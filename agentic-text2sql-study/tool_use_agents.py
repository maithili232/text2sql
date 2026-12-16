"""
Tool-Use Agents — the second task type behind the pluggable eval harness.

Mirrors bird_agents.py's shape exactly: an AGENT_BUILDERS registry mapping a
name to a `(model_spec: str) -> CompiledGraph` factory, a run_one() with a
fixed call signature, and a TaskSpec (TOOL_USE_TASK, at the bottom) that
bird_harness.evaluate() drives without knowing anything tool-use-specific.

Where text2sql scores "did the SQL execute to the right rows," this task
scores "did the agent call the right tool(s), with the right arguments."
The tools below are deterministic stubs (small lookup tables, no real APIs)
for the same reason BIRD's databases are local sqlite files: reproducible,
offline, zero-cost grading.

Agents:
    react         — multi-step tool loop: call a tool, see its result, decide
                    whether to call another or answer. Standard ReAct pattern.
    single_shot   — one LLM turn only: every tool call it's going to make must
                    be decided in that turn, no chance to react to a result.
                    Useful contrast for whether an agent even attempts
                    multi-step composition vs. front-loading everything.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TypedDict, Literal, Callable

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from bird_models import get_chat_model
from task_spec import TaskSpec, ScoreResult


# ---------------------------------------------------------------------------
# TOOLS — deterministic stubs, not real APIs. Only their name/args matter for
# scoring; the returned values just let a multi-step agent form a final answer.
# ---------------------------------------------------------------------------

_WEATHER_DB = {"boston": "58F and cloudy", "tokyo": "72F and sunny", "paris": "61F and rainy"}
_STOCK_DB = {"AAPL": 227.50, "GOOG": 172.30, "MSFT": 415.20}
_FX_RATES = {("USD", "EUR"): 0.92, ("USD", "JPY"): 149.0, ("EUR", "USD"): 1.09}


@tool
def get_weather(city: str) -> str:
    """Get the current weather for a city."""
    return _WEATHER_DB.get(city.strip().lower(), "unknown city")


@tool
def get_stock_price(ticker: str) -> float:
    """Get the current stock price for a ticker symbol."""
    return _STOCK_DB.get(ticker.strip().upper(), -1.0)


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> float:
    """Convert an amount from one currency to another."""
    rate = _FX_RATES.get((from_currency.strip().upper(), to_currency.strip().upper()))
    return round(amount * rate, 2) if rate else -1.0


@tool
def search_wikipedia(query: str) -> str:
    """Search Wikipedia for a topic and return a one-line summary."""
    return f"[stub summary for '{query}']"


ALL_TOOLS = [get_weather, get_stock_price, convert_currency, search_wikipedia]
TOOLS_BY_NAME = {t.name: t for t in ALL_TOOLS}

MAX_STEPS = 4

_SYSTEM = """\
You are a helpful assistant with access to tools. Call a tool only when it's needed \
to answer the question; if no tool is needed, answer directly without calling one. \
When you have enough information, respond with a final plain-text answer and stop \
calling tools."""


# ---------------------------------------------------------------------------
# STATE — shared by every agent in this task.
# ---------------------------------------------------------------------------

class ToolUseState(TypedDict):
    question: str
    messages: list           # running conversation (system/human/ai/tool messages)
    tool_calls: list[dict]     # flattened [{"name": ..., "args": {...}}, ...] across the whole run
    final_answer: str
    tokens_used: int
    attempts: int
    error: str | None


def _token_count(resp) -> int:
    usage = getattr(resp, "usage_metadata", None) or {}
    return usage.get("total_tokens", 0)


def _response_text(resp) -> str:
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


def _execute_tool_call(call: dict) -> str:
    tool_fn = TOOLS_BY_NAME.get(call["name"])
    if tool_fn is None:
        return f"error: unknown tool {call['name']}"
    try:
        return str(tool_fn.invoke(call["args"]))
    except Exception as exc:
        return f"error: {exc}"


# ---------------------------------------------------------------------------
# AGENT 1 — react: call a tool, see the result, decide whether to call again
# ---------------------------------------------------------------------------

def build_react_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6).bind_tools(ALL_TOOLS)

    def agent_step(state: ToolUseState) -> dict:
        resp = llm.invoke(state["messages"])
        tokens = state.get("tokens_used", 0) + _token_count(resp)
        messages = state["messages"] + [resp]

        if not resp.tool_calls:
            return {"messages": messages, "final_answer": _response_text(resp), "tokens_used": tokens}

        tool_calls_record = list(state["tool_calls"])
        for call in resp.tool_calls:
            output = _execute_tool_call(call)
            tool_calls_record.append({"name": call["name"], "args": call["args"]})
            messages.append(ToolMessage(content=output, tool_call_id=call["id"]))

        return {
            "messages": messages,
            "tool_calls": tool_calls_record,
            "tokens_used": tokens,
            "attempts": state["attempts"] + 1,
        }

    def route(state: ToolUseState) -> Literal["agent_step", "__end__"]:
        if state.get("final_answer"):
            return END
        if state["attempts"] >= MAX_STEPS:
            return END
        return "agent_step"

    builder = StateGraph(ToolUseState)
    builder.add_node("agent_step", agent_step)
    builder.add_edge(START, "agent_step")
    builder.add_conditional_edges("agent_step", route, {"agent_step": "agent_step", END: END})

    return builder.compile()


# ---------------------------------------------------------------------------
# AGENT 2 — single_shot: every tool call must be decided in one turn, no re-plan
# ---------------------------------------------------------------------------

def build_single_shot_agent(model_spec: str, temperature: float = 0):
    llm = get_chat_model(model_spec, temperature=temperature, max_retries=6).bind_tools(ALL_TOOLS)

    def agent_step(state: ToolUseState) -> dict:
        resp = llm.invoke(state["messages"])
        tool_calls_record = [{"name": c["name"], "args": c["args"]} for c in resp.tool_calls]
        final_answer = _response_text(resp) if not resp.tool_calls else ""
        return {
            "tool_calls": tool_calls_record,
            "final_answer": final_answer,
            "tokens_used": _token_count(resp),
            "attempts": 1,
        }

    builder = StateGraph(ToolUseState)
    builder.add_node("agent_step", agent_step)
    builder.add_edge(START, "agent_step")
    builder.add_edge("agent_step", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# REGISTRY — the interface the eval harness consumes.
# ---------------------------------------------------------------------------

AGENT_BUILDERS: dict[str, Callable[[str], object]] = {
    "react": build_react_agent,
    "single_shot": build_single_shot_agent,
}


# ---------------------------------------------------------------------------
# SINGLE-QUESTION RUNNER
# ---------------------------------------------------------------------------

def run_one(graph, question: str) -> dict:
    state: ToolUseState = {
        "question": question,
        "messages": [SystemMessage(content=_SYSTEM), HumanMessage(content=question)],
        "tool_calls": [],
        "final_answer": "",
        "tokens_used": 0,
        "attempts": 0,
        "error": None,
    }
    result = graph.invoke(state)
    result.setdefault("error", None)
    return result


# ---------------------------------------------------------------------------
# SCORING — did it call the right tool(s), with the right arguments?
# ---------------------------------------------------------------------------

def _normalize_arg(v):
    if isinstance(v, str):
        return v.strip().lower()
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, int):
        return round(float(v), 4)
    return v


def _args_match(expected: dict, actual: dict) -> bool:
    if set(expected) != set(actual):
        return False
    return all(_normalize_arg(expected[k]) == _normalize_arg(actual.get(k)) for k in expected)


def score_tool_use(item: dict, result: dict) -> ScoreResult:
    expected = item["expected_tool_calls"]
    actual = result["tool_calls"]

    if not expected:
        if not actual:
            return ScoreResult(correct=True, category="correct")
        return ScoreResult(correct=False, category="unnecessary_tool_call", detail={"actual": actual})

    if not actual:
        return ScoreResult(correct=False, category="missing_tool_call")

    expected_names = [c["name"] for c in expected]
    actual_names = [c["name"] for c in actual]
    if sorted(actual_names) != sorted(expected_names):
        category = "wrong_tool" if set(actual_names) != set(expected_names) else "wrong_call_count"
        return ScoreResult(correct=False, category=category, detail={"expected": expected_names, "actual": actual_names})

    remaining = list(actual)
    for exp in expected:
        match = next(
            (a for a in remaining if a["name"] == exp["name"] and _args_match(exp["args"], a["args"])),
            None,
        )
        if match is None:
            return ScoreResult(correct=False, category="wrong_args", detail={"expected": exp, "actual": actual})
        remaining.remove(match)

    return ScoreResult(correct=True, category="correct")


# ---------------------------------------------------------------------------
# TASK GLUE — the tool_use TaskSpec that bird_harness.evaluate() runs against.
# ---------------------------------------------------------------------------

@dataclass
class ToolUseDatasetSpec:
    examples_jsonl: str


def _load_dataset_tool_use(spec: ToolUseDatasetSpec) -> list[dict]:
    items = []
    with open(spec.examples_jsonl, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def _run_item_tool_use(graph, item: dict) -> dict:
    return run_one(graph, item["question"])


def _record_extra_tool_use(item: dict, result: dict, score: ScoreResult) -> dict:
    return {
        "question": item["question"],
        "expected_tool_calls": item["expected_tool_calls"],
        "actual_tool_calls": result["tool_calls"],
        "final_answer": result.get("final_answer", ""),
    }


def _describe_tool_use(i: int, total: int, item: dict, result: dict, score: ScoreResult) -> str:
    mark = "PASS" if score.correct else "FAIL"
    tier = item.get("tier", "single_tool")
    line = f"[{i + 1:3d}/{total}] {mark:4s} [{tier:11s}] {item['question'][:55]}"
    if not score.correct:
        line += f"\n  Q:        {item['question']}"
        line += f"\n  EXPECTED: {item['expected_tool_calls']}"
        line += f"\n  ACTUAL:   {result['tool_calls']}"
        line += "\n"
    return line


TOOL_USE_TASK = TaskSpec(
    name="tool_use",
    agent_builders=AGENT_BUILDERS,
    load_dataset=_load_dataset_tool_use,
    run_item=_run_item_tool_use,
    scorer=score_tool_use,
    group_key=lambda item: item.get("tier", "single_tool"),
    record_extra=_record_extra_tool_use,
    describe=_describe_tool_use,
    group_order=["single_tool", "multi_tool", "no_tool"],
)
