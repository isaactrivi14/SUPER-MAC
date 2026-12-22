#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for lucius_logo.py, the generator of the LUCIUS logo.

They check that the generation is deterministic and matches the committed files; that
every SVG parses, has a viewBox and no text, fonts or external references; that the ink
is a token of Áurea; and that the drawing is sound: the light never touches the world,
its thickness is the declared one and the symbol fills its box.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "lucius_logo.py"
MARCA = ROOT / "design" / "marca"

sys.path.insert(0, str(ROOT / "tools"))
import lucius_logo as logo  # noqa: E402

FORBIDDEN_TAGS = {"text", "tspan", "textPath", "font", "font-face", "style", "image",
                  "foreignObject", "script", "use", "a"}


def run_tool(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True,
                          text=True, encoding="utf-8", cwd=ROOT)


class Files(unittest.TestCase):
    def test_committed_files_are_up_to_date(self) -> None:
        result = run_tool("--check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_no_leftover_svg(self) -> None:
        self.assertEqual({p.name for p in MARCA.glob("*.svg")}, set(logo.FILES))

    def test_check_finds_changed_and_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "marca"
            shutil.copytree(MARCA, out)
            self.assertEqual(run_tool("--check", "--out", str(out)).returncode, 0)
            (out / "icono.svg").write_text("<svg/>", encoding="utf-8")
            (out / "simbolo-dia.svg").unlink()
            result = run_tool("--check", "--out", str(out))
            self.assertEqual(result.returncode, 1)
            self.assertIn("stale: icono.svg", result.stderr)
            self.assertIn("stale: simbolo-dia.svg", result.stderr)

    def test_svgs_are_self_contained(self) -> None:
        for filename, build in logo.FILES.items():
            with self.subTest(file=filename):
                source = build()
                self.assertEqual(source, build(), "the generation is not deterministic")
                root = ET.fromstring(source)
                box = [float(v) for v in root.attrib["viewBox"].split()]
                self.assertEqual(box, [0, 0, float(root.attrib["width"]), float(root.attrib["height"])])
                ids = {e.attrib["id"] for e in root.iter() if "id" in e.attrib}
                for element in root.iter():
                    self.assertNotIn(element.tag.split("}")[-1], FORBIDDEN_TAGS)
                    for name, value in element.attrib.items():
                        self.assertNotIn("href", name)
                        for ref in re.findall(r"url\(([^)]*)\)", value):
                            self.assertIn(ref.lstrip("#"), ids)

    def test_ink_is_a_token(self) -> None:
        tokens = (ROOT / "design" / "aurea" / "tokens" / "core.tokens.json").read_text(encoding="utf-8")
        palette = json.loads(tokens)["palette"]
        self.assertEqual(logo.TINTA.lower(), palette["dia"]["tinta"]["$value"]["hex"])
        self.assertEqual(logo.TINTA_CLARA.lower(), palette["noche"]["tinta-clara"]["$value"]["hex"])

    def test_one_ink_files_use_one_colour(self) -> None:
        for filename in ("simbolo-tinta.svg", "simbolo-16.svg", "logotipo-tinta.svg"):
            self.assertEqual(set(re.findall(r"#[0-9A-Fa-f]{6}", logo.FILES[filename]())), {logo.TINTA})
        for filename in ("simbolo-claro.svg", "logotipo-claro.svg"):
            self.assertEqual(set(re.findall(r"#[0-9A-Fa-f]{6}", logo.FILES[filename]())),
                             {logo.TINTA_CLARA})


class Drawing(unittest.TestCase):
    MARKS = {"symbol": logo.SIMBOLO, "small": logo.PEQUENO}

    def test_the_light_keeps_its_distance_and_thickness(self) -> None:
        for label, mark in self.MARKS.items():
            with self.subTest(mark=label):
                points = [p for polygon in mark.light_path().polygons(64) for p in polygon]
                distances = [math.hypot(*p) for p in points]
                self.assertAlmostEqual(min(distances), mark.world + mark.gap, delta=0.01 * mark.world)
                self.assertAlmostEqual(max(distances), mark.inner + mark.light, delta=0.01 * mark.world)
                self.assertAlmostEqual(mark.thickness(0.0), mark.light, places=6)

    def test_the_tips_are_as_thick_as_they_are_round(self) -> None:
        for label, mark in self.MARKS.items():
            with self.subTest(mark=label):
                x, y = mark.tip_centre
                self.assertAlmostEqual(math.hypot(x, y), mark.inner + mark.tip, places=6)
                self.assertAlmostEqual(math.hypot(x - mark.lift, y), mark.outer - mark.tip, places=6)

    def test_the_symbol_fills_its_box(self) -> None:
        for label, mark in self.MARKS.items():
            with self.subTest(mark=label):
                world, light = logo.symbol(mark, 10, 20, 100)
                boxes = [world.bounds(), light.bounds()]
                x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
                x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
                for value, expected in zip((x0, y0, x1, y1), (10, 20, 110, 120)):
                    self.assertAlmostEqual(value, expected, delta=0.05)

    def test_the_small_symbol_is_open_at_16_px(self) -> None:
        """At 16 px the ring between the world and the light keeps at least one pixel."""
        x0, _, x1, _ = logo.PEQUENO.frame()
        self.assertGreaterEqual(logo.PEQUENO.gap * 14 / (x1 - x0), 1.0)

    def test_the_name(self) -> None:
        letters = logo.name(0, 100, 100)
        self.assertEqual(len(letters), 6)
        boxes = [letter.bounds() for letter in letters]
        self.assertAlmostEqual(boxes[0][0], 0, places=6)       # the L starts at x
        self.assertAlmostEqual(boxes[0][1], 0, places=6)       # and has the cap height
        self.assertAlmostEqual(boxes[0][3], 100, places=6)     # over the baseline
        for left, right in zip(boxes, boxes[1:]):
            self.assertGreater(right[0], left[2])              # letters never touch
        dot = letters[3].polygons()[-1]                        # the dot of the i is a circle
        cx = sum(p[0] for p in dot) / len(dot)
        cy = sum(p[1] for p in dot) / len(dot)
        radii = [math.dist(p, (cx, cy)) for p in dot]
        self.assertLess(max(radii) - min(radii), 0.02)

    def test_the_lockup_fits_its_canvas(self) -> None:
        width, height, world, light, letters = logo.lockup(200)
        for path in (world, light, *letters):
            x0, y0, x1, y1 = path.bounds()
            self.assertGreaterEqual(min(x0, y0), 0)
            self.assertLessEqual(x1, width)
            self.assertLessEqual(y1, height)

    def test_the_colours_of_dawn_go_from_top_to_bottom(self) -> None:
        positions = [position for position, _ in logo.ALBA]
        self.assertEqual(positions, sorted(set(positions)))
        self.assertEqual((positions[0], positions[-1]), (0.0, 1.0))


if __name__ == "__main__":
    unittest.main()
