"""
Write a question set of the questions an agent's budget-capped run did not reach.

    python make_topup_set.py decompose_verify gpt-4o minidev_v1
    -> results/question_set_topup_<agent>.json  (key "all"), for --question_ids_file

Missing = questions in question_set_minidev_v1.json "all" that have no record for this
(agent, model) under the given run tags (comma-separated; the trial counts too).
"""

from __future__ import annotations

import json
import sys

from bird_harness import RESULTS_DIR, list_runs

QSET = RESULTS_DIR / "question_set_minidev_v1.json"


def main(agent: str, model: str, tags: str) -> None:
    wanted = json.loads(QSET.read_text(encoding="utf-8"))["all"]
    tagset = {t.strip() for t in tags.split(",")}
    done = {
        str(r.get("question_id"))
        for run in list_runs(dataset="bird_minidev", agent=agent, model=model)
        if run.run_tag in tagset
        for r in run.records
    }
    missing = [q for q in wanted if str(q) not in done]
    # Model-specific name, so a check for one model never overwrites another model's top-up set
    # (gpt-4o keeps the original name, which its top-up run's metadata references).
    suffix = "" if model == "gpt-4o" else "_" + model.replace(":", "-")
    out = RESULTS_DIR / f"question_set_topup_{agent}{suffix}.json"
    out.write_text(json.dumps({"description": f"top-up for {agent}/{model} ({tags})", "all": missing}, indent=1))
    print(f"{agent}/{model}: {len(done & {str(q) for q in wanted})} of {len(wanted)} done, {len(missing)} missing -> {out}")
    print("missing:", missing)


if __name__ == "__main__":
    main(*sys.argv[1:4])
