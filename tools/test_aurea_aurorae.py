#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for aurea_aurorae.py, the generator of the LUCIUS window decoration.

They check that the generation is deterministic and matches the committed files under
theme/aurorae/, that --check catches stale files, that every SVG parses and has the
element ids Aurorae looks up, that the frame pieces fit together the way KSvg's FrameSvg
needs, that the rc files carry the layout keys, that the padding holds the whole shadow
and that the lights and titles keep the contrast of the tokens in every state.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 -m unittest discover -s tools -v
"""
from __future__ import annotations

import configparser
import contextlib
import io
import math
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurea_aurorae as aa  # noqa: E402
import check_contrast as cc  # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
GENERAL_KEYS = ("ActiveTextColor", "InactiveTextColor", "TitleAlignment", "TitleVerticalAlignment",
                "Animation", "DecorationPosition", "ButtonGroupHover")
LAYOUT_KEYS = ("BorderLeft", "BorderRight", "BorderBottom", "BorderTop", "TitleEdgeTop", "TitleEdgeBottom",
               "TitleEdgeLeft", "TitleEdgeRight", "TitleEdgeTopMaximized", "TitleEdgeBottomMaximized",
               "TitleEdgeLeftMaximized", "TitleEdgeRightMaximized", "TitleBorderLeft", "TitleBorderRight",
               "TitleHeight", "ButtonWidth", "ButtonHeight", "ButtonSpacing", "ButtonMarginTop",
               "ButtonMarginTopMaximized", "ExplicitButtonSpacer", "PaddingLeft", "PaddingRight",
               "PaddingTop", "PaddingBottom")


def read_rc(text: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(interpolation=None, comment_prefixes=("#",))
    parser.optionxform = str  # KConfig keys are case-sensitive
    parser.read_string(text)
    return parser


def groups(root: ET.Element) -> dict:
    return {g.get("id"): g for g in root.iter(f"{SVG}g") if g.get("id")}


def bounds(group: ET.Element) -> tuple:
    """The transparent rectangle that opens every piece and sets its bounds."""
    first = list(group)[0]
    assert first.tag == f"{SVG}rect" and first.get("fill-opacity") == "0", group.get("id")
    x, y, w, h = (float(first.get(k)) for k in ("x", "y", "width", "height"))
    return x, y, x + w, y + h


def points(element: ET.Element) -> list:
    """Extreme points of a shape, enough to know whether it stays inside a rectangle."""
    tag = element.tag.replace(SVG, "")
    if tag == "rect":
        x, y, w, h = (float(element.get(k)) for k in ("x", "y", "width", "height"))
        return [(x, y), (x + w, y + h)]
    if tag in ("circle", "ellipse"):
        cx, cy = float(element.get("cx")), float(element.get("cy"))
        rx = float(element.get("r") or element.get("rx"))
        ry = float(element.get("r") or element.get("ry"))
        return [(cx - rx, cy - ry), (cx + rx, cy + ry)]
    if tag == "path":
        out = []
        for command in re.findall(r"[MLA][^MLAZ]*", element.get("d")):
            values = [float(v) for v in NUMBER.findall(command)]
            out.append((values[-2], values[-1]))  # the end point of M, L and A
        return out
    raise AssertionError(f"unexpected element {tag}")


class GeneratorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = aa.generate()

    def svg(self, path: str) -> ET.Element:
        return ET.fromstring(self.files[path])

    def test_generation_is_deterministic(self) -> None:
        self.assertEqual(aa.generate(), self.files)

    def test_committed_files_are_up_to_date(self) -> None:
        self.assertEqual(aa.stale(), [], "run python3 tools/aurea_aurorae.py and commit the result")

    def test_check_mode_reports_stale_and_extra_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            quiet = contextlib.redirect_stdout(io.StringIO())
            with quiet:
                self.assertEqual(aa.main(["--out", str(out)]), 0)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(aa.main(["--check", "--out", str(out)]), 0)
            target = out / "lucius-dia" / "close.svg"
            target.write_bytes(target.read_bytes().replace(b"#f26d7d", b"#ff0000"))
            report = io.StringIO()
            with contextlib.redirect_stdout(report):
                self.assertEqual(aa.main(["--check", "--out", str(out)]), 1)
            self.assertIn("lucius-dia/close.svg (differs)", report.getvalue())
            (out / "lucius-noche" / "help.svg").write_text("<svg/>", encoding="utf-8")
            self.assertIn("lucius-noche/help.svg (not generated)", aa.stale(out))
            with contextlib.redirect_stdout(io.StringIO()):
                aa.main(["--out", str(out)])
            self.assertEqual(aa.stale(out), [])

    def test_every_theme_has_its_files(self) -> None:
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            expected = {"decoration.svg", "close.svg", "minimize.svg", "maximize.svg", "restore.svg",
                        f"{name}rc", "metadata.desktop"}
            present = {path.split("/", 1)[1] for path in self.files if path.startswith(name + "/")}
            self.assertEqual(present, expected, name)

    def test_metadata_names_the_theme(self) -> None:
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            meta = read_rc(self.files[f"{name}/metadata.desktop"].decode("utf-8"))
            self.assertEqual(meta["Desktop Entry"]["Name"], aa.variant_label(theme, profile))
            self.assertEqual(meta["Desktop Entry"]["X-KDE-PluginInfo-Name"], name)

    def test_rc_files_carry_the_layout(self) -> None:
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            rc = read_rc(self.files[f"{name}/{name}rc"].decode("utf-8"))
            for key in GENERAL_KEYS:
                self.assertIn(key, rc["General"], f"{name}: [General] {key}")
            for key in LAYOUT_KEYS:
                self.assertIn(key, rc["Layout"], f"{name}: [Layout] {key}")
                int(rc["Layout"][key])
            layout = {key: int(value) for key, value in rc["Layout"].items()}
            tokens = cc.build(theme, profile)
            for key, path in (("ActiveTextColor", "color.text.primary"),
                              ("InactiveTextColor", "color.text.secondary" if profile else "color.text.on-glass")):
                expected = ",".join(str(round(c * 255)) for c in tokens[path]["value"]["components"])
                self.assertEqual(rc["General"][key], expected, f"{name}: {key}")
            # Three 13 px lights, 8 px apart, the first one 20 px from the window edge.
            self.assertEqual(layout["ButtonWidth"] - aa.LIGHT_DIAMETER, aa.LIGHT_GAP)
            self.assertEqual(layout["TitleEdgeLeft"] + (layout["ButtonWidth"] - aa.LIGHT_DIAMETER) / 2,
                             aa.LIGHT_INSET)
            self.assertEqual(layout["ExplicitButtonSpacer"], 3 * layout["ButtonWidth"])
            self.assertEqual(layout["ButtonHeight"], layout["TitleHeight"])
            self.assertEqual(layout["TitleHeight"] % aa.GRID, 0)
            self.assertEqual(rc["General"]["ButtonGroupHover"], "true")

    def test_padding_holds_the_whole_shadow(self) -> None:
        """Every layer fades out (3σ, with σ = blur / 2) before the edge of the padding."""
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            layout = read_rc(self.files[f"{name}/{name}rc"].decode("utf-8"))["Layout"]
            tokens = cc.build(theme, profile)
            for path in ("shadow.window.active", "shadow.window.inactive"):
                for layer in tokens[path]["value"]:
                    reach = 1.5 * layer["blur"]["value"] + layer["spread"]["value"]
                    dx, dy = layer["offsetX"]["value"], layer["offsetY"]["value"]
                    self.assertGreaterEqual(int(layout["PaddingLeft"]), reach - dx, f"{name} {path}")
                    self.assertGreaterEqual(int(layout["PaddingRight"]), reach + dx, f"{name} {path}")
                    self.assertGreaterEqual(int(layout["PaddingTop"]), reach - dy, f"{name} {path}")
                    self.assertGreaterEqual(int(layout["PaddingBottom"]), reach + dy, f"{name} {path}")

    def test_decoration_pieces_fit_together(self) -> None:
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            root = self.svg(f"{name}/decoration.svg")
            found = groups(root)
            self.assertIsNotNone(root.find(f".//{SVG}rect[@id='hint-stretch-borders']"), name)
            layout = read_rc(self.files[f"{name}/{name}rc"].decode("utf-8"))["Layout"]
            pad = [int(layout[k]) for k in ("PaddingLeft", "PaddingTop", "PaddingRight", "PaddingBottom")]
            sizes = {}
            for prefix in ("decoration", "decoration-inactive"):
                box = {piece: bounds(found[f"{prefix}-{piece}"]) for piece in aa.PIECES}
                size = {piece: (b[2] - b[0], b[3] - b[1]) for piece, b in box.items()}
                # FrameSvg reads the margins from the edges: each column and row shares them.
                for column in (("topleft", "left", "bottomleft"), ("topright", "right", "bottomright")):
                    self.assertEqual(len({size[p][0] for p in column}), 1, f"{name} {prefix} {column}")
                for row in (("topleft", "top", "topright"), ("bottomleft", "bottom", "bottomright")):
                    self.assertEqual(len({size[p][1] for p in row}), 1, f"{name} {prefix} {row}")
                # The pieces tile the frame without gaps.
                self.assertEqual(box["topleft"][2], box["top"][0])
                self.assertEqual(box["top"][2], box["topright"][0])
                self.assertEqual(box["topleft"][3], box["left"][1])
                self.assertEqual(box["left"][3], box["bottomleft"][1])
                margins = (size["left"][0], size["top"][1], size["right"][0], size["bottom"][1])
                for value in margins:
                    self.assertEqual(value % aa.GRID, 0, f"{name} {prefix}: {margins}")
                # The title bar fits in the top row; the corners reach past the 20 px radius.
                self.assertGreaterEqual(margins[1] - pad[1], int(layout["TitleHeight"]), name)
                self.assertGreaterEqual(margins[0] - pad[0], cc.build(theme, profile)["radius.window"]
                                        ["value"]["value"], name)
                self.assertGreaterEqual(margins[3] - pad[3], int(layout["BorderBottom"]), name)
                sizes[prefix] = margins
                for piece in aa.PIECES:
                    x0, y0, x1, y1 = box[piece]
                    for element in list(found[f"{prefix}-{piece}"])[1:]:
                        for x, y in points(element):
                            self.assertTrue(x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6,
                                            f"{name} {prefix}-{piece}: ({x}, {y}) outside {box[piece]}")
            self.assertEqual(sizes["decoration"], sizes["decoration-inactive"], name)
            for prefix in ("decoration-maximized", "decoration-maximized-inactive"):
                x0, y0, x1, y1 = bounds(found[f"{prefix}-center"])
                self.assertEqual(y1 - y0, int(layout["TitleHeight"]), f"{name} {prefix}")

    def test_the_title_bar_is_glass(self) -> None:
        """KWin blurs what is behind the mask, and only the glass is there: neither the shadow nor
        the outline of the window. The materials of Luz pura are solid."""
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            found = groups(self.svg(f"{name}/decoration.svg"))
            layout = read_rc(self.files[f"{name}/{name}rc"].decode("utf-8"))["Layout"]
            opacity = cc.build(theme, profile)["color.surface.glass"]["value"].get("alpha", 1)
            for state in ("decoration-maximized-center", "decoration-maximized-inactive-center"):
                self.assertAlmostEqual(float(list(found[state])[1].get("fill-opacity", "1")), opacity, 3, f"{name} {state}")
            if profile:
                self.assertEqual(opacity, 1, name)
                self.assertFalse([piece for piece in found if piece.startswith("mask")], name)
                continue
            self.assertLess(opacity, 1, name)
            for prefix in ("decoration", "decoration-inactive"):
                x0, y0, x1, y1 = bounds(found[f"{prefix}-top"])
                edge = y0 + int(layout["PaddingTop"])
                below = []
                for element in list(found[f"{prefix}-top"])[1:]:
                    ends = [y for _, y in points(element)]
                    if max(ends) > edge + 0.01 and min(ends) < edge + aa.TITLE_HEIGHT - 0.01:
                        below.append(element)
                self.assertEqual(len(below), 2 if prefix == "decoration" else 1, f"{name} {prefix}: the bar, and its highlight")
            for piece in aa.PIECES:
                frame, mask = bounds(found[f"decoration-{piece}"]), bounds(found[f"mask-{piece}"])
                self.assertEqual((frame[2] - frame[0], frame[3] - frame[1]), (mask[2] - mask[0], mask[3] - mask[1]), f"{name} {piece}")
                for element in list(found[f"mask-{piece}"])[1:]:
                    self.assertEqual((element.get("fill"), element.get("fill-opacity")), ("#000000", None), f"{name} mask-{piece}")
                    for x, y in points(element):
                        self.assertTrue(mask[0] <= x <= mask[2] and mask[1] <= y <= mask[3], f"{name} mask-{piece}")

    def test_buttons_have_every_state(self) -> None:
        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            layout = read_rc(self.files[f"{name}/{name}rc"].decode("utf-8"))["Layout"]
            for kind in aa.BUTTON_FILES:
                found = groups(self.svg(f"{name}/{kind}.svg"))
                for state in aa.STATES:
                    group = found.get(f"{state}-center")
                    self.assertIsNotNone(group, f"{name}/{kind}.svg: {state}-center")
                    x0, y0, x1, y1 = bounds(group)
                    self.assertEqual((x1 - x0, y1 - y0),
                                     (int(layout["ButtonWidth"]), int(layout["ButtonHeight"])))
                    for element in list(group)[1:]:
                        for x, y in points(element):
                            self.assertTrue(x0 <= x <= x1 and y0 <= y <= y1, f"{name}/{kind}.svg {state}")
                    glyphs = [e for e in group.iter(f"{SVG}path") if e.get("stroke")]
                    pal = aa.palette(theme, profile)
                    shown = state in ("hover", "pressed", "hover-inactive", "pressed-inactive") or (
                        state == "active" and pal.glyphs_always)
                    self.assertEqual(bool(glyphs), shown, f"{name}/{kind}.svg {state}: glyph")

    def test_lights_and_titles_keep_their_contrast(self) -> None:
        def contrast(a: tuple, b: tuple) -> float:
            return cc.contrast(list(a), list(b))

        for theme, profile in aa.VARIANTS:
            name = aa.variant_name(theme, profile)
            pal = aa.palette(theme, profile)
            low = cc.minimum(3.0, profile)
            text = cc.minimum(4.5, profile)
            # The titles can be read over any background; the lights, over that of the theme.
            worst = aa.BLACK if theme == "dia" else aa.WHITE
            base = aa.token_color(cc.build(theme, profile), "color.background.base")[0]
            top, bar = ((lambda below, c=colour, a=alpha: aa.mix(below, c, a))
                        for colour, alpha in ((pal.bar_top, pal.bar_alpha[0]), (pal.bar, pal.bar_alpha[1])))
            for behind in (base, worst):
                for glass in (top, bar):
                    self.assertGreaterEqual(contrast(pal.text_active, glass(behind)), text, name)
                self.assertGreaterEqual(contrast(pal.text_inactive, bar(behind)), text, name)
            self.assertGreaterEqual(contrast(pal.light_inactive.ring, bar(base)), low, name)
            for kind, light in pal.lights.items():
                for glass in (top, bar):
                    self.assertGreaterEqual(contrast(light.ring, glass(base)), low, f"{name} {kind} ring")
                for state in ("active", "hover", "pressed", "hover-inactive", "pressed-inactive"):
                    look = aa.light_look(state, pal, light)
                    if look["glyph"] is None:
                        continue
                    where = f"{name} {kind} {state}"
                    self.assertGreaterEqual(contrast(look["glyph"], look["fill"]), low, where)
                    if look["depth"]:  # the darkest stop of the light's gradient
                        shade = aa.mix(look["fill"], aa.BLACK, aa.LIGHT_SHADE)
                        self.assertGreaterEqual(contrast(look["glyph"], shade), 3.0, where)


class ShadowModelTest(unittest.TestCase):
    def test_straight_edge_is_half_strength_at_the_edge(self) -> None:
        self.assertAlmostEqual(aa.phic(0), 0.5)
        self.assertLess(aa.phic(3), 0.0014)

    def test_gradient_stops_are_ordered_and_fade_out(self) -> None:
        pal = aa.palette("noche", None)
        for layer in pal.shadow_active + pal.shadow_inactive:
            for stops in (aa.profile_stops(layer),
                          aa.radial_stops(layer, pal.radius + aa.corner_shift(layer, pal.radius, aa.CORNERS[0]))):
                offsets = [s[0] for s in stops]
                self.assertEqual(offsets, sorted(set(offsets)))
                self.assertTrue(0 <= offsets[0] and offsets[-1] <= 1 + 1e-9)
            self.assertEqual(aa.profile_stops(layer)[0][2], 0.0)
            radial = aa.radial_stops(layer, pal.radius)
            self.assertEqual(radial[-1][2], 0.0)
            self.assertLessEqual(radial[0][2], layer.alpha)

    def test_corner_shift_follows_the_blur(self) -> None:
        pal = aa.palette("dia", None)
        for layer in pal.shadow_active + pal.shadow_inactive:
            for corner in aa.CORNERS:
                k = aa.corner_shift(layer, pal.radius, corner)
                ideal = 1.57 * layer.sigma * math.exp(-0.5 * aa.corner_radius(layer, pal.radius, corner)
                                                      / layer.sigma)
                self.assertIsInstance(k, int)
                self.assertLessEqual(abs(k - ideal), 2.5, f"{layer} {corner.name}")


if __name__ == "__main__":
    unittest.main()
