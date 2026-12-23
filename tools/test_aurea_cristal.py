#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_cristal.py, which gives the glass of the tokens to the style plugin.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_cristal as cristal  # noqa: E402
from aurea_build import Look  # noqa: E402


class CristalTests(unittest.TestCase):

    def test_the_header_in_the_repository_is_up_to_date(self) -> None:
        self.assertEqual(cristal.OUT.read_text(encoding="utf-8"), cristal.header(),
                         "Run: python3 tools/aurea_cristal.py")

    def test_the_glass_is_the_one_of_the_popups_of_plasma(self) -> None:
        text = cristal.header()
        for theme, name in cristal.NAMES.items():
            look = Look.of(theme)
            block = text.split(f"Material {name}{{\n")[1].split("};")[0].split(",\n")
            self.assertEqual(float(block[0]), look.rgba("surface.glass")[1])
            rim = int(block[1].strip(), 16)
            self.assertEqual(rim >> 24, round(255 * look.rgba("border.glass-rim")[1]))
        self.assertEqual(text.count("ShadowLayer{"), 2 * len(Look.of("dia").shadow("menu")))
        self.assertIn(f"menuRadius = {Look.of('dia').radius('menu'):.0f};", text)

    def test_it_writes_only_when_something_changes(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "material.h"
            for arguments, code, said in ((["--check"], 1, "Run:"), ([], 0, "wrote:"), ([], 0, "unchanged:"), (["--check"], 0, "up to date")):
                output = io.StringIO()
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    self.assertEqual(cristal.main([*arguments, "--out", str(out)]), code)
                self.assertIn(said, output.getvalue())


if __name__ == "__main__":
    unittest.main()
