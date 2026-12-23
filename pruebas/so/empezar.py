# SPDX-License-Identifier: GPL-3.0-or-later
"""The LUCIUS side of the journey: the test mode of the USB starts it when the desktop is up.

It does what is LUCIUS's turn and asks the watchdog for a restart. The computer goes back to Windows
by itself, because the order of its starts never changes. If its firmware prefers a USB, LUCIUS
starts again with its part done: then it asks for Windows by name, only for the next start.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comun import linux as system  # noqa: E402
from comun.journey import OURS, REHEARSAL, REPORT, WINDOWS, Journey  # noqa: E402
from comun.store import Run, read_json  # noqa: E402

RESTART, TO_WINDOWS, STAY = "reiniciar", "windows", ""


def run_tests(journey: Journey) -> None:
    subprocess.run([sys.executable, str(ROOT / "correr.py"), "--carpeta", str(journey.folder), "--propio", str(Path.home() / "pruebas"),
                    "--perfil", journey.profile], check=False)
    # What the system carried, next to what it did. After the tests, so that it takes nothing from them.
    with open(journey.folder / "ficha-so.txt", "w", encoding="utf-8") as sheet:
        subprocess.run(["bash", str(ROOT / "so" / "ficha.sh")], stdout=sheet, stderr=subprocess.STDOUT, timeout=300, check=False)


def turn(journey: Journey) -> str:
    """Does what there is to do, and returns what to ask the watchdog for."""
    if journey.phase in (WINDOWS, REPORT):
        return TO_WINDOWS
    if journey.phase not in (REHEARSAL, OURS):
        return STAY
    run = Run(journey.folder, "so")
    if journey.started and (journey.phase == REHEARSAL or run.state().get("terminado_so")):
        return TO_WINDOWS
    # Before anything else: with a disk of the computer that can be written, nothing is run.
    problems = system.problems(read_json(ROOT / "usb.json", {}).get("disco", ""))
    journey.write_start(ok=not problems, motivo="; ".join(problems), **system.start_facts())
    for problem in problems:
        run.say(f"LUCIUS no corre las pruebas: {problem}")
    if journey.phase == OURS and not problems:
        system.notify("Pruebas de rendimiento", "Duran de dos a tres horas. No toques el equipo ni lo desconectes del cargador.")
        run_tests(journey)
    return RESTART


def main() -> int:
    order = turn(Journey(ROOT))
    if order == STAY:
        system.notify("LUCIUS", "No hay pruebas en marcha: puedes usarlo. Al reiniciar vuelves a Windows.")
    else:
        system.tell(order)
    return 0


if __name__ == "__main__":
    sys.exit(main())
