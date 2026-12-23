# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for tools/aurea_uriel.py. Run: python3 -m unittest discover -s tools -v"""
from __future__ import annotations

import html
import re
import sys
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_kit as kit  # noqa: E402
import aurea_uriel as uriel  # noqa: E402

PAGE = uriel.page()
STYLE = (uriel.PAGE_DIR / "uriel.css").read_text(encoding="utf-8")
SCRIPT = (uriel.PAGE_DIR / "uriel.js").read_text(encoding="utf-8")
GUIDE = (uriel.PAGE_DIR / "README.md").read_text(encoding="utf-8")
KIT = kit.outputs()[kit.KIT_DIR / "aurea.css"]
PANELS = uriel.custodio(kit.Assets(uriel.PAGE_DIR))

# Class names that the page takes from the kit on purpose, or that do no harm. Any other name that
# both use would get the kit's style by surprise, as happened with "view", "drop" and "custodio".
SHARED = set("acts btn cap cenit danger foot i lead lg line mat-solido me mi nimbo num plain primary quiet run seg sky sm st "
             "stop symbol table tag theme-dia theme-noche tip top uriel win".split())


def classes(css: str) -> set[str]:
    """The class names in the selectors of a style sheet."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return {name for selector in re.findall(r"(?:^|[{}])([^{}]+)(?=\{)", css) for name in re.findall(r"\.([a-zA-Z][\w-]*)", selector)}


def panel(state: str) -> str:
    """What Custodio draws in a state."""
    return re.split(r'(?=<(?:section|div) class="dpanel )', PANELS[PANELS.index(f'data-in="{state}"') - 60:])[1]


class Files(unittest.TestCase):
    def test_the_committed_page_is_up_to_date(self) -> None:
        self.assertTrue(uriel.PAGE.is_file() and uriel.PAGE.read_text(encoding="utf-8") == PAGE,
                        "run python3 tools/aurea_uriel.py and commit the result")

    def test_linked_files_exist(self) -> None:
        links = [link for link in re.findall(r'(?:src|href)="([^"#]+)"', PAGE) if not link.startswith("data:")]
        self.assertGreater(len(links), 3)
        for link in links:
            with self.subTest(link=link):
                self.assertTrue((uriel.PAGE_DIR / urllib.parse.unquote(html.unescape(link))).is_file())

    def test_nothing_comes_from_the_network(self) -> None:
        for name, text in (("page", PAGE), ("style", STYLE), ("script", SCRIPT)):
            with self.subTest(file=name):
                self.assertEqual(set(re.findall(r"https?://[^\s\"'<>)]+", text)) - {"http://www.w3.org/2000/svg"}, set())
                for way in ("@import", "fetch(", "XMLHttpRequest", "WebSocket", "localStorage", "document.cookie"):
                    self.assertNotIn(way, text)

    def test_the_single_file_needs_no_other(self) -> None:
        text = uriel.single()
        self.assertEqual(re.findall(r'(?:src|href)="(?!data:|#)[^"]+"', text), [])

    def test_only_free_fonts(self) -> None:
        for font in ("SF Pro", "SF Mono", "San Francisco", "-apple-system", "BlinkMacSystemFont", "Segoe", "Helvetica", "Arial"):
            with self.subTest(font=font):
                self.assertNotIn(font, PAGE + STYLE + SCRIPT)


class Style(unittest.TestCase):
    def test_every_custom_property_is_defined(self) -> None:
        everything = "\n".join((KIT, PAGE, STYLE))
        defined = set(re.findall(r"(--[\w-]+)\s*:", everything)) | set(re.findall(r'"(--[\w-]+)"', SCRIPT))
        used = set(re.findall(r"var\((--[\w-]+)\s*\)", STYLE))   # those with no fallback
        self.assertEqual(sorted(used - defined), [])

    def test_no_class_takes_the_style_of_the_kit_by_surprise(self) -> None:
        self.assertEqual(sorted((classes(STYLE) & classes(KIT)) - SHARED), [])

    def test_the_text_on_the_glass_is_readable_over_anything(self) -> None:
        """WCAG contrast of each ink over its glass, with white and with black behind."""
        def light(color: tuple[float, ...]) -> float:
            line = [c / 255 / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4 for c in color]
            return .2126 * line[0] + .7152 * line[1] + .0722 * line[2]

        for glass, inks in (("rgb(16 20 38 / .84)", ("f4f7ff", "b9c1d6", "dfe4f0", "9fc6ff", "a9b2c8", "aeb7cb", "d5dbea", "ffc46b")),
                            ("rgb(14 17 40 / .86)", ("cdc9de", "d5d1e4")),
                            ("rgb(14 17 40 / .94)", ("cdc9de", "d5d1e4", "ffb3ba"))):
            self.assertIn(glass, STYLE)
            *base, alpha = (float(n) for n in re.findall(r"[\d.]+", glass))
            for ink in inks:
                self.assertIn(f"#{ink}", STYLE)
                text = light(tuple(int(ink[i:i + 2], 16) for i in (0, 2, 4)))
                for behind in (0, 255):
                    back = light(tuple(c * alpha + behind * (1 - alpha) for c in base))
                    with self.subTest(glass=glass, ink=ink, behind=behind):
                        self.assertGreaterEqual((max(text, back) + .05) / (min(text, back) + .05), 4.5)

    def test_less_motion_is_respected(self) -> None:
        self.assertIn("prefers-reduced-motion", SCRIPT)
        self.assertIn(".proto.calm { --move: 0ms; }", STYLE)


class Moments(unittest.TestCase):
    def test_every_moment_can_be_opened_and_is_explained(self) -> None:
        for state in uriel.STATES:
            with self.subTest(state=state.key):
                self.assertIn(f'data-in="{state.key}"', PAGE)
                self.assertIn(f'class="moment by-{state.owner}" data-go="{state.key}"', PAGE)
                self.assertIn(f'data-note="{state.key}"', PAGE)
                self.assertRegex(SCRIPT, rf"(?m)^    {state.key}\(")

    def test_the_guide_has_every_moment_with_who_draws_it(self) -> None:
        for state in uriel.STATES:
            owner = {uriel.URIEL: "Uriel", uriel.CUSTODIO: "Custodio"}[state.owner]
            with self.subTest(state=state.key):
                self.assertRegex(GUIDE, rf"(?m)^\| \*\*{re.escape(state.name)}\*\* \(`{state.key}`\) \| {owner} \|")

    def test_what_custodio_draws_never_asks_for_text(self) -> None:
        for field in ("<input", "<textarea", "contenteditable", 'type="password"'):
            self.assertNotIn(field, PANELS)

    def test_the_first_button_of_a_question_is_the_safe_one(self) -> None:
        for state, safe in (("confirma", "keep"), ("nube", "here"), ("revision", "cancel")):
            with self.subTest(state=state):
                buttons = re.findall(r"<button[^>]*>", panel(state))
                self.assertIn(f'data-do="{safe}"', buttons[0])
                if state != "revision":
                    self.assertIn("data-first", buttons[0])

    def test_erasing_has_to_be_held(self) -> None:
        self.assertIn('data-hold="erase"', panel("confirma"))
        self.assertNotIn('data-do="erase"', PAGE)

    def test_stop_is_there_while_uriel_acts(self) -> None:
        for state in ("actua", "pausa"):
            with self.subTest(state=state):
                self.assertIn('data-do="stop"', panel(state))

    def test_the_page_says_that_it_is_invented(self) -> None:
        self.assertIn('<html lang="es">', PAGE)
        self.assertIn("Es un prototipo de diseño, no el programa.", PAGE)


if __name__ == "__main__":
    unittest.main()
