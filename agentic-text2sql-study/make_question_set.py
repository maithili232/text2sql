"""
Build the budget question set for the paper's main experiments on bird_minidev.

    random     — 200 questions, difficulty-stratified to match Mini-Dev's
                 148/248/102 mix (RQ1: agent vs baseline accuracy). It is a
                 SUPERSET of the 50-question trial subset, so trial runs stay
                 comparable.
    corrected  — every question whose gold SQL was corrected by Jin et al.
                 (RQ2: only these can score differently under original vs
                 corrected gold, so RQ2 needs all of them and nothing else).
    all        — union of the two, in dataset order (grouped by database, which
                 lets provider-side prompt caching reuse each schema prefix).

Questions whose gold SQL cannot be executed (timeouts) are excluded up front.

Run (free, no API calls):  python make_question_set.py
Then pass it to the CLI:   --question_ids_file results/question_set_minidev_v1.json
"""

from __future__ import annotations

import json
import random
from collections import Counter

from bird_harness import DATASETS, RESULTS_DIR, TASKS
from bird_agents import run_gold_sql

SEED = 42
N_RANDOM = 200
TRIAL_SUBSET = RESULTS_DIR / "bird_minidev_subset_50_seed42.json"
OUT = RESULTS_DIR / "question_set_minidev_v1.json"


def main() -> None:
    task = TASKS["text2sql"]
    pool = task.load_dataset(DATASETS["bird_minidev"])

    unscorable = {
        it["question_id"]
        for it in pool
        if run_gold_sql(it["db_path"], it["SQL"])[1] or run_gold_sql(it["db_path"], it["SQL_original"])[1]
    }
    print("excluded (gold SQL fails/times out):", sorted(unscorable))

    trial = [pool[i]["question_id"] for i in json.loads(TRIAL_SUBSET.read_text())]
    assert not set(trial) & unscorable

    # Target per-difficulty counts for N_RANDOM, proportional to the full benchmark.
    full = Counter(it["difficulty"] for it in pool)
    target = {d: round(N_RANDOM * c / len(pool)) for d, c in full.items()}
    target[max(target, key=target.get)] += N_RANDOM - sum(target.values())  # fix rounding

    have = Counter(it["difficulty"] for it in pool if it["question_id"] in set(trial))
    rng = random.Random(SEED)
    chosen = set(trial)
    for diff, want in target.items():
        candidates = [it["question_id"] for it in pool
                      if it["difficulty"] == diff and it["question_id"] not in chosen | unscorable]
        chosen.update(rng.sample(candidates, want - have[diff]))

    corrected = {it["question_id"] for it in pool if it["gold_corrected"] and it["question_id"] not in unscorable}
    order = [it["question_id"] for it in pool]  # dataset order = grouped by db
    random_ids = [q for q in order if q in chosen]
    corrected_ids = [q for q in order if q in corrected]
    all_ids = [q for q in order if q in chosen | corrected]

    OUT.write_text(json.dumps({
        "description": "bird_minidev budget set: stratified random 200 (superset of the 50-q trial) + all corrected-gold questions",
        "seed": SEED,
        "random": random_ids,
        "corrected": corrected_ids,
        "all": all_ids,
        # Questions not yet covered by the 50-q trial — run only these for agents
        # whose trial results are reused (the report merges runs per question).
        "new_vs_trial": [q for q in all_ids if q not in set(trial)],
    }, indent=1), encoding="utf-8")

    by_id = {it["question_id"]: it for it in pool}
    print(f"random: {len(random_ids)} {dict(Counter(by_id[q]['difficulty'] for q in random_ids))}")
    print(f"corrected: {len(corrected_ids)} (overlap with random: {len(set(random_ids) & set(corrected_ids))})")
    print(f"all: {len(all_ids)} (new vs trial: {len(all_ids) - len(set(trial) & set(all_ids))}) -> {OUT}")


if __name__ == "__main__":
    main()
