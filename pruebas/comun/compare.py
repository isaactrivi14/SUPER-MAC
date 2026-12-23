# SPDX-License-Identifier: GPL-3.0-or-later
"""Puts together what the two systems measured, and says who wins each test."""
from __future__ import annotations

import csv
import io
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .catalogue import FULL, MISSING, MORE, PARTIAL, TESTS, Metric, Test
from .stats import geometric_mean, marks, variation
from .store import STATE, read_json, read_records, write_safely

OURS, WINDOWS = "so", "windows"
NAMES = {OURS: "LUCIUS", WINDOWS: "Windows"}

TIE = 0.03        # below this difference, nobody wins
TIE_ONCE = 0.10   # the same for what is measured only once
UNSTABLE = 0.05   # repetitions that vary more than this

WINS, LOSES, DRAWS, APART = "gana", "pierde", "empate", "no comparable"


@dataclass
class Side:
    """What one system measured of a metric, without the warm-up."""

    values: List[float]

    @property
    def median(self) -> float:
        return statistics.median(self.values)

    @property
    def variation(self) -> float:
        return variation(self.values)


@dataclass
class Row:
    metric: Metric
    sides: Dict[str, Side]
    quotient: Optional[float] = None  # above 1, LUCIUS does it better


@dataclass
class Result:
    test: Test
    rows: List[Row]
    level: str = FULL
    quotient: Optional[float] = None
    variation: float = 0.0
    verdict: str = APART
    reasons: List[str] = field(default_factory=list)  # why it cannot be compared
    notes: List[str] = field(default_factory=list)    # what has to be known to read it

    @property
    def difference(self) -> Optional[float]:
        return None if self.quotient is None else self.quotient - 1

    @property
    def unstable(self) -> bool:
        return not self.test.once and self.variation > UNSTABLE


def quotient(metric: Metric, ours: float, windows: float) -> Optional[float]:
    """How many times better LUCIUS is, whether more or less is better."""
    ours, windows = max(ours, metric.floor), max(windows, metric.floor)
    if ours <= 0 or windows <= 0:
        return None
    return ours / windows if metric.better == MORE else windows / ours


def verdict(value: float, varies: float, once: bool) -> str:
    limit = TIE_ONCE if once else max(TIE, varies)
    # The rounding keeps a difference of exactly the limit out of the tie.
    if round(abs(value - 1), 9) < limit:
        return DRAWS
    return WINS if value > 1 else LOSES


def compare_test(test: Test, records: Dict[str, List[Dict[str, Any]]]) -> Result:
    result = Result(test, [])
    comparable = {}
    for system, lines in records.items():
        mine = [line for line in lines if line["prueba"] == test.number]
        if not mine:
            result.reasons.append(f"faltan los resultados de {NAMES[system]}")
        for line in mine:
            text = line.get("motivo") or ""
            if text:
                text = f"{NAMES[system]}: {text}"
                kept = result.notes if line.get("comparable", True) else result.reasons
                if text not in kept:
                    kept.append(text)
            if not line.get("comparable", True):
                comparable[line["metrica"]] = False
        if system == OURS:
            levels = {line.get("nivel", FULL) for line in mine}
            result.level = next((level for level in (MISSING, PARTIAL) if level in levels), FULL if mine else MISSING)

    for metric in test.metrics:
        sides = {}
        for system, lines in records.items():
            values = [line["valor"] for line in lines if line["prueba"] == test.number and line["metrica"] == metric.name
                      and not line.get("calentamiento") and line.get("valor") is not None]
            if values:
                sides[system] = Side(values)
        if not sides:
            continue
        row = Row(metric, sides)
        if len(sides) == 2 and comparable.get(metric.name, True):
            row.quotient = quotient(metric, sides[OURS].median, sides[WINDOWS].median)
        result.rows.append(row)

    counted = [row for row in result.rows if row.metric.main and row.quotient is not None]
    if not counted:
        return result
    result.quotient = geometric_mean(row.quotient for row in counted)
    names = {row.metric.name for row in counted}
    for system, lines in records.items():
        repetitions: Dict[int, Dict[str, float]] = {}
        for line in lines:
            if line["prueba"] == test.number and line["metrica"] in names and not line.get("calentamiento"):
                repetitions.setdefault(line["repeticion"], {})[line["metrica"]] = line["valor"]
        result.variation = max(result.variation, variation(marks(test, list(repetitions.values()))))
    result.verdict = verdict(result.quotient, result.variation, test.once)
    return result


@dataclass
class Comparison:
    name: str
    results: List[Result]
    conditions: Dict[str, Dict[str, Any]]
    state: Dict[str, Any]
    interpretation: Dict[str, Any]

    @property
    def rehearsal(self) -> bool:
        """The numbers of a rehearsal are not worth anything: only that everything runs."""
        return self.state.get("perfil") == "ensayo"

    def of(self, wanted: str) -> List[Result]:
        """The tests with that verdict, from the biggest difference to the smallest."""
        found = [result for result in self.results if result.verdict == wanted]
        return sorted(found, key=lambda result: -abs((result.quotient or 1) - 1)) if wanted != APART else found

    @property
    def counted(self) -> List[Result]:
        return [result for result in self.results if result.quotient is not None]

    @property
    def overall(self) -> Optional[float]:
        return geometric_mean(result.quotient for result in self.counted) - 1 if self.counted else None

    def worst(self, count: int = 5) -> List[Tuple[float, Result, Row]]:
        """The measures where LUCIUS loses most: where to look first."""
        losing = [(row.quotient, result, row) for result in self.counted for row in result.rows
                  if row.quotient is not None and verdict(row.quotient, max(side.variation for side in row.sides.values()),
                                                          result.test.once) == LOSES]
        return sorted(losing, key=lambda item: item[0])[:count]


def compare(folder: Path) -> Comparison:
    records = {system: list(read_records(folder / f"{system}.jsonl")) for system in (WINDOWS, OURS)}
    return Comparison(
        name=folder.name,
        results=[compare_test(test, records) for test in TESTS],
        conditions={system: read_json(folder / f"condiciones-{system}.json", {}) for system in (WINDOWS, OURS)},
        state=read_json(folder / STATE, {}) or {},
        interpretation=read_json(folder / "interpretacion.json", {}) or {})


HISTORY = ("corrida", "version", "prueba", "medida", "unidad", "windows", "so", "diferencia")


def write_history(path: Path, comparison: Comparison) -> None:
    """One line for each measure of each run, so the progress of LUCIUS can be seen."""
    old: List[Dict[str, str]] = []
    if path.exists():
        with open(path, encoding="utf-8", newline="") as file:
            old = [line for line in csv.DictReader(file) if line["corrida"] != comparison.name]
    version = str(comparison.conditions[OURS].get("version", ""))
    new = []

    def add(test: object, measure: str, unit: str, windows: Optional[float], ours: Optional[float], value: Optional[float]) -> None:
        texts = ("" if number is None else f"{number:.6g}" for number in (windows, ours, value))
        new.append(dict(zip(HISTORY, (comparison.name, version, test, measure, unit, *texts))))

    for result in comparison.results:
        for row in result.rows:
            medians = [row.sides[system].median if system in row.sides else None for system in (WINDOWS, OURS)]
            add(result.test.number, row.metric.name, row.metric.unit, *medians, None if row.quotient is None else row.quotient - 1)
        add(result.test.number, "conjunto", "", None, None, result.difference)
    add("todas", "conjunto", "", None, None, comparison.overall)
    text = io.StringIO()
    writer = csv.DictWriter(text, HISTORY, lineterminator="\n")
    writer.writeheader()
    writer.writerows([*old, *new])
    write_safely(path, text.getvalue())
