"""
Error analysis on the random 200 (corrected gold). No API calls.

Part 1 — automatic near-miss taxonomy. Every WRONG prediction is re-executed (format-tolerant
extraction, so format failures are not counted twice) and its result compared with the gold
result, in this order:
    exec_failure       still fails to execute (after tolerant extraction)
    empty              executes, returns no rows (gold is non-empty)
    float_tolerance    same rows/columns; equal within numeric tolerance (rel 1e-4), treating
                       numeric strings as numbers — the strict EX metric marks it wrong because
                       of rounding or a text-vs-number type difference
    column_projection  gold rows are exactly a projection (subset/reordering of columns) of the
                       predicted rows — right answer plus extra / reordered columns
    row_subset         predicted rows are a strict subset of the gold rows
    row_superset       predicted rows are a strict superset of the gold rows
    wrong_values       anything else
Part 2 — the "hard core": questions every backbone's baseline gets wrong (format-tolerant), dumped
to results/error_hardcore.md for manual labeling (model error vs. residual annotation issue,
E1-E4 of Jin et al. 2026).

    python error_analysis.py   -> results/error_analysis.json, results/error_hardcore.md
"""

from __future__ import annotations

import itertools
import json
import math
from collections import Counter

from bird_harness import DATASETS, RESULTS_DIR, TASKS, list_runs
from bird_agents import run_gold_sql, run_sql
from rescore_lenient import RUNS, lenient_extract

AGENTS = ["baseline", "self_correction", "schema_linking", "decompose_verify"]
NAMES = {"gpt-4o": "GPT-4o", "gpt-6.2-sol": "GPT-6.2 Sol",
         "anthropic:claude-haiku-5-5": "Claude Haiku 5.5", "anthropic:claude-sonnet-5-5": "Claude Sonnet 5.5"}
CATS = ["exec_failure", "empty", "float_tolerance", "column_projection", "row_subset", "row_superset", "wrong_values"]

RANDOM = [str(q) for q in json.loads((RESULTS_DIR / "question_set_minidev_v1.json").read_text())["random"]]
LENIENT = json.loads((RESULTS_DIR / "lenient_rescore.json").read_text())


def _num(v):
    """Numbers as-is; numeric strings (e.g. a TEXT column holding '202.484') as float."""
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            return None
    return None


def _close(a, b) -> bool:
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return math.isclose(na, nb, rel_tol=1e-4, abs_tol=1e-6)
    return a == b


def _rows_close(pred: list[tuple], gold: list[tuple]) -> bool:
    if len(set(pred)) != len(set(gold)):
        return False
    key = lambda r: tuple((0, round(_num(v), 3)) if _num(v) is not None else (1, str(v)) for v in r)
    p, g = sorted(set(pred), key=key), sorted(set(gold), key=key)
    return all(len(x) == len(y) and all(_close(u, v) for u, v in zip(x, y)) for x, y in zip(p, g))


def _projection(pred: list[tuple], gold: list[tuple]) -> bool:
    if not pred or not gold:
        return False
    pw, gw = len(pred[0]), len(gold[0])
    if gw > pw or pw > 8:
        return False
    gset = set(gold)
    for idx in itertools.permutations(range(pw), gw):
        if idx == tuple(range(gw)) and pw == gw:
            continue  # identical shape = not a projection
        if {tuple(r[i] for i in idx) for r in pred} == gset:
            return True
    return False


def classify(pred, err, gold) -> str:
    if err is not None or pred is None:
        return "exec_failure"
    if not pred:
        return "empty"
    pred, gold = [tuple(r) for r in pred], [tuple(r) for r in gold]
    if pred and gold and len(pred[0]) == len(gold[0]) and _rows_close(pred, gold):
        return "float_tolerance"
    if _projection(pred, gold):
        return "column_projection"
    p, g = set(pred), set(gold)
    if pred and gold and len(pred[0]) == len(gold[0]):
        if p < g:
            return "row_subset"
        if p > g:
            return "row_superset"
    return "wrong_values"


def main() -> None:
    pool = {str(it["question_id"]): it for it in TASKS["text2sql"].load_dataset(DATASETS["bird_minidev"])}
    table, wrong_by_model, preds = {}, {}, {}
    for model, tags in RUNS.items():
        for agent in AGENTS:
            recs = {}
            for run in sorted(list_runs(dataset="bird_minidev", agent=agent, model=model), key=lambda r: r.run_batch):
                if run.run_tag in tags:
                    for r in run.records:
                        recs[str(r["question_id"])] = r
            if not recs:
                continue
            cats = Counter()
            for q in RANDOM:
                if LENIENT[f"{model}|{agent}|{q}"]["correct"]:
                    continue
                r, item = recs[q], pool[q]
                sql = r["predicted_sql"]
                if r.get("error"):
                    sql = lenient_extract(sql) or sql
                rows, err = run_sql(item["db_path"], sql)
                gold, _ = run_gold_sql(item["db_path"], item["SQL"])
                c = classify(rows, err, list(gold) if gold is not None else [])
                cats[c] += 1
                if agent == "baseline":
                    wrong_by_model.setdefault(model, set()).add(q)
                    preds[(model, q)] = (sql, rows, err, c)
            table[f"{model}|{agent}"] = dict(cats)

    print(f"{'backbone':18s} {'agent':17s} {'wrong':>5s}  " + "  ".join(f"{c[:12]:>12s}" for c in CATS))
    for key, cats in table.items():
        model, agent = key.split("|")
        n = sum(cats.values())
        print(f"{NAMES[model]:18s} {agent:17s} {n:5d}  " + "  ".join(f"{cats.get(c, 0):12d}" for c in CATS))

    hard = sorted(set.intersection(*wrong_by_model.values()), key=int)
    print(f"\nhard core (all {len(wrong_by_model)} baselines wrong, format-tolerant): {len(hard)} questions")

    lines = ["# Error analysis — hard core", "",
             f"{len(hard)} questions of the random 200 that every backbone's baseline answers wrongly "
             "(corrected gold, format-tolerant). For each, decide: **model error** (all models wrong; "
             "gold is right) or **residual annotation issue** (gold still wrong/ambiguous), with an "
             "E1-E4 category from Jin et al. (2026): E1 question/SQL logic mismatch, E2 SQL conflicts "
             "with schema/data, E3 domain knowledge, E4 ambiguous question or output format.", ""]
    for q in hard:
        item = pool[q]
        gold, _ = run_gold_sql(item["db_path"], item["SQL"])
        lines += [f"## q{q} · {item['db_id']} · {item['difficulty']}",
                  f"**Q:** {item['question']}", f"**Evidence:** {item.get('evidence') or '(none)'}",
                  "Gold (corrected):", "```sql", item["SQL"], "```",
                  f"Gold result: `{list(gold)[:4]}`" + (f" ... ({len(gold)} rows)" if gold and len(gold) > 4 else ""), ""]
        for model in RUNS:
            sql, rows, err, c = preds[(model, q)]
            shown = err if err else f"{rows[:3]}" + (f" ... ({len(rows)} rows)" if rows and len(rows) > 3 else "")
            lines += [f"**{NAMES[model]}** — `{c}`", "```sql", (sql or "").strip(), "```", f"→ `{shown}`", ""]
        lines += ["**Label:** ", ""]
    (RESULTS_DIR / "error_hardcore.md").write_text("\n".join(lines), encoding="utf-8")
    (RESULTS_DIR / "error_analysis.json").write_text(json.dumps({"taxonomy": table, "hard_core": hard}, indent=1))
    print("wrote results/error_analysis.json and results/error_hardcore.md")


if __name__ == "__main__":
    main()
