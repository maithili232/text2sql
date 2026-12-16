"""
Small, dependency-free statistics for comparing eval runs.

All comparisons between agents are PAIRED: every agent in a comparison answers
the same pinned question set, so per-question outcomes are matched and the
right tests are paired ones (McNemar, paired bootstrap), not two independent
proportions. Paired tests are much more sensitive at the same n because
questions every agent gets right (or wrong) cancel out.

    wilson_ci(k, n)                     — 95% CI for one accuracy
    mcnemar_exact(a, b)                 — exact two-sided McNemar p for paired 0/1 outcomes
    paired_bootstrap_ci(a, b)           — 95% CI for mean(b) - mean(a)
    holm(pvalues)                       — Holm–Bonferroni adjusted p-values
"""

from __future__ import annotations

import math
import random
from typing import Sequence


def wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion k/n (better than the normal
    approximation at small n or accuracy near 0/1)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(a: Sequence[bool], b: Sequence[bool]) -> tuple[int, int, float]:
    """Exact (binomial) two-sided McNemar test on paired outcomes.

    Returns (n_a_only, n_b_only, p): the discordant counts — questions only A got
    right, questions only B got right — and the p-value under H0 that either
    discordant direction is equally likely.
    """
    if len(a) != len(b):
        raise ValueError("paired outcomes must have equal length")
    a_only = sum(1 for x, y in zip(a, b) if x and not y)
    b_only = sum(1 for x, y in zip(a, b) if y and not x)
    n = a_only + b_only
    if n == 0:
        return a_only, b_only, 1.0
    k = min(a_only, b_only)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return a_only, b_only, min(1.0, 2 * tail)


def paired_bootstrap_ci(
    a: Sequence[bool], b: Sequence[bool], iters: int = 10_000, seed: int = 0, alpha: float = 0.05
) -> tuple[float, float, float]:
    """Percentile bootstrap over questions for the accuracy difference mean(b) - mean(a).
    Returns (diff, lo, hi). Resamples question indices, keeping each pair together."""
    if len(a) != len(b):
        raise ValueError("paired outcomes must have equal length")
    n = len(a)
    if n == 0:
        return (0.0, 0.0, 0.0)
    d = [int(y) - int(x) for x, y in zip(a, b)]
    diff = sum(d) / n
    rng = random.Random(seed)
    stats = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(iters))
    lo = stats[int(alpha / 2 * iters)]
    hi = stats[min(iters - 1, int((1 - alpha / 2) * iters))]
    return diff, lo, hi


def holm(pvalues: Sequence[float]) -> list[float]:
    """Holm–Bonferroni step-down adjustment (controls family-wise error rate)."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted
