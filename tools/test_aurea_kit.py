# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for tools/aurea_kit.py. Run: python3 -m unittest discover -s tools -v"""
from __future__ import annotations

import html
import re
import sys
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_kit as kit  # noqa: E402
import lucius_logo as logo  # noqa: E402

FILES = kit.outputs()
CSS = FILES[kit.KIT_DIR / "aurea.css"]
PAGES = {path: text for path, text in FILES.items() if path.suffix == ".html"}


class Files(unittest.TestCase):
    def test_committed_files_are_up_to_date(self) -> None:
        stale = [path.name for path, text in FILES.items()
                 if not path.is_file() or path.read_text(encoding="utf-8") != text]
        self.assertEqual(stale, [], "run python3 tools/aurea_kit.py and commit the result")

    def test_every_scene_has_both_themes(self) -> None:
        for slug, _, _ in kit.SCENES:
            for theme in kit.THEMES:
                self.assertIn(kit.SCENES_DIR / f"{slug}-{theme}.html", FILES)

    def test_linked_files_exist(self) -> None:
        for path, text in PAGES.items():
            links = re.findall(r'(?:src|href)="([^"#]+)"', text)
            links += re.findall(r"url\(['\"]?([^'\")]+)", html.unescape(text))
            local = [link for link in links if not link.startswith("data:")]
            self.assertTrue(local, path.name)
            for link in local:
                with self.subTest(page=path.name, link=link):
                    self.assertTrue((path.parent / urllib.parse.unquote(link)).is_file())


class Content(unittest.TestCase):
    def test_every_custom_property_is_defined(self) -> None:
        """A token that is renamed or removed would leave a var() without a value."""
        everything = "\n".join(FILES.values())
        defined = set(re.findall(r"(--[\w-]+)\s*:", everything))
        used = set(re.findall(r"var\((--[\w-]+)\s*\)", everything))   # those with no fallback
        self.assertEqual(sorted(used - defined), [])

    def test_nothing_comes_from_the_network(self) -> None:
        for path, text in FILES.items():
            with self.subTest(file=path.name):
                urls = set(re.findall(r"https?://[^\s\"'<>)]+", text)) - {"http://www.w3.org/2000/svg"}
                self.assertEqual(urls, set())
                self.assertNotIn("@import", text)

    def test_only_free_fonts(self) -> None:
        for path, text in FILES.items():
            for font in ("SF Pro", "SF Mono", "San Francisco", "-apple-system", "BlinkMacSystemFont",
                         "Segoe", "Helvetica", "Arial"):
                with self.subTest(file=path.name, font=font):
                    self.assertNotIn(font, text)

    def test_pages_are_in_spanish(self) -> None:
        for path, text in PAGES.items():
            with self.subTest(page=path.name):
                self.assertIn('<html lang="es"', text)

    def test_the_bar_opens_with_the_symbol_of_the_logo(self) -> None:
        world, light = logo.symbol(logo.PEQUENO, 1, 1, 14)
        page = FILES[kit.SCENES_DIR / "escritorio-dia.html"]
        self.assertIn(world.d() + light.d(), page)


if __name__ == "__main__":
    unittest.main()
