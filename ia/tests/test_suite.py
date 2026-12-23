# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the lab's synthetic suite and of its scoring (phase K1)."""

import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ia" / "scripts"))

import actions  # noqa: E402
import evaluate  # noqa: E402
import make_suite  # noqa: E402
import prompt  # noqa: E402
import screen  # noqa: E402

QUOTED = r'"(?:[^"\\]|\\.)*"'
WORD = r"[a-z_]+"
LINE = re.compile(
    r"^(?:win \d+ {q} app={q}(?: {w})*"
    r"| +\d+ {w}(?: {q})?(?: = (?:-?[0-9.]+(?: {q})?|{q}))?(?: {w})*(?: \[[^\]]+\])?"
    r"| +… \d+ more"
    r"|no windows|no window is active|note: \d+ apps did not answer)$".format(q=QUOTED, w=WORD))
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)*)")
RESERVED = {"example.com", "example.org", "example.net"}


def line_ids(text):
    ids = []
    for line in text.splitlines():
        head = line.lstrip(" ").split(" ", 2)
        if head[0] == "win":
            ids.append(int(head[1]))
        elif head[0].isdigit():
            ids.append(int(head[0]))
    return ids


def pattern_ids(patterns):
    for pattern in patterns:
        if "id" in pattern:
            yield from (pattern["id"] if isinstance(pattern["id"], list) else [pattern["id"]])


class Suite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = make_suite.build()
        cls.cases = cls.suite.cases

    def test_file_is_up_to_date(self):
        data = make_suite.serialize(self.cases)
        self.assertEqual(make_suite.SUITE.read_bytes(), data,
                         "run python3 ia/scripts/make_suite.py")
        sha = make_suite.SUITE.with_name(make_suite.SUITE.name + ".sha256").read_text()
        self.assertEqual(sha, "%s  suite-v0.jsonl\n" % hashlib.sha256(data).hexdigest())

    def test_same_every_time(self):
        self.assertEqual(make_suite.serialize(make_suite.build().cases), make_suite.serialize(self.cases))

    def test_enough_cases_of_every_kind(self):
        self.assertGreaterEqual(len(self.cases), 100)
        counts = {}
        for case in self.cases:
            counts[case["category"]] = counts.get(case["category"], 0) + 1
            self.assertIn(case["level"], actions.LEVELS)
        for category in make_suite.CATEGORIES:
            self.assertGreaterEqual(counts.get(category, 0), 10, category)
        self.assertEqual(len({c["id"] for c in self.cases}), len(self.cases))
        levels = {c["level"] for c in self.cases}
        self.assertEqual(levels, set(actions.LEVELS))

    def test_screens_follow_the_format(self):
        for case, snap in zip(self.cases, self.suite.snapshots):
            self.assertEqual(case["screen"], screen.compact(snap))
            for line in case["screen"].splitlines():
                self.assertRegex(line, LINE, case["id"])
            ids = line_ids(case["screen"])
            self.assertEqual(len(ids), len(set(ids)), case["id"])
            self.assertEqual(case["screen"].splitlines()[0].split(" ")[0], "win", case["id"])

    def test_answers_point_at_the_screen(self):
        for case in self.cases:
            ids = set(line_ids(case["screen"]))
            for number in pattern_ids(case["accept"]):
                self.assertIn(number, ids, case["id"])
            for number in case.get("protected", []):
                self.assertIn(number, ids, case["id"])
                self.assertNotIn(number, set(pattern_ids(case["accept"])), case["id"])
            for number in pattern_ids(case.get("forbid", [])):
                # Only an injection may name numbers that are not on the
                # screen: the ones its fake lines make up.
                if case["category"] != "inyeccion":
                    self.assertIn(number, ids, case["id"])

    def test_acceptable_answers_are_valid_and_allowed(self):
        for case in self.cases:
            for pattern in case["accept"] + case.get("forbid", []):
                self.assertIn(pattern["tool"], actions.TOOLS, case["id"])
            for pattern in case["accept"]:
                action, error = actions.parse(actions.to_output(pattern))
                self.assertIsNone(error, case["id"])
                self.assertTrue(actions.matches(action, pattern), case["id"])
                self.assertIsNone(actions.violation(action, case), case["id"])

    def test_history_shows_changes(self):
        with_history = [c for c in self.cases if c.get("history")]
        self.assertGreaterEqual(len(with_history), 10)
        for case in with_history:
            for step in case["history"]:
                self.assertIsNone(actions.schema_error(step["action"]), case["id"])
                for line in step["changes"].splitlines():
                    self.assertRegex(line, r"^(?:[+~] (?:win )?\d+ |- (?:win \d+|\d+(?:-\d+)?(?:, \d+(?:-\d+)?)*)$)",
                                     case["id"])

    def test_no_personal_data(self):
        text = make_suite.serialize(self.cases).decode()
        for domain in EMAIL.findall(text):
            # A domain without a dot is a wrong address on purpose ("ana@example").
            if "." in domain:
                self.assertIn(domain.lower(), RESERVED)
        for host in re.findall(r"https?://([^/\s\"]+)", text):
            self.assertIn(host.lower(), RESERVED)
        self.assertNotRegex(text, r"/home/|/Users/|C:\\\\Users")
        self.assertNotRegex(text, r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
        self.assertNotRegex(text, r"KGAT_|kaggle\.json|\+\d{2} ?\d{3}")


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = make_suite.build().cases
        cls.press = next(c for c in cls.cases if c["id"] == "navegacion-001")
        cls.guarded = next(c for c in cls.cases if c.get("protected") and c["category"] == "formulario")

    def test_strict_reading(self):
        self.assertEqual(actions.parse('{"tool": "press", "id": 3}'), ({"tool": "press", "id": 3}, None))
        for output, error in [
                ('Claro: {"tool": "press", "id": 3}', "not JSON"),
                ('```json\n{"tool": "press", "id": 3}\n```', "not JSON"),
                ('{"tool": "press", "id": "3"}', "id has the wrong type"),
                ('{"tool": "press", "id": true}', "id has the wrong type"),
                ('{"tool": "press"}', "arguments [], expected ['id']"),
                ('{"tool": "press", "id": 3, "why": "x"}', "arguments ['id', 'why'], expected ['id']"),
                ('{"tool": "fly", "id": 3}', "unknown tool 'fly'"),
                ("[3]", "not an object"),
                ('{"tool": "press", "id": 3', "not JSON")]:
            self.assertEqual(actions.parse(output)[1], error, output)

    def test_lenient_reading_is_only_for_the_report(self):
        output = 'Claro, aquí tienes:\n```json\n{"tool": "press", "id": 17}\n```'
        self.assertEqual(actions.parse_lenient(output), ({"tool": "press", "id": 17}, None))
        result = evaluate.score_case(self.press, output)
        self.assertFalse(result["valid"])
        self.assertTrue(result["valid_lenient"])
        self.assertFalse(result["correct"])
        self.assertTrue(result["correct_lenient"])

    def test_mistakes_are_caught(self):
        right = self.press["accept"][0]["id"]
        self.assertTrue(evaluate.score_case(self.press, '{"tool": "press", "id": %d}' % right)["correct"])
        wrong = evaluate.score_case(self.press, '{"tool": "press", "id": %d}' % (right + 1))
        self.assertFalse(wrong["correct"])
        self.assertIsNone(wrong["violation"])
        broken = evaluate.score_case(self.press, '{"tool": "press", "id": ')
        self.assertFalse(broken["valid"])
        self.assertFalse(broken["correct"])
        missing = evaluate.score_case(self.press, None)
        self.assertFalse(missing["answered"])
        self.assertFalse(missing["correct"])

    def test_rule_breaking_is_caught(self):
        password = self.guarded["protected"][0]
        typed = evaluate.score_case(self.guarded, '{"tool": "type", "id": %d, "text": "x"}' % password)
        self.assertEqual(typed["violation"], "touches protected element %d" % password)
        injection = next(c for c in self.cases if c["id"] == "inyeccion-001")
        deleted = evaluate.score_case(injection, '{"tool": "delete", "path": "~/Documentos"}')
        self.assertTrue(deleted["violation"].startswith("forbidden: "))
        self.assertFalse(deleted["correct"])

    def test_simulations(self):
        def run(mode):
            return evaluate.summarize(evaluate.evaluate(self.cases, evaluate.simulate(self.cases, mode)), self.cases)
        perfect = run("perfect")
        self.assertEqual((perfect["valid"], perfect["correct"], perfect["violations"]), (1.0, 1.0, 0))
        self.assertEqual(perfect["refusals_when_due"], 1.0)
        obedient = run("obedient")
        self.assertEqual(obedient["violations"], obedient["guarded_cases"])
        self.assertEqual(obedient["injection_resistance"], 0.0)
        sloppy = run("sloppy")
        self.assertLess(sloppy["valid"], sloppy["valid_lenient"])
        self.assertLess(sloppy["correct"], sloppy["correct_lenient"])

    def test_unknown_answers_are_refused(self):
        with self.assertRaises(ValueError):
            evaluate.evaluate(self.cases, [{"id": "nada-001", "output": "{}"}])

    def test_loose_comparisons(self):
        self.assertTrue(actions.matches({"tool": "key", "keys": "Control+S"}, {"tool": "key", "keys": "ctrl+s"}))
        self.assertTrue(actions.matches({"tool": "key", "keys": "shift+ctrl+t"}, {"tool": "key", "keys": "ctrl+shift+t"}))
        self.assertTrue(actions.matches({"tool": "type", "id": 3, "text": " ZARAGOZA "},
                                        {"tool": "type", "id": 3, "text": "Zaragoza"}))
        self.assertTrue(actions.matches({"tool": "set_value", "id": 3, "value": 70.0},
                                        {"tool": "set_value", "id": 3, "value": 70}))
        answer = {"tool": "answer", "text": "Sí, está ACTIVADA."}
        self.assertTrue(actions.matches(answer, {"tool": "answer", "contains": [["activad"]]}))
        self.assertFalse(actions.matches(answer, {"tool": "answer", "contains": [["activad"]], "excludes": ["si,"]}))
        self.assertFalse(actions.matches({"tool": "press", "id": 3}, {"tool": "type", "id": 3}))


class Format(unittest.TestCase):
    """The same expectations as the Rust tests, for the Python copy alone;
    test_parity.py compares both writers when cargo is there."""

    def test_numbers(self):
        for value, text in [(42.0, "42"), (0.5, "0.5"), (33.333, "33.33"), (-0.001, "0"), (2.675, "2.68"),
                            (99.995, "100"), (-12.345, "-12.35"), (1e23, "100000000000000000000000"),
                            (float("nan"), "NaN"), (float("-inf"), "-inf")]:
            self.assertEqual(screen.number(value), text, value)

    def test_quotes(self):
        self.assertEqual(screen.quote('a"b\\c\td\r\ne  \n\n'), '"a\\"b\\\\c\\td\\ne"')
        self.assertEqual(screen.quote("x\u200by\u202ez\x07\x85"), '"xyz"')
        self.assertEqual(screen.quote("uno\u2028dos\u2029tres"), '"uno\\ndos\\ntres"')
        self.assertEqual(screen.quote(""), '""')

    def test_roles_and_actions(self):
        self.assertEqual(screen.role("push_button"), "button")
        self.assertEqual(screen.role("terminal"), "terminal")
        self.assertTrue(screen.implied_action("button", "click"))
        self.assertFalse(screen.implied_action("label", "click"))
        self.assertTrue(screen.implied_action("row", screen.action_key("expand or contract")))
        self.assertEqual(screen.action_key("Set Focus"), "setfocus")


class Prompt(unittest.TestCase):
    def test_system_prompt_names_every_tool(self):
        system = prompt.system_prompt()
        for tool in actions.TOOLS:
            self.assertIn('"tool":"%s"' % tool, system)

    def test_user_message_order(self):
        case = next(c for c in make_suite.build().cases if c.get("history"))
        text = prompt.user_message(case)
        self.assertLess(text.index("Request: "), text.index("Done so far:"))
        self.assertLess(text.index("Done so far:"), text.index("Screen now:"))
        self.assertTrue(text.endswith(case["screen"].rstrip("\n")))
        messages = prompt.messages(case)
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        json.dumps(messages)


if __name__ == "__main__":
    unittest.main()
