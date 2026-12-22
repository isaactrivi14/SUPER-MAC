#!/usr/bin/env python3
"""Tests for check_contrast.py.

Each test copies the checker and the Áurea tokens into a temporary directory, breaks
one thing on purpose and checks that the tool reports it with the right exit code:
0 when everything passes, 1 for contrast or theme-parity failures, 2 for structural
errors in the token files.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check_contrast.py"
AUREA = ROOT / "design" / "aurea"


class CheckContrastTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "tools").mkdir()
        shutil.copy2(CHECKER, self.root / "tools" / CHECKER.name)
        (self.root / "design").mkdir()
        shutil.copytree(AUREA / "tokens", self.root / "design" / "aurea" / "tokens")
        shutil.copy2(AUREA / "contrast.json", self.root / "design" / "aurea" / "contrast.json")

    # ----------------------------------------------------------------- helpers

    def edit(self, relative: str, change: Callable[[dict], None]) -> None:
        path = self.root / "design" / "aurea" / relative
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def run_checker(self) -> tuple[int, str]:
        result = subprocess.run(
            [sys.executable, "-I", str(self.root / "tools" / CHECKER.name)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=self.root,
        )
        return result.returncode, result.stdout + result.stderr

    def assert_reports(self, expected_code: int, expected_text: str) -> None:
        code, output = self.run_checker()
        self.assertEqual(code, expected_code, output)
        self.assertIn(expected_text, output)

    # ------------------------------------------------------------------- tests

    def test_shipped_tokens_pass(self) -> None:
        self.assert_reports(0, "Theme parity: ok")

    def test_alias_to_missing_token(self) -> None:
        def change(t: dict) -> None:
            t["color"]["text"]["primary"]["$value"] = "{color.does-not-exist}"

        self.edit("tokens/dia.tokens.json", change)
        self.assert_reports(2, "alias to missing token")

    def test_hex_that_does_not_match_components(self) -> None:
        def change(t: dict) -> None:
            t["palette"]["dia"]["perla"]["$value"]["hex"] = "#123456"

        self.edit("tokens/core.tokens.json", change)
        self.assert_reports(2, "does not match components")

    def test_alias_cycle(self) -> None:
        def change(t: dict) -> None:
            t["color"]["text"]["primary"]["$value"] = "{color.text.secondary}"
            t["color"]["text"]["secondary"]["$value"] = "{color.text.primary}"

        self.edit("tokens/dia.tokens.json", change)
        self.assert_reports(2, "alias cycle")

    def test_alias_of_the_wrong_type(self) -> None:
        def change(t: dict) -> None:
            t["color"]["text"]["primary"]["$value"] = "{radius.window}"

        self.edit("tokens/dia.tokens.json", change)
        self.assert_reports(2, "which is dimension")

    def test_pair_that_references_a_missing_token(self) -> None:
        def change(p: dict) -> None:
            p["pairs"][0]["fg"] = "color.text.removed"

        self.edit("contrast.json", change)
        self.assert_reports(2, "contrast pair references missing token")

    def test_low_contrast(self) -> None:
        def change(t: dict) -> None:
            t["color"]["text"]["primary"]["$value"] = {
                "colorSpace": "srgb",
                "components": [0.9412, 0.9412, 0.9412],
                "hex": "#F0F0F0",
            }

        self.edit("tokens/dia.tokens.json", change)
        self.assert_reports(1, "FAIL")

    def test_luz_pura_raises_the_minimums(self) -> None:
        # The standard secondary text passes 4.5:1 but not the 7:1 that Luz pura asks for.
        def change(t: dict) -> None:
            t["color"]["text"]["secondary"]["$value"] = "{palette.dia.tinta-suave}"

        self.edit("tokens/luz-pura-dia.tokens.json", change)
        self.assert_reports(1, "(min 7.0)")

    def test_profile_cannot_add_tokens(self) -> None:
        def change(t: dict) -> None:
            t["color"]["text"]["brand-new"] = {"$value": "{palette.dia.tinta}"}

        self.edit("tokens/luz-pura-noche.tokens.json", change)
        self.assert_reports(2, "adds tokens that core and the theme do not define: color.text.brand-new")

    def test_token_missing_from_one_theme(self) -> None:
        def change(t: dict) -> None:
            del t["color"]["overlay"]["scrim"]

        self.edit("tokens/noche.tokens.json", change)
        self.assert_reports(1, "only in Día: color.overlay.scrim")


if __name__ == "__main__":
    unittest.main()
