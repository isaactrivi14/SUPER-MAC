# SPDX-License-Identifier: GPL-3.0-or-later
"""The comparison, with invented data, before it is used with the real ones."""
from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comun import report  # noqa: E402
from comun.catalogue import BY_NUMBER, LESS, MORE, Metric  # noqa: E402
from comun.compare import APART, DRAWS, LOSES, WINS, compare, quotient, verdict, write_history  # noqa: E402
from comun.stats import variation  # noqa: E402
from comun.store import Run  # noqa: E402

METRICS = {(test.number, metric.name): metric for test in BY_NUMBER.values() for metric in test.metrics}


class ComparisonTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / "2027-01-05"

    def measure(self, system: str, test: int, metric: str, *values: float, **options) -> None:
        run = Run(self.folder, system)
        for repetition, value in enumerate(values, 1):
            run.add(BY_NUMBER[test], METRICS[test, metric], value, repetition=repetition, **options)

    def result(self, test: int):
        return next(result for result in compare(self.folder).results if result.test.number == test)

    # ------------------------------------------------ the examples of the brief
    def test_more_is_better(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100)
        self.measure("so", 1, "fps_promedio", 120)
        self.assertAlmostEqual(self.result(1).difference, 0.20)
        self.assertEqual(self.result(1).verdict, WINS)
        self.assertEqual(report.percent(self.result(1).difference), "+20\u202f%")

    def test_less_is_better(self) -> None:
        self.measure("windows", 2, "arranque", 10)
        self.measure("so", 2, "arranque", 8)
        self.assertAlmostEqual(self.result(2).difference, 0.25)
        self.assertEqual(self.result(2).verdict, WINS)

    def test_less_is_better_and_lucius_loses(self) -> None:
        self.measure("windows", 2, "arranque", 10)
        self.measure("so", 2, "arranque", 12.5)
        self.assertAlmostEqual(self.result(2).difference, -0.20)
        self.assertEqual(self.result(2).verdict, LOSES)
        self.assertEqual(report.percent(self.result(2).difference), "\u221220\u202f%")

    def test_a_small_difference_is_a_draw(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100)
        self.measure("so", 1, "fps_promedio", 102)
        self.assertEqual(self.result(1).verdict, DRAWS)

    # ------------------------------------------------------------ the rules
    def test_a_difference_smaller_than_the_variation_is_a_draw(self) -> None:
        self.measure("windows", 1, "fps_promedio", 90, 95, 100, 105, 110)
        self.measure("so", 1, "fps_promedio", 106, 106, 106, 106, 106)
        self.assertAlmostEqual(self.result(1).variation, 0.10)
        self.assertEqual(self.result(1).verdict, DRAWS)
        self.assertTrue(self.result(1).unstable)

    def test_what_is_measured_once_needs_a_tenth(self) -> None:
        self.assertEqual(verdict(1.09, 0, once=True), DRAWS)
        self.assertEqual(verdict(1.10, 0, once=True), WINS)
        self.assertEqual(verdict(1.03, 0, once=False), WINS)
        self.assertEqual(verdict(0.97, 0, once=False), LOSES)

    def test_the_warm_up_does_not_count(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100)
        self.measure("so", 1, "fps_promedio", 5, warm_up=True)
        self.measure("so", 1, "fps_promedio", 120)
        self.assertAlmostEqual(self.result(1).difference, 0.20)

    def test_the_median_forgets_an_odd_repetition(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100, 100, 100, 100, 20)
        self.measure("so", 1, "fps_promedio", 100, 100, 100, 100, 100)
        self.assertAlmostEqual(self.result(1).difference, 0)
        self.assertEqual(variation([100, 100, 100, 100, 20]), 0)

    def test_a_test_with_several_measures_counts_once(self) -> None:
        for metric, windows, ours in (("fps_promedio", 100, 200), ("fps_1_bajo", 50, 25)):
            self.measure("windows", 1, metric, windows)
            self.measure("so", 1, metric, ours)
        self.measure("windows", 2, "arranque", 10)
        self.measure("so", 2, "arranque", 2.5)
        comparison = compare(self.folder)
        self.assertAlmostEqual(self.result(1).quotient, 1)          # twice better and half as good
        self.assertAlmostEqual(comparison.overall, 1)               # the mean of 1 and 4 is 2: +100 %
        self.assertEqual(len(comparison.counted), 2)

    def test_secondary_measures_are_only_shown(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100)
        self.measure("so", 1, "fps_promedio", 100)
        self.measure("windows", 1, "tirones", 1)
        self.measure("so", 1, "tirones", 50)
        self.assertAlmostEqual(self.result(1).quotient, 1)

    def test_two_noises_are_the_same(self) -> None:
        metric = METRICS[3, "cpu_reposo"]
        self.assertEqual(quotient(metric, 0.0, 0.4), 1)
        self.assertEqual(quotient(metric, 0.1, 2.0), 4)
        self.assertIsNone(quotient(Metric("x", "x", "x", MORE), 0, 5))
        self.assertEqual(quotient(Metric("x", "x", "x", LESS), 2, 5), 2.5)

    # ------------------------------------------------- what cannot be compared
    def test_what_did_not_run_goes_apart_with_its_reason(self) -> None:
        self.measure("windows", 9, "video_leer", 60)
        Run(self.folder, "so").add_missing(BY_NUMBER[9], "colgado; lo último: repetición 2")
        result = self.result(9)
        self.assertEqual((result.verdict, result.level), (APART, "no_corre"))
        self.assertEqual(result.reasons, ["LUCIUS: colgado; lo último: repetición 2"])
        self.assertIn("faltan los resultados de Windows", self.result(8).reasons)

    def test_a_measure_that_is_not_comparable_does_not_count(self) -> None:
        self.measure("windows", 2, "arranque", 10, comparable=False, reason="sin el registro de Windows")
        self.measure("so", 2, "arranque", 5)
        self.assertEqual(self.result(2).verdict, APART)
        self.assertEqual(self.result(2).reasons, ["Windows: sin el registro de Windows"])

    def test_a_cut_line_does_not_break_the_report(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100)
        self.measure("so", 1, "fps_promedio", 120)
        with open(self.folder / "so.jsonl", "a", encoding="utf-8") as file:
            file.write('{"sistema": "so", "prueba": 1, "metr')
        self.assertAlmostEqual(self.result(1).difference, 0.20)

    # ------------------------------------------------------------- the report
    def fill(self) -> None:
        self.measure("windows", 1, "fps_promedio", 100, 101, 99)
        self.measure("so", 1, "fps_promedio", 120, 121, 119)
        self.measure("windows", 2, "arranque", 10)
        self.measure("so", 2, "arranque", 12.5)
        self.measure("windows", 7, "crear_proceso", 900, 910, 905, 903, 899)
        self.measure("so", 7, "crear_proceso", 300, 301, 299, 300, 302)

    def test_the_report_says_where_it_wins_and_where_it_loses(self) -> None:
        self.fill()
        first, second, third = report.sentences(compare(self.folder))
        self.assertIn("gana en 2 de las 3 pruebas", first)
        self.assertIn("«Núcleo» (+201\u202f%) y «Minecraft» (+20\u202f%)", first)
        self.assertIn("Pierde en 1: «Arranque» (\u221220\u202f%)", second)
        self.assertIn("Entran 3 de las 10 pruebas", third)

    def test_nobody_wins_in_a_rehearsal(self) -> None:
        self.fill()
        Run(self.folder, "so").update_state(perfil="ensayo")
        comparison = compare(self.folder)
        self.assertIn("sus números no dicen cuál es más rápido", " ".join(report.sentences(comparison)))
        for text in (report.page(comparison), report.short(comparison)):
            self.assertIn("LUCIUS frente a Windows", text)
            self.assertIn("(ensayo)", text)
            self.assertNotIn("gana en", text)
            self.assertNotIn("Pierde en", text)

    def test_the_pages_have_everything_and_need_no_internet(self) -> None:
        self.fill()
        (self.folder / "interpretacion.json").write_text(json.dumps({"texto": ["Un <párrafo>."], "mejoras": [
            {"mejora": "Arrancar antes.", "medicion": "12,5 s frente a 10.", "comprobacion": "systemd-analyze."}]}), encoding="utf-8")
        comparison = compare(self.folder)
        page, text = report.page(comparison), report.short(comparison)
        self.assertIn("Un &lt;párrafo&gt;.", page)
        self.assertIn("Arrancar antes.", text)
        for word in ("http://", "https://", "src="):
            self.assertNotIn(word, page.replace("http://www.w3.org/2000/svg", ""))
        self.assertEqual(text.count("\n| Arranque |"), 1)
        ElementTree.fromstring(report.picture(comparison))

    def test_the_reports_work_with_nothing_measured(self) -> None:
        self.folder.mkdir()
        comparison = compare(self.folder)
        self.assertIn("Todavía no hay", report.short(comparison))
        ElementTree.fromstring(report.picture(comparison))
        self.assertIn("faltan los resultados", report.page(comparison))

    def test_the_history_keeps_one_entry_for_each_run(self) -> None:
        self.fill()
        path = self.folder.parent / "historial.csv"
        path.write_text("corrida,version,prueba,medida,unidad,windows,so,diferencia\n2026-12-30,1,1,fps_promedio,fps,100,90,-0.1\n", encoding="utf-8")
        write_history(path, compare(self.folder))
        write_history(path, compare(self.folder))
        lines = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
        self.assertEqual(sum(line["corrida"] == "2026-12-30" for line in lines), 1)
        mine = [line for line in lines if line["corrida"] == "2027-01-05" and line["medida"] == "fps_promedio"]
        self.assertEqual([(line["windows"], line["so"], line["diferencia"]) for line in mine], [("100", "120", "0.2")])

    def test_numbers_are_written_in_spanish(self) -> None:
        for value, text in ((4158, "4\u202f158"), (0.0634, "0,0634"), (87.44, "87,4"), (0, "0"), (12, "12"), (1.5, "1,5"), (0.00004, "0")):
            self.assertEqual(report.number(value), text)
        self.assertEqual(report.percent(0.004), "+0,4\u202f%")
        self.assertEqual(report.percent(0.0), "0\u202f%")


if __name__ == "__main__":
    unittest.main()
