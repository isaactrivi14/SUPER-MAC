#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_boot.py, the generator of the boot screen.

They check that the pictures are the ones that Plymouth can paint without changing them
(opaque, over the colour of the screen), that the light comes out until it is the logo, that
nothing shows where a picture ends, and that the theme has every screen that Plymouth can ask
for.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import configparser
import contextlib
import io
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_boot as boot  # noqa: E402
import lucius_logo as logo  # noqa: E402


class Picture:
    """A PNG of the ones that the generator writes, back in pixels."""

    def __init__(self, data: bytes) -> None:
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        at, body = 8, b""
        while at < len(data):
            size, kind = struct.unpack(">I4s", data[at:at + 8])
            chunk = data[at + 8:at + 8 + size]
            assert struct.unpack(">I", data[at + 8 + size:at + 12 + size])[0] == zlib.crc32(kind + chunk)
            if kind == b"IHDR":
                self.width, self.height, depth, self.type = struct.unpack(">IIBB", chunk[:10])
                assert depth == 8
            body += chunk if kind == b"IDAT" else b""
            at += size + 12
        self.channels = {2: 3, 6: 4}[self.type]
        raw, stride = zlib.decompress(body), self.width * self.channels
        self.rows, above = [], bytes(stride)
        for y in range(self.height):
            row = raw[y * (stride + 1):(y + 1) * (stride + 1)]
            assert row[0] == 2
            above = bytes((a + b) & 255 for a, b in zip(row[1:], above))
            self.rows.append(above)

    def __getitem__(self, point: tuple) -> tuple:
        x, y = point
        return tuple(self.rows[y][x * self.channels:(x + 1) * self.channels])


def far(a: tuple, b: tuple) -> float:
    return max(abs(x - y) for x, y in zip(a, b))


class BootScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ground = boot.colour("background.base")
        steps = (0, round(boot.FRAMES * 0.25), boot.FRAMES // 2, boot.FRAMES - 1)
        cls.dark, cls.rising, cls.formed, cls.last = (Picture(boot.frame(i)) for i in steps)
        cls.all = (cls.dark, cls.rising, cls.formed, cls.last)

    def gold(self, picture: Picture) -> list:
        """The points of the light, which is the only thing with much red and little blue."""
        return [(x, y) for y in range(boot.SIZE) for x in range(boot.SIZE)
                if picture[x, y][0] > 200 and picture[x, y][2] < 130]

    def test_plymouth_paints_the_pictures_as_they_are(self) -> None:
        """It would apply a transparency twice when the picture is still, and once when it changes."""
        for picture in self.all:
            self.assertEqual((picture.width, picture.height, picture.type), (boot.SIZE, boot.SIZE, 2))

    def test_nothing_shows_where_the_pictures_end(self) -> None:
        end = boot.SIZE - 1
        for picture in self.all:
            for i in range(boot.SIZE):
                for point in ((i, 0), (i, end), (0, i), (end, i)):
                    self.assertEqual(picture[point], self.ground)

    def test_the_light_comes_out(self) -> None:
        sizes = [len(self.gold(picture)) for picture in self.all]
        self.assertLess(sizes[0], sizes[-1] * 0.05)
        self.assertLess(sizes[0], sizes[1])
        self.assertLess(sizes[1], sizes[2])
        # The first boot of a computer ends about here: the logo has to be whole.
        self.assertGreater(sizes[2], sizes[3] * 0.97)

    def test_the_last_picture_is_the_logo(self) -> None:
        x, y, scale = boot.WORLD
        self.assertLess(far(self.last[round(x), round(y)], boot.rgb(logo.TINTA_CLARA)), 2)
        gold = self.gold(self.last)
        x0, y0, x1, y1 = logo.SIMBOLO.light_path().bounds()
        self.assertAlmostEqual(max(x for x, _ in gold) + 1, x + x1 * scale, delta=1.5)
        self.assertAlmostEqual(min(y for _, y in gold), y + y0 * scale, delta=1.5)
        # The whole logo is in the middle, and as wide as it has to be.
        left = x - logo.SIMBOLO.world * scale
        self.assertAlmostEqual(left + x + x1 * scale, boot.SIZE, delta=0.5)
        self.assertAlmostEqual(x + x1 * scale - left, boot.SYMBOL, delta=0.5)

    def test_the_glow_has_no_bands(self) -> None:
        """Between two levels of a colour, the pixels of a cell mix both in proportion."""
        self.assertEqual(sorted(boot.THRESHOLDS), [(i + 0.5) / 64 for i in range(64)])
        for level in (12.0, 12.25, 12.5, 12.98):
            mean = sum(int(level + t) for t in boot.THRESHOLDS) / 64
            self.assertAlmostEqual(mean, level, delta=0.01)

    def test_turning_off_is_starting_backwards(self) -> None:
        links = boot.links()
        self.assertEqual(len(links), boot.FRAMES)
        self.assertEqual(links["shutdown-animation-01.png"], f"progress-{boot.FRAMES:02d}.png")
        self.assertEqual(links[f"shutdown-animation-{boot.FRAMES:02d}.png"], "progress-01.png")

    def test_the_password_has_its_pictures(self) -> None:
        """Plymouth does not show the theme if one of these is missing."""
        pictures = {name: Picture(data) for name, data in boot.dialog().items()}
        self.assertEqual(set(pictures), {"entry.png", "bullet.png", "lock.png"})
        for name, picture in pictures.items():
            self.assertEqual(picture.type, 6, name)
            self.assertEqual(picture[0, 0][3], 0, name)
            ink = [picture[x, y] for y in range(picture.height) for x in range(picture.width) if picture[x, y][3]]
            self.assertTrue(ink, name)
            self.assertEqual({point[:3] for point in ink}, {boot.rgb(logo.TINTA_CLARA)}, name)
        self.assertGreater(pictures["entry.png"].width, 10 * pictures["bullet.png"].width)

    def test_the_theme_has_every_screen(self) -> None:
        theme = configparser.ConfigParser(interpolation=None)
        theme.optionxform = str
        theme.read_string(boot.theme())
        self.assertEqual(theme["Plymouth Theme"]["ModuleName"], "two-step")
        screen = theme["two-step"]
        self.assertEqual(screen["ImageDir"], boot.INSTALLED)
        for key in ("BackgroundStartColor", "BackgroundEndColor"):
            self.assertEqual(screen[key], "0x%02x%02x%02x" % self.ground)
        # The bar can be told from the screen, and what is done, from the rest.
        ground, track, ink = (int(screen[key], 16) for key in
                              ("BackgroundStartColor", "ProgressBarBackgroundColor", "ProgressBarForegroundColor"))
        self.assertGreater((track >> 8 & 255) - (ground >> 8 & 255), 30)
        self.assertGreater((ink >> 8 & 255) - (track >> 8 & 255), 100)
        for mode in ("boot-up", "shutdown", "reboot", "updates", "system-upgrade", "firmware-upgrade", "system-reset"):
            self.assertIn(mode, theme)
        for mode in ("shutdown", "reboot"):
            self.assertEqual(theme[mode]["UseEndAnimation"], "true")
        for mode in ("updates", "system-upgrade", "firmware-upgrade", "system-reset"):
            self.assertEqual(theme[mode]["UseProgressBar"], "true")
            self.assertEqual(theme[mode]["SubTitle"], "Do not turn off your computer")

    def test_it_writes_the_theme(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(boot, "pictures", return_value={"progress-01.png": b"1"}):
            folder = Path(tmp) / "lucius"
            for _ in range(2):  # it can be run again over what it wrote
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    self.assertEqual(boot.main([str(folder)]), 0)
            self.assertIn("1 pictures and 24 links", said.getvalue())
            self.assertEqual((folder / "lucius.plymouth").read_text(encoding="utf-8"), boot.theme())
            self.assertEqual((folder / "progress-01.png").read_bytes(), b"1")
            self.assertEqual((folder / f"shutdown-animation-{boot.FRAMES}.png").read_bytes(), b"1")


if __name__ == "__main__":
    unittest.main()
