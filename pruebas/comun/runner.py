# SPDX-License-Identifier: GPL-3.0-or-later
"""The order of the tests, their repetitions, and what is done when one goes wrong."""
from __future__ import annotations

import time
import traceback
from typing import Any, Callable, Dict, Iterable, List

from .catalogue import BY_NUMBER, FULL, ORDER, PARTIAL, Test
from .measure import MEASURES, Bench, Reading
from .programs import Failed, Unavailable
from .stats import marks, variation


STARTING = (2, 3)  # they have their own moment, right after the start of the system


def run_all(bench: Bench, numbers: Iterable[int] = ORDER, after_start: Callable[[], None] = lambda: None) -> None:
    """Goes through the tests that are left. Each one ends with results or with the reason why not."""
    run, profile = bench.run, bench.profile
    chosen = [number for number in bench.machine.order if number in set(numbers)]
    hung = run.interrupted()
    if hung is not None:
        # The computer started again in the middle of a test: that one is not tried again.
        last = run.last_words()
        run.add_missing(BY_NUMBER[hung], f"colgado; lo último: {last}")
        run.finish_test(BY_NUMBER[hung])
        run.say(f"La prueba {hung} se quedó colgada la vez anterior: se deja apuntada y se sigue.")
    left = [number for number in chosen if number not in run.done]
    settled = False
    for number in left:
        test = BY_NUMBER[number]
        if number not in STARTING:
            if settled:
                bench.rest(profile["pausa_s"])
            else:
                settled = True
                after_start()
                if not bench.wait_for_quiet():
                    run.say("El procesador no ha llegado a estar tranquilo: se sigue, y queda apuntado.")
                    run.update_state(**{f"inquieto_{run.system}": True})
        run.start_test(test)
        run.say(f"Prueba {number} · {test.label} ({chosen.index(number) + 1} de {len(chosen)})")
        run_test(bench, test)
        bench.pulse.beat()
        run.finish_test(test)


def run_test(bench: Bench, test: Test) -> None:
    run, profile = bench.run, bench.profile
    suffix = "_minecraft" if test.key == "minecraft" else ""
    wanted = 1 if test.once else profile["repeticiones" + suffix]
    most = 1 if test.once else profile["repeticiones_maximas" + suffix]
    warm_up = profile["calentamiento"] and not test.once
    mains = [metric for metric in test.metrics if metric.main]
    valid: List[Dict[str, float]] = []
    failures: List[str] = []
    while len(valid) < most:
        run.say(f"  {'calentamiento' if warm_up else f'repetición {len(valid) + 1}'}")
        start = time.monotonic()
        try:
            found = MEASURES[test.key](bench)
        except Unavailable as error:
            run.say(f"  no se puede hacer: {error}")
            run.add_missing(test, str(error))
            return
        except Exception as error:  # noqa: BLE001: whatever goes wrong in one, the others go on
            reason = str(error)
            if not isinstance(error, Failed):
                reason = f"error del corredor: {type(error).__name__}: {error}"
                run.note(traceback.format_exc())
            failures.append(reason)
            run.say(f"  falló: {reason}")
            if len(failures) == 2:
                break
            continue
        readings = {name: value if isinstance(value, Reading) else Reading(value) for name, value in found.items()}
        missing = [metric.label for metric in mains if metric.name not in readings]
        for metric in test.metrics:
            if metric.name in readings:
                reading = readings[metric.name]
                run.add(test, metric, reading.value, repetition=len(valid) + 1, warm_up=warm_up,
                        level=PARTIAL if missing else FULL, comparable=reading.comparable, reason=reading.reason)
        run.say(f"  {time.monotonic() - start:.0f} s: " + summary(test, readings))
        if warm_up:
            warm_up = False
            continue
        valid.append({name: reading.value for name, reading in readings.items()})
        if len(valid) >= wanted and steady(test, valid, profile["variacion_maxima"]):
            break
    if not valid:
        run.add_missing(test, "falló dos veces: " + "; ".join(failures))


def steady(test: Test, valid: List[Dict[str, float]], most: float) -> bool:
    return variation(marks(test, valid)) <= most


def summary(test: Test, readings: Dict[str, Any]) -> str:
    return ", ".join(f"{metric.label}: {readings[metric.name].value:.4g} {metric.unit}"
                     for metric in test.metrics if metric.main and metric.name in readings)
