# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the whole thing is: each system reads it when it starts, and leaves it ready for the other one.

    ensayo      LUCIUS has to start once, write a file and come back
    so          LUCIUS has to run its tests
    windows     Windows has to run its own
    informe     the results of both are there
    terminado   nothing is left
    parado      something went wrong, and a person has to look at it
"""
from __future__ import annotations

import datetime
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from .catalogue import BY_NUMBER, ORDER
from .store import Run, read_json, write_json

REHEARSAL, OURS, WINDOWS, REPORT, DONE, STOPPED = "ensayo", "so", "windows", "informe", "terminado", "parado"
ACTIVE = (REHEARSAL, OURS, WINDOWS, REPORT)
STARTED = "arranque-de-lucius.json"  # what LUCIUS writes as soon as it is up
GOOD_START = "ensayo-de-arranque.json"  # and what stays for the next runs: here, it starts


class Journey:
    def __init__(self, root: Path) -> None:
        self.results = Path(root) / "resultados"
        self.path = self.results / "recorrido.json"
        self.data: Dict[str, Any] = read_json(self.path, {}) or {}

    # -------------------------------------------------------------------- state
    @property
    def phase(self) -> str:
        return self.data.get("fase", DONE)

    @property
    def active(self) -> bool:
        return self.phase in ACTIVE

    @property
    def folder(self) -> Path:
        return self.results / self.data["corrida"]

    @property
    def profile(self) -> str:
        return self.data.get("perfil", "completo")

    @property
    def only_ours(self) -> bool:
        return bool(self.data.get("solo_so"))

    @property
    def restarts(self) -> int:
        """How many times the computer has been sent to LUCIUS in this phase."""
        return int(self.data.get("reinicios", 0))

    def update(self, **changes: Any) -> None:
        self.data.update(changes)
        write_json(self.path, self.data)

    # ------------------------------------------------------------------- a run
    def begin(self, only_ours: bool = False, profile: str = "completo", today: Optional[datetime.date] = None) -> None:
        day = (today or datetime.date.today()).isoformat()
        name, number = day, 1
        while (self.results / name).exists():
            number += 1
            name = f"{day}-{number}"
        (self.results / name).mkdir(parents=True)
        self.data = {}
        known = (self.results / GOOD_START).exists()
        self.update(corrida=name, fase=OURS if known else REHEARSAL, perfil=profile, solo_so=only_ours, reinicios=0, aviso="")

    def stop(self, reason: str) -> None:
        self.update(fase=STOPPED, aviso=reason)

    # ---------------------------------------------------- after LUCIUS has run
    @property
    def started(self) -> Optional[Dict[str, Any]]:
        """What LUCIUS wrote when it was up, if it got there in this phase."""
        return read_json(self.folder / STARTED)

    def write_start(self, **facts: Any) -> None:
        """LUCIUS calls it as soon as it is up."""
        write_json(self.folder / STARTED, facts)

    def approve_start(self) -> None:
        """LUCIUS starts in this computer and comes back: the next runs do not try it again."""
        # Moved, not copied: in the next phase LUCIUS has to write its own.
        os.replace(self.folder / STARTED, self.results / GOOD_START)
        self.update(fase=OURS, reinicios=0)

    def close_ours(self) -> List[int]:
        """The tests that LUCIUS did not finish get the reason in place of a result. Returns which."""
        run = Run(self.folder, "so")
        if run.state().get("terminado_so"):
            return []
        hung = run.interrupted()
        last = run.last_words() or "no llegó a escribir nada"
        missing = [number for number in ORDER if number not in run.done]
        for number in missing:
            if hung is None or number == hung:
                reason = f"colgado; lo último: {last}"
            else:
                reason = f"no llegó a correr: LUCIUS se quedó colgado en la prueba {hung}"
            run.add_missing(BY_NUMBER[number], reason)
        run.update_state(en_curso=None, colgadas=missing, terminado_so=True)
        return missing

    def last_windows(self) -> Optional[Path]:
        """The newest run where Windows finished, whose numbers serve for one of only LUCIUS."""
        current = self.data["corrida"] if self.active else None  # it has no Windows yet
        for results in sorted(self.results.glob("*/windows.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True):
            state = Run(results.parent, "windows").state()
            if results.parent.name != current and state.get("terminado_windows") and state.get("perfil") == self.profile:
                return results.parent
        return None

    def borrow_windows(self) -> bool:
        source = self.last_windows()
        if source is None:
            return False
        for name in ("windows.jsonl", "condiciones-windows.json"):
            if (source / name).exists():
                shutil.copyfile(source / name, self.folder / name)
        Run(self.folder, "so").update_state(windows_de=source.name)
        return True
