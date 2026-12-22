#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write what KDE's first-boot wizard says in LUCIUS, in its translations.

KDE's programs read their texts from catalogues, one for each language and program
(gettext's .mo files). This does two things in the ones of an image:

- it writes the catalogue "lucius", with the texts of our page of the wizard (theme/setup/);
- it changes the greeting of the wizard, "Welcome to Plasma Desktop", for the name of the
  system. The greeting is inside a program, so without a catalogue it stays: in the English
  of the United States, and in the languages that are not here.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/setup_texts.py /usr/share/locale
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

WIZARD, OURS = "org.kde.plasmasetup", "lucius"
GREETING = "Welcome to<br/><b>Plasma Desktop</b>"
GREETINGS = {
    "ca": "Us donem la benvinguda a<br/><b>LUCIUS</b>",
    "de": "Willkommen bei<br/><b>LUCIUS</b>",
    "es": "Te damos la bienvenida a<br/><b>LUCIUS</b>",
    "fr": "Bienvenue sur<br/><b>LUCIUS</b>",
    "gl": "Dámosche a benvida a<br/><b>LUCIUS</b>",
    "it": "Benvenuto in<br/><b>LUCIUS</b>",
    "ja": "<b>LUCIUS</b>へ<br/>ようこそ",
    "nl": "Welkom bij<br/><b>LUCIUS</b>",
    "pl": "Witaj w<br/><b>LUCIUS</b>",
    "pt_BR": "Boas-vindas ao<br/><b>LUCIUS</b>",
    "zh_CN": "欢迎使用<br/><b>LUCIUS</b>",
}
PAGES = {
    "es": {
        "Day": "Día",
        "Night": "Noche",
        "You can change it at any time in System Settings.": "Puedes cambiarlo cuando quieras en Preferencias del sistema.",
    },
}
MAGIC = 0x950412DE


def read(data: bytes) -> dict:
    """The messages of a catalogue, as they are in the file: with their context and their plurals."""
    order = next((mark for mark in "<>" if struct.unpack(f"{mark}I", data[:4])[0] == MAGIC), None)
    if order is None:
        raise ValueError("this is not a catalogue of gettext")
    _, count, ids, texts = struct.unpack(f"{order}4I", data[4:20])

    def string(table: int, i: int) -> bytes:
        size, start = struct.unpack_from(f"{order}2I", data, table + 8 * i)
        return data[start:start + size]

    return {string(ids, i): string(texts, i) for i in range(count)}


def write(messages: dict) -> bytes:
    """A catalogue with these messages, in the order in which gettext looks for them."""
    names = sorted(messages)
    ids, texts = 28, 28 + 8 * len(names)
    start = texts + 8 * len(names)
    tables, body = [], b""
    for strings in (names, [messages[name] for name in names]):
        for text in strings:
            tables.append(struct.pack("<2I", len(text), start + len(body)))
            body += text + b"\0"
    return struct.pack("<7I", MAGIC, 0, len(names), ids, texts, 0, start) + b"".join(tables) + body


def pages(language: str) -> bytes:
    head = f"Language: {language}\nMIME-Version: 1.0\nContent-Type: text/plain; charset=UTF-8\nContent-Transfer-Encoding: 8bit\n"
    return write({b"": head.encode(), **{name.encode(): text.encode() for name, text in PAGES[language].items()}})


def main(argv: list | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    folder = Path(arguments[0])
    for language in PAGES:
        path = folder / language / "LC_MESSAGES" / f"{OURS}.mo"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pages(language))
    greeted = []
    for language, greeting in GREETINGS.items():
        path = folder / language / "LC_MESSAGES" / f"{WIZARD}.mo"
        if path.is_file():
            messages = read(path.read_bytes())
            if GREETING.encode() in messages:
                path.write_bytes(write({**messages, GREETING.encode(): greeting.encode()}))
                greeted.append(language)
    if "es" not in greeted:
        print(f"ERROR: the greeting of the wizard is not in the Spanish {WIZARD}.mo", file=sys.stderr)
        return 1
    print(f"Pages in {', '.join(PAGES)}; the wizard greets with LUCIUS in {', '.join(greeted)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
