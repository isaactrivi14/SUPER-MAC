#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the performance tests in the system where it is started, and writes the results on the USB.

    correr.py --carpeta resultados/2027-01-05 --propio CARPETA [--perfil completo] [--pruebas 4,5]

It goes on where it was if the folder already has results of this system. The person does not call
it: EMPEZAR.cmd does it in Windows, and the test mode in LUCIUS.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from comun import runner  # noqa: E402
from comun.catalogue import BY_NUMBER, ORDER  # noqa: E402
from comun.measure import Bench, Machine  # noqa: E402
from comun.programs import Failed, Pulse, Unavailable, values  # noqa: E402
from comun.store import Run, read_json, write_json  # noqa: E402


def this_machine() -> Machine:
    if sys.platform == "win32":
        from comun.windows import Windows
        return Windows()
    from comun.linux import Linux
    return Linux()


def pulse() -> Pulse:
    if sys.platform == "win32":
        return Pulse(None)
    from comun.linux import watchdog
    return Pulse(watchdog())


def numbers(text: str) -> list:
    chosen = [int(word) for word in text.split(",")]
    unknown = [number for number in chosen if number not in BY_NUMBER]
    if unknown:
        raise argparse.ArgumentTypeError(f"no hay prueba {unknown[0]}")
    return chosen


def write_conditions(bench: Bench) -> None:
    """How this system was when it was measured: without it, the numbers cannot be explained."""
    run = bench.run
    path = run.folder / f"condiciones-{run.system}.json"
    if path.exists():
        return
    run.say("Condiciones del equipo")
    found = bench.machine.conditions()
    checks = [("ver", ["info"], 60), ("medir", ["frequency", bench.profile["frecuencia_s"]], 120)]
    if run.system == "so":  # the clock to prove is the one of LUCIUS, and Windows does not let a program see the other one
        checks.append(("medir", ["clock", bench.profile["reloj_s"]], 180))
    for program, arguments, limit in checks:
        try:
            output = bench.program(program, *arguments, limit=limit)
        except (Failed, Unavailable) as error:
            found[f"sin_{program}_{arguments[0]}"] = str(error)
            continue
        found.update(values(output) if program == "medir" else
                     dict(line.split(" ", 1) for line in output.splitlines() if " " in line and not line.startswith("#")))
    found["programas"] = read_json(ROOT / "programas" / "listo" / "programas.json", {})
    write_json(path, found)
    if run.system == "so":
        run.update_state(temperatura=bench.readable_temperature)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--carpeta", type=Path, required=True, help="donde van los resultados, en el USB")
    parser.add_argument("--propio", type=Path, required=True, help="una carpeta en el sistema de archivos de este sistema")
    parser.add_argument("--perfil", default="completo", choices=["completo", "ensayo"])
    parser.add_argument("--pruebas", type=numbers, default=list(ORDER), help="solo estas, por ejemplo 4,5")
    options = parser.parse_args()

    machine = this_machine()
    run = Run(options.carpeta, machine.system)
    profile = read_json(ROOT / "config.json")[options.perfil]
    options.propio.mkdir(parents=True, exist_ok=True)
    bench = Bench(run, machine, ROOT, options.propio, profile, pulse())
    run.update_state(perfil=options.perfil)
    run.say(f"Empieza {machine.system} con el perfil {options.perfil}")
    machine.prepare()
    try:
        # The start is measured before anything else disturbs it.
        runner.run_all(bench, options.pruebas, after_start=lambda: write_conditions(bench))
    finally:
        machine.restore()
    run.update_state(**{f"terminado_{machine.system}": True})
    run.say("Terminado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
