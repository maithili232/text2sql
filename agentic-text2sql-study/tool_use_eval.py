"""
Tool-Use Eval CLI — a thin client over bird_harness.evaluate(), same shape as
bird_sql_agent.py but pointed at the tool_use task instead of text2sql.

The framework is shared: bird_harness.py (TASKS registry, DATASETS registry,
Run, evaluate(), load_run(), list_runs()) and tool_use_agents.py
(AGENT_BUILDERS, the tool stubs, the tool-call scorer). This file just parses
comma-separated --agent/--model lists, calls evaluate(task="tool_use", ...)
once per pair, and prints each Run's summary plus a cross-run comparison
table — identical pattern to bird_sql_agent.py.

Setup:
    Add OPENAI_API_KEY (and ANTHROPIC_API_KEY, if using Claude models) to ../.env.
    The dataset (tool_use_data/examples.jsonl) is a small, hand-written set of
    10 questions across three tiers: single_tool, multi_tool, no_tool.

Run:
    python tool_use_eval.py                                   # both agents, gpt-4o, all 10 examples
    python tool_use_eval.py --agent react                     # just the multi-step ReAct agent
    python tool_use_eval.py --model gpt-4o,anthropic:claude-sonnet-5  # compare across providers
"""

from __future__ import annotations

import argparse

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv(usecwd=False))  # nearest .env above this file (<ai-cookbook>/.env), any cwd

from tool_use_agents import AGENT_BUILDERS
from bird_harness import DATASETS, RESULTS_DIR, evaluate

DEFAULT_AGENTS = list(AGENT_BUILDERS.keys())


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate tool-use agent(s) on a registered dataset")
    parser.add_argument(
        "--dataset",
        default="tool_use_demo",
        help=f"Registered dataset name, from {list(DATASETS)}",
    )
    parser.add_argument(
        "--n",
        type=int,
        default=10,
        help="Number of questions to evaluate (default: 10, the full example set)",
    )
    parser.add_argument(
        "--agent",
        default=",".join(DEFAULT_AGENTS),
        help=f"Comma-separated agent name(s) to evaluate, from {DEFAULT_AGENTS}",
    )
    parser.add_argument(
        "--model",
        default="gpt-4o",
        help=(
            "Comma-separated model spec(s) to evaluate. Each entry is either a bare model "
            "name (assumed OpenAI, e.g. gpt-4o) or a provider:model pair (e.g. "
            "anthropic:claude-sonnet-5). Example: gpt-4o,anthropic:claude-sonnet-5"
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for stratified sampling (default: 42)",
    )
    parser.add_argument(
        "--stratified",
        dest="stratified",
        action="store_true",
        default=False,
        help="Sample a tier-stratified, pinned subset instead of using all examples (off by default: the demo set is tiny and hand-curated)",
    )
    parser.add_argument(
        "--run_tag",
        default=None,
        help="Optional label recorded in run metadata for readability",
    )
    args = parser.parse_args()

    agents = [a.strip() for a in args.agent.split(",") if a.strip()]
    models = [m.strip() for m in args.model.split(",") if m.strip()]

    runs = []
    for agent in agents:
        for model in models:
            run = evaluate(
                agent=agent,
                model=model,
                task="tool_use",
                dataset=args.dataset,
                n=args.n,
                seed=args.seed,
                stratified=args.stratified,
                run_tag=args.run_tag,
            )
            print("\n" + str(run) + "\n")
            runs.append(run)

    if len(runs) > 1:
        print("=" * 55)
        print("  Cross-Run Summary (overall tool-call accuracy)")
        print("=" * 55)
        for run in runs:
            label = f"{run.agent} / {run.model}"
            print(f"  {label:35s}: {run.overall_correct:3d}/{run.overall_total:3d}  ({run.overall_accuracy:6.1%})")
        print("=" * 55)

    print(f"\nResults written to {RESULTS_DIR}/ — run `python bird_eval_report.py` to compare runs.")


if __name__ == "__main__":
    main()
