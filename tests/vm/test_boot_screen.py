#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for boot_screen.py: what it looks for is what tools/aurea_boot.py draws.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tests/vm -v
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
import aurea_boot  # noqa: E402
import boot_screen  # noqa: E402

WIDTH, HEIGHT = 640, 480


def screen(ground: tuple, picture: bytes = b"") -> bytes:
    """A picture of the screen (PPM) with one of the theme where Plymouth puts it."""
    data, row = bytearray(bytes(ground) * (WIDTH * HEIGHT)), 3 * aurea_boot.SIZE
    left, top = (WIDTH - aurea_boot.SIZE) // 2, round(HEIGHT * 0.46) - aurea_boot.SIZE // 2
    for y in range(len(picture) // row):
        at = 3 * ((top + y) * WIDTH + left)
        data[at:at + row] = picture[y * row:(y + 1) * row]
    return b"P6\n%d %d\n255\n" % (WIDTH, HEIGHT) + data


class Machine:
    """A machine that shows these screens, one after another, and then turns itself off."""

    def __init__(self, screens: list) -> None:
        self.screens = list(screens)

    def command(self, name: str, arguments: dict) -> None:
        if not self.screens:
            raise ValueError("nobody answers")
        now = self.screens.pop(0)
        if now is None:
            raise RuntimeError("screendump: no surface")
        Path(arguments["filename"]).write_bytes(now)

    def screenshot(self, path: str) -> None:
        Path(path).write_bytes(b"PNG")


class BootScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ground = aurea_boot.colour("background.base")
        cls.first, cls.last = (screen(cls.ground, aurea_boot.picture(progress, cls.ground)) for progress in (0.0, 1.0))
        cls.black, cls.empty = screen((0, 0, 0)), screen(cls.ground)

    def watch(self, screens: list) -> tuple:
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as said, \
                mock.patch.object(boot_screen, "Machine", lambda _: Machine(screens)), \
                mock.patch.object(boot_screen.time, "sleep"):
            code = boot_screen.main(["socket", folder, "arranque", "60"])
            return code, said.getvalue(), sorted(path.name for path in Path(folder).iterdir())

    def test_it_knows_the_theme(self) -> None:
        self.assertEqual(self.ground, boot_screen.GROUND)
        first, last = boot_screen.look(self.first), boot_screen.look(self.last)
        self.assertGreaterEqual(first, boot_screen.ENOUGH)
        self.assertGreater(last, 10 * first)
        for other in (self.black, self.empty, screen((250, 248, 244), aurea_boot.picture(1.0, self.ground))):
            self.assertEqual(boot_screen.look(other), 0)

    def test_it_says_when_the_boot_screen_was_there(self) -> None:
        code, said, files = self.watch([None, self.black, self.first, self.last, self.last] + 9 * [self.black])
        self.assertEqual(code, 0)
        self.assertRegex(said, r"BOOT-SCREEN arranque: from 0 s to 0 s, with \d+ to \d+ points of light")
        self.assertEqual(files, ["arranque-1.png", "arranque-2.png"])

    def test_the_machine_can_turn_off_meanwhile(self) -> None:
        self.assertEqual(self.watch([self.last, self.last])[0], 0)
        code, said, files = self.watch([self.black])
        self.assertEqual((code, files), (1, []))
        self.assertIn("not seen", said)


if __name__ == "__main__":
    unittest.main()
