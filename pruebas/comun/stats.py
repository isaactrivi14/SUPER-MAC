# SPDX-License-Identifier: GPL-3.0-or-later
"""The few sums of the tests."""
from __future__ import annotations

import math
import statistics
from typing import Dict, Iterable, List, Sequence

from .catalogue import MORE, Test


def variation(values: Sequence[float]) -> float:
    """How much the repetitions differ: the distance between their quartiles, as a part of the median.

    With one odd repetition out of five it stays low; if the odd ones are two, it goes up.
    """
    if len(values) < 2:
        return 0.0
    middle = statistics.median(values)
    if middle == 0:
        return 0.0 if min(values) == max(values) else math.inf
    low, _, high = statistics.quantiles(values, n=4, method="inclusive")
    return abs((high - low) / middle)


def geometric_mean(values: Iterable[float]) -> float:
    return math.exp(statistics.fmean(math.log(value) for value in values))


def marks(test: Test, repetitions: Sequence[Dict[str, float]]) -> List[float]:
    """One number for each repetition of a test: the geometric mean of its measures against their medians.

    It says how much the whole test varies, whatever the units of its measures. More is always better.
    """
    chosen = [metric for metric in test.metrics if metric.main and
              all(repetition.get(metric.name) is not None for repetition in repetitions)]
    if not chosen or not repetitions:
        return []
    parts: List[List[float]] = [[] for _ in repetitions]
    for metric in chosen:
        values = [max(repetition[metric.name], metric.floor) for repetition in repetitions]
        middle = statistics.median(values)
        if min(values) <= 0:
            continue
        for part, value in zip(parts, values):
            part.append(value / middle if metric.better == MORE else middle / value)
    return [geometric_mean(part) for part in parts] if parts[0] else []
