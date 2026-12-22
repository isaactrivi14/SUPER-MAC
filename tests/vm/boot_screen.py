#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Look for the boot screen of LUCIUS while a QEMU virtual machine starts or turns off.

Usage: boot_screen.py QMP_SOCKET FOLDER NAME SECONDS

It looks at the screen twice a second, for SECONDS at most: the boot screen is there when the
ground has the colour of the theme and the light of the logo is in the middle (the theme:
tools/aurea_boot.py). It leaves in FOLDER two pictures, NAME-1.png and NAME-2.png: when the
light is seen for the first time, and the last one before the screen changes. It says from
when to when, in seconds since it began to look, and how big the light was; without a boot
screen the exit status is 1. Needs QEMU 7.1 or newer. Standard library only.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qmp import Machine  # noqa: E402

GROUND = (12, 16, 36)  # background.base of Áurea Noche
ENOUGH = 40  # points of light: at the beginning it is only a thin line
EVERY = 0.5  # seconds between two pictures
GONE = 6  # seconds without it that mean that it is over: the screen goes black for a moment
          # when the driver of the graphics card takes it
AROUND = 240  # half of the side of the square where the logo is, with some more


def look(picture: bytes) -> int:
    """The points of light in a picture (PPM), or 0 if the ground is not the one of the theme."""
    head, size, depth, data = picture.split(b"\n", 3)
    if head != b"P6" or depth != b"255":
        raise ValueError("this is not a picture of the screen")
    width, height = (int(number) for number in size.split())
    corners = (0, 3 * (width - 1), 3 * width * (height - 1), 3 * (width * height - 1))
    if any(abs(data[corner + i] - GROUND[i]) > 3 for corner in corners for i in range(3)):
        return 0
    left, right = max(0, width // 2 - AROUND), min(width, width // 2 + AROUND)
    middle, light = round(height * 0.46), 0
    for y in range(max(0, middle - AROUND), min(height, middle + AROUND)):
        row = data[3 * (y * width + left):3 * (y * width + right)]
        light += sum(1 for r, g, b in zip(row[0::3], row[1::3], row[2::3]) if r > 235 and 125 < g < 230 and b < 120)
    return light


def main(arguments: list) -> int:
    if len(arguments) != 4:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    folder, name, seconds = Path(arguments[1]), arguments[2], float(arguments[3])
    start, seen = time.monotonic(), []
    screen, last = folder / f"{name}.ppm", folder / f"{name}-2.png"
    try:
        machine = Machine(arguments[0])
        while (now := time.monotonic() - start) < seconds and not (seen and now - seen[-1][0] > GONE):
            try:
                machine.command("screendump", {"filename": str(screen)})
                light = look(screen.read_bytes())
            except RuntimeError:  # there is no screen yet
                light = 0
            if light >= ENOUGH:
                seen.append((now, light))
                machine.screenshot(str(last if len(seen) > 1 else folder / f"{name}-1.png"))
            time.sleep(max(0.0, now + EVERY - (time.monotonic() - start)))
    except (OSError, ValueError):
        pass  # the machine is off: that is how it ends when it turns off
    screen.unlink(missing_ok=True)
    if not seen:
        print(f"BOOT-SCREEN {name}: not seen in {time.monotonic() - start:.0f} s")
        return 1
    lights = [light for _, light in seen]
    print(f"BOOT-SCREEN {name}: from {seen[0][0]:.0f} s to {seen[-1][0]:.0f} s, with {min(lights)} to {max(lights)} points of light")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
