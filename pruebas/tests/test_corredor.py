# SPDX-License-Identifier: GPL-3.0-or-later
"""The runner: repetitions, failures, cuts and what each program says."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comun import programs, runner  # noqa: E402
from comun.catalogue import BY_NUMBER, ORDER, TESTS  # noqa: E402
from comun.measure import MEASURES, Bench, Machine, Reading, ffmpeg_seconds, fio_job, seven_zip_mips  # noqa: E402
from comun.programs import Failed, Pulse, Unavailable  # noqa: E402
from comun.store import Run, read_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROFILE = {**read_json(ROOT / "config.json")["completo"], "pausa_s": 0}


class FakeBench(Bench):
    """Gives the results that each test asks for, in the order in which they are asked."""

    def __init__(self, folder: Path, answers: Dict[str, List[Any]]) -> None:
        super().__init__(Run(folder, "so"), Machine(), ROOT, folder, PROFILE, Pulse(None))
        self.answers = answers
        self.asked: List[str] = []

    def wait_for_quiet(self) -> bool:
        self.asked.append("tranquilo")
        return True

    def answer(self, key: str) -> Dict[str, Any]:
        self.asked.append(key)
        answers = self.answers[key]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


class RunnerTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        kept = dict(MEASURES)
        self.addCleanup(MEASURES.update, kept)
        MEASURES.update({key: (lambda bench, key=key: bench.answer(key)) for key in kept})

    def go(self, numbers, answers, **options) -> FakeBench:
        bench = FakeBench(self.folder, answers)
        with contextlib.redirect_stdout(io.StringIO()):
            runner.run_all(bench, numbers, **options)
        return bench

    def lines(self, metric: str) -> List[Dict[str, Any]]:
        return [line for line in Run(self.folder, "so").records() if line["metrica"] == metric]

    def test_a_warm_up_and_five_repetitions(self) -> None:
        bench = self.go([9], {"video": [{"video_leer": 60.0, "video_crear": 15.0}]})
        self.assertEqual(bench.asked.count("video"), 6)
        lines = self.lines("video_leer")
        self.assertEqual([line["calentamiento"] for line in lines], [True] + [False] * 5)
        self.assertEqual([line["repeticion"] for line in lines[1:]], [1, 2, 3, 4, 5])
        self.assertEqual({key: lines[1][key] for key in ("sistema", "prueba", "valor", "unidad", "mejor", "nivel", "comparable", "motivo")},
                         {"sistema": "so", "prueba": 9, "valor": 60.0, "unidad": "fps", "mejor": "mayor", "nivel": "completo", "comparable": True, "motivo": ""})

    def test_up_to_ten_repetitions_if_they_differ(self) -> None:
        answers = [{"video_leer": value, "video_crear": 15.0} for value in (60, 60, 90, 50, 80, 60, 90, 50, 80, 60, 90, 50)]
        self.assertEqual(self.go([9], {"video": answers}).asked.count("video"), 11)

    def test_two_of_ten_measures_that_vary_do_not_repeat_the_whole_test(self) -> None:
        names = [metric.name for metric in BY_NUMBER[5].metrics if metric.main]
        steady = {name: 100.0 for name in names}
        answers = [{**steady, names[0]: 100.0 + 5 * (turn % 3)} for turn in range(20)]
        self.assertEqual(self.go([5], {"disco": answers}).asked.count("disco"), 6)

    def test_the_start_and_the_idle_are_measured_once_and_before_anything_else(self) -> None:
        order = []
        answers = {"arranque": [{"arranque": Reading(30.0, False, "sin registro")}], "reposo": [{"ram_usada": 1500.0, "cpu_reposo": 1.0}],
                   "nucleo": [{"llamada": 0.1}]}
        bench = self.go([7, 3, 2], answers, after_start=lambda: order.append(True))
        self.assertEqual(bench.asked[:3], ["arranque", "reposo", "tranquilo"])
        self.assertEqual(len(order), 1)
        self.assertEqual([(line["comparable"], line["motivo"]) for line in self.lines("arranque")], [(False, "sin registro")])

    def test_what_the_system_cannot_do_leaves_its_reason(self) -> None:
        self.go([9, 7], {"video": [Unavailable("falta el clip")], "nucleo": [{"llamada": 0.1}]})
        self.assertEqual([(line["valor"], line["nivel"], line["motivo"]) for line in self.lines("video_leer")], [(None, "no_corre", "falta el clip")])
        self.assertEqual(len(self.lines("llamada")), 6)

    def test_a_failure_is_tried_again_and_two_end_the_test(self) -> None:
        good = {"video_leer": 60.0, "video_crear": 15.0}
        self.assertEqual(self.go([9], {"video": [good, Failed("una vez"), good]}).asked.count("video"), 7)
        self.assertEqual(len(self.lines("video_leer")), 6)

    def test_two_failures_keep_what_was_measured(self) -> None:
        good = {"video_leer": 60.0, "video_crear": 15.0}
        self.go([9], {"video": [good, good, Failed("una"), Failed("dos")]})
        self.assertEqual([line["valor"] for line in self.lines("video_leer")], [60.0, 60.0])

    def test_a_test_that_always_fails_says_why(self) -> None:
        self.go([9], {"video": [Failed("no terminó en 900 s")]})
        self.assertEqual(self.lines("video_leer")[0]["motivo"], "falló dos veces: no terminó en 900 s; no terminó en 900 s")

    def test_a_fault_of_the_runner_does_not_stop_the_others(self) -> None:
        good = {name: 1.0 for name in ("llamada", "cambio_contexto", "crear_hilo", "crear_proceso", "fallo_pagina", "tuberia", "tcp_local")}
        self.go([1, 7], {"minecraft": [KeyError("gpu")], "nucleo": [good]})
        self.assertIn("error del corredor: KeyError: 'gpu'", self.lines("fps_promedio")[0]["motivo"])
        self.assertEqual(len(self.lines("llamada")), 6)
        self.assertIn("Traceback", (self.folder / "so-errores.log").read_text(encoding="utf-8"))

    def test_it_goes_on_where_it_was(self) -> None:
        run = Run(self.folder, "so")
        with contextlib.redirect_stdout(io.StringIO()):
            run.finish_test(BY_NUMBER[7])
            run.start_test(BY_NUMBER[8])
            run.say("  repetición 3")
        bench = self.go([7, 8, 9], {"nucleo": [{}], "graficos": [{}], "video": [{"video_leer": 60.0, "video_crear": 15.0}]})
        self.assertNotIn("nucleo", bench.asked)
        self.assertNotIn("graficos", bench.asked)
        self.assertIn("video", bench.asked)
        self.assertIn("colgado; lo último: ", self.lines("graficos_fps")[0]["motivo"])
        self.assertIn("repetición 3", self.lines("graficos_fps")[0]["motivo"])
        self.assertEqual(run.done, [7, 8, 9])
        self.assertIsNone(run.interrupted())

    def test_the_other_system_does_not_take_its_place(self) -> None:
        Run(self.folder, "so").start_test(BY_NUMBER[8])
        self.assertIsNone(Run(self.folder, "windows").interrupted())
        self.assertEqual(Run(self.folder, "windows").done, [])


class ProgramsTest(unittest.TestCase):
    def python(self, code: str, limit: float = 20, **options) -> str:
        return programs.run([sys.executable, "-c", code], limit, **options)

    def test_the_values(self) -> None:
        output = self.python("print('# mide'); print('llamada 0.063'); print('gpu Una gráfica larga'); print('fps 60')")
        self.assertEqual(programs.values(output), {"llamada": 0.063, "fps": 60.0})

    def test_the_facts_come_without_what_the_driver_says(self) -> None:
        output = "MESA: error: vdrm_device_connect failed\nradv/amdgpu: failed to initialize device.\n# nota\npantalla 1920x1080\ngpu Una Tarjeta (2)\n"
        self.assertEqual(programs.facts(output), {"pantalla": "1920x1080", "gpu": "Una Tarjeta (2)"})

    def test_the_lines_arrive_while_it_runs(self) -> None:
        seen: List[float] = []
        self.python("import time\nfor _ in range(3): print('x', flush=True); time.sleep(0.3)", on_line=lambda line: seen.append(time.monotonic()))
        self.assertGreater(seen[-1] - seen[0], 0.4)

    def test_a_program_that_does_not_end_is_stopped(self) -> None:
        with self.assertRaisesRegex(Failed, "no terminó en 1 s"):
            self.python("import time; time.sleep(30)", limit=1)

    def test_a_program_is_stopped_if_there_is_trouble(self) -> None:
        with self.assertRaisesRegex(Failed, "parado a los 96 °C"):
            self.python("import time; time.sleep(30)", trouble=lambda: "parado a los 96 °C")

    def test_what_a_system_lacks_is_not_a_failure(self) -> None:
        with self.assertRaisesRegex(Unavailable, "there is no clock"):
            self.python("import sys; print('ERROR: there is no clock', file=sys.stderr); sys.exit(3)")
        with self.assertRaisesRegex(Failed, "broken"):
            self.python("import sys; print('broken', file=sys.stderr); sys.exit(1)")
        with self.assertRaises(Unavailable):
            programs.run(["/no/hay/tal-programa"], 5)

    def test_the_reason_of_a_java_program_is_not_where_it_was(self) -> None:
        trace = ('Exception in thread "main" java.lang.IllegalStateException: no hay ventana', "\tat juego.Main.main(Main.java:23)",
                 "Caused by: java.io.IOException: sin pantalla", "\tat juego.Window.open(Window.java:7)", "\t... 12 more", "")
        with self.assertRaisesRegex(Failed, ": Caused by: java.io.IOException: sin pantalla$"):
            self.python(f"import sys; print({chr(10).join(trace)!r}); sys.exit(1)")


class ReadingsTest(unittest.TestCase):
    def test_seven_zip(self) -> None:
        self.assertEqual(seven_zip_mips("Avr:   4057  99  3967  3948  |  50815  100  4349  4339\nTot:             100   4158   4143\n"), 4143)
        with self.assertRaises(Failed):
            seven_zip_mips("nada")

    def test_fio_with_a_warning_before_the_json(self) -> None:
        self.assertEqual(fio_job('fio: warning\n{"jobs": [{"read": {"iops": 5}}]}\n')["read"]["iops"], 5)
        with self.assertRaises(Failed):
            fio_job("no es json")

    def test_ffmpeg(self) -> None:
        self.assertEqual(ffmpeg_seconds("frame=300\nbench: utime=2.1s stime=0.1s rtime=1.250s\n"), 1.25)
        with self.assertRaises(Failed):
            ffmpeg_seconds("Error")


class ConfigurationTest(unittest.TestCase):
    def test_the_ten_tests(self) -> None:
        self.assertEqual([test.number for test in TESTS], list(range(1, 11)))
        self.assertEqual(sorted(ORDER), list(range(1, 11)))
        self.assertEqual(set(MEASURES), {test.key for test in TESTS})
        for test in TESTS:
            self.assertTrue(any(metric.main for metric in test.metrics), test.key)

    def test_both_profiles_have_the_same_settings(self) -> None:
        profiles = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        full, rehearsal = profiles["completo"], profiles["ensayo"]
        self.assertEqual(set(full), set(rehearsal))
        for key, value in full.items():
            if isinstance(value, dict):
                self.assertEqual(set(value), set(rehearsal[key]), key)


if __name__ == "__main__":
    unittest.main()
