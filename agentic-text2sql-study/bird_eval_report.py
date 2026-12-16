"""
BIRD SQL Agent — eval comparison report.

Reads every run written via bird_harness.evaluate() (results/*_meta.json + matching
.jsonl per-question records, loaded through bird_harness.list_runs()) and prints:
  1. Execution accuracy by (agent/model, difficulty)
  2. Failure-mode breakdown by agent/model (see classify_failure() in bird_harness.py)

If 2+ variants are present, also saves a grouped bar chart comparing accuracy by
difficulty across them to results/comparison_<timestamp>.png.

Run:
    python bird_eval_report.py                    # all runs in results/
    python bird_eval_report.py --latest_batch_only # only the most recent evaluate() batch
"""

from __future__ import annotations

import json
import time
import argparse
from pathlib import Path

# Import bird_harness (and transitively, its torch DLL-load-order workaround —
# see bird_models.py) before pandas: on this environment, pandas/numpy loading
# first reliably breaks torch's own DLL init later. Order matters here.
from bird_harness import list_runs, TASKS, RESULTS_DIR
from bird_stats import wilson_ci, mcnemar_exact, paired_bootstrap_ci, holm

import pandas as pd
from rich.console import Console
from rich.table import Table


DIFFICULTY_ORDER = ["simple", "moderate", "challenging"]  # legacy text2sql fallback order


def _group_order(df: pd.DataFrame) -> list[str]:
    """Column order for the accuracy table. Uses the originating task's own
    group_order (e.g. tool_use's single_tool/multi_tool/no_tool) when every
    loaded run belongs to one task; falls back to the legacy SQL difficulty
    order for reports that mix tasks, with any unrecognized groups appended
    alphabetically so nothing is silently dropped."""
    present = set(df["difficulty"].unique())
    tasks = df["task"].unique() if "task" in df.columns else ["text2sql"]
    if len(tasks) == 1 and tasks[0] in TASKS and TASKS[tasks[0]].group_order:
        preferred = TASKS[tasks[0]].group_order
    else:
        preferred = DIFFICULTY_ORDER
    known = [g for g in preferred if g in present]
    other = sorted(g for g in present if g not in preferred)
    return known + other


def add_variant_column(df: pd.DataFrame) -> pd.DataFrame:
    """Build a single comparison label per row: the agent name alone if only one
    model is present across the loaded runs (the common case), else "agent / model"
    so both axes stay visible when a run mixes multiple models."""
    df = df.copy()
    if df["model"].nunique() > 1:
        df["variant"] = df["agent"] + " / " + df["model"]
    else:
        df["variant"] = df["agent"]
    if df["dataset"].nunique() > 1:
        df["variant"] = df["variant"] + " @ " + df["dataset"]
    return df


def load_runs(
    results_dir: Path,
    latest_batch_only: bool = False,
    dataset: str | None = None,
    run_tag: str | None = None,
    all_runs: bool = False,
) -> pd.DataFrame:
    """Load per-question records from runs in results_dir, via bird_harness.list_runs().

    By default, records from all matching runs of the same (agent, model, dataset) are
    MERGED per question, keeping the most recent result for each question — so an
    experiment can be assembled from several runs (e.g. a trial plus a top-up run over
    the remaining questions). run_tag may be a comma-separated list of tags.
    Pass all_runs=True to pool every record without de-duplication (old behaviour).
    """
    runs = list_runs(results_dir=results_dir, dataset=dataset)
    if run_tag:
        tags = {t.strip() for t in run_tag.split(",") if t.strip()}
        runs = [run for run in runs if run.run_tag in tags]
    if not runs:
        return pd.DataFrame()

    if latest_batch_only:
        latest_batch = max(run.run_batch for run in runs)
        runs = [run for run in runs if run.run_batch == latest_batch]

    runs = sorted(runs, key=lambda r: r.run_batch)  # oldest first, so "keep last" = newest

    frames = []
    for run in runs:
        df = run.to_dataframe()
        if df.empty:
            continue
        df["run_id"] = run.run_id
        df["run_batch"] = run.run_batch
        df["run_tag"] = run.run_tag
        df["task"] = run.task
        df["dataset"] = run.dataset
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)

    if not all_runs:
        before = len(df)
        df = (df.assign(_qkey=_question_key(df))
                .drop_duplicates(subset=["agent", "model", "dataset", "_qkey"], keep="last")
                .drop(columns="_qkey"))
        if len(df) < before:
            print(f"Merged runs: kept the newest result for each question ({before - len(df)} older duplicates dropped).")

    # A question whose gold query itself failed (e.g. timed out) can't be scored:
    # every agent is marked wrong regardless of its prediction. Drop it everywhere.
    bad = pd.Series(False, index=df.index)
    for col in ("gold_error", "gold_original_error"):
        if col in df.columns:
            bad |= df[col].notna()
    if bad.any():
        keys = set(_question_key(df[bad]))
        print(f"Excluding {len(keys)} question(s) whose gold SQL failed to execute: {sorted(keys)}")
        df = df[~_question_key(df).isin(keys)]
    return df


def print_accuracy_table(console: Console, df: pd.DataFrame) -> None:
    group_order = _group_order(df)

    table = Table(title="Accuracy by Agent x Group")
    table.add_column("Agent", style="cyan")
    for diff in group_order:
        table.add_column(diff.capitalize(), justify="right")
    table.add_column("Overall", justify="right", style="bold")
    table.add_column("95% CI", justify="right")

    grouped = df.groupby(["variant", "difficulty"])["correct"].agg(["sum", "count"])

    for variant in sorted(df["variant"].unique()):
        row = [variant]
        total_c = total_t = 0
        for diff in group_order:
            if (variant, diff) in grouped.index:
                c, t = grouped.loc[(variant, diff)]
                c, t = int(c), int(t)
                row.append(f"{c}/{t} ({c / t:.1%})" if t else "—")
                total_c += c
                total_t += t
            else:
                row.append("—")
        row.append(f"{total_c}/{total_t} ({total_c / total_t:.1%})" if total_t else "—")
        lo, hi = wilson_ci(total_c, total_t)
        row.append(f"{lo:.1%}–{hi:.1%}" if total_t else "—")
        table.add_row(*row)

    console.print(table)


# ---------------------------------------------------------------------------
# PAIRED COMPARISONS — every variant vs a reference, on shared questions only
# ---------------------------------------------------------------------------

def _question_key(df: pd.DataFrame) -> pd.Series:
    """Stable per-question key for pairing runs. Prefers question_id (newer runs);
    falls back to db_id + question text for runs logged before question_id existed."""
    if "question_id" in df.columns and df["question_id"].notna().all():
        return df["question_id"].astype(str)
    if {"db_id", "question"} <= set(df.columns):
        return df["db_id"].astype(str) + "::" + df["question"].astype(str)
    return df["idx"].astype(str)


def _outcome_matrix(df: pd.DataFrame, column: str = "correct") -> pd.DataFrame:
    """questions x variants table of 0/1 outcomes, restricted to questions every variant answered."""
    df = df.assign(_qkey=_question_key(df))
    wide = df.pivot_table(index="_qkey", columns="variant", values=column, aggfunc="first")
    return wide.dropna().astype(bool)


def print_paired_table(console: Console, df: pd.DataFrame, reference: str | None) -> None:
    wide = _outcome_matrix(df)
    variants = list(wide.columns)
    if len(variants) < 2 or wide.empty:
        return
    if reference is None or reference not in variants:
        reference = next((v for v in variants if v.split(" / ")[0].split(" @ ")[0] == "baseline"), variants[0])

    others = [v for v in variants if v != reference]
    rows = []
    for v in others:
        ref_only, v_only, p = mcnemar_exact(wide[reference].tolist(), wide[v].tolist())
        diff, lo, hi = paired_bootstrap_ci(wide[reference].tolist(), wide[v].tolist())
        rows.append((v, diff, lo, hi, v_only, ref_only, p))
    adjusted = holm([r[-1] for r in rows])

    table = Table(title=f"Paired comparison vs {reference}  (n = {len(wide)} shared questions)")
    table.add_column("Variant", style="cyan")
    table.add_column("Δ acc", justify="right")
    table.add_column("95% CI (bootstrap)", justify="right")
    table.add_column("wins / losses", justify="right")
    table.add_column("McNemar p", justify="right")
    table.add_column("Holm p", justify="right", style="bold")
    for (v, diff, lo, hi, wins, losses, p), p_adj in zip(rows, adjusted):
        table.add_row(v, f"{diff:+.1%}", f"[{lo:+.1%}, {hi:+.1%}]", f"{wins} / {losses}", f"{p:.3f}", f"{p_adj:.3f}")
    console.print(table)
    console.print("[dim]wins = questions only this variant got right; losses = only the reference got right.[/dim]")


def print_gold_comparison_table(console: Console, df: pd.DataFrame) -> None:
    """Original vs corrected gold, same predictions. Only for datasets that carry both."""
    if "correct_original_gold" not in df.columns or df["correct_original_gold"].isna().all():
        return
    sub = df[df["correct_original_gold"].notna()]
    wide_c = _outcome_matrix(sub, "correct")
    wide_o = _outcome_matrix(sub, "correct_original_gold")
    if wide_c.empty:
        return

    acc_c = wide_c.mean().sort_values(ascending=False)
    acc_o = wide_o.mean()
    rank_c = acc_c.rank(ascending=False, method="min").astype(int)
    rank_o = acc_o.rank(ascending=False, method="min").astype(int)

    table = Table(title=f"Original vs corrected gold  (same predictions, n = {len(wide_c)})")
    table.add_column("Variant", style="cyan")
    table.add_column("Acc (original)", justify="right")
    table.add_column("Rank", justify="right")
    table.add_column("Acc (corrected)", justify="right", style="bold")
    table.add_column("Rank", justify="right", style="bold")
    table.add_column("Δ", justify="right")
    for v in acc_c.index:
        table.add_row(
            v, f"{acc_o[v]:.1%}", str(rank_o[v]), f"{acc_c[v]:.1%}", str(rank_c[v]), f"{acc_c[v] - acc_o[v]:+.1%}"
        )
    console.print(table)

    if "gold_corrected" in sub.columns:
        changed = sub.assign(_qkey=_question_key(sub)).drop_duplicates("_qkey")["gold_corrected"].sum()
        console.print(f"[dim]{int(changed)} of {len(wide_c)} questions have a corrected gold query.[/dim]")


def print_failure_table(console: Console, df: pd.DataFrame) -> None:
    table = Table(title="Failure-Mode Breakdown by Agent")
    table.add_column("Agent", style="cyan")

    counts = df.groupby(["variant", "failure_category"]).size().unstack(fill_value=0)
    categories = list(counts.columns)
    for cat in categories:
        table.add_column(cat, justify="right")

    for variant in sorted(df["variant"].unique()):
        row = [variant]
        for cat in categories:
            val = int(counts.loc[variant, cat]) if variant in counts.index else 0
            row.append(str(val))
        table.add_row(*row)

    console.print(table)


def save_comparison_chart(df: pd.DataFrame, results_dir: Path) -> Path | None:
    variants = sorted(df["variant"].unique())
    if len(variants) < 2:
        return None

    group_order = _group_order(df)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    accuracy = df.groupby(["variant", "difficulty"])["correct"].mean().unstack(fill_value=0)
    accuracy = accuracy.reindex(columns=group_order, fill_value=0)

    fig, ax = plt.subplots(figsize=(9, 5))
    x = range(len(group_order))
    width = 0.8 / len(variants)

    for i, variant in enumerate(variants):
        offsets = [xi + i * width for xi in x]
        ax.bar(offsets, accuracy.loc[variant], width=width, label=variant)

    ax.set_xticks([xi + width * (len(variants) - 1) / 2 for xi in x])
    ax.set_xticklabels([d.capitalize() for d in group_order])
    ax.set_ylabel("Accuracy")
    ax.set_ylim(0, 1)
    ax.set_title("Accuracy by Group")
    ax.legend()
    fig.tight_layout()

    out_path = results_dir / f"comparison_{time.strftime('%Y%m%d-%H%M%S')}.png"
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare BIRD SQL agent eval runs")
    parser.add_argument("--results_dir", default=str(RESULTS_DIR), help="Directory of run outputs")
    parser.add_argument(
        "--latest_batch_only",
        action="store_true",
        help="Only include runs from the most recent run_eval() invocation",
    )
    parser.add_argument("--dataset", default=None, help="Only include runs on this dataset (e.g. bird_minidev)")
    parser.add_argument("--run_tag", default=None, help="Only include runs with this run_tag")
    parser.add_argument(
        "--all_runs",
        action="store_true",
        help="Pool every matching run instead of keeping the latest per (agent, model, dataset)",
    )
    parser.add_argument("--reference", default=None, help="Variant to compare others against (default: baseline)")
    parser.add_argument("--agents", default=None,
                        help="Comma-separated agents to include (default: all). Paired tables use only questions "
                             "EVERY included agent answered, so leave out agents run on fewer questions.")
    parser.add_argument("--questions_file", default=None, help="Question-set JSON from make_question_set.py")
    parser.add_argument("--part", default=None,
                        help='Restrict to one list in --questions_file, e.g. "random" (RQ1) or "corrected" (RQ2)')
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    console = Console()

    df = load_runs(
        results_dir,
        latest_batch_only=args.latest_batch_only,
        dataset=args.dataset,
        run_tag=args.run_tag,
        all_runs=args.all_runs,
    )
    if df.empty:
        console.print(f"[yellow]No runs found in {results_dir}/ — run bird_sql_agent.py first.[/yellow]")
        return

    if args.agents:
        wanted = {a.strip() for a in args.agents.split(",") if a.strip()}
        df = df[df["agent"].isin(wanted)]

    if args.part:
        if not args.questions_file:
            parser.error("--part requires --questions_file")
        keep = {str(q) for q in json.loads(Path(args.questions_file).read_text(encoding="utf-8"))[args.part]}
        df = df[df["question_id"].astype(str).isin(keep)]
        console.print(f"Restricted to part {args.part!r} of {args.questions_file} ({len(keep)} questions).")

    df = add_variant_column(df)
    console.print(f"Loaded {len(df)} question results across {df['run_id'].nunique()} run(s).\n")
    if "cost_usd" in df.columns and df["cost_usd"].notna().any():
        cost = df.groupby("variant").agg(questions=("cost_usd", "size"), usd=("cost_usd", "sum"),
                                         in_tok=("input_tokens", "sum"), out_tok=("output_tokens", "sum"))
        console.print("Estimated cost (list prices, records that logged it):")
        console.print(cost.to_string(float_format=lambda x: f"{x:,.3f}"), "\n")

    print_accuracy_table(console, df)
    console.print()
    if not args.all_runs:
        print_paired_table(console, df, args.reference)
        console.print()
        print_gold_comparison_table(console, df)
        console.print()
    print_failure_table(console, df)

    chart_path = save_comparison_chart(df, results_dir)
    if chart_path:
        console.print(f"\nSaved comparison chart to {chart_path}")


if __name__ == "__main__":
    main()
