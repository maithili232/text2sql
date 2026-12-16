"""
Validate questions.py and write dev.json (BIRD layout) for the harness dataset "synthetic_hard".

Checks every gold query (no API calls):
  - executes read-only within the 30 s timeout
  - returns at least one row, and not only NULLs
  - survives the anonymization round trip used by baseline_anonymized (same result)
  - flags "ORDER BY COUNT(...) ... LIMIT 1" superlatives for a manual tie check
Prints a summary plus one line per question, for human review.

Run from the repo root:  python dev/synthetic_hard/build_dev.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "agentic-text2sql-study"))
sys.path.insert(0, str(HERE))

from bird_agents import anonymize_schema, anonymize_text, deanonymize_sql, run_sql, results_match  # noqa: E402
from questions import QUESTIONS  # noqa: E402

DB_DIR = HERE / "databases"
OUT = HERE / "dev.json"


def main() -> None:
    items, problems = [], []
    for qid, (db, diff, question, evidence, sql) in enumerate(QUESTIONS, start=1):
        db_path = str(DB_DIR / db / f"{db}.sqlite")
        rows, err = run_sql(db_path, sql)
        note = ""
        if err:
            problems.append((qid, f"ERROR: {err}"))
        elif not rows:
            problems.append((qid, "EMPTY result"))
        elif all(v is None for r in rows for v in r):
            problems.append((qid, "only NULLs"))
        else:
            _, tok2real, real2tok = anonymize_schema(db_path)
            back = deanonymize_sql(anonymize_text(sql, real2tok), tok2real)
            rows2, err2 = run_sql(db_path, back)
            if err2 or not results_match(rows2, rows):
                problems.append((qid, f"anonymization round trip failed: {err2}"))
            if re.search(r"ORDER BY\s+COUNT\(.*LIMIT 1", sql, re.IGNORECASE | re.DOTALL):
                note = "  [check ties]"
        preview = "ERR" if err else f"{len(rows)} row(s): {str(rows[:2])[:70]}"
        print(f"q{qid:3d} {db:14s} {diff:11s} {preview}{note}")
        items.append({"question_id": qid, "db_id": db, "question": question, "evidence": evidence,
                      "SQL": sql, "difficulty": diff})

    OUT.write_text(json.dumps(items, indent=2), encoding="utf-8")

    # Human review sheet: one block per question with the gold answer, to tick off.
    review = ["# Synthetic-hard question review", "",
              "For each question check: (1) the question is unambiguous, (2) the evidence is correct and sufficient, "
              "(3) the gold SQL answers the question as asked, (4) the gold answer looks plausible. "
              "Mark OK or write what is wrong.", ""]
    for it in items:
        db_path = str(DB_DIR / it["db_id"] / f"{it['db_id']}.sqlite")
        rows, _ = run_sql(db_path, it["SQL"])
        shown = rows[:5] if rows else rows
        more = f" ... ({len(rows)} rows)" if rows and len(rows) > 5 else ""
        review += [f"## q{it['question_id']} · {it['db_id']} · {it['difficulty']}",
                   f"**Q:** {it['question']}", f"**Evidence:** {it['evidence'] or '(none)'}",
                   "```sql", it["SQL"], "```", f"**Gold answer:** `{shown}`{more}", "", "**Review:** ", ""]
    (HERE / "review.md").write_text("\n".join(review), encoding="utf-8")
    print(f"\n{len(items)} questions -> {OUT}")
    print("by db/difficulty:", dict(Counter((i["db_id"], i["difficulty"]) for i in items)))
    print(f"with evidence: {sum(bool(i['evidence']) for i in items)}/{len(items)}")
    print(f"problems: {len(problems)}")
    for qid, msg in problems:
        print(f"  q{qid}: {msg}")


if __name__ == "__main__":
    main()
