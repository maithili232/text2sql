"""
Sensitivity analysis: re-score failed predictions with a format-tolerant SQL extractor.

The harness's extract_sql() strips markdown fences only. Some models (notably Claude Sonnet 5.5
at baseline) occasionally write prose before the query despite the "output ONLY the SQL"
instruction, so the whole text is executed and fails with a syntax error. Here, for every
prediction that FAILED TO EXECUTE, we take the SQL from the first line that starts with
SELECT or WITH (to the first ';' if any) and re-execute it. Predictions that executed are
unchanged. Applied identically to every backbone and agent. No API calls.

    python rescore_lenient.py   ->  results/lenient_rescore.json
         { "<model>|<agent>|<question_id>": {"correct": bool, "correct_original_gold": bool,
                                              "recovered": bool}, ... }
Use with:  python paper_stats.py ... --lenient   and   python make_fig_cost.py --lenient
"""

from __future__ import annotations

import json
import re

from bird_harness import DATASETS, RESULTS_DIR, TASKS, list_runs
from bird_agents import results_match, run_gold_sql, run_sql

RUNS = {  # model -> run tags (same as the paper's analysis)
    "gpt-4o": {"minidev_trial50", "minidev_v1"},
    "gpt-6.2-sol": {"sol_v1", "sol_ext_v1"},
    # *_ext_v1: self_correction + schema_linking on the v1 set; *_rest_v1: the other 248 Mini-Dev
    # questions (baseline + decompose_verify). Keys are per question, so adding tags only adds rows.
    "anthropic:claude-haiku-5-5": {"haiku_v1", "haiku_ext_v1", "haiku_rest_v1"},
    "anthropic:claude-sonnet-5-5": {"sonnet_v1", "sonnet_ext_v1", "sonnet_rest_v1"},
}
AGENTS = ["baseline", "self_correction", "schema_linking", "decompose_verify"]
_START = re.compile(r"^\s*(WITH|SELECT)\b", re.IGNORECASE | re.MULTILINE)


def lenient_extract(text: str) -> str | None:
    m = _START.search(text or "")
    if not m:
        return None
    sql = text[m.start():]
    semi = sql.find(";")
    return sql[: semi + 1] if semi >= 0 else sql


def main() -> None:
    pool = {str(it["question_id"]): it for it in TASKS["text2sql"].load_dataset(DATASETS["bird_minidev"])}
    out, summary = {}, []
    for model, tags in RUNS.items():
        for agent in AGENTS:
            recs = {}
            for run in sorted(list_runs(dataset="bird_minidev", agent=agent, model=model), key=lambda r: r.run_batch):
                if run.run_tag in tags:
                    for r in run.records:
                        recs[str(r["question_id"])] = r
            if not recs:
                continue
            failed = recovered = newly_correct = 0
            for qid, r in recs.items():
                corr, corr_orig, rec = bool(r["correct"]), bool(r.get("correct_original_gold", r["correct"])), False
                if r.get("error"):
                    failed += 1
                    sql = lenient_extract(r.get("predicted_sql", ""))
                    if sql and sql.strip() != (r.get("predicted_sql") or "").strip():
                        rows, err = run_sql(pool[qid]["db_path"], sql)
                        if err is None:
                            rec = True
                            recovered += 1
                            item = pool[qid]
                            gold, _ = run_gold_sql(item["db_path"], item["SQL"])
                            corr = results_match(rows, list(gold) if gold is not None else None)
                            gold_o, _ = run_gold_sql(item["db_path"], item["SQL_original"])
                            corr_orig = results_match(rows, list(gold_o) if gold_o is not None else None)
                            newly_correct += corr
                out[f"{model}|{agent}|{qid}"] = {"correct": corr, "correct_original_gold": corr_orig, "recovered": rec}
            summary.append((model, agent, len(recs), failed, recovered, newly_correct))

    (RESULTS_DIR / "lenient_rescore.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"{'model':28s} {'agent':17s} {'n':>4s} {'exec-failed':>11s} {'recovered':>9s} {'now correct':>11s}")
    for m, a, n, f, r, c in summary:
        print(f"{m:28s} {a:17s} {n:4d} {f:11d} {r:9d} {c:11d}")


if __name__ == "__main__":
    main()
