"""
Strict vs format-tolerant paired comparisons for GPT-6.2 Sol and the Claude backbones
(full-Mini-Dev comparisons for the Claude backbones only). No API calls.

  - random 200: every pipeline vs baseline (Table 1, Delta_tol column; Holm within backbone)
  - new 248 / full 496: decompose_verify vs baseline (Table 2, Sec. "Robustness: the full Mini-Dev")
  - robustness of the full-496 residual: without the 83 corrected questions, and under original gold
  - Sonnet 5.5 RQ2 "advantage lost" under tolerant extraction (Table 3 caption)

Requires results/lenient_rescore.json (python rescore_lenient.py).

    python full_minidev_stats.py
"""

from __future__ import annotations

import json

from bird_harness import RESULTS_DIR, list_runs
from bird_stats import mcnemar_exact, paired_bootstrap_ci
from paper_stats import boot_ci, result_changing_ids

V1 = json.loads((RESULTS_DIR / "question_set_minidev_v1.json").read_text(encoding="utf-8"))
REST = json.loads((RESULTS_DIR / "question_set_minidev_rest.json").read_text(encoding="utf-8"))
LEN = json.loads((RESULTS_DIR / "lenient_rescore.json").read_text(encoding="utf-8"))
CFG = {
    "gpt-6.2-sol": {"sol_v1", "sol_ext_v1"},
    "anthropic:claude-haiku-5-5": {"haiku_v1", "haiku_ext_v1", "haiku_rest_v1"},
    "anthropic:claude-sonnet-5-5": {"sonnet_v1", "sonnet_ext_v1", "sonnet_rest_v1"},
}
FULL_MINIDEV = {"anthropic:claude-haiku-5-5", "anthropic:claude-sonnet-5-5"}  # have the rest-set runs
PIPELINES = ["self_correction", "schema_linking", "decompose_verify"]


def recs(model: str, agent: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for run in sorted(list_runs(dataset="bird_minidev", agent=agent, model=model), key=lambda r: r.run_batch):
        if run.run_tag in CFG[model]:
            for r in run.records:
                out[str(r["question_id"])] = r
    return out


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - k) * ps[i]))
        adj[i] = running
    return adj


def outcome(model, R, agent, q, mode, key="correct"):
    if mode == "strict":
        return bool(R[agent][q]["correct"] if key == "correct" else R[agent][q]["correct_original_gold"])
    return bool(LEN[f"{model}|{agent}|{q}"][key])


def compare(model, R, agents, ids, label, keys=("correct",)):
    for a in ["baseline"] + agents:
        missing = [q for q in ids if q not in R[a]]
        assert not missing, f"{model} {a} missing {len(missing)} of {label}"
    print(f"\n== {model.split(':')[-1]} | {label} (n={len(ids)})")
    for key in keys:
        for mode in ("strict", "tolerant"):
            base = [outcome(model, R, "baseline", q, mode, key) for q in ids]
            rows = []
            for a in agents:
                v = [outcome(model, R, a, q, mode, key) for q in ids]
                d, lo, hi = paired_bootstrap_ci(base, v, iters=10_000)
                w, l, p = mcnemar_exact(v, base)
                rows.append((a, sum(v) / len(ids), d, lo, hi, w, l, p))
            gold = "corrected gold" if key == "correct" else "original gold"
            print(f"  [{mode}, {gold}] baseline {100 * sum(base) / len(ids):.1f}%")
            for (a, acc, d, lo, hi, w, l, p), ph in zip(rows, holm([r[-1] for r in rows])):
                print(f"    {a:17s} {100*acc:5.1f}%  d={100*d:+5.1f} [{100*lo:+5.1f}, {100*hi:+5.1f}]  "
                      f"W/L {w}/{l}  p={p:.3f}  holm={ph:.3f}")


def main() -> None:
    rand = [str(q) for q in V1["random"]]
    rest = [str(q) for q in REST["all"]]
    full = [str(q) for q in V1["all"]] + rest
    corrected = {str(q) for q in V1["corrected"]}
    for model in CFG:
        R = {a: recs(model, a) for a in ["baseline"] + PIPELINES}
        compare(model, R, PIPELINES, rand, "random 200")
        if model not in FULL_MINIDEV:
            continue
        compare(model, R, ["decompose_verify"], rest, "new 248")
        compare(model, R, ["decompose_verify"], full, "full 496", keys=("correct", "correct_original_gold"))
        compare(model, R, ["decompose_verify"], [q for q in full if q not in corrected], "full 496 minus corrected")

    model = "anthropic:claude-sonnet-5-5"
    changing = result_changing_ids()
    corr = [str(q) for q in V1["corrected"]]
    g = lambda a, q, k: int(LEN[f"{model}|{a}|{q}"][k])
    print("\n== Sonnet 5.5 RQ2 advantage lost, format-tolerant")
    for label, ids in (("83 corrected", corr), ("51 result-changing", [q for q in corr if q in changing])):
        for a in PIPELINES:
            inter = [(g(a, q, "correct_original_gold") - g("baseline", q, "correct_original_gold"))
                     - (g(a, q, "correct") - g("baseline", q, "correct")) for q in ids]
            d, lo, hi = boot_ci(inter)
            print(f"  {label:18s} {a:17s} {100*d:+.1f} [{100*lo:+.1f}, {100*hi:+.1f}]")


if __name__ == "__main__":
    main()
