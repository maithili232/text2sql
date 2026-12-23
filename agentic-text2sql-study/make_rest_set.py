"""
Write the question set of every scorable Mini-Dev question NOT in question_set_minidev_v1.json.

Together with the v1 "all" set (248) this covers the full scorable Mini-Dev (496), so RQ1 can
be evaluated on all of it instead of the random 200. Questions whose gold SQL (original or
corrected) fails or times out are excluded, exactly as in make_question_set.py.

Run (free, no API calls):  python make_rest_set.py
Then:                      --question_ids_file results/question_set_minidev_rest.json
"""

from __future__ import annotations

import json
from collections import Counter

from bird_harness import DATASETS, RESULTS_DIR, TASKS
from bird_agents import run_gold_sql

V1 = RESULTS_DIR / "question_set_minidev_v1.json"
OUT = RESULTS_DIR / "question_set_minidev_rest.json"


def main() -> None:
    pool = TASKS["text2sql"].load_dataset(DATASETS["bird_minidev"])
    done = set(json.loads(V1.read_text(encoding="utf-8"))["all"])

    unscorable = {
        it["question_id"]
        for it in pool
        if run_gold_sql(it["db_path"], it["SQL"])[1] or run_gold_sql(it["db_path"], it["SQL_original"])[1]
    }
    print("excluded (gold SQL fails/times out):", sorted(unscorable))

    rest = [it["question_id"] for it in pool if it["question_id"] not in done | unscorable]  # dataset order
    OUT.write_text(json.dumps({
        "description": "bird_minidev: every scorable question not in question_set_minidev_v1 'all' "
                       "(v1 all + rest = full scorable Mini-Dev)",
        "all": rest,
    }, indent=1), encoding="utf-8")

    by_id = {it["question_id"]: it for it in pool}
    print(f"pool {len(pool)}, v1 {len(done)}, unscorable {len(unscorable)}, rest {len(rest)} "
          f"{dict(Counter(by_id[q]['difficulty'] for q in rest))} -> {OUT}")
    assert not set(rest) & done


if __name__ == "__main__":
    main()
