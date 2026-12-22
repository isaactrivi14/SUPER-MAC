#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Look at the screen of a running QEMU virtual machine and use its keyboard and its mouse, through QMP.

Usage: qmp.py QMP_SOCKET screenshot OUTPUT.png
       qmp.py QMP_SOCKET press KEY...            all at once: «press meta_l u» is Super + U
       qmp.py QMP_SOCKET type TEXT               lower-case letters, digits and spaces
       qmp.py QMP_SOCKET click X Y               a point of the 1920 x 1080 screen
       qmp.py QMP_SOCKET brightness              says the average, from 0 (black) to 255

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
from pathlib import Path

HOLD_MS = 80
SCREEN = (1920, 1080)
AWAY = (1890, 540)  # nothing of the desktop is there
LEAST = {"screenshot": 1, "press": 1, "type": 1, "click": 2, "brightness": 0}  # arguments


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

    def click(self, x: str, y: str) -> None:
        self.point(int(x), int(y))
        for down in (True, False):
            self.command("input-send-event", {"events": [{"type": "btn", "data": {"button": "left", "down": down}}]})
            time.sleep(HOLD_MS / 1000)
        self.point(*AWAY)

    def brightness(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            picture = Path(folder) / "screen.ppm"
            self.command("screendump", {"filename": str(picture)})
            points = picture.read_bytes().split(b"\n", 3)[3]
        print(round(sum(points) / len(points)))


def main(arguments: list) -> int:
    if len(arguments) < 2 or len(arguments) - 2 < LEAST.get(arguments[1], len(arguments)):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    getattr(Machine(arguments[0]), arguments[1])(*arguments[2:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
