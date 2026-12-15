"""
TaskSpec — the pluggable-task abstraction bird_harness.evaluate() runs against.

Each task type (text2sql, tool_use, ...) owns its own agent registry, dataset
loading, per-item execution, and scoring — bird_harness.py never contains
task-specific logic itself. It just does: load pool -> sample subset -> for each
item, run_item() then scorer() -> aggregate by group_key() -> write records.

A task's TaskSpec is defined alongside its agents (see TEXT2SQL_TASK at the
bottom of bird_agents.py, TOOL_USE_TASK at the bottom of tool_use_agents.py) and
registered once in bird_harness.TASKS.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ScoreResult:
    correct: bool
    category: str  # failure-taxonomy bucket; "correct" on success
    detail: dict = field(default_factory=dict)


@dataclass
class TaskSpec:
    name: str
    agent_builders: dict[str, Callable[[str], object]]
    load_dataset: Callable[[Any], list[dict]]  # dataset spec -> pool of gold items
    run_item: Callable[[object, dict], dict]  # (graph, gold_item) -> result dict
    scorer: Callable[[dict, dict], ScoreResult]  # (gold_item, result) -> ScoreResult
    group_key: Callable[[dict], str]  # gold_item -> stratification/report bucket name
    record_extra: Callable[[dict, dict, ScoreResult], dict]  # extra jsonl fields beyond the common ones
    describe: Callable[[int, int, dict, dict, ScoreResult], str]  # one verbose progress line (+ failure detail)
    group_order: list[str] | None = None  # preferred display order for accuracy_by_difficulty; unlisted groups appended after
