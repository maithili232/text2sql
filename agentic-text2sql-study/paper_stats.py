"""
Paper statistics that the generic report does not compute. No API calls.

  RQ2  interaction: does an agent's advantage over baseline change between original and
       corrected gold?  Per question q:  [A_orig(q) - B_orig(q)] - [A_corr(q) - B_corr(q)],
       paired bootstrap over the corrected questions (and over the subset whose gold
       RESULT changed). Also each agent's own original->corrected drop (exact McNemar).
  RQ3  difference-in-differences: (baseline - anonymized) on BIRD minus the same on the
       synthetic control. The two datasets are independent samples, so each is resampled
       separately (paired within dataset).
  Repair loops: how often each agent's extra stages fired and the accuracy when they did.

Run:  python paper_stats.py      (writes results/paper_stats.json and prints a summary)
"""

from __future__ import annotations

import json
import random

from bird_harness import RESULTS_DIR, DATASETS, TASKS, list_runs
from bird_agents import run_gold_sql, results_match
from bird_stats import mcnemar_exact, paired_bootstrap_ci, wilson_ci

import sys as _sys

# Defaults = the GPT-4o main experiment. Override for another backbone:
#   python paper_stats.py anthropic:claude-haiku-5-5 haiku_v1 baseline,decompose_verify
MODEL = _sys.argv[1] if len(_sys.argv) > 1 else "gpt-4o"
MAIN_TAGS = set(_sys.argv[2].split(",")) if len(_sys.argv) > 2 else {"minidev_trial50", "minidev_v1"}
AGENTS = _sys.argv[3].split(",") if len(_sys.argv) > 3 else ["baseline", "self_correction", "schema_linking", "decompose_verify"]
SYNTH_TAGS = {"synth_v1"}
RUN_RQ3 = len(_sys.argv) <= 1  # the synthetic control was run on GPT-4o only
QSET = json.loads((RESULTS_DIR / "question_set_minidev_v1.json").read_text(encoding="utf-8"))
ITERS = 10_000


def records(dataset: str, agent: str, tags: set[str]) -> dict[str, dict]:
    """question_id -> newest record for (agent, MODEL) on dataset under tags."""
    out: dict[str, dict] = {}
    runs = [r for r in list_runs(dataset=dataset, agent=agent, model=MODEL) if r.run_tag in tags]
    for run in sorted(runs, key=lambda r: r.run_batch):
        for rec in run.records:
            out[str(rec["question_id"])] = rec
    return out


def boot_ci(values: list[float], iters: int = ITERS, seed: int = 0) -> tuple[float, float, float]:
    n = len(values)
    rng = random.Random(seed)
    stats = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(iters))
    return sum(values) / n, stats[int(0.025 * iters)], stats[int(0.975 * iters) - 1]


PINNED_CHANGING = RESULTS_DIR / "result_changing_ids_minidev.json"


def result_changing_ids(recompute: bool = False) -> set[str]:
    """The 51 result-changing questions. Read from the pinned file by default: recomputing
    executes gold queries, and question 1031's depend on the current date (see the file)."""
    if PINNED_CHANGING.exists() and not recompute:
        return set(json.loads(PINNED_CHANGING.read_text(encoding="utf-8"))["ids"])
    pool = TASKS["text2sql"].load_dataset(DATASETS["bird_minidev"])
    ids = set()
    for it in pool:
        if it["gold_corrected"]:
            a, ea = run_gold_sql(it["db_path"], it["SQL"])
            b, eb = run_gold_sql(it["db_path"], it["SQL_original"])
            if not (ea or eb) and not results_match(list(a), list(b)):
                ids.add(str(it["question_id"]))
    return ids


def rq2(recs: dict[str, dict[str, dict]]) -> dict:
    changing = result_changing_ids()
    out = {}
    for label, ids in [("corrected_all", [str(q) for q in QSET["corrected"]]),
                       ("corrected_result_changed", [str(q) for q in QSET["corrected"] if str(q) in changing])]:
        sec = {"n": len(ids), "agents": {}}
        base = recs["baseline"]
        for agent in AGENTS:
            r = recs[agent]
            orig = [bool(r[q]["correct_original_gold"]) for q in ids]
            corr = [bool(r[q]["correct"]) for q in ids]
            only_orig, only_corr, p = mcnemar_exact(orig, corr)
            entry = {
                "acc_original": sum(orig) / len(ids),
                "acc_corrected": sum(corr) / len(ids),
                "right_only_under_original": only_orig,
                "right_only_under_corrected": only_corr,
                "mcnemar_p_orig_vs_corr": p,
            }
            if agent != "baseline":
                inter = [
                    (int(r[q]["correct_original_gold"]) - int(base[q]["correct_original_gold"]))
                    - (int(r[q]["correct"]) - int(base[q]["correct"]))
                    for q in ids
                ]
                d, lo, hi = boot_ci(inter)
                entry["interaction_vs_baseline"] = {"estimate": d, "ci95": [lo, hi]}
            sec["agents"][agent] = entry
        out[label] = sec
    return out


def rq3() -> dict:
    out = {}
    diffs = {}
    for ds, tags, ids in [("bird_minidev", MAIN_TAGS, [str(q) for q in QSET["random"]]),
                          ("synthetic_dev", SYNTH_TAGS, None)]:
        b, a = records(ds, "baseline", tags), records(ds, "baseline_anonymized", tags)
        ids = ids or sorted(set(b) & set(a), key=int)
        bv = [bool(b[q]["correct"]) for q in ids]
        av = [bool(a[q]["correct"]) for q in ids]
        drop, lo, hi = paired_bootstrap_ci(av, bv, iters=ITERS)  # mean(b) - mean(a)
        _, _, p = mcnemar_exact(bv, av)
        diffs[ds] = [int(x) - int(y) for x, y in zip(bv, av)]
        out[ds] = {"n": len(ids), "acc_baseline": sum(bv) / len(ids), "acc_anonymized": sum(av) / len(ids),
                   "drop": drop, "drop_ci95": [lo, hi], "mcnemar_p": p,
                   "acc_baseline_ci95": list(wilson_ci(sum(bv), len(ids)))}
    # Independent bootstrap per dataset for the difference-in-differences.
    rng = random.Random(1)
    bird, syn = diffs["bird_minidev"], diffs["synthetic_dev"]
    stats = sorted(
        sum(bird[rng.randrange(len(bird))] for _ in bird) / len(bird)
        - sum(syn[rng.randrange(len(syn))] for _ in syn) / len(syn)
        for _ in range(ITERS)
    )
    did = sum(bird) / len(bird) - sum(syn) / len(syn)
    out["difference_in_differences"] = {"estimate": did, "ci95": [stats[int(0.025 * ITERS)], stats[int(0.975 * ITERS) - 1]]}
    return out


def repair_stats(recs: dict[str, dict[str, dict]]) -> dict:
    ids = [str(q) for q in QSET["random"]]
    out = {}
    for agent in AGENTS:
        r = recs[agent]
        fired = [q for q in ids if r[q].get("attempts", 1) > 1]
        out[agent] = {
            "n": len(ids),
            "extra_stage_fired": len(fired),
            "acc_when_fired": (sum(bool(r[q]["correct"]) for q in fired) / len(fired)) if fired else None,
            "baseline_acc_on_same_questions": (sum(bool(recs["baseline"][q]["correct"]) for q in fired) / len(fired)) if fired else None,
            # Average only over records that logged a cost: the 50 pilot questions predate
            # cost logging and must not count as $0.
            "mean_cost_usd": (lambda c: sum(c) / len(c) if c else None)(
                [r[q]["cost_usd"] for q in ids if r[q].get("cost_usd") is not None]),
            "mean_tokens": sum(r[q].get("tokens_used", 0) for q in ids) / len(ids),
        }
    return out


def main() -> None:
    recs = {a: records("bird_minidev", a, MAIN_TAGS) for a in AGENTS}
    stats = {"model": MODEL, "rq2": rq2(recs), "rq3": rq3() if RUN_RQ3 else None, "repair": repair_stats(recs)}
    safe = MODEL.replace(":", "-")
    out = RESULTS_DIR / ("paper_stats.json" if MODEL == "gpt-4o" else f"paper_stats_{safe}.json")
    out.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    pct = lambda x: f"{100 * x:+.1f}"
    print("== RQ2: original -> corrected gold ==")
    for label, sec in stats["rq2"].items():
        print(f"-- {label} (n={sec['n']})")
        for agent, e in sec["agents"].items():
            line = (f"  {agent:17s} orig {100*e['acc_original']:5.1f}  corr {100*e['acc_corrected']:5.1f}  "
                    f"right only under orig/corr {e['right_only_under_original']}/{e['right_only_under_corrected']}  "
                    f"p={e['mcnemar_p_orig_vs_corr']:.3f}")
            if "interaction_vs_baseline" in e:
                i = e["interaction_vs_baseline"]
                line += f"  | advantage lost vs baseline {pct(i['estimate'])} [{pct(i['ci95'][0])}, {pct(i['ci95'][1])}]"
            print(line)
    if stats["rq3"] is None:
        print("\n(RQ3 skipped: synthetic control only run on GPT-4o)")
    for ds in (("bird_minidev", "synthetic_dev") if stats["rq3"] else ()):
        if ds == "bird_minidev":
            print("\n== RQ3: anonymization ==")
        e = stats["rq3"][ds]
        print(f"  {ds:14s} n={e['n']:3d}  base {100*e['acc_baseline']:5.1f}  anon {100*e['acc_anonymized']:5.1f}  "
              f"drop {pct(e['drop'])} [{pct(e['drop_ci95'][0])}, {pct(e['drop_ci95'][1])}]  p={e['mcnemar_p']:.4f}")
    if stats["rq3"]:
        d = stats["rq3"]["difference_in_differences"]
        print(f"  diff-in-diff (BIRD drop - synthetic drop): {pct(d['estimate'])} [{pct(d['ci95'][0])}, {pct(d['ci95'][1])}]")
    print("\n== Extra stages (random 200) ==")
    for agent, e in stats["repair"].items():
        acc = f"{100*e['acc_when_fired']:.0f}% (baseline {100*e['baseline_acc_on_same_questions']:.0f}%)" if e["acc_when_fired"] is not None else "-"
        print(f"  {agent:17s} fired {e['extra_stage_fired']:3d}/{e['n']}  acc when fired {acc:26s} "
              f"${e['mean_cost_usd']:.4f}/q  {e['mean_tokens']:.0f} tok/q")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
