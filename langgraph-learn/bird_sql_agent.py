"""
BIRD Text-to-SQL Eval CLI — a thin client over bird_harness.evaluate().

The actual framework lives in bird_harness.py (DATASETS registry, Run,
evaluate(), load_run(), list_runs()) and bird_agents.py (AGENT_BUILDERS
registry). This file just parses comma-separated --agent/--model lists,
calls evaluate() once per (agent, model) pair, and prints each Run's summary
plus a cross-run comparison table. For programmatic/notebook use, import
bird_harness directly instead of shelling out to this script:

    from bird_harness import evaluate
    run1 = evaluate(agent="baseline", model="gpt-4o", dataset="bird_dev", n=50)

Setup:
    1. Download BIRD dev set from https://bird-bench.github.io/
       and unzip to langgraph-learn/dev/
       Expected layout:
           dev/dev_20240627/dev.json
           dev/dev_20240627/dev_databases/<db_id>/<db_id>.sqlite

    2. Add OPENAI_API_KEY (and ANTHROPIC_API_KEY, if using Claude models) to ../.env.

Run:
    python bird_sql_agent.py                                              # all 5 agents, gpt-4o, 150 stratified questions
    python bird_sql_agent.py --agent baseline,self_correction              # compare just two agents
    python bird_sql_agent.py --model gpt-4o,anthropic:claude-sonnet-5      # compare across model providers
    python bird_sql_agent.py --n 6 --run_tag smoketest                    # quick smoke test
"""

from __future__ import annotations

import argparse

from dotenv import load_dotenv
load_dotenv(dotenv_path="../.env")

from bird_agents import AGENT_BUILDERS
from bird_harness import DATASETS, RESULTS_DIR, evaluate

DEFAULT_AGENTS = list(AGENT_BUILDERS.keys())


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate LangGraph SQL agent(s) on a registered dataset")
    parser.add_argument(
        "--dataset",
        default="bird_dev",
        help=f"Registered dataset name, from {list(DATASETS)}",
    )
    parser.add_argument(
        "--n",
        type=int,
        default=150,
        help="Number of questions to evaluate (default: 150)",
    )
    parser.add_argument(
        "--db_id",
        default=None,
        help="Filter to a specific database (e.g. formula_1, card_games, superhero)",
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
        default=True,
        help="Sample a difficulty-stratified, pinned subset (default: on)",
    )
    parser.add_argument(
        "--no-stratified",
        dest="stratified",
        action="store_false",
        help="Use the first n questions instead of a stratified sample",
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
                dataset=args.dataset,
                n=args.n,
                seed=args.seed,
                stratified=args.stratified,
                db_id=args.db_id,
                run_tag=args.run_tag,
            )
            print("\n" + str(run) + "\n")
            runs.append(run)

    if len(runs) > 1:
        print("=" * 55)
        print("  Cross-Run Summary (overall execution accuracy)")
        print("=" * 55)
        for run in runs:
            label = f"{run.agent} / {run.model}"
            print(f"  {label:35s}: {run.overall_correct:3d}/{run.overall_total:3d}  ({run.overall_accuracy:6.1%})")
        print("=" * 55)

    print(f"\nResults written to {RESULTS_DIR}/ — run `python bird_eval_report.py` to compare runs.")


if __name__ == "__main__":
    main()
