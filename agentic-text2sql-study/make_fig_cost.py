"""
Paper figures, computed from results/ (no API calls).

  Figure 1  fig_cost_accuracy.pdf  accuracy vs. cost per question: baseline and
            decompose_verify for every backbone, joined per backbone.
  Figure 2  fig_models.pdf         per-backbone forest plot:
            (a) RQ1  decompose_verify - baseline accuracy (random 200, corrected gold),
                paired bootstrap 95% CI;
            (b) RQ2  advantage lost under corrected labels on the 51 questions whose
                gold result changes, paired bootstrap 95% CI.

Backbones with incomplete data (e.g. a run still in progress) are skipped automatically.

Dataviz choices: scatter caps categorical color at 3 series, so Figure 1 colors by AGENT
(2 slots: blue, orange — validated reference palette, contrast on white 4.4:1 / 3.2:1) and
labels each backbone directly; Figure 2 is a single-series forest plot with a zero
reference line, two panels with separate x scales (never a dual axis).

Cost: mean estimated $/question over records that logged a cost (the 50 GPT-4o pilot
questions predate cost logging and are excluded, not counted as $0).

    python make_fig_cost.py
"""

from __future__ import annotations

import json

from bird_harness import HERE, RESULTS_DIR, list_runs
from bird_stats import paired_bootstrap_ci, wilson_ci
from paper_stats import boot_ci, result_changing_ids

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullLocator

QSET = json.loads((RESULTS_DIR / "question_set_minidev_v1.json").read_text())
_LEN = RESULTS_DIR / "lenient_rescore.json"  # from rescore_lenient.py; optional
LENIENT = json.loads(_LEN.read_text()) if _LEN.exists() else None
RANDOM = [str(q) for q in QSET["random"]]

BACKBONES = [  # (model spec, run tags, display name) — display order = row order in Figure 2
    ("gpt-4o", {"minidev_trial50", "minidev_v1"}, "GPT-4o"),
    ("gpt-6.2-sol", {"sol_v1"}, "GPT-6.2 Sol"),
    ("anthropic:claude-haiku-5-5", {"haiku_v1", "haiku_rest_v1"}, "Claude Haiku 5.5"),
    ("anthropic:claude-sonnet-5-5", {"sonnet_v1", "sonnet_rest_v1"}, "Claude Sonnet 5.5"),
]
AGENT_STYLE = {"baseline": ("baseline", "#2a78d6"), "decompose_verify": ("decompose-verify", "#eb6834")}
INK, INK2, GRID, AXIS = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"


def records(model: str, tags: set[str], agent: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for run in sorted(list_runs(dataset="bird_minidev", agent=agent, model=model), key=lambda r: r.run_batch):
        if run.run_tag in tags:
            for r in run.records:
                out[str(r["question_id"])] = r
    return out


def collect():
    changing = sorted(result_changing_ids(), key=int)
    data = []
    for model, tags, name in BACKBONES:
        b, d = records(model, tags, "baseline"), records(model, tags, "decompose_verify")
        needed = set(RANDOM) | set(changing)
        if not (needed <= set(b) and needed <= set(d)):
            print(f"skipping {name}: incomplete ({len(set(b) & needed)}/{len(needed)} baseline, "
                  f"{len(set(d) & needed)}/{len(needed)} decompose_verify)")
            continue
        entry = {"name": name, "agents": {}}
        for agent, recs in (("baseline", b), ("decompose_verify", d)):
            sel = [recs[q] for q in RANDOM]
            k = sum(bool(r["correct"]) for r in sel)
            costed = [r["cost_usd"] for r in sel if r.get("cost_usd") is not None]
            lo, hi = wilson_ci(k, len(sel))
            entry["agents"][agent] = dict(acc=k / len(sel), lo=lo, hi=hi, cost=sum(costed) / len(costed))
        # (a) RQ1: paired difference decompose_verify - baseline on the random 200
        diff, dlo, dhi = paired_bootstrap_ci([bool(b[q]["correct"]) for q in RANDOM],
                                             [bool(d[q]["correct"]) for q in RANDOM])
        entry["rq1"] = (diff, dlo, dhi)
        # (b) RQ2: advantage lost = [D_orig - B_orig] - [D_corr - B_corr], 51 result-changing q
        inter = [(int(d[q]["correct_original_gold"]) - int(b[q]["correct_original_gold"]))
                 - (int(d[q]["correct"]) - int(b[q]["correct"])) for q in changing]
        entry["rq2"] = boot_ci(inter)
        # Same two statistics under format-tolerant extraction (results/lenient_rescore.json).
        if LENIENT:
            lb = {q: LENIENT[f"{model}|baseline|{q}"] for q in needed}
            ld = {q: LENIENT[f"{model}|decompose_verify|{q}"] for q in needed}
            entry["rq1_tol"] = paired_bootstrap_ci([lb[q]["correct"] for q in RANDOM], [ld[q]["correct"] for q in RANDOM])
            entry["rq2_tol"] = boot_ci([(int(ld[q]["correct_original_gold"]) - int(lb[q]["correct_original_gold"]))
                                        - (int(ld[q]["correct"]) - int(lb[q]["correct"])) for q in changing])
        data.append(entry)
    return data


def style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def fig_cost(data):
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    for e in data:
        b, d = e["agents"]["baseline"], e["agents"]["decompose_verify"]
        ax.plot([b["cost"], d["cost"]], [100 * b["acc"], 100 * d["acc"]], color=AXIS, lw=1.2, zorder=1)
        for agent, a in e["agents"].items():
            label, color = AGENT_STYLE[agent]
            ax.plot([a["cost"]] * 2, [100 * a["lo"], 100 * a["hi"]], color=color, lw=1.1, alpha=0.45, zorder=2)
            ax.scatter([a["cost"]], [100 * a["acc"]], s=58, color=color, edgecolor="white", linewidth=1.5, zorder=3,
                       label=label if e is data[0] else None)
        # Sol and Sonnet share an 81.0% baseline at nearby costs, so a label at the baseline end is
        # ambiguous; label those two at their (well-separated) decompose-verify end instead.
        if e["name"] in ("GPT-6.2 Sol", "Claude Sonnet 5.5"):
            anchor, xytext, ha = d, (9, 0), "left"
        else:
            anchor, xytext, ha = b, (-9, 0), "right"
        ax.annotate(e["name"], (anchor["cost"], 100 * anchor["acc"]), xytext=xytext, textcoords="offset points",
                    ha=ha, va="center", fontsize=8, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(0.00007, 0.08)
    ax.set_xticks([0.0003, 0.001, 0.003, 0.01, 0.03])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    ax.set_xlabel("Estimated cost per question (USD, log scale)")
    ax.set_ylabel("Execution accuracy (%)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    style_axes(ax)
    leg = ax.legend(loc="lower left", frameon=False, handletextpad=0.3)
    for t in leg.get_texts():
        t.set_color(INK)
    fig.tight_layout()
    return fig


def fig_models(data):
    fig, axes = plt.subplots(1, 2, figsize=(6.2, 0.55 * len(data) + 1.2), sharey=True)
    ys = list(range(len(data)))[::-1]
    panels = [("rq1", "(a) Decompose-verify − baseline,\naccuracy (pts)"),
              ("rq2", "(b) Advantage lost under\ncorrected labels (pts)")]
    # Two series per row: strict extraction (as run; filled blue) and format-tolerant extraction
    # (hollow orange). Redundant encoding (fill + color) so the pair reads without color.
    series = [("", 0.14, "#2a78d6", True, "strict (as run)"),
              ("_tol", -0.14, "#eb6834", False, "format-tolerant")]
    for ax, (key, title) in zip(axes, panels):
        ax.axvline(0, color=AXIS, lw=1.0, zorder=1)
        for suffix, dy, color, filled, label in series:
            if suffix and not LENIENT:
                continue
            for y, e in zip(ys, data):
                est, lo, hi = (100 * v for v in e[key + suffix])
                ax.plot([lo, hi], [y + dy, y + dy], color=color, lw=1.6, solid_capstyle="round", zorder=2)
                ax.scatter([est], [y + dy], s=40, zorder=3, linewidth=1.4,
                           color=color if filled else "white", edgecolor="white" if filled else color,
                           label=label if (ax is axes[0] and y == ys[0]) else None)
                ax.annotate(f"{est:+.1f}", (hi, y + dy), xytext=(4, 0), textcoords="offset points", ha="left",
                            va="center", fontsize=7, color=INK2)
        ax.set_title(title, fontsize=8.5, color=INK, loc="left")
        ax.grid(axis="x", color=GRID, lw=0.6)
        style_axes(ax)
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels([e["name"] for e in data], color=INK)
    axes[0].set_ylim(-0.6, len(data) - 0.4)
    if LENIENT:
        fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False,
                   bbox_to_anchor=(0.55, 0.0), fontsize=8)
        fig.tight_layout(rect=(0, 0.07, 1, 1))
    else:
        fig.tight_layout()
    return fig


def main() -> None:
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 8.5, "axes.edgecolor": AXIS,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK2})
    data = collect()
    print(f"{'backbone':18s} {'agent':17s} {'acc':>6s} {'95% CI':>15s} {'$/q':>8s}")
    for e in data:
        for agent, a in e["agents"].items():
            print(f"{e['name']:18s} {agent:17s} {100*a['acc']:5.1f}  [{100*a['lo']:4.1f}, {100*a['hi']:4.1f}]  {a['cost']:.4f}")
        print(f"{'':18s} RQ1 dv-base {100*e['rq1'][0]:+.1f} [{100*e['rq1'][1]:+.1f}, {100*e['rq1'][2]:+.1f}]   "
              f"RQ2 lost {100*e['rq2'][0]:+.1f} [{100*e['rq2'][1]:+.1f}, {100*e['rq2'][2]:+.1f}]")
    for fig, stem in ((fig_cost(data), "fig_cost_accuracy"), (fig_models(data), "fig_models")):
        out = HERE / "paper" / stem
        fig.savefig(out.with_suffix(".pdf"))
        fig.savefig(out.with_suffix(".png"), dpi=200)
        print(f"wrote {out}.pdf / .png")


if __name__ == "__main__":
    main()
