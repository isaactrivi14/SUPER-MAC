#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the boot screen of LUCIUS for Plymouth: the first light comes out behind the world.

It writes a theme for the two-step plugin, the one that Fedora uses and that is already in
the first moments of the boot:

- progress-*.png: the light comes out while the system starts, until it is the logo;
- shutdown-animation-*.png: the same pictures backwards (links), so that it hides at the end;
- entry.png, bullet.png and lock.png: what asks for the password of an encrypted disk;
- lucius.plymouth: where everything goes, and the colours.

The shapes are the ones of tools/lucius_logo.py and the colours, the ones of Áurea Noche, so
the boot, the login and the logo cannot drift apart. The pictures are computed pixel by pixel
while the image is built (image/build/70-boot-screen.sh): nothing else is needed, it takes a
few seconds, and the repository does not carry them.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/aurea_boot.py /tmp/lucius
"""
from __future__ import annotations

import argparse
import math
import string
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lucius_logo as logo  # noqa: E402
from aurea_build import LICENSE, SPDX, Look  # noqa: E402

INSTALLED = "/usr/share/plymouth/themes/lucius"

SIZE = 360       # side of the pictures, in pixels: the glow fades out before their edge
SYMBOL = 120     # width of the finished logo; the splash of the session draws it at 112
FRAMES = 24      # Plymouth mixes each picture with the next one
FORMED = 0.5     # part of the boot after which the light is out. The first boot of a computer
                 # does not know how long it takes, and it ends about there
CELL = 4         # the glow is soft, so it is computed every few pixels and interpolated

# The glow, from far to near: the violet and the rose of the dawn, and the gold of the light.
GLOW = ((0.0, (0x6A, 0x4A, 0xA8)), (0.22, (0xC8, 0x78, 0xA6)), (0.55, (0xFF, 0xAE, 0x58)), (1.0, (0xFF, 0xD3, 0x5C)))
GLOW_ALPHA = 0.62


# ------------------------------------------------------------------------------- png

def png(width: int, height: int, data: bytes) -> bytes:
    """A picture in RGB or in RGBA. Every row is stored as the difference with the one above."""
    channels = len(data) // (width * height)
    stride = width * channels
    rows, above = [], bytes(stride)
    for y in range(height):
        row = data[y * stride:(y + 1) * stride]
        rows.append(b"\2" + bytes((a - b) & 255 for a, b in zip(row, above)))
        above = row

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    header = struct.pack(">IIBBBBB", width, height, 8, {3: 2, 4: 6}[channels], 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------------------- light

def ease(t: float) -> float:
    """Slow, fast and slow again, from 0 to 1."""
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ramp(stops: tuple, t: float) -> tuple:
    for (a, low), (b, high) in zip(stops, stops[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            return tuple(x + (y - x) * k for x, y in zip(low, high))
    return stops[-1][1]


def rgb(colour: str) -> tuple:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def eclipse(rise: float) -> logo.Eclipse:
    """The logo with its light part of the way out."""
    mark = logo.SIMBOLO
    return replace(mark, light=mark.light * rise, grow=mark.grow * rise,
                   tip=min(mark.tip, mark.light * rise * 0.2))


def glow(mark: logo.Eclipse, scale: float, side: int) -> list:
    """How bright the air around the light is, in a grid of side + 1 points, from 0 to 1."""
    x, y = mark.tip_centre
    reach = math.atan2(y, x)
    points = []
    for i in range(13):
        angle = reach * (i / 6 - 1)
        depth = mark.thickness(angle)
        weight = depth / logo.SIMBOLO.light
        if weight > 0:
            radius = mark.inner + depth / 2
            points.append((radius * math.cos(angle), radius * math.sin(angle), weight))
    corner = (SIZE / 2 - WORLD[0], SIZE / 2 - WORLD[1])
    out = []
    for j in range(side + 1):
        for i in range(side + 1):
            # From the centre of the world, along the axis of the light and across it.
            px, py = i * CELL - SIZE / 2 + corner[0], j * CELL - SIZE / 2 + corner[1]
            u, v = (px - py) * math.sqrt(0.5) / scale, (px + py) * math.sqrt(0.5) / scale
            total = 0.0
            for a, b, weight in points:
                d = math.hypot(u - a, v - b)
                total += weight * (0.13 * math.exp(-(d / 10.5) ** 2) + 0.075 * math.exp(-d / 17.0))
            edge = max(abs(i * CELL / SIZE - 0.5), abs(j * CELL / SIZE - 0.5)) * 2
            out.append(min(1.0, total) * (1 - ease((edge - 0.72) / 0.28)))
    return out


def _world() -> tuple:
    """Centre of the world in the picture, with the finished logo in the middle."""
    x0, y0, x1, y1 = logo.SIMBOLO.frame()
    k = SYMBOL / (x1 - x0)
    return SIZE / 2 - (x0 + x1) / 2 * k, SIZE / 2 - (y0 + y1) / 2 * k, k


WORLD = _world()


def _thresholds() -> list:
    """An ordered dithering of 8 by 8 pixels, from 0 to 1: the glow is so dark that, without it,
    the levels of a colour would show as bands."""
    out = []
    for y in range(8):
        for x in range(8):
            value = 0
            for bit in range(3):
                value |= ((y >> (2 - bit)) & 1) << (2 * bit) | (((x ^ y) >> (2 - bit)) & 1) << (2 * bit + 1)
            out.append((value + 0.5) / 64)
    return out


THRESHOLDS = _thresholds()


def mix(below: tuple, above: tuple, opacity: float) -> tuple:
    return tuple(a + (b - a) * opacity for a, b in zip(below, above))


def picture(progress: float, ground: tuple) -> bytes:
    """The boot screen when this part of the boot is done, in RGB, over the colour of the screen.

    It is opaque because Plymouth 26 draws a still picture of the progress with its transparency
    applied twice, and one that is changing, once: the glow would go down after every step.
    """
    out = ease(progress / FORMED)
    mark = eclipse(0.07 + 0.93 * out)
    cx, cy, k = WORLD
    # The world is dark until the light comes.
    world = mix(ground, rgb(logo.TINTA_CLARA), 0.16 + 0.84 * ease(progress / FORMED * 1.1))
    near, far = rgb(logo.LUZ_NOCHE[0]), rgb(logo.LUZ_NOCHE[1])
    x0, y0, x1, _ = logo.SIMBOLO.light_path().bounds()
    start, end = max(x1, -y0) * 0.86 * math.sqrt(2), -logo.SIMBOLO.world * 0.5 * math.sqrt(2)
    tx, ty = mark.tip_centre
    side = SIZE // CELL
    air = glow(mark, k, side)
    strength = GLOW_ALPHA * (0.7 + 0.3 * progress)
    half = math.sqrt(0.5) / k
    data = bytearray(bytes(ground) * (SIZE * SIZE))
    for j in range(SIZE):
        fy = (j + 0.5) / CELL
        gj = min(side - 1, int(fy))
        fy -= gj
        above, below = air[gj * (side + 1):(gj + 1) * (side + 1)], air[(gj + 1) * (side + 1):(gj + 2) * (side + 1)]
        dy = j + 0.5 - cy
        for i in range(SIZE):
            dx = i + 0.5 - cx
            r = math.hypot(dx, dy) / k
            inside = min(1.0, max(0.0, 0.5 - (r - mark.world) * k))
            colour = ground
            if inside < 1:
                fx = (i + 0.5) / CELL
                gi = min(side - 1, int(fx))
                fx -= gi
                g = ((above[gi] * (1 - fx) + above[gi + 1] * fx) * (1 - fy)
                     + (below[gi] * (1 - fx) + below[gi + 1] * fx) * fy)
                if g > 0:
                    colour = mix(colour, ramp(GLOW, g), strength * g)
                if mark.inner - 1 < r < mark.outer + mark.lift + 1:
                    u, v = (dx - dy) * half, abs(dx + dy) * half
                    if u * ty >= v * tx:
                        d = max(mark.inner - r, math.hypot(u - mark.lift, v) - mark.outer)
                    else:
                        d = math.hypot(u - tx, v - ty) - mark.tip
                    light = min(1.0, max(0.0, 0.5 - d * k))
                    if light > 0:
                        colour = mix(colour, mix(near, far, min(1.0, max(0.0, (start - u) / (start - end)))), light)
            if inside > 0:
                colour = mix(colour, world, inside)
            if colour is not ground:
                at, threshold = (j * SIZE + i) * 3, THRESHOLDS[(j % 8) * 8 + i % 8]
                data[at:at + 3] = bytes(int(c + threshold) for c in colour)
    return bytes(data)


# ------------------------------------------------------------------------------- password

def rounded(x: float, y: float, w: float, h: float, r: float) -> float:
    """Distance from a point, relative to the centre, to a rounded rectangle."""
    dx, dy = abs(x) - w / 2 + r, abs(y) - h / 2 + r
    return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r


def flat(width: int, height: int, colour: tuple, alpha_at) -> bytes:
    """A picture of one colour whose opacity depends on the point."""
    data = bytearray()
    for j in range(height):
        for i in range(width):
            data += bytes((*colour, int(min(1.0, max(0.0, alpha_at(i + 0.5, j + 0.5))) * 255 + 0.5)))
    return bytes(data)


def cover(distance: float) -> float:
    return min(1.0, max(0.0, 0.5 - distance))


def dialog() -> dict:
    ink = rgb(logo.TINTA_CLARA)

    def entry(x: float, y: float) -> float:
        d = rounded(x - 150, y - 20, 300, 40, 20)
        return cover(d) * 0.10 + cover(abs(d + 0.75) - 0.75) * 0.30

    def bullet(x: float, y: float) -> float:
        return cover(math.hypot(x - 7, y - 7) - 4)

    def lock(x: float, y: float) -> float:
        body = rounded(x - 13, y - 25, 20, 15, 4)
        arc = abs(math.hypot(x - 13, y - 14.5) - 6) - 1.1 if y < 14.5 else abs(abs(x - 13) - 6) - 1.1
        shackle = max(arc, y - 19)
        return cover(min(body, shackle)) * 0.86

    return {
        "entry.png": png(300, 40, flat(300, 40, ink, entry)),
        "bullet.png": png(14, 14, flat(14, 14, ink, bullet)),
        "lock.png": png(40, 40, flat(40, 40, ink, lock)),
    }


# ------------------------------------------------------------------------------- theme

THEME = string.Template("""\
# $spdx: $license
# Generated by tools/aurea_boot.py from the logo and the Áurea tokens; do not edit.
#
# The updates have no percentage: Plymouth writes it right under the pictures, and the title
# goes at a part of the height of the screen, so on many screens they would overlap.
[Plymouth Theme]
Name=LUCIUS
Description=The first light comes out from behind the world
ModuleName=two-step

[two-step]
ImageDir=$folder
Font=Inter 12
TitleFont=Inter 26
HorizontalAlignment=.5
VerticalAlignment=.46
DialogHorizontalAlignment=.5
DialogVerticalAlignment=.5
TitleHorizontalAlignment=.5
TitleVerticalAlignment=.64
BackgroundStartColor=$background
BackgroundEndColor=$background
ProgressBarHorizontalAlignment=.5
ProgressBarVerticalAlignment=.72
ProgressBarWidth=240
ProgressBarHeight=4
ProgressBarBackgroundColor=$track
ProgressBarForegroundColor=$ink
Transition=merge-fade
TransitionDuration=.35
ProgressFunction=wwoods
ShowAnimationPercent=1
MessageBelowAnimation=true

[boot-up]
UseEndAnimation=false

[shutdown]
UseEndAnimation=true

[reboot]
UseEndAnimation=true

[updates]
SuppressMessages=true
UseAnimation=true
UseEndAnimation=false
UseProgressBar=true
Title=Installing Updates...
SubTitle=Do not turn off your computer

[system-upgrade]
SuppressMessages=true
UseAnimation=true
UseEndAnimation=false
UseProgressBar=true
Title=Upgrading System...
SubTitle=Do not turn off your computer

[firmware-upgrade]
SuppressMessages=true
UseAnimation=true
UseEndAnimation=false
UseProgressBar=true
Title=Upgrading Firmware...
SubTitle=Do not turn off your computer

[system-reset]
SuppressMessages=true
UseAnimation=true
UseEndAnimation=false
UseProgressBar=true
Title=Resetting System...
SubTitle=Do not turn off your computer
""")


def colour(path: str) -> tuple:
    """A colour of Áurea Noche, in levels from 0 to 255."""
    return tuple(round(v * 255) for v in Look.of("noche").rgb(path))


def theme() -> str:
    ground, ink = colour("background.base"), colour("text.primary")
    colours = {"background": ground, "ink": ink, "track": tuple(round(c) for c in mix(ground, ink, 0.2))}
    return THEME.substitute(spdx=SPDX, license=LICENSE, folder=INSTALLED,
                            **{name: "0x%02x%02x%02x" % value for name, value in colours.items()})


def frame(i: int) -> bytes:
    """One of the pictures of the progress, from 0 to FRAMES - 1."""
    return png(SIZE, SIZE, picture(i / (FRAMES - 1), colour("background.base")))


def pictures() -> dict:
    """What Plymouth finds by its name in the folder of the theme."""
    with ProcessPoolExecutor() as pool:
        frames = pool.map(frame, range(FRAMES))
    return {**dialog(), **{f"progress-{i:02d}.png": data for i, data in enumerate(frames, 1)}}


def links() -> dict:
    """Turning off is starting backwards."""
    return {f"shutdown-animation-{i + 1:02d}.png": f"progress-{FRAMES - i:02d}.png" for i in range(FRAMES)}


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draw the boot screen of LUCIUS for Plymouth.")
    parser.add_argument("folder", type=Path, help=f"where to write the theme; the system has it in {INSTALLED}")
    folder = parser.parse_args(argv).folder
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lucius.plymouth").write_text(theme(), encoding="utf-8")
    files = pictures()
    for name, data in files.items():
        (folder / name).write_bytes(data)
    for name, target in links().items():
        (folder / name).unlink(missing_ok=True)
        (folder / name).symlink_to(target)
    print(f"{len(files)} pictures and {len(links())} links in {folder}: {sum(map(len, files.values())) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
