#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for qmp.py, with a machine that only writes down what it is asked for.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tests/vm -v
"""
from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qmp  # noqa: E402


class Machine(qmp.Machine):
    def __init__(self, picture: bytes = b"") -> None:
        self.asked, self.picture = [], picture

    def command(self, name: str, arguments: dict | None = None) -> None:
        self.asked.append((name, arguments))
        if name == "screendump":
            Path(arguments["filename"]).write_bytes(self.picture)


class QmpTest(unittest.TestCase):
    def run_main(self, machine: Machine, *arguments: str) -> tuple:
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(qmp, "Machine", lambda path: machine), mock.patch.object(qmp.time, "sleep"), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = qmp.main(["socket", *arguments])
        return status, out.getvalue(), err.getvalue()

    def test_brightness_is_the_average_of_the_screen(self) -> None:
        # The points can have the value of a line break, which also separates the header.
        for points, expected in ((bytes([0, 0, 0] * 4), "0"), (bytes([255] * 12), "255"), (bytes([10, 20, 60] * 4), "30")):
            status, out, _ = self.run_main(Machine(b"P6\n2 2\n255\n" + points), "brightness")
            self.assertEqual((status, out.strip()), (0, expected))
        # Two dark points, and under them two light ones.
        halves = b"P6\n2 2\n255\n" + bytes([20] * 6 + [220] * 6)
        for place, expected in ((("0", "0", "2", "1"), "20"), (("1", "1", "1", "1"), "220")):
            status, out, _ = self.run_main(Machine(halves), "brightness", *place)
            self.assertEqual((status, out.strip()), (0, expected))

    def test_glass_tells_a_blurred_background_from_a_sharp_one(self) -> None:
        def screen(column) -> bytes:
            row = b"".join(bytes([column(x), 40, 200]) for x in range(32))
            return b"P6\n32 8\n255\n" + row * 8

        for name, column, expected in (("solid", lambda x: 90, "0 0"), ("blurred", lambda x: 90 + x, "1 23"),
                                       ("sharp", lambda x: 90 if x < 16 else 130, "40 40")):
            status, out, _ = self.run_main(Machine(screen(column)), "glass", "4", "2", "24", "4")
            self.assertEqual((status, out.strip()), (0, expected), name)

    def test_the_colour_of_a_page_is_the_one_it_has_most_of(self) -> None:
        # Three points of the page and one of a letter; out of the part, another colour.
        page, letter, other = bytes([15, 20, 40]), bytes([240, 240, 250]), bytes([200, 0, 0])
        machine = Machine(b"P6\n3 2\n255\n" + page + letter + other + page + page + other)
        for wanted, expected in (("15,20,40", "15,20,40 0"), ("35,38,41", "15,20,40 20"), ("14,21,40", "15,20,40 1")):
            status, out, _ = self.run_main(machine, "colour", wanted, "0", "0", "2", "2")
            self.assertEqual((status, out.strip()), (0, expected))

    def test_a_click_goes_to_the_point_and_leaves(self) -> None:
        machine = Machine()
        self.assertEqual(self.run_main(machine, "click", "1919", "0")[0], 0)
        events = [event for _, arguments in machine.asked for event in arguments["events"]]
        self.assertEqual([event["data"]["value"] for event in events[:2]], [0x7FFF, 0])
        self.assertEqual([event["data"]["down"] for event in events if event["type"] == "btn"], [True, False])
        self.assertNotEqual([event["data"]["value"] for event in events[-2:]], [0x7FFF, 0])
        for button, order in (("left", ("click", "5", "5")), ("right", ("click", "5", "5", "right"))):
            machine = Machine()
            self.assertEqual(self.run_main(machine, *order)[0], 0)
            events = [event for _, arguments in machine.asked for event in arguments["events"]]
            self.assertEqual({event["data"]["button"] for event in events if event["type"] == "btn"}, {button})

    def test_wrong_orders_show_the_help(self) -> None:
        for arguments in ((), ("dance",), ("click", "5"), ("glass", "0", "0", "9"), ("colour", "0", "0", "9", "9"), ("press",), ("command", "quit")):
            status, _, err = self.run_main(Machine(), *arguments)
            self.assertEqual(status, 2, arguments)
            self.assertIn("Usage: qmp.py", err)


if __name__ == "__main__":
    unittest.main()
