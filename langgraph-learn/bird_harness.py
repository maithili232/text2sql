"""
bird_harness — the public eval-framework API.

    from bird_harness import evaluate, load_run, list_runs

    run1 = evaluate(agent="baseline", model="gpt-4o", dataset="bird_dev", n=50)
    print(run1)                  # accuracy-by-group summary
    run1.to_dataframe()          # per-question records as a DataFrame
    load_run(run1.run_id)        # rehydrate the same run later, from disk
    list_runs(agent="baseline")  # find runs by filter

Names here are deliberately generic (evaluate/Run/DATASETS, not
evaluate_sql/SQLRun/BIRD_PATHS) — the public surface isn't meant to imply
this only ever works for text2SQL. It doesn't: evaluate() itself contains no
task-specific logic. Every task (text2sql, tool_use, ...) supplies a TaskSpec
(task_spec.py) bundling its own agent registry, dataset loader, per-item
runner, and scorer; evaluate() just drives that interface generically and
writes whatever records the task's scorer produces. See TASKS below.

Everything here operates on one (agent, model, task) triple per evaluate()
call and returns one Run. bird_sql_agent.py is a thin CLI client that loops
over comma-separated agent/model lists and calls evaluate() once per pair.
"""

from __future__ import annotations

import re
import json
import time
import random
from dataclasses import dataclass, field, fields
from pathlib import Path

# bird_agents (-> bird_models) must import before pandas: on this environment,
# pandas/numpy loading first reliably breaks torch's DLL init later, when
# langchain_core lazily reaches for transformers. See bird_models.py.
from bird_agents import TEXT2SQL_TASK, classify_failure  # noqa: F401 (classify_failure re-exported)
from tool_use_agents import TOOL_USE_TASK, ToolUseDatasetSpec
from task_spec import TaskSpec

import pandas as pd


# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

RESULTS_DIR = Path("results")


# ---------------------------------------------------------------------------
# TASK REGISTRY — one TaskSpec per task type. evaluate() looks up the task's
# agent registry, dataset loader, per-item runner, and scorer here; it never
# imports anything task-specific itself.
# ---------------------------------------------------------------------------

TASKS: dict[str, TaskSpec] = {
    "text2sql": TEXT2SQL_TASK,
    "tool_use": TOOL_USE_TASK,
}


# ---------------------------------------------------------------------------
# DATASET REGISTRY — dataset specs are opaque to evaluate(); only the owning
# task's load_dataset() knows how to interpret one.
# ---------------------------------------------------------------------------

@dataclass
class DatasetSpec:
    dev_json: str
    db_dir: str


DATASETS: dict[str, object] = {
    "bird_dev": DatasetSpec(
        dev_json="dev/dev_20240627/dev.json",
        db_dir="dev/dev_20240627/dev_databases",
    ),
    "synthetic_dev": DatasetSpec(
        dev_json="dev/synthetic/dev.json",
        db_dir="dev/synthetic/synthetic_databases",
    ),
    "tool_use_demo": ToolUseDatasetSpec(
        examples_jsonl="tool_use_data/examples.jsonl",
    ),
}


# ---------------------------------------------------------------------------
# FILENAME SAFETY — provider-qualified model specs like "anthropic:claude-
# sonnet-5" contain a colon, which Windows treats as an NTFS alternate-data-
# stream separator rather than an invalid character: the write silently
# "succeeds" while the content goes nowhere. Sanitize only the on-disk name;
# the human-readable spec stays intact in the logged JSON content.
# ---------------------------------------------------------------------------

_UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*]')


def _safe_filename(s: str) -> str:
    return _UNSAFE_FILENAME_CHARS.sub("-", s)


# ---------------------------------------------------------------------------
# PINNED, STRATIFIED EVAL SUBSET
# ---------------------------------------------------------------------------

def load_eval_subset(
    dev: list[dict],
    n: int,
    seed: int,
    cache_path: Path,
    group_key,
    db_id_filter: str | None = None,
) -> list[dict]:
    """Return a fixed subset of `dev`, stratified by group_key(item) and cached to `cache_path`.

    The first call for a given (n, seed, db_id_filter) samples proportionally from each
    group (e.g. SQL difficulty tier, or tool-use complexity tier) and writes the chosen
    dev.json indices to cache_path. Every later call reuses those cached indices, so all
    runs — across every agent and model in a comparison — are scored on the exact same
    pinned question set.
    """
    pool = dev if not db_id_filter else [item for item in dev if item.get("db_id") == db_id_filter]

    if cache_path.exists():
        with open(cache_path, encoding="utf-8") as f:
            indices = json.load(f)
        return [pool[i] for i in indices]

    by_group: dict[str, list[int]] = {}
    for i, item in enumerate(pool):
        by_group.setdefault(group_key(item), []).append(i)

    rng = random.Random(seed)
    total = len(pool)
    indices: list[int] = []
    for idxs in by_group.values():
        share = round(n * len(idxs) / total) if total else 0
        indices.extend(rng.sample(idxs, min(share, len(idxs))))

    # Rounding can leave the sample a few short of or over n — top up or trim.
    if len(indices) > n:
        rng.shuffle(indices)
        indices = indices[:n]
    elif len(indices) < n:
        remaining = [i for i in range(total) if i not in set(indices)]
        rng.shuffle(remaining)
        indices.extend(remaining[: n - len(indices)])

    indices.sort()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(indices, f, indent=2)

    return [pool[i] for i in indices]


# ---------------------------------------------------------------------------
# RUN — the object evaluate() returns and load_run()/list_runs() rehydrate
# ---------------------------------------------------------------------------

@dataclass
class Run:
    run_id: str
    run_batch: str
    run_tag: str | None
    agent: str
    model: str
    dataset: str
    n: int
    seed: int
    stratified: bool
    db_id_filter: str | None
    started_at: str
    finished_at: str
    accuracy_by_difficulty: dict
    overall_accuracy: float
    overall_correct: int
    overall_total: int
    jsonl_file: str
    meta_file: str
    task: str = "text2sql"
    records: list[dict] = field(default_factory=list, repr=False)

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self.records)

    def summary(self) -> str:
        lines = ["=" * 55, f"  Accuracy by Group — {self.agent} / {self.model} ({self.task})", "=" * 55]
        for diff, stats in self.accuracy_by_difficulty.items():
            c, t = stats["correct"], stats["total"]
            lines.append(f"  {diff:12s}: {c:3d}/{t:3d}  ({c / t:6.1%})")
        lines.append("-" * 55)
        lines.append(f"  {'OVERALL':12s}: {self.overall_correct:3d}/{self.overall_total:3d}  ({self.overall_accuracy:6.1%})")
        lines.append("=" * 55)
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.summary()

    def __repr__(self) -> str:
        return f"Run({self.agent}/{self.model} on {self.dataset}, n={self.overall_total}, acc={self.overall_accuracy:.1%})"


# ---------------------------------------------------------------------------
# EVALUATE — the core primitive: one (agent, model) pair in, one Run out
# ---------------------------------------------------------------------------

def evaluate(
    agent: str,
    model: str,
    task: str = "text2sql",
    dataset: str = "bird_dev",
    n: int = 150,
    seed: int = 42,
    stratified: bool = True,
    db_id: str | None = None,
    run_tag: str | None = None,
    verbose: bool = True,
) -> Run:
    if task not in TASKS:
        raise ValueError(f"Unknown task {task!r}; choose from {list(TASKS)}")
    task_spec = TASKS[task]

    if agent not in task_spec.agent_builders:
        raise ValueError(f"Unknown agent {agent!r} for task {task!r}; choose from {list(task_spec.agent_builders)}")
    if dataset not in DATASETS:
        raise ValueError(f"Unknown dataset {dataset!r}; choose from {list(DATASETS)}")

    spec = DATASETS[dataset]
    pool = task_spec.load_dataset(spec)

    RESULTS_DIR.mkdir(exist_ok=True)

    if stratified:
        subset_name = f"{dataset}_subset_{n}_seed{seed}" + (f"_{db_id}" if db_id else "") + ".json"
        cache_path = RESULTS_DIR / subset_name
        questions = load_eval_subset(pool, n, seed, cache_path, task_spec.group_key, db_id_filter=db_id)
        if verbose:
            print(f"Using stratified pinned subset: {cache_path} ({len(questions)} questions)\n")
    else:
        filtered = pool if not db_id else [item for item in pool if item.get("db_id") == db_id]
        questions = filtered[:n]

    if not questions:
        raise ValueError(f"No questions found for dataset={dataset!r}, db_id={db_id!r}")

    if verbose:
        print("=" * 55)
        print(f"  Evaluating task: {task}  |  agent: {agent}  |  model: {model}")
        print("=" * 55)

    graph = task_spec.agent_builders[agent](model)

    totals: dict[str, list[int]] = {}
    records: list[dict] = []
    started_at = time.strftime("%Y-%m-%dT%H:%M:%S")

    for i, item in enumerate(questions):
        t0 = time.perf_counter()
        result = task_spec.run_item(graph, item)
        latency_s = time.perf_counter() - t0

        score = task_spec.scorer(item, result)
        group = task_spec.group_key(item)

        totals.setdefault(group, [0, 0])
        totals[group][1] += 1
        if score.correct:
            totals[group][0] += 1

        record = {
            "agent": agent,
            "model": model,
            "idx": i,
            "difficulty": group,
            "correct": score.correct,
            "attempts": result.get("attempts", 0),
            "error": result.get("error"),
            "failure_category": score.category,
            "latency_s": round(latency_s, 3),
            "tokens_used": result.get("tokens_used", 0),
            **task_spec.record_extra(item, result, score),
        }
        records.append(record)

        time.sleep(2)  # stay under rate limits

        if verbose:
            print(task_spec.describe(i, len(questions), item, result, score))

    finished_at = time.strftime("%Y-%m-%dT%H:%M:%S")

    batch_ts = time.strftime("%Y%m%d-%H%M%S")
    run_id = f"{batch_ts}__{agent}__{model}"
    safe_run_id = _safe_filename(run_id)
    jsonl_path = RESULTS_DIR / f"{safe_run_id}.jsonl"
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")

    all_c = all_t = 0
    acc_by_group: dict[str, dict[str, int]] = {}
    ordered_groups = list(task_spec.group_order or []) + [g for g in totals if g not in (task_spec.group_order or [])]
    for group in ordered_groups:
        c, t = totals.get(group, [0, 0])
        if t:
            acc_by_group[group] = {"correct": c, "total": t}
            all_c += c
            all_t += t
    overall = all_c / all_t if all_t else 0.0

    meta = {
        "run_id": run_id,
        "run_batch": batch_ts,
        "run_tag": run_tag,
        "agent": agent,
        "model": model,
        "task": task,
        "dataset": dataset,
        "n": len(questions),
        "seed": seed,
        "stratified": stratified,
        "db_id_filter": db_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "accuracy_by_difficulty": acc_by_group,
        "overall_accuracy": overall,
        "overall_correct": all_c,
        "overall_total": all_t,
        "jsonl_file": str(jsonl_path),
    }
    meta_path = RESULTS_DIR / f"{safe_run_id}_meta.json"
    meta["meta_file"] = str(meta_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    return Run(records=records, **{k: v for k, v in meta.items()})


# ---------------------------------------------------------------------------
# LOAD / LIST — rehydrate Runs already written to results/
# ---------------------------------------------------------------------------

_RUN_FIELD_NAMES = {f.name for f in fields(Run)} - {"records"}


def _run_from_meta_file(meta_path: Path) -> Run:
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    jsonl_path = Path(meta["jsonl_file"])
    records = []
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
    meta.setdefault("meta_file", str(meta_path))
    meta.setdefault("dataset", "bird_dev")  # runs logged before the dataset registry existed
    meta.setdefault("task", "text2sql")  # runs logged before the task registry existed
    # Older runs (pre-dataset-registry) logged extra fields like dev_json/db_dir that
    # Run doesn't know about — filter to known fields so old result files still load.
    filtered = {k: v for k, v in meta.items() if k in _RUN_FIELD_NAMES}
    return Run(records=records, **filtered)


def load_run(run_id: str, results_dir: Path = RESULTS_DIR) -> Run:
    """Rehydrate a Run by its run_id (matched against meta content, not the filename —
    filenames are sanitized and can differ from the human-readable run_id)."""
    for meta_path in results_dir.glob("*_meta.json"):
        with open(meta_path, encoding="utf-8") as f:
            if json.load(f).get("run_id") == run_id:
                return _run_from_meta_file(meta_path)
    raise FileNotFoundError(f"No run found with run_id={run_id!r} in {results_dir}/")


def list_runs(
    results_dir: Path = RESULTS_DIR,
    agent: str | None = None,
    model: str | None = None,
    dataset: str | None = None,
    task: str | None = None,
) -> list[Run]:
    """Return every Run in results_dir, optionally filtered by agent/model/dataset/task."""
    runs = []
    for meta_path in sorted(results_dir.glob("*_meta.json")):
        run = _run_from_meta_file(meta_path)
        if agent and run.agent != agent:
            continue
        if model and run.model != model:
            continue
        if dataset and run.dataset != dataset:
            continue
        if task and run.task != task:
            continue
        runs.append(run)
    return runs
