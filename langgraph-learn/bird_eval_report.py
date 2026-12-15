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

import time
import argparse
from pathlib import Path

# Import bird_harness (and transitively, its torch DLL-load-order workaround —
# see bird_models.py) before pandas: on this environment, pandas/numpy loading
# first reliably breaks torch's own DLL init later. Order matters here.
from bird_harness import list_runs, TASKS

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
    return df


def load_runs(results_dir: Path, latest_batch_only: bool = False) -> pd.DataFrame:
    """Load all per-question records from every run in results_dir, via bird_harness.list_runs()."""
    runs = list_runs(results_dir=results_dir)
    if not runs:
        return pd.DataFrame()

    if latest_batch_only:
        latest_batch = max(run.run_batch for run in runs)
        runs = [run for run in runs if run.run_batch == latest_batch]

    frames = []
    for run in runs:
        df = run.to_dataframe()
        if df.empty:
            continue
        df["run_id"] = run.run_id
        df["run_batch"] = run.run_batch
        df["run_tag"] = run.run_tag
        df["task"] = run.task
        frames.append(df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)


def print_accuracy_table(console: Console, df: pd.DataFrame) -> None:
    group_order = _group_order(df)

    table = Table(title="Accuracy by Agent x Group")
    table.add_column("Agent", style="cyan")
    for diff in group_order:
        table.add_column(diff.capitalize(), justify="right")
    table.add_column("Overall", justify="right", style="bold")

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
        table.add_row(*row)

    console.print(table)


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
    parser.add_argument("--results_dir", default="results", help="Directory of run outputs (default: results)")
    parser.add_argument(
        "--latest_batch_only",
        action="store_true",
        help="Only include runs from the most recent run_eval() invocation",
    )
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    console = Console()

    df = load_runs(results_dir, latest_batch_only=args.latest_batch_only)
    if df.empty:
        console.print(f"[yellow]No runs found in {results_dir}/ — run bird_sql_agent.py first.[/yellow]")
        return

    df = add_variant_column(df)
    console.print(f"Loaded {len(df)} question results across {df['run_id'].nunique()} run(s).\n")

    print_accuracy_table(console, df)
    console.print()
    print_failure_table(console, df)

    chart_path = save_comparison_chart(df, results_dir)
    if chart_path:
        console.print(f"\nSaved comparison chart to {chart_path}")


if __name__ == "__main__":
    main()
