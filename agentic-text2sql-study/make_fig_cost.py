"""
Figure: accuracy vs. cost per question, one point per (agent, backbone). No API calls.

Accuracy: execution accuracy on the random 200 (corrected gold), with 95% Wilson CI.
Cost: mean estimated $/question over the records that logged a cost. The 50 pilot
questions were run before cost logging existed, so they are EXCLUDED from the cost
mean (not counted as zero) — this also prints the corrected numbers for Table 1.

Encoding (dataviz skill): color = backbone (2 categorical slots, validated reference
palette slots 1-2; contrast on white 4.4:1 and 3.2:1); agent identity = direct text
labels, so nothing relies on color alone. Log x-axis: costs span ~40x.

    python make_fig_cost.py   ->  paper/fig_cost_accuracy.pdf (+ .png preview)
"""

from __future__ import annotations

import json

from bird_harness import HERE, RESULTS_DIR, list_runs
from bird_stats import wilson_ci

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RANDOM = {str(q) for q in json.loads((RESULTS_DIR / "question_set_minidev_v1.json").read_text())["random"]}
BACKBONES = [  # (model spec, run tags, label, color)
    ("gpt-4o", {"minidev_trial50", "minidev_v1"}, "GPT-4o", "#2a78d6"),
    ("anthropic:claude-haiku-5-5", {"haiku_v1"}, "Claude Haiku 5.5", "#eb6834"),
]
AGENTS = {"baseline": "baseline", "self_correction": "self-correction",
          "schema_linking": "schema linking", "decompose_verify": "decompose-verify"}

INK, INK2, GRID, AXIS = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"


def collect():
    rows = []
    for model, tags, label, color in BACKBONES:
        for agent in AGENTS:
            recs: dict[str, dict] = {}
            for run in sorted(list_runs(dataset="bird_minidev", agent=agent, model=model), key=lambda r: r.run_batch):
                if run.run_tag in tags:
                    for r in run.records:
                        recs[str(r["question_id"])] = r
            sel = [recs[q] for q in RANDOM if q in recs]
            if len(sel) < len(RANDOM):
                continue  # agent not run on this backbone
            k = sum(bool(r["correct"]) for r in sel)
            costed = [r["cost_usd"] for r in sel if r.get("cost_usd") is not None]
            lo, hi = wilson_ci(k, len(sel))
            rows.append(dict(model=label, color=color, agent=agent, acc=k / len(sel), lo=lo, hi=hi,
                             cost=sum(costed) / len(costed), n_costed=len(costed)))
    return rows


def main() -> None:
    rows = collect()
    print(f"{'backbone':18s} {'agent':17s} {'acc':>6s} {'95% CI':>15s} {'$/q':>8s}  (cost over n)")
    for r in rows:
        print(f"{r['model']:18s} {r['agent']:17s} {100*r['acc']:5.1f}  [{100*r['lo']:4.1f}, {100*r['hi']:4.1f}]  "
              f"{r['cost']:.4f}  ({r['n_costed']})")

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8.5, "axes.edgecolor": AXIS,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK2})
    fig, ax = plt.subplots(figsize=(5.6, 3.1))
    fig.patch.set_facecolor("white")

    # Hand-placed label offsets (points) so the clustered GPT-4o labels don't collide.
    offsets = {("GPT-4o", "baseline"): (-8, -2, "right"), ("GPT-4o", "self_correction"): (-8, 6, "right"),
               ("GPT-4o", "schema_linking"): (8, 2, "left"), ("GPT-4o", "decompose_verify"): (8, -6, "left"),
               ("Claude Haiku 5.5", "baseline"): (8, 2, "left"),
               ("Claude Haiku 5.5", "decompose_verify"): (8, -2, "left")}

    for model, _, label, color in BACKBONES:
        pts = [r for r in rows if r["model"] == label]
        for r in pts:
            ax.plot([r["cost"]] * 2, [100 * r["lo"], 100 * r["hi"]], color=color, lw=1.2, alpha=0.55,
                    solid_capstyle="round", zorder=2)
        ax.scatter([r["cost"] for r in pts], [100 * r["acc"] for r in pts], s=62, color=color,
                   edgecolor="white", linewidth=1.6, zorder=3, label=label)
        for r in pts:
            dx, dy, ha = offsets[(label, r["agent"])]
            ax.annotate(AGENTS[r["agent"]], (r["cost"], 100 * r["acc"]), xytext=(dx, dy),
                        textcoords="offset points", ha=ha, va="center", color=INK, fontsize=8)

    ax.set_xscale("log")
    ax.set_xlim(0.00025, 0.08)
    ax.set_ylim(60, 86)
    ax.set_xticks([0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    ax.set_xlabel("Estimated cost per question (USD, log scale)")
    ax.set_ylabel("Execution accuracy (%)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    leg = ax.legend(loc="lower left", frameon=False, handletextpad=0.3, borderaxespad=0.2)
    for t in leg.get_texts():
        t.set_color(INK)
    fig.tight_layout()

    out = HERE / "paper" / "fig_cost_accuracy"
    fig.savefig(out.with_suffix(".pdf"))
    fig.savefig(out.with_suffix(".png"), dpi=200)
    print(f"wrote {out}.pdf / .png")


if __name__ == "__main__":
    main()
