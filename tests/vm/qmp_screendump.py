#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Save a PNG screenshot of a running QEMU virtual machine through its QMP socket.

Usage: qmp_screendump.py QMP_SOCKET OUTPUT.png

Needs QEMU 7.1 or newer (PNG support in screendump). Standard library only.
"""
from __future__ import annotations

import json
import socket
import sys


def main(socket_path: str, png_path: str) -> int:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(30)
        sock.connect(socket_path)
        stream = sock.makefile("rw", encoding="utf-8", newline="\n")
        json.loads(stream.readline())  # greeting

        def command(name: str, arguments: dict | None = None) -> object:
            message: dict = {"execute": name}
            if arguments:
                message["arguments"] = arguments
            stream.write(json.dumps(message) + "\n")
            stream.flush()
            while True:
                reply = json.loads(stream.readline())
                if "return" in reply:
                    return reply["return"]
                if "error" in reply:
                    raise RuntimeError(f"{name}: {reply['error']}")
                # Anything else is an asynchronous event: skip it.

        command("qmp_capabilities")
        command("screendump", {"filename": png_path, "format": "png"})
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__.strip().splitlines()[2])
    sys.exit(main(sys.argv[1], sys.argv[2]))
