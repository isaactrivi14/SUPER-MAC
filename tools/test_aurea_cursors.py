# SPDX-License-Identifier: GPL-3.0-or-later
"""The cursors of LUCIUS: the names that programs ask for, where they point and what they are made of."""
from __future__ import annotations

import json
import math
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import aurea_cursors as pluma

# https://drafts.csswg.org/css-ui/#cursor, without `none` and `auto`.
CSS = """default context-menu help pointer progress wait cell crosshair text vertical-text alias copy move no-drop not-allowed grab grabbing
e-resize n-resize ne-resize nw-resize s-resize se-resize sw-resize w-resize ew-resize ns-resize nesw-resize nwse-resize col-resize row-resize
all-scroll zoom-in zoom-out""".split()
# What KWin and the applications of X11 still ask for by its old name.
OLD = "left_ptr hand1 hand2 xterm ibeam watch left_ptr_watch size_hor size_ver size_bdiag size_fdiag size_all split_h split_v openhand closedhand".split()
SVG = "{http://www.w3.org/2000/svg}"


def area(loop) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))) / 2


def pictures(data: bytes):
    magic, header, _, count = struct.unpack("<4s3I", data[:16])
    assert magic == b"Xcur" and header == 16
    for number in range(count):
        kind, size, place = struct.unpack("<3I", data[16 + 12 * number:28 + 12 * number])
        head = struct.unpack("<9I", data[place:place + 36])
        assert head[:4] == (36, kind, size, 1)
        wide, tall, x, y, delay = head[4:]
        yield size, wide, tall, (x, y), delay, data[place + 36:place + 36 + 4 * wide * tall]


class CursorsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cursors = pluma.cursors()
        cls.small = {name: list(pictures(pluma.xcursor(cursor, (24,)))) for name, cursor in cls.cursors.items()}

    def test_every_name_has_its_cursor_and_only_one(self) -> None:
        others = [other for cursor in self.cursors.values() for other in cursor.names]
        names = list(self.cursors) + others
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual([name for name in CSS + OLD if name not in names], [])

    def test_they_point_with_their_tip(self) -> None:
        for name in ("default", "pointer", "help", "copy", "progress"):
            with self.subTest(name):
                cursor = self.cursors[name]
                self.assertLess(abs(cursor.body(*cursor.spot)), 0.45, "the tip is not on the edge")
                x, y = cursor.spot
                self.assertGreater(cursor.body(x, y - 1), 0.5, "there is something over the tip")
        for name, cursor in self.cursors.items():
            self.assertTrue(all(0 < value < pluma.CANVAS for value in cursor.spot), name)

    def test_they_are_seen_over_light_and_over_dark(self) -> None:
        for name, moments in self.small.items():
            with self.subTest(name):
                _, wide, tall, _, _, data = moments[0]
                pixels = [data[place:place + 4] for place in range(0, len(data), 4)]
                self.assertEqual(len(pixels), wide * tall)
                light = sum(1 for b, g, r, a in pixels if a > 200 and r + g + b > 560)
                dark = sum(1 for b, g, r, a in pixels if a > 130 and r + g + b < 260)
                self.assertGreater(light, 12, "it would be lost over something dark")
                self.assertGreater(dark, 12, "it would be lost over something light")

    def test_the_files_of_x11_are_well_made(self) -> None:
        for name, moments in self.small.items():
            with self.subTest(name):
                self.assertEqual(len(moments), pluma.FRAMES // 2 if self.cursors[name].turning else 1)
                for size, wide, tall, (x, y), delay, data in moments:
                    self.assertEqual((size, wide, tall, len(data)), (24, 32, 32, 4 * 32 * 32))
                    self.assertTrue(x < wide and y < tall)
                    self.assertEqual(delay > 0, len(moments) > 1)
                    self.assertTrue(all(max(data[i:i + 3]) <= data[i + 3] + 1 for i in range(0, len(data), 4)), "not multiplied by its alpha")

    def test_the_light_goes_around_without_a_jump(self) -> None:
        frames = [moment[-1] for moment in self.small["wait"]]
        steps = [sum(abs(a - b) for a, b in zip(one, two)) for one, two in zip(frames, frames[1:] + frames[:1])]
        self.assertGreater(min(steps), 0)
        self.assertLess(max(steps), 2 * min(steps))

    def test_the_edges_are_the_ones_of_the_shape(self) -> None:
        self.assertAlmostEqual(area(pluma.trace(pluma.circle(16, 16, 9))[0]), math.pi * 81, delta=0.5)
        loops = pluma.trace(pluma.ring(16, 16, 8, 1))
        self.assertEqual(len(loops), 2)
        self.assertAlmostEqual(abs(area(loops[0]) - area(loops[1])), math.pi * (81 - 49), delta=0.5)
        self.assertEqual(len(pluma.trace(pluma.union(pluma.circle(8, 8, 3), pluma.circle(24, 24, 3)))), 2)

    def test_the_drawings_use_nothing_that_qt_does_not_know(self) -> None:
        """KWin draws them with QtSvg: SVG Tiny, without filters, that it would draw blurred."""
        for name in ("default", "pointer", "not-allowed", "progress"):
            with self.subTest(name):
                frames = pluma.svg(self.cursors[name])
                self.assertEqual(len(frames), pluma.FRAMES if self.cursors[name].turning else 1)
                root = ElementTree.fromstring(frames[0])
                self.assertEqual({item.tag.replace(SVG, "") for item in root.iter()}, {"svg", "linearGradient", "stop", "path"})
                self.assertLess(len(frames[0]), 40_000)

    def test_the_theme_has_what_kwin_reads(self) -> None:
        only = {name: self.cursors[name] for name in ("default", "wait")}
        with tempfile.TemporaryDirectory() as folder:
            pluma.write(Path(folder), only_svg=True, names=list(only))
            pluma.write(Path(folder), only_svg=True, names=list(only))  # twice, as when the image is built again
            scalable = Path(folder) / "pluma/cursors_scalable"
            for name, cursor in only.items():
                entries = json.loads((scalable / name / "metadata.json").read_text(encoding="utf-8"))
                self.assertTrue(all((scalable / name / entry["filename"]).is_file() for entry in entries))
                self.assertEqual({(entry["nominal_size"], entry["hotspot_x"], entry["hotspot_y"]) for entry in entries}, {(24, *cursor.spot)})
                for other in cursor.names:
                    self.assertEqual((scalable / other).resolve(), (scalable / name).resolve())
            self.assertIn("Inherits=Breeze_Light", (Path(folder) / "pluma/index.theme").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
