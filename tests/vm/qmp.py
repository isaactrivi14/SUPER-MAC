#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Look at the screen of a running QEMU virtual machine and use its keyboard and its mouse, through QMP.

Usage: qmp.py QMP_SOCKET screenshot OUTPUT.png
       qmp.py QMP_SOCKET press KEY...            all at once: «press meta_l u» is Super + U
       qmp.py QMP_SOCKET type TEXT               lower-case letters, digits and spaces
       qmp.py QMP_SOCKET click X Y [BUTTON]      a point of the 1920 x 1080 screen, with the left
                                                 button or the one that is told
       qmp.py QMP_SOCKET brightness [X Y WIDTH HEIGHT]
                                                 says the average of the screen, or of a part
                                                 of it, from 0 (black) to 255
       qmp.py QMP_SOCKET glass X Y WIDTH HEIGHT  two numbers, from 0 to 255, about a part of the
                                                 screen: the sharpest edge between two points
                                                 and how far the colours go
       qmp.py QMP_SOCKET colour R,G,B X Y WIDTH HEIGHT
                                                 the colour that a part of the screen has most
                                                 of, and how far it is from that one

The keys are the QKeyCode names of QEMU, and they get to the system like those of a real
keyboard. The mouse needs a tablet in the machine (-device virtio-tablet-pci), and after a
click it goes away to the edge, where nothing is under it. Needs QEMU 7.1 or newer (PNG
support in screendump). Standard library only.
"""
from __future__ import annotations

import json
import re
import socket
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HOLD_MS = 80
SCREEN = (1920, 1080)
AWAY = (1890, 540)  # nothing of the desktop is there
LEAST = {"screenshot": 1, "press": 1, "type": 1, "click": 2, "brightness": 0, "glass": 4, "colour": 5}  # arguments


def key_name(character: str) -> str:
    """The key that writes a character, the same on the keyboards of most languages."""
    if character == " ":
        return "spc"
    if re.fullmatch("[a-z0-9]", character):
        return character
    raise ValueError(f"no key for {character!r}")


class Machine:
    def __init__(self, socket_path: str) -> None:
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(30)
        self.socket.connect(socket_path)
        self.stream = self.socket.makefile("rw", encoding="utf-8", newline="\n")
        json.loads(self.stream.readline())  # greeting
        self.command("qmp_capabilities")

    def command(self, name: str, arguments: dict | None = None) -> object:
        message: dict = {"execute": name}
        if arguments:
            message["arguments"] = arguments
        self.stream.write(json.dumps(message) + "\n")
        self.stream.flush()
        while True:
            reply = json.loads(self.stream.readline())
            if "return" in reply:
                return reply["return"]
            if "error" in reply:
                raise RuntimeError(f"{name}: {reply['error']}")
            # Anything else is an asynchronous event: skip it.

    def screenshot(self, path: str) -> None:
        self.command("screendump", {"filename": path, "format": "png"})

    def press(self, *keys: str) -> None:
        self.command("send-key", {"keys": [{"type": "qcode", "data": key} for key in keys],
                                  "hold-time": HOLD_MS})
        time.sleep(2 * HOLD_MS / 1000)  # QEMU answers before it lets the keys go

    def type(self, text: str) -> None:
        for key in [key_name(character) for character in text]:
            self.press(key)

    def point(self, x: int, y: int) -> None:
        events = [{"type": "abs", "data": {"axis": axis, "value": round(at * 0x7FFF / (size - 1))}}
                  for axis, at, size in zip("xy", (x, y), SCREEN)]
        self.command("input-send-event", {"events": events})
        time.sleep(HOLD_MS / 1000)

    def click(self, x: str, y: str, button: str = "left") -> None:
        self.point(int(x), int(y))
        for down in (True, False):
            self.command("input-send-event", {"events": [{"type": "btn", "data": {"button": button, "down": down}}]})
            time.sleep(HOLD_MS / 1000)
        self.point(*AWAY)

    def points(self) -> tuple:
        """How many points a row of the screen has, and the three colours of all of them."""
        with tempfile.TemporaryDirectory() as folder:
            picture = Path(folder) / "screen.ppm"
            self.command("screendump", {"filename": str(picture)})
            _, size, _, colours = picture.read_bytes().split(b"\n", 3)
        return int(size.split()[0]), colours

    def part(self, x: str, y: str, width: str, height: str) -> list:
        """The rows of a part of the screen, with the three colours of each point."""
        across, colours = self.points()
        left, top, right, bottom = int(x), int(y), int(x) + int(width), int(y) + int(height)
        return [colours[3 * (row * across + left):3 * (row * across + right)] for row in range(top, bottom)]

    def brightness(self, *place: str) -> None:
        colours = b"".join(self.part(*place)) if place else self.points()[1]
        print(round(sum(colours) / len(colours)))

    def glass(self, x: str, y: str, width: str, height: str) -> None:
        """Through glass that blurs, what is behind changes the colour little by little."""
        rows = self.part(x, y, width, height)
        beside = max(abs(a - b) for row in rows for a, b in zip(row, row[3:]))
        below = max(abs(a - b) for row, following in zip(rows, rows[1:]) for a, b in zip(row, following))
        reach = max(max(max(row[i::3]) for row in rows) - min(min(row[i::3]) for row in rows) for i in range(3))
        print(max(beside, below), reach)

    def colour(self, wanted: str, *place: str) -> None:
        points = b"".join(self.part(*place))
        common = Counter(points[at:at + 3] for at in range(0, len(points), 3)).most_common(1)[0][0]
        print(",".join(map(str, common)), max(abs(a - int(b)) for a, b in zip(common, wanted.split(","))))


def main(arguments: list) -> int:
    if len(arguments) < 2 or len(arguments) - 2 < LEAST.get(arguments[1], len(arguments)):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    getattr(Machine(arguments[0]), arguments[1])(*arguments[2:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
