#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for setup_texts.py, which writes what the first-boot wizard says.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import contextlib
import gettext
import io
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import setup_texts as texts  # noqa: E402

PAGES = Path(__file__).resolve().parents[1] / "theme" / "setup"
HEAD = {b"": b"Content-Type: text/plain; charset=UTF-8\n"}
KDE = {**HEAD, texts.GREETING.encode(): "Bienvenido al<br/><b>Escritorio Plasma</b>".encode(),
       b"@action:button\x04Next": b"Siguiente", b"%1 day\0%1 days": "%1 día\0%1 días".encode()}


def big_endian(messages: dict) -> bytes:
    """The same catalogue as a machine of the other kind writes it."""
    data = texts.write(messages)
    count = struct.unpack_from("<I", data, 8)[0]
    words = 7 + 4 * count
    return struct.pack(f">{words}I", *struct.unpack_from(f"<{words}I", data)) + data[4 * words:]


class SetupTextsTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.locale = Path(tmp.name)

    def catalogue(self, language: str, name: str) -> Path:
        path = self.locale / language / "LC_MESSAGES" / f"{name}.mo"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def run_main(self) -> tuple:
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = texts.main([str(self.locale)])
        return code, out.getvalue() + err.getvalue()

    def test_a_catalogue_comes_back_as_it_was(self) -> None:
        self.assertEqual(texts.read(texts.write(KDE)), KDE)
        self.assertEqual(texts.read(big_endian(KDE)), KDE)
        with self.assertRaises(ValueError):
            texts.read(b"\x7fELF and something else")

    def test_the_wizard_greets_with_our_name(self) -> None:
        self.catalogue("es", texts.WIZARD).write_bytes(texts.write(KDE))
        self.catalogue("fi", texts.WIZARD).write_bytes(texts.write(KDE))
        self.catalogue("de", texts.WIZARD).write_bytes(texts.write(HEAD))
        code, said = self.run_main()
        self.assertEqual(code, 0, said)
        self.assertIn("in es\n", said)
        spanish = gettext.translation(texts.WIZARD, self.locale, ["es"])
        self.assertEqual(spanish.gettext(texts.GREETING), "Te damos la bienvenida a<br/><b>LUCIUS</b>")
        self.assertEqual(spanish.pgettext("@action:button", "Next"), "Siguiente")
        self.assertEqual(spanish.ngettext("%1 day", "%1 days", 2), "%1 días")
        # A language that is not in the list, or without a greeting, keeps what KDE says.
        self.assertEqual(texts.read(self.catalogue("fi", texts.WIZARD).read_bytes()), KDE)
        self.assertEqual(texts.read(self.catalogue("de", texts.WIZARD).read_bytes()), HEAD)

    def test_it_says_when_kde_changes_the_greeting(self) -> None:
        self.catalogue("es", texts.WIZARD).write_bytes(texts.write(HEAD))
        code, said = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("is not in the Spanish", said)

    def test_our_page_is_translated(self) -> None:
        self.catalogue("es", texts.WIZARD).write_bytes(texts.write(KDE))
        self.run_main()
        spanish = gettext.translation(texts.OURS, self.locale, ["es"])
        used = set()
        for path in PAGES.rglob("*.qml"):
            code = path.read_text(encoding="utf-8")
            self.assertNotRegex(code, r"\bi18n[cnp]*\(", f"{path}: it needs our catalogue, with i18nd")
            used |= set(re.findall(rf'i18nd\("{texts.OURS}", "([^"]+)"\)', code))
        self.assertGreater(len(used), 0)
        for language, page in texts.PAGES.items():
            self.assertEqual(set(page), used, language)
        self.assertEqual(spanish.gettext("Day"), "Día")

    def test_every_greeting_has_the_name(self) -> None:
        for language, greeting in texts.GREETINGS.items():
            self.assertIn("<b>LUCIUS</b>", greeting, language)
            self.assertEqual(greeting.count("<br/>"), 1, language)


if __name__ == "__main__":
    unittest.main()
