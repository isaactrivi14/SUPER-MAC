# SPDX-License-Identifier: GPL-3.0-or-later
"""The folder of a run on the USB: results, state and progress.

The computer may turn off at any moment, so each result gets to the disk before the next one starts,
and a file that changes is replaced in one go.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .catalogue import FULL, MISSING, Metric, Test

STATE = "estado.json"


def write_safely(path: Path, text: str) -> None:
    """Replaces a file: whoever reads it finds the old one or the new one, never half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".nuevo")
    with open(temporary, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def write_json(path: Path, value: Any) -> None:
    write_safely(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


class Run:
    """What one system writes in the folder of a run."""

    def __init__(self, folder: Path, system: str) -> None:
        self.folder = Path(folder)
        self.system = system
        self.folder.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ results
    @property
    def results(self) -> Path:
        return self.folder / f"{self.system}.jsonl"

    def _append(self, path: Path, line: str) -> None:
        with open(path, "a", encoding="utf-8", newline="\n") as file:
            file.write(line + "\n")
            file.flush()
            os.fsync(file.fileno())

    def add(self, test: Test, metric: Metric, value: Optional[float], repetition: int = 1, warm_up: bool = False,
            level: str = FULL, comparable: bool = True, reason: str = "") -> None:
        self._append(self.results, json.dumps({
            "sistema": self.system, "prueba": test.number, "metrica": metric.name, "valor": value, "unidad": metric.unit,
            "mejor": metric.better, "repeticion": repetition, "calentamiento": warm_up, "nivel": level,
            "comparable": comparable, "motivo": reason}, ensure_ascii=False))

    def add_missing(self, test: Test, reason: str) -> None:
        """A test that gave no result leaves the reason where the results would be."""
        for metric in test.metrics:
            if metric.main:
                self.add(test, metric, None, level=MISSING, comparable=False, reason=reason)

    def records(self) -> Iterator[Dict[str, Any]]:
        yield from read_records(self.results)

    # ----------------------------------------------------------------- progress
    @property
    def log(self) -> Path:
        return self.folder / f"{self.system}-avance.log"

    def say(self, text: str) -> None:
        """Progress for the person, and the last thing that is known if the system stops here."""
        print(text, flush=True)
        self._append(self.log, f"{time.strftime('%H:%M:%S')} {text}")

    def note(self, text: str) -> None:
        """What only helps to find a fault: it goes to a file of its own."""
        self._append(self.folder / f"{self.system}-errores.log", f"{time.strftime('%H:%M:%S')} {text}")

    def last_words(self, count: int = 3) -> str:
        try:
            lines = self.log.read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return ""
        return " / ".join(lines[-count:])

    # -------------------------------------------------------------------- state
    def state(self) -> Dict[str, Any]:
        return read_json(self.folder / STATE, {}) or {}

    def update_state(self, **changes: Any) -> Dict[str, Any]:
        state = self.state()
        state.update(changes)
        write_json(self.folder / STATE, state)
        return state

    @property
    def done(self) -> List[int]:
        """The tests that this system has already gone through, with result or with a reason."""
        return list(self.state().get("hechas", {}).get(self.system, []))

    def start_test(self, test: Test) -> None:
        self.update_state(**{"en_curso": {"sistema": self.system, "prueba": test.number}})

    def finish_test(self, test: Test) -> None:
        done = dict(self.state().get("hechas", {}))
        done[self.system] = [*done.get(self.system, []), test.number]
        self.update_state(hechas=done, en_curso=None)

    def interrupted(self) -> Optional[int]:
        """The test that was running when this system stopped, if there was one."""
        current = self.state().get("en_curso")
        return current["prueba"] if current and current.get("sistema") == self.system else None


def read_records(path: Path) -> Iterator[Dict[str, Any]]:
    """The results of a file. If the computer stopped while writing the last line, that one is left out."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and "metrica" in record:
            yield record
