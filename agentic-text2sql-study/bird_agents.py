"""
BIRD Text-to-SQL Agents — the "agent library."

This module is deliberately kept separate from the eval harness
(bird_sql_agent.py): it exposes a single AGENT_BUILDERS registry mapping a
name to a `(model_spec: str) -> CompiledGraph` factory, and every agent
produces output compatible with the same contract (sql, execution_result,
error, attempts, tokens_used). The eval harness only ever touches that
registry — it never reaches into an agent's internals — so it can evaluate
any agent that conforms to the interface, not just the ones defined here.

Each agent below is a small, LLM-prompting-level implementation of a
different strategy from the text-to-SQL research literature, so that
comparing them isolates *architecture* as the variable (all target the same
underlying chat model):

    baseline          — naive single-shot generation, no repair. The
                         standard control condition in text-to-SQL LLM
                         evaluations (e.g. Rajkumar et al. 2022).
    self_correction    — generate → execute → on error, an LLM "fixer"
                         rewrites the query, up to MAX_RETRIES times. Maps
                         to the self-repair line of work (DIN-SQL's
                         correction module; "Self-Debugging"-style repair).
    schema_linking     — an LLM call first selects the relevant tables from
                         the full schema; generation only sees the pruned
                         schema. Maps to schema-linking research (RESDSQL,
                         DIN-SQL's schema-linking module) — pruning
                         irrelevant tables reduces hallucination on wide
                         schemas, at the risk of excluding a needed table.
    self_consistency   — samples k candidate queries at higher temperature,
                         executes each, and majority-votes by execution
                         result (not text). No LLM-driven repair; robustness
                         comes from sampling (DAIL-SQL; Wang et al. 2022
                         self-consistency prompting).
    decompose_verify   — a planner LLM breaks the question into a short
                         sub-step plan before generation; after execution
                         succeeds, a separate verifier LLM checks the SQL
                         against the question's *intent* (not just whether it
                         ran) and, on failure, sends it back with feedback for
                         a dedicated reviser. Maps to the multi-role,
                         guided-error-correction line of work (MAC-SQL's
                         Selector/Decomposer/Refiner roles; SQL-of-Thought).
                         Unlike self_correction/schema_linking, its retry loop
                         is triggered by a semantic judgment, not only a
                         SQLite execution error.

baseline_anonymized is not a sixth *strategy* in that sense — it's a diagnostic
twin of baseline for detecting benchmark contamination. Every table/column name
in the schema and the evidence hint is replaced with a generic token (tbl_1,
col_1, col_2, ...) before the LLM ever sees it, and the model's SQL is translated
back to real identifiers before execution (see the CONTAMINATION-DETECTION
ABLATION section: anonymize_schema/anonymize_text/deanonymize_sql). Compare
its accuracy against plain baseline on the same question set: a big drop under
anonymization suggests the model was recognizing memorized schema names from a
public benchmark's published solutions rather than reasoning from structure; no
drop (expected on a dataset with nothing to memorize, e.g. a synthetic one)
validates that the anonymization mechanism itself isn't just breaking queries.

Graph shapes:
    baseline:            START -> schema_retriever -> sql_generator -> sql_executor -> END
    baseline_anonymized: START -> schema_retriever -> schema_anonymizer -> sql_generator -> sql_deanonymizer -> sql_executor -> END
    self_correction:     START -> schema_retriever -> sql_generator -> sql_executor -> [sql_fixer loop] -> END
    schema_linking:      START -> schema_retriever -> schema_linker -> sql_generator -> sql_executor -> [sql_fixer loop] -> END
    self_consistency:    START -> schema_retriever -> sample_and_vote -> END
    decompose_verify:    START -> schema_retriever -> decomposer -> sql_generator -> sql_executor
                         -> [sql_fixer loop on execution error] -> verifier -> [sql_reviser loop on semantic fail] -> END
"""

from __future__ import annotations

import re
import json
import time
import sqlite3
import functools
from pathlib import Path
from typing import TypedDict, Literal, Callable

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from bird_models import get_chat_model, record_usage
from task_spec import TaskSpec, ScoreResult


# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

MAX_RETRIES = 3


# ---------------------------------------------------------------------------
# STATE — shared by every agent. Agents that don't use a field (e.g.
# full_schema outside schema_linking) simply leave it unused.
# ---------------------------------------------------------------------------

class SQLAgentState(TypedDict):
    question: str          # NL question from BIRD
    db_id: str              # database name
    db_path: str             # path to .sqlite file
    evidence: str             # BIRD-provided extra context / hints
    schema: str                # schema actually used for generation (pruned for schema_linking)
    full_schema: str            # complete extracted schema, always populated by schema_retriever
    sql: str                      # current SQL being tried
    execution_result: list | None  # rows returned (None if error)
    error: str | None               # SQLite error message
    attempts: int                     # how many times sql_executor (or sampling) has run
    tokens_used: int                    # cumulative LLM tokens spent on this question
    decomposition: str                    # decompose_verify only: planner's sub-step plan
    verifier_feedback: str | None           # decompose_verify only: verifier's critique, if any
    verified: bool                            # decompose_verify only: whether the verifier passed the SQL
    schema_token_map: dict[str, str]            # baseline_anonymized only: token -> real identifier


# ---------------------------------------------------------------------------
# HELPERS — shared by every agent
# ---------------------------------------------------------------------------

def extract_sql(raw: str) -> str:
    """Strip markdown fences that the LLM sometimes wraps around SQL."""
    match = re.search(r"```(?:sql)?\s*([\s\S]*?)```", raw, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return raw.strip()


def read_db_schema(db_path: str) -> list[tuple[str, list[tuple[str, str]], list]]:
    """Structured schema: [(table, [(column, declared_type), ...], sample_rows), ...].
    Shared by get_db_schema and the anonymized variant so both render identically."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cur.fetchall()]
    out = []
    for table in tables:
        cur.execute(f"PRAGMA table_info(`{table}`)")
        cols = [(c[1], c[2]) for c in cur.fetchall()]
        try:
            cur.execute(f"SELECT * FROM `{table}` LIMIT 3")
            samples = cur.fetchall()
        except Exception:
            samples = []
        out.append((table, cols, samples))
    conn.close()
    return out


def _render_schema(tables: list[tuple[str, list[tuple[str, str]], list]]) -> str:
    return "\n\n".join(
        f"Table {table} ({', '.join(f'{name} {ctype}' for name, ctype in cols)})\nSample rows: {samples}"
        for table, cols, samples in tables
    )


def get_db_schema(db_path: str) -> str:
    """Return a compact schema string with column types and 3 sample rows per table."""
    return _render_schema(read_db_schema(db_path))


SQL_TIMEOUT_S = 30.0  # matches the official BIRD evaluator's per-query timeout


def run_sql(db_path: str, sql: str, timeout_s: float = SQL_TIMEOUT_S) -> tuple[list | None, str | None]:
    """Execute SQL read-only and return (rows, None) on success or (None, error_str) on failure.

    A query running longer than timeout_s is interrupted and reported as an error
    ("interrupted"), so one pathological query can't stall a whole eval run.
    """
    conn = None
    try:
        conn = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
        deadline = time.monotonic() + timeout_s
        # Return non-zero to abort; checked every 10k SQLite VM instructions.
        conn.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
        rows = conn.execute(sql).fetchall()
        return rows, None
    except Exception as exc:
        msg = str(exc)
        if msg == "interrupted":
            msg = f"timeout: query exceeded {timeout_s:.0f}s"
        return None, msg
    finally:
        if conn is not None:
            conn.close()


@functools.lru_cache(maxsize=4096)
def run_gold_sql(db_path: str, sql: str) -> tuple[tuple | None, str | None]:
    """run_sql for gold queries, memoized: every agent in a comparison is scored
    against the same gold rows, so each gold query only executes once per process."""
    rows, err = run_sql(db_path, sql)
    return (tuple(rows) if rows is not None else None), err


def results_match(pred: list | None, gold: list | None) -> bool:
    """Execution accuracy, as in the official BIRD evaluator: the predicted and gold
    result sets match if they contain the same rows, ignoring order and duplicates."""
    if pred is None or gold is None:
        return False
    return set(map(tuple, pred)) == set(map(tuple, gold))


def _token_count(resp) -> int:
    """Total tokens for one LLM response; also feeds bird_models.TOKEN_METER so the
    harness can attribute exact input/output tokens (and dollars) per question."""
    return record_usage(resp)


def _response_text(resp) -> str:
    """Normalize an AIMessage's content to plain text.

    OpenAI always returns content as a string; some providers (e.g. Anthropic) can
    return a list of content blocks instead (text blocks mixed with others), so this
    can't assume a uniform shape across providers.
    """
    content = resp.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


_TABLE_HEADER_RE = re.compile(r"^Table\s+(\S+)\s*\(", re.IGNORECASE)


def _prune_schema(full_schema: str, table_names: list[str]) -> str:
    """Keep only the schema blocks whose table name appears in `table_names`."""
    wanted = {t.strip().strip("`").lower() for t in table_names}
    kept = []
    for block in full_schema.split("\n\n"):
        m = _TABLE_HEADER_RE.match(block)
        if m and m.group(1).strip("`").lower() in wanted:
            kept.append(block)
    return "\n\n".join(kept)


# ---------------------------------------------------------------------------
# CONTAMINATION-DETECTION ABLATION — anonymize/deanonymize schema identifiers.
#
# Rationale: a model that scored well on a public benchmark because it partially
# memorized question->SQL pairs from that benchmark's own published solutions should
# score much worse once table/column names stop matching whatever it memorized. A
# model reasoning from schema structure alone should hold steady. Renaming every
# identifier to a generic token (T1, C1, C2, ...) and translating the model's SQL
# back to real names before execution isolates exactly that variable — see
# build_baseline_anonymized_agent below.
#
# Design (v2 — v1 had three flaws that confounded the probe, fixed here):
#   - Tokens are tbl_N / col_N. v1 used T1/C1, but LLMs conventionally alias
#     tables as T1, T2 ("FROM x AS T1"), so back-translation rewrote aliases.
#   - Built from the database (PRAGMA), not by re-parsing schema text. v1 split
#     each column entry at the first space, so names like "Free Meal Count (K-12)"
#     were truncated to "Free" and the rest of the real name leaked through.
#   - The evidence hint is anonymized too. It routinely names real identifiers
#     (e.g. "Currency = 'EUR'") that otherwise refer to nothing in the anonymized
#     schema — penalizing the agent for reasons unrelated to memorization.
#     Identifiers appearing as plain words in evidence prose are replaced as well;
#     leaving them would leak the real name.
#   - One token per distinct identifier NAME (case-insensitive, as in SQLite), not
#     per (table, column). Back-translation stays unambiguous, and a name shared
#     across tables (typically a join key) keeps the same cue it carries in the real
#     schema: the probe removes names, not structure.
#
# Deliberately NOT altered: the question (the natural-language task input), sample
# row values, and literals — so this probes memorization of schema *names*, not of
# data values. Back-translation also rewrites a token inside a string literal; an
# LLM has no reason to write one there, so this is accepted.
# ---------------------------------------------------------------------------

# A single-quoted SQL string literal ('' is an escaped quote). Capturing group so
# re.split keeps the literals in the output at odd indices.
_SQL_STRING_LITERAL_RE = re.compile(r"('(?:[^']|'')*')")

_SQL_WORDS = frozenset("""
    select from where group order by having limit offset join inner left right outer cross
    natural on using as and or not in is null like glob between exists case when then else
    end distinct all union intersect except asc desc cast collate values insert update
    delete into set create table index view primary key foreign references default check
    unique count sum avg min max total abs round length substr lower upper coalesce ifnull
    iif date time datetime julianday strftime
""".split())

_ANON_TOKEN_RE = re.compile(
    r"`((?:tbl|col)_\d+)`|\"((?:tbl|col)_\d+)\"|\[((?:tbl|col)_\d+)\]|\b((?:tbl|col)_\d+)\b"
)


def anonymize_schema(db_path: str) -> tuple[str, dict[str, str], dict[str, str]]:
    """Return (anonymized schema text, token -> real name, real name (lowercased) -> token).

    Rendering is identical to get_db_schema except for the identifiers themselves.
    """
    tables = read_db_schema(db_path)
    table_tok: dict[str, str] = {}
    col_tok: dict[str, str] = {}
    token_to_real: dict[str, str] = {}
    for table, cols, _ in tables:
        if table.lower() not in table_tok:
            tok = f"tbl_{len(table_tok) + 1}"
            table_tok[table.lower()], token_to_real[tok] = tok, table
        for name, _ in cols:
            if name.lower() not in col_tok:
                tok = f"col_{len(col_tok) + 1}"
                col_tok[name.lower()], token_to_real[tok] = tok, name

    anon = [
        (table_tok[t.lower()], [(col_tok[n.lower()], ctype) for n, ctype in cols], samples)
        for t, cols, samples in tables
    ]
    # On a table/column name clash, the column token wins for free text: evidence
    # hints overwhelmingly reference columns.
    real_to_token = {**table_tok, **col_tok}
    return _render_schema(anon), token_to_real, real_to_token


def anonymize_text(text: str, real_to_token: dict[str, str]) -> str:
    """Replace real identifiers in free text (the evidence hint) with their tokens.
    Matches bare names (not touching other word characters) and `quoted` / "quoted" /
    [quoted] forms, case-insensitively; longest names first so a multi-word name
    like "Free Meal Count (K-12)" is replaced before its prefix "Free".

    Single-quoted string literals are left untouched: they hold data VALUES, which
    can coincide with identifier names (e.g. position = 'Member' in a schema with a
    `member` table) and must reach the model unchanged."""
    if not text:
        return text
    patterns = []
    for r in sorted(real_to_token, key=len, reverse=True):
        esc = re.escape(r)
        quoted = rf"`{esc}`|\"{esc}\"|\[{esc}\]"
        # A name that is also an SQL keyword/function (e.g. the financial DB's `order`
        # table) is only replaced when quoted, as SQL itself requires — bare, it is
        # far more likely the keyword ("ORDER BY") or an English word.
        pattern = quoted if r.lower() in _SQL_WORDS else rf"{quoted}|(?<!\w){esc}(?!\w)"
        patterns.append((re.compile(pattern, re.IGNORECASE), real_to_token[r]))
    # Even-indexed pieces are outside quotes; odd-indexed ones are 'literals' (kept verbatim).
    pieces = _SQL_STRING_LITERAL_RE.split(text)
    for i in range(0, len(pieces), 2):
        for pattern, tok in patterns:
            pieces[i] = pattern.sub(tok, pieces[i])
    return "".join(pieces)


def _quote_ident(name: str) -> str:
    return "`" + name.replace("`", "``") + "`"


def deanonymize_sql(sql: str, token_to_real: dict[str, str]) -> str:
    """Translate a query written against tbl_N/col_N tokens back to real identifiers,
    in a single pass (no cascading replacements). Every real name is emitted
    backtick-quoted, which is valid for any SQLite identifier — including names
    with spaces or parentheses. Unknown tokens are left as-is (and will fail to
    execute, which is the honest outcome)."""

    def repl(m: re.Match) -> str:
        tok = next(g for g in m.groups() if g)
        real = token_to_real.get(tok)
        return _quote_ident(real) if real is not None else m.group(0)

    return _ANON_TOKEN_RE.sub(repl, sql)


# ---------------------------------------------------------------------------
# NODES shared across agents — no LLM dependency, so module-level.
# ---------------------------------------------------------------------------

def schema_retriever(state: SQLAgentState) -> dict:
    schema = get_db_schema(state["db_path"])
    return {"schema": schema, "full_schema": schema, "attempts": 0}


def sql_executor(state: SQLAgentState) -> dict:
    rows, error = run_sql(state["db_path"], state["sql"])
    return {
        "execution_result": rows,
        "error": error,
        "attempts": state["attempts"] + 1,
    }


def route_after_execution(state: SQLAgentState) -> Literal["sql_fixer", "__end__"]:
    if state["error"] and state["attempts"] < MAX_RETRIES:
        return "sql_fixer"
    return END


_GEN_SYSTEM = """\
You are an expert SQLite SQL writer.
Given a database schema, an optional evidence hint, and a natural language question,
write a single valid SQLite SQL query that correctly answers the question.

Rules:
- Output ONLY the raw SQL query — no explanation, no markdown fences.
- Backtick-quote any table or column names that contain spaces or special characters.
- Prefer explicit JOINs over implicit comma joins.
- Use LIMIT only when the question implies a count or "top N"."""


_FIX_SYSTEM = """\
You are an expert SQLite SQL debugger.
A SQL query failed with an error. Produce a corrected version that fixes the error
and still answers the original question.

Rules:
- Output ONLY the corrected SQL — no explanation, no markdown fences."""


def _make_sql_nodes(llm) -> tuple[Callable, Callable]:
    """Build (sql_generator, sql_fixer) node functions closed over `llm`.

    Shared by baseline / self_correction / schema_linking — they only differ
    in which schema (full vs. pruned) ends up in state["schema"] and in
    whether sql_fixer is ever wired into the graph.
    """

    def sql_generator(state: SQLAgentState) -> dict:
        prompt = (
            f"Schema:\n{state['schema']}\n\n"
            f"Evidence: {state['evidence'] or 'None'}\n\n"
            f"Question: {state['question']}\n\n"
            "SQL:"
        )
        resp = llm.invoke([SystemMessage(content=_GEN_SYSTEM), HumanMessage(content=prompt)])
        return {
            "sql": extract_sql(_response_text(resp)),
            "error": None,
            "execution_result": None,
            "tokens_used": state.get("tokens_used", 0) + _token_count(resp),
        }

    def sql_fixer(state: SQLAgentState) -> dict:
        prompt = (
            f"Schema:\n{state['schema']}\n\n"
            f"Evidence: {state['evidence'] or 'None'}\n\n"
            f"Question: {state['question']}\n\n"
            f"Failed SQL:\n{state['sql']}\n\n"
            f"Error: {state['error']}\n\n"
            "Fixed SQL:"
        )
        resp = llm.invoke([SystemMessage(content=_FIX_SYSTEM), HumanMessage(content=prompt)])
        return {
            "sql": extract_sql(_response_text(resp)),
            "error": None,
            "execution_result": None,
            "tokens_used": state.get("tokens_used", 0) + _token_count(resp),
        }

    return sql_generator, sql_fixer


# ---------------------------------------------------------------------------
# AGENT 1 — baseline: naive single-shot, no repair
# ---------------------------------------------------------------------------

def build_baseline_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)
    sql_generator, _ = _make_sql_nodes(llm)

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("sql_generator", sql_generator)
    builder.add_node("sql_executor", sql_executor)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "sql_generator")
    builder.add_edge("sql_generator", "sql_executor")
    builder.add_edge("sql_executor", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 1b — baseline_anonymized: baseline, but the LLM only ever sees a schema
# with every table/column renamed to a generic token. Not a "better" agent —
# a diagnostic twin of baseline for the contamination ablation described above.
# Single-shot, no repair loop, so the only variable versus baseline is whether
# schema identifiers are real or anonymized.
# ---------------------------------------------------------------------------

def build_baseline_anonymized_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)
    sql_generator, _ = _make_sql_nodes(llm)

    def schema_anonymizer(state: SQLAgentState) -> dict:
        anon_schema, token_to_real, real_to_token = anonymize_schema(state["db_path"])
        return {
            "schema": anon_schema,
            "schema_token_map": token_to_real,
            # Only the agent's view of the evidence changes; scoring and the logged
            # record use the dataset item, not this state.
            "evidence": anonymize_text(state["evidence"], real_to_token),
        }

    def sql_deanonymizer(state: SQLAgentState) -> dict:
        return {"sql": deanonymize_sql(state["sql"], state["schema_token_map"])}

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("schema_anonymizer", schema_anonymizer)
    builder.add_node("sql_generator", sql_generator)
    builder.add_node("sql_deanonymizer", sql_deanonymizer)
    builder.add_node("sql_executor", sql_executor)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "schema_anonymizer")
    builder.add_edge("schema_anonymizer", "sql_generator")
    builder.add_edge("sql_generator", "sql_deanonymizer")
    builder.add_edge("sql_deanonymizer", "sql_executor")
    builder.add_edge("sql_executor", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 2 — self_correction: generate/execute/fix retry loop
# ---------------------------------------------------------------------------

def build_self_correction_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)
    sql_generator, sql_fixer = _make_sql_nodes(llm)

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("sql_generator", sql_generator)
    builder.add_node("sql_executor", sql_executor)
    builder.add_node("sql_fixer", sql_fixer)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "sql_generator")
    builder.add_edge("sql_generator", "sql_executor")
    builder.add_conditional_edges(
        "sql_executor",
        route_after_execution,
        {"sql_fixer": "sql_fixer", END: END},
    )
    builder.add_edge("sql_fixer", "sql_executor")

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 3 — schema_linking: prune schema before generation, then retry loop
# ---------------------------------------------------------------------------

class _SchemaLinkResult(BaseModel):
    relevant_tables: list[str] = Field(
        description=(
            "Names of tables from the schema needed to answer the question. "
            "Include a table if a column from it is referenced by the question, "
            "or if it's needed to join between two other needed tables."
        )
    )


def build_schema_linking_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)
    sql_generator, sql_fixer = _make_sql_nodes(llm)

    def schema_linker(state: SQLAgentState) -> dict:
        linker_llm = llm.with_structured_output(_SchemaLinkResult, include_raw=True)
        result = linker_llm.invoke([
            SystemMessage(content=(
                "You are a database schema analyst. Given a full schema and a question, "
                "list only the table names needed to answer it. Always include any table "
                "required for a necessary join, even if it isn't directly mentioned."
            )),
            HumanMessage(content=(
                f"Schema:\n{state['full_schema']}\n\n"
                f"Evidence: {state['evidence'] or 'None'}\n\n"
                f"Question: {state['question']}"
            )),
        ])
        parsed: _SchemaLinkResult | None = result.get("parsed")
        tokens = _token_count(result.get("raw"))
        pruned = _prune_schema(state["full_schema"], parsed.relevant_tables) if parsed else ""
        return {
            # Fall back to the full schema if linking failed to parse or pruned everything away.
            "schema": pruned or state["full_schema"],
            "tokens_used": state.get("tokens_used", 0) + tokens,
        }

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("schema_linker", schema_linker)
    builder.add_node("sql_generator", sql_generator)
    builder.add_node("sql_executor", sql_executor)
    builder.add_node("sql_fixer", sql_fixer)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "schema_linker")
    builder.add_edge("schema_linker", "sql_generator")
    builder.add_edge("sql_generator", "sql_executor")
    builder.add_conditional_edges(
        "sql_executor",
        route_after_execution,
        {"sql_fixer": "sql_fixer", END: END},
    )
    builder.add_edge("sql_fixer", "sql_executor")

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 4 — self_consistency: sample k candidates, majority-vote by execution result
# ---------------------------------------------------------------------------

def build_self_consistency_agent(model_spec: str, temperature: float = 0.7, k: int = 5):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)

    def sample_and_vote(state: SQLAgentState) -> dict:
        candidates = []
        tokens_total = state.get("tokens_used", 0)

        for _ in range(k):
            prompt = (
                f"Schema:\n{state['schema']}\n\n"
                f"Evidence: {state['evidence'] or 'None'}\n\n"
                f"Question: {state['question']}\n\n"
                "SQL:"
            )
            resp = llm.invoke([SystemMessage(content=_GEN_SYSTEM), HumanMessage(content=prompt)])
            sql = extract_sql(_response_text(resp))
            tokens_total += _token_count(resp)
            rows, error = run_sql(state["db_path"], sql)
            candidates.append({"sql": sql, "rows": rows, "error": error})

        # Group candidates that executed successfully by their result set, vote for the
        # largest group (ties: earliest-sampled group wins). Keyed by the SET of rows —
        # the same equivalence the scorer uses (results_match) — which also avoids the
        # TypeError that sorting raised on rows mixing NULL with numbers or text.
        groups: dict[frozenset, list[dict]] = {}
        for c in candidates:
            if c["error"] is None:
                key = frozenset(map(tuple, c["rows"]))
                groups.setdefault(key, []).append(c)

        if groups:
            winner = max(groups.values(), key=len)[0]
            return {
                "sql": winner["sql"],
                "execution_result": winner["rows"],
                "error": None,
                "attempts": k,
                "tokens_used": tokens_total,
            }

        # Every candidate errored — surface the first one so failure taxonomy has something to classify.
        first = candidates[0]
        return {
            "sql": first["sql"],
            "execution_result": None,
            "error": first["error"],
            "attempts": k,
            "tokens_used": tokens_total,
        }

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("sample_and_vote", sample_and_vote)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "sample_and_vote")
    builder.add_edge("sample_and_vote", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 5 — decompose_verify: plan -> generate -> execute -> semantically
# verify -> revise-on-failure. Two independent retry loops share the same
# `attempts` budget: sql_fixer repairs execution errors (as in
# self_correction), sql_reviser repairs semantic mismatches the verifier
# flags even when the query executed cleanly.
# ---------------------------------------------------------------------------

class _VerificationResult(BaseModel):
    passes: bool = Field(
        description=(
            "True only if the SQL query clearly and completely answers the question "
            "given the schema and evidence — right tables, right filters, right "
            "aggregation grain, right columns selected."
        )
    )
    feedback: str = Field(
        description=(
            "If passes is False, a specific, actionable explanation of what's wrong "
            "(e.g. 'missing a filter on the evidence's date range', 'grouping by the "
            "wrong column', 'join duplicates rows'). Empty string if passes is True."
        )
    )


_DECOMPOSE_SYSTEM = """\
You are a database query planning assistant. Given a schema, an optional evidence
hint, and a natural language question, write a short step-by-step plan for the SQL
query needed to answer it. Do NOT write SQL.

Your plan should note:
- which table(s) are needed and how they join
- which filters/conditions apply, including anything mentioned in the evidence
- whether an aggregation or GROUP BY is needed, and at what grain
- what the final selected column(s) should be

Keep it to 3-6 short bullet points."""


_VERIFY_SYSTEM = """\
You are a meticulous SQL reviewer for a text-to-SQL system. Given a question, an
optional evidence hint, a schema, the plan the query was supposed to follow, the SQL
query itself, and a sample of the rows it returned, judge whether the query genuinely
answers the question as intended — not just whether it ran without error.

Check for:
- wrong aggregation level or a missing/incorrect GROUP BY
- filters or conditions from the question or evidence that got dropped
- wrong join cardinality (duplicated or missing rows)
- selecting the wrong or extra columns
- a suspiciously empty result when the question implies data should exist

Only pass a query that clearly implements the question's intent."""


_REVISE_SYSTEM = """\
You are an expert SQLite SQL writer performing a revision. A reviewer inspected your
SQL query against the original question and flagged an issue. Rewrite the query to
fix it while still answering the original question.

Rules:
- Output ONLY the corrected SQL — no explanation, no markdown fences."""


def build_decompose_verify_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6)
    _, sql_fixer = _make_sql_nodes(llm)

    def decomposer(state: SQLAgentState) -> dict:
        prompt = (
            f"Schema:\n{state['schema']}\n\n"
            f"Evidence: {state['evidence'] or 'None'}\n\n"
            f"Question: {state['question']}\n\n"
            "Plan:"
        )
        resp = llm.invoke([SystemMessage(content=_DECOMPOSE_SYSTEM), HumanMessage(content=prompt)])
        return {
            "decomposition": _response_text(resp).strip(),
            "tokens_used": state.get("tokens_used", 0) + _token_count(resp),
        }

    def sql_generator_with_plan(state: SQLAgentState) -> dict:
        prompt = (
            f"Schema:\n{state['schema']}\n\n"
            f"Evidence: {state['evidence'] or 'None'}\n\n"
            f"Plan:\n{state['decomposition']}\n\n"
            f"Question: {state['question']}\n\n"
            "SQL:"
        )
        resp = llm.invoke([SystemMessage(content=_GEN_SYSTEM), HumanMessage(content=prompt)])
        return {
            "sql": extract_sql(_response_text(resp)),
            "error": None,
            "execution_result": None,
            "verified": False,
            "verifier_feedback": None,
            "tokens_used": state.get("tokens_used", 0) + _token_count(resp),
        }

    def verifier(state: SQLAgentState) -> dict:
        verifier_llm = llm.with_structured_output(_VerificationResult, include_raw=True)
        sample_rows = (state["execution_result"] or [])[:5]
        result = verifier_llm.invoke([
            SystemMessage(content=_VERIFY_SYSTEM),
            HumanMessage(content=(
                f"Schema:\n{state['schema']}\n\n"
                f"Evidence: {state['evidence'] or 'None'}\n\n"
                f"Plan:\n{state['decomposition']}\n\n"
                f"Question: {state['question']}\n\n"
                f"SQL:\n{state['sql']}\n\n"
                f"Sample result rows (up to 5): {sample_rows}"
            )),
        ])
        parsed: _VerificationResult | None = result.get("parsed")
        tokens = _token_count(result.get("raw"))
        # Fail open on a parse failure — don't burn retries second-guessing a query
        # the verifier couldn't even score.
        passes = parsed.passes if parsed else True
        feedback = parsed.feedback if parsed else ""
        return {
            "verified": passes,
            "verifier_feedback": feedback,
            "tokens_used": state.get("tokens_used", 0) + tokens,
        }

    def sql_reviser(state: SQLAgentState) -> dict:
        prompt = (
            f"Schema:\n{state['schema']}\n\n"
            f"Evidence: {state['evidence'] or 'None'}\n\n"
            f"Plan:\n{state['decomposition']}\n\n"
            f"Question: {state['question']}\n\n"
            f"Current SQL:\n{state['sql']}\n\n"
            f"Reviewer feedback: {state['verifier_feedback']}\n\n"
            "Corrected SQL:"
        )
        resp = llm.invoke([SystemMessage(content=_REVISE_SYSTEM), HumanMessage(content=prompt)])
        return {
            "sql": extract_sql(_response_text(resp)),
            "error": None,
            "execution_result": None,
            "tokens_used": state.get("tokens_used", 0) + _token_count(resp),
        }

    def route_after_execution_verify(state: SQLAgentState) -> Literal["sql_fixer", "verifier", "__end__"]:
        if state["error"]:
            if state["attempts"] < MAX_RETRIES:
                return "sql_fixer"
            return END
        return "verifier"

    def route_after_verify(state: SQLAgentState) -> Literal["sql_reviser", "__end__"]:
        if not state["verified"] and state["attempts"] < MAX_RETRIES:
            return "sql_reviser"
        return END

    builder = StateGraph(SQLAgentState)
    builder.add_node("schema_retriever", schema_retriever)
    builder.add_node("decomposer", decomposer)
    builder.add_node("sql_generator", sql_generator_with_plan)
    builder.add_node("sql_executor", sql_executor)
    builder.add_node("sql_fixer", sql_fixer)
    builder.add_node("verifier", verifier)
    builder.add_node("sql_reviser", sql_reviser)

    builder.add_edge(START, "schema_retriever")
    builder.add_edge("schema_retriever", "decomposer")
    builder.add_edge("decomposer", "sql_generator")
    builder.add_edge("sql_generator", "sql_executor")
    builder.add_conditional_edges(
        "sql_executor",
        route_after_execution_verify,
        {"sql_fixer": "sql_fixer", "verifier": "verifier", END: END},
    )
    builder.add_edge("sql_fixer", "sql_executor")
    builder.add_conditional_edges(
        "verifier",
        route_after_verify,
        {"sql_reviser": "sql_reviser", END: END},
    )
    builder.add_edge("sql_reviser", "sql_executor")

    return builder.compile()


# ---------------------------------------------------------------------------
# REGISTRY — the interface the eval harness consumes. It never reaches past
# this dict into an agent's internals.
# ---------------------------------------------------------------------------

AGENT_BUILDERS: dict[str, Callable[[str], object]] = {
    "baseline": build_baseline_agent,
    "baseline_anonymized": build_baseline_anonymized_agent,
    "self_correction": build_self_correction_agent,
    "schema_linking": build_schema_linking_agent,
    "self_consistency": build_self_consistency_agent,
    "decompose_verify": build_decompose_verify_agent,
}


# ---------------------------------------------------------------------------
# SINGLE-QUESTION RUNNER — same call shape regardless of which agent built the graph
# ---------------------------------------------------------------------------

def run_one(graph, question: str, db_id: str, db_path: str, evidence: str = "") -> dict:
    state: SQLAgentState = {
        "question": question,
        "db_id": db_id,
        "db_path": db_path,
        "evidence": evidence,
        "schema": "",
        "full_schema": "",
        "sql": "",
        "execution_result": None,
        "error": None,
        "attempts": 0,
        "tokens_used": 0,
        "decomposition": "",
        "verifier_feedback": None,
        "verified": False,
        "schema_token_map": {},
    }
    return graph.invoke(state)


# ---------------------------------------------------------------------------
# FAILURE TAXONOMY — the "Docent" analogue: buckets each miss instead of
# collapsing everything into a single accuracy number. Lives here (not in
# bird_harness.py) because it's SQL-specific: it pattern-matches sqlite error
# text, which only ever shows up for this task's scorer.
# ---------------------------------------------------------------------------

_FAILURE_PATTERNS = [
    (re.compile(r"no such column", re.IGNORECASE), "schema_error_column"),
    (re.compile(r"no such table", re.IGNORECASE), "schema_error_table"),
    (re.compile(r"ambiguous column name", re.IGNORECASE), "ambiguous_reference"),
    (re.compile(r"syntax error", re.IGNORECASE), "syntax_error"),
]


def classify_failure(error: str | None, correct: bool) -> str:
    """Rule-based failure taxonomy used in the eval report's failure-mode breakdown."""
    if error:
        for pattern, label in _FAILURE_PATTERNS:
            if pattern.search(error):
                return label
        return "other_execution_error"
    if not correct:
        return "wrong_result_semantic"
    return "correct"


# ---------------------------------------------------------------------------
# TASK GLUE — the text2sql TaskSpec that bird_harness.evaluate() runs against.
# Reproduces the exact loop body evaluate() used to hardcode, just factored
# into the pluggable interface so a second task type (tool_use) can register
# alongside it without evaluate() knowing anything SQL-specific.
# ---------------------------------------------------------------------------

def _load_dataset_text2sql(spec) -> list[dict]:
    with open(spec.dev_json, encoding="utf-8") as f:
        dev = json.load(f)
    db_dir = Path(spec.db_dir)
    for item in dev:
        item["db_path"] = str(db_dir / item["db_id"] / f"{item['db_id']}.sqlite")
    return dev


def _run_item_text2sql(graph, item: dict) -> dict:
    return run_one(
        graph,
        question=item["question"],
        db_id=item["db_id"],
        db_path=item["db_path"],
        evidence=item.get("evidence", ""),
    )


def _score_text2sql(item: dict, result: dict) -> ScoreResult:
    """Score against item["SQL"]. If the dataset also carries an alternative gold
    (item["SQL_original"], e.g. the uncorrected Mini-Dev annotation), the same
    prediction is scored against it too — one agent run, two gold sets, so the
    original-vs-corrected comparison is paired on identical predictions."""
    pred = result["execution_result"]
    gold_rows, gold_err = run_gold_sql(item["db_path"], item["SQL"])
    correct = results_match(pred, gold_rows)
    detail = {"predicted_sql": result["sql"], "gold_sql": item["SQL"], "gold_error": gold_err}

    if "SQL_original" in item:
        if item["SQL_original"] == item["SQL"]:
            correct_orig, orig_err = correct, gold_err
        else:
            orig_rows, orig_err = run_gold_sql(item["db_path"], item["SQL_original"])
            correct_orig = results_match(pred, orig_rows)
        detail.update(correct_original_gold=correct_orig, gold_original_error=orig_err)

    return ScoreResult(correct=correct, category=classify_failure(result.get("error"), correct), detail=detail)


def _record_extra_text2sql(item: dict, result: dict, score: ScoreResult) -> dict:
    rec = {
        "question_id": item.get("question_id"),
        "db_id": item["db_id"],
        "question": item["question"],
        "evidence": item.get("evidence", ""),
        "predicted_sql": result["sql"],
        "gold_sql": item["SQL"],
        "gold_error": score.detail.get("gold_error"),
    }
    if "SQL_original" in item:
        rec.update(
            gold_sql_original=item["SQL_original"],
            gold_corrected=item.get("gold_corrected", item["SQL_original"] != item["SQL"]),
            correct_original_gold=score.detail["correct_original_gold"],
            gold_original_error=score.detail.get("gold_original_error"),
        )
    return rec


def _describe_text2sql(i: int, total: int, item: dict, result: dict, score: ScoreResult) -> str:
    mark = "PASS" if score.correct else "FAIL"
    retry_note = f" (attempts: {result['attempts']})" if result["attempts"] > 1 else ""
    diff = item.get("difficulty", "simple")
    line = f"[{i + 1:3d}/{total}] {mark:4s} [{diff:11s}] {item['db_id']}: {item['question'][:55]}{retry_note}"
    if not score.correct:
        line += f"\n  Q:    {item['question']}"
        line += f"\n  AGENT:{result['sql']}"
        line += f"\n  GOLD: {item['SQL']}"
        if result.get("error"):
            line += f"\n  ERR:  {result['error'][:120]}"
        line += "\n"
    return line


TEXT2SQL_TASK = TaskSpec(
    name="text2sql",
    agent_builders=AGENT_BUILDERS,
    load_dataset=_load_dataset_text2sql,
    run_item=_run_item_text2sql,
    scorer=_score_text2sql,
    group_key=lambda item: item.get("difficulty", "simple"),
    record_extra=_record_extra_text2sql,
    describe=_describe_text2sql,
    group_order=["simple", "moderate", "challenging"],
)
