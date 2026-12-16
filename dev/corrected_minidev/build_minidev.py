"""
Builds a dual-gold BIRD Mini-Dev file for the eval harness.

Source: Jin et al. (2026), "Pervasive Annotation Errors Break Text-to-SQL
Benchmarks and Leaderboards" — corrected Arcwise BIRD Mini-Dev, downloaded from
https://github.com/uiuc-kang-lab/text_to_sql_benchmarks (data/, CC BY-SA 4.0):

    arcwise_plat_sql_only_with_diff.json  — gold SQL corrected, questions/evidence untouched
    arcwise_plat_full_with_diff.json      — also rewrites ambiguous questions/evidence
                                            (and ships schema fixes); not used here yet

In the source files, only corrected items carry `original_SQL`; for the rest the
original and corrected gold are identical. Difficulty labels are missing from
the source, so they are joined from the official BIRD dev.json by question_id.

Output (minidev_sql_only.json) uses the dev.json layout bird_harness expects,
plus `SQL_original`, so one agent run is scored against BOTH gold sets:
    SQL           — corrected gold (primary metric)
    SQL_original  — original Mini-Dev gold

Run once from the repo root:  python dev/corrected_minidev/build_minidev.py
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV_DIR = HERE.parent / "dev_20240627"
DB_DIR = DEV_DIR / "dev_databases"
SRC = HERE / "arcwise_plat_sql_only_with_diff.json"
OUT = HERE / "minidev_sql_only.json"


TIMEOUT_S = 30.0  # same per-query limit as the harness / official BIRD evaluator


def _executes(db_path: Path, sql: str) -> tuple[str | None, float]:
    """Return (error or None, seconds). Interrupts queries running past TIMEOUT_S."""
    t0 = time.monotonic()
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    conn.set_progress_handler(lambda: time.monotonic() - t0 > TIMEOUT_S, 10_000)
    try:
        conn.execute(sql).fetchall()
        err = None
    except Exception as exc:  # noqa: BLE001
        err = "timeout" if str(exc) == "interrupted" else str(exc)
    finally:
        conn.close()
    return err, time.monotonic() - t0


def main() -> None:
    src = json.loads(SRC.read_text(encoding="utf-8"))
    dev = {str(d["question_id"]): d for d in json.loads((DEV_DIR / "dev.json").read_text(encoding="utf-8"))}

    out = []
    for x in src:
        qid = str(x["question_id"])
        out.append({
            "question_id": int(qid),
            "db_id": x["db_id"],
            "question": x["question"],
            "evidence": x.get("evidence") or "",
            "SQL": x["SQL"],
            "SQL_original": x.get("original_SQL", x["SQL"]),
            "gold_corrected": "original_SQL" in x,
            "difficulty": dev[qid]["difficulty"],
        })

    # Sanity check: every gold query (both versions) must execute on the local DBs.
    failures, slow = [], []
    for n, item in enumerate(out, 1):
        db_path = DB_DIR / item["db_id"] / f"{item['db_id']}.sqlite"
        keys = ["SQL"] if item["SQL_original"] == item["SQL"] else ["SQL", "SQL_original"]
        for key in keys:
            err, secs = _executes(db_path, item[key])
            if err:
                failures.append((item["question_id"], key, err))
            elif secs > 5:
                slow.append((item["question_id"], key, round(secs, 1)))
        if n % 50 == 0:
            print(f"  checked {n}/{len(out)}", flush=True)

    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Wrote {len(out)} items to {OUT}")
    print("difficulty:", dict(Counter(i["difficulty"] for i in out)))
    print("gold corrected:", sum(i["gold_corrected"] for i in out))
    print(f"gold queries that fail to execute: {len(failures)}")
    for qid, key, err in failures[:20]:
        print(f"  q{qid} {key}: {err}")
    print(f"gold queries slower than 5s: {len(slow)}", slow[:20])


if __name__ == "__main__":
    main()
