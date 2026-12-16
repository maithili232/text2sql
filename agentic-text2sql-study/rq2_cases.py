"""
Dump the RQ2 cases for qualitative analysis: questions where an agent is correct under
the ORIGINAL gold but wrong under the CORRECTED gold (it "agrees with the annotation
error"), with both gold queries, the agent's SQL and baseline's SQL side by side.

    python rq2_cases.py [agent]        (default: decompose_verify; no API calls)
    -> results/rq2_cases_<agent>.md
"""

from __future__ import annotations

import sys

from bird_harness import RESULTS_DIR
from paper_stats import MAIN_TAGS, QSET, records


def main(agent: str = "decompose_verify") -> None:
    ag = records("bird_minidev", agent, MAIN_TAGS)
    base = records("bird_minidev", "baseline", MAIN_TAGS)
    ids = [str(q) for q in QSET["corrected"]]
    cases = [q for q in ids if ag[q]["correct_original_gold"] and not ag[q]["correct"]]
    reverse = [q for q in ids if ag[q]["correct"] and not ag[q]["correct_original_gold"]]

    lines = [f"# RQ2 cases: `{agent}` right under ORIGINAL gold, wrong under CORRECTED gold",
             f"{len(cases)} cases (reverse direction: {len(reverse)}). "
             f"Baseline on the same {len(cases)}: right under original in "
             f"{sum(bool(base[q]['correct_original_gold']) for q in cases)}, under corrected in "
             f"{sum(bool(base[q]['correct']) for q in cases)}.", ""]
    for q in cases:
        r, b = ag[q], base[q]
        lines += [
            f"## q{q} — {r['db_id']} ({r['difficulty']})",
            f"**Question:** {r['question']}",
            f"**Evidence:** {r.get('evidence') or '(none)'}",
            "", "Original gold:", "```sql", r["gold_sql_original"].strip(), "```",
            "Corrected gold:", "```sql", r["gold_sql"].strip(), "```",
            f"`{agent}` (attempts {r.get('attempts')}):", "```sql", (r["predicted_sql"] or "").strip(), "```",
            f"baseline (orig {'✓' if b['correct_original_gold'] else '✗'}, corr {'✓' if b['correct'] else '✗'}):",
            "```sql", (b["predicted_sql"] or "").strip(), "```",
            "**Label (fill in):** ", "",
        ]
    out = RESULTS_DIR / f"rq2_cases_{agent}.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{len(cases)} cases (+{len(reverse)} reverse) -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
