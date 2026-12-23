#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the LUCIUS window decoration: four Aurorae themes built from the Áurea tokens.

Aurorae is KWin's engine for SVG window decorations. For each theme (Día, Noche) and
profile (standard, Luz pura) this script writes theme/aurorae/lucius-<variant>/ with:

- decoration.svg: the frame, as the nine pieces that KSvg's FrameSvg stretches around a
  window, for the active and the inactive window, plus the maximized title bars. The
  pieces carry the window shadow (the layers of shadow.window.*, each a Gaussian blur
  approximated with gradients), a 1 px outline, the title bar with radius.window top
  corners, its top highlight and its bottom hairline. The bar is of glass: it lets
  through what KWin blurs behind it, inside the shape of the pieces called mask-*. In
  Luz pura, whose materials are solid, it is opaque and there is no mask;
- close.svg, minimize.svg, maximize.svg and restore.svg: the three lights, in the eight
  states that Aurorae knows (active, hover, pressed, deactivated and their -inactive
  twins). restore.svg is the maximize light of a maximized window;
- lucius-<variant>rc, with the layout and the title colours, and metadata.desktop, which
  Aurorae needs to list the theme.

It also writes theme/aurorae/preview.html, which assembles the pieces the way FrameSvg
does, around a mock window, in every theme and state.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/aurea_aurorae.py            # write the themes and the preview
    python3 tools/aurea_aurorae.py --check    # exit code 1 if a committed file is stale
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contrast as cc  # noqa: E402  (token loading, merging and alias resolution)

OUT = cc.ROOT / "theme" / "aurorae"
PREVIEW = "preview.html"
VARIANTS = (("dia", None), ("noche", None), ("dia", "luz-pura"), ("noche", "luz-pura"))
BUTTON_FILES = ("close", "minimize", "maximize", "restore")
STATES = ("active", "hover", "pressed", "deactivated",
          "inactive", "hover-inactive", "pressed-inactive", "deactivated-inactive")
PIECES = ("topleft", "top", "topright", "left", "center", "right",
          "bottomleft", "bottom", "bottomright")

# Layout, in logical pixels at 96 dpi. Paddings, piece sizes and the title bar are
# multiples of GRID, so that their edges land on whole device pixels at 125, 150 and
# 175 % scaling too.
GRID = 4
TITLE_HEIGHT = 36
LIGHT_DIAMETER = 13
LIGHT_GAP = 8
LIGHT_INSET = 20                       # from the window edge to the edge of the first light
BUTTON_WIDTH = LIGHT_DIAMETER + LIGHT_GAP                       # one light and one gap
TITLE_EDGE = LIGHT_INSET - (BUTTON_WIDTH - LIGHT_DIAMETER) // 2  # the light is centred in its slot
TITLE_GAP = 12                         # between the lights and the caption
SPACER = 3 * BUTTON_WIDTH              # "_" in the button layout: as wide as the three lights
LIGHT_X = BUTTON_WIDTH / 2
# Centred between the top edge and the hairline (11 px above and below); on a pixel
# centre, the odd diameter falls on whole pixels and keeps the glyphs crisp.
LIGHT_Y = (TITLE_HEIGHT - 1) / 2
BOTTOM_BORDER = 1                      # BorderSize=NoSides keeps 1 to 4 px; the outline goes there
EDGE = 40                              # length of the stretched edge pieces in decoration.svg
SHEET_GAP = 24                         # space between the frames laid out in decoration.svg

# Cristal, the default material of the design: the title bars, and what Plasma opens.
MATERIAL = "glass"
# Title bar: a sheen of the glass highlight at the top. The highlight line fades along the
# top corners.
BAR_SHEEN = 0.35
# Lights: a soft radial gradient, lighter at the top, and a gloss on the upper half.
LIGHT_TINT = 0.32
LIGHT_SHADE = 0.12
PRESSED_DARKEN = 0.16
PRESSED_GLYPH = 0.5                    # the glyph darkens more, to keep its contrast
HOVER_TINT = 0.25                      # hover feedback where the glyphs are always shown
PROFILE_STYLE = {
    # flat: no gradients, gloss or drop shadow on the lights, and a flat title bar, so that
    # every colour pair is exactly the one checked in design/aurea/contrast.json.
    # glyphs_always: colour is not the only cue (WCAG 1.4.1): the glyphs never hide.
    None: {"flat": False, "glyphs_always": False, "glyph_width": 1.25},
    "luz-pura": {"flat": True, "glyphs_always": True, "glyph_width": 1.5},
}
STOPS = 17                             # gradient stops per shadow profile, from +3σ to −3σ

WHITE = (1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0)


# --------------------------------------------------------------------------- names

def variant_name(theme: str, profile: str | None) -> str:
    return f"lucius-{theme}" + (f"-{profile}" if profile else "")


def variant_label(theme: str, profile: str | None) -> str:
    label = f"LUCIUS {cc.THEME_LABELS[theme]}"
    return f"{label} · {cc.PROFILE_LABELS[profile]}" if profile else label


# --------------------------------------------------------------------------- colours

def mix(a: tuple, b: tuple, t: float) -> tuple:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def quantize(rgb: tuple) -> tuple:
    return tuple(round(c * 255) / 255 for c in rgb)


def hexrgb(rgb: tuple) -> str:
    return "#" + "".join(f"{round(c * 255):02x}" for c in rgb)


def triplet(rgb: tuple) -> str:
    return ",".join(str(round(c * 255)) for c in rgb)


def token_color(tokens: dict, path: str) -> tuple:
    value = tokens[path]["value"]
    return quantize(tuple(value["components"])), float(value.get("alpha", 1))


def token_px(tokens: dict, path: str) -> float:
    return px(tokens[path]["value"])


def px(dimension: dict) -> float:
    value = float(dimension["value"])
    return value * 16 if dimension["unit"] == "rem" else value


# --------------------------------------------------------------------------- numbers

def num(value: float, places: int = 3) -> str:
    text = f"{value:.{places}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def ceil_grid(value: float) -> int:
    return int(math.ceil(value / GRID - 1e-9)) * GRID


def phic(z: float) -> float:
    """Upper tail of the standard normal distribution: the blur of a straight edge."""
    return 0.5 * math.erfc(z / math.sqrt(2))


# --------------------------------------------------------------------------- tokens

@dataclass(frozen=True)
class Layer:
    """One drop shadow layer: a Gaussian blur of the window shape (CSS: blur = 2σ)."""
    rgb: tuple
    alpha: float
    dx: float
    dy: float
    sigma: float
    spread: float


@dataclass(frozen=True)
class Light:
    fill: tuple
    ring: tuple
    glyph: tuple


@dataclass(frozen=True)
class Palette:
    theme: str
    profile: str | None
    radius: float
    hairline: float
    bar_top: tuple                # the top of the bar of the active window, with its sheen
    bar: tuple                    # the rest of it, and the bars without focus or maximized
    bar_alpha: tuple              # how opaque both are
    body: tuple
    rule: tuple | None            # the hairline under an opaque title bar, composited
    outline: tuple
    outline_alpha: float
    highlight: tuple
    highlight_alpha: float        # 0 where the title bar has no highlight
    text_active: tuple
    text_inactive: tuple
    lights: dict
    light_inactive: Light
    ring_width: float
    glyph_width: float
    glyphs_always: bool
    flat: bool
    disabled_opacity: float
    shadow_active: tuple
    shadow_inactive: tuple
    control_shadow: tuple
    duration: float

    @property
    def glass(self) -> bool:
        """The bar lets the background through."""
        return self.bar_alpha[1] < 1


def shadow_layers(tokens: dict, path: str) -> tuple:
    value = tokens[path]["value"]
    layers = []
    for layer in value if isinstance(value, list) else [value]:
        if layer.get("inset"):
            continue
        rgb, alpha = quantize(tuple(layer["color"]["components"])), float(layer["color"].get("alpha", 1))
        dx, dy, spread = px(layer["offsetX"]), px(layer["offsetY"]), px(layer["spread"])
        if not all(float(v).is_integer() for v in (dx, dy, spread)):
            raise cc.TokenError(f"{path}: offsets and spread must be whole pixels for the decoration")
        layers.append(Layer(rgb, alpha, dx, dy, max(px(layer["blur"]) / 2, 0.5), spread))
    return tuple(layers)


def palette(theme: str, profile: str | None) -> Palette:
    tokens = cc.build(theme, profile)
    standard = cc.build(theme, None)
    style = PROFILE_STYLE[profile]
    raised, _ = token_color(tokens, "color.background.raised")
    highlight, highlight_alpha = token_color(tokens, "color.border.glass-highlight")
    subtle, subtle_alpha = token_color(tokens, "color.border.subtle")
    tint, tint_alpha = token_color(tokens, f"color.surface.{MATERIAL}")
    glass = tint_alpha < 1
    # The sheen lies over the tint: both together are one colour, a little more opaque.
    sheen = 0.0 if style["flat"] else highlight_alpha * BAR_SHEEN
    top_alpha = 1 - (1 - tint_alpha) * (1 - sheen)
    # A glass bar has no line below: it goes on in the tool bar.
    rule = None if glass else quantize(mix(tint, subtle, subtle_alpha))
    lights = {}
    for kind in ("close", "minimize", "maximize"):
        lights[kind] = Light(*(token_color(tokens, f"color.window-control.{kind}.{part}")[0]
                               for part in ("fill", "ring", "glyph")))
    inactive_fill, _ = token_color(tokens, "color.window-control.inactive.fill")
    inactive_ring, _ = token_color(tokens, "color.window-control.inactive.ring")
    hairline = token_px(tokens, "border-width.hairline")
    # Luz pura thickens the rings in the same ratio as it thickens the focus ring.
    ring_width = hairline * token_px(tokens, "border-width.focus") / token_px(standard, "border-width.focus")
    return Palette(
        theme=theme, profile=profile,
        radius=token_px(tokens, "radius.window"), hairline=hairline,
        bar_top=quantize(mix(tint, highlight, sheen / top_alpha)), bar=tint, bar_alpha=(top_alpha, tint_alpha),
        body=raised, rule=rule,
        outline=subtle, outline_alpha=subtle_alpha,
        highlight=highlight, highlight_alpha=0.0 if style["flat"] else highlight_alpha,
        text_active=token_color(tokens, "color.text.primary")[0],
        text_inactive=token_color(tokens, "color.text.on-glass" if glass else "color.text.secondary")[0],
        lights=lights, light_inactive=Light(inactive_fill, inactive_ring, inactive_ring),
        ring_width=ring_width, glyph_width=style["glyph_width"],
        glyphs_always=style["glyphs_always"], flat=style["flat"],
        disabled_opacity=float(tokens["opacity.disabled"]["value"]),
        shadow_active=shadow_layers(tokens, "shadow.window.active"),
        shadow_inactive=shadow_layers(tokens, "shadow.window.inactive"),
        control_shadow=shadow_layers(tokens, "shadow.control"),
        duration=px(tokens["transition.hover"]["value"]["duration"]),
    )


# --------------------------------------------------------------------------- geometry

@dataclass(frozen=True)
class Corner:
    name: str
    sx: int                       # -1 left, +1 right: the outward direction
    sy: int                       # -1 top, +1 bottom


CORNERS = (Corner("topleft", -1, -1), Corner("topright", 1, -1),
           Corner("bottomleft", -1, 1), Corner("bottomright", 1, 1))


def shape_edges(layer: Layer, width: float, height: float) -> tuple:
    """Left, top, right and bottom of a shadow layer's shape, around a width × height window."""
    s = layer.spread
    return (-s + layer.dx, -s + layer.dy, width + s + layer.dx, height + s + layer.dy)


def corner_radius(layer: Layer, radius: float, corner: Corner) -> float:
    return max(0.0, (radius if corner.sy < 0 else 0.0) + layer.spread)


def corner_shift(layer: Layer, radius: float, corner: Corner) -> int:
    """How far the centre of a corner's radial gradient moves inwards, in whole pixels.

    A blurred corner fades more than a radial gradient around the arc centre suggests.
    Moving the centre inwards by k and growing its radius by k matches a true Gaussian
    blur to within about 1.5 % of the layer's opacity, with k ≈ 1.57σ·exp(−r / 2σ) for a
    corner of radius r. k is nudged by up to 2 px so that the edges between the radial
    gradient and the straight profiles fall on the GRID, and seams stay invisible at
    fractional scales.
    """
    r = corner_radius(layer, radius, corner)
    ideal = 1.57 * layer.sigma * math.exp(-0.5 * r / layer.sigma)
    left, top, right, bottom = shape_edges(layer, 0, 0)
    ex, ey = (left if corner.sx < 0 else right), (top if corner.sy < 0 else bottom)
    if corner.sy < 0:
        # The square outside the title bar's arc must stay inside the radial region.
        k_min = max(0.0, corner.sx * layer.dx, -layer.dy)
    else:
        # The bottom border row must lie below the radial region's top edge.
        k_min = max(0.0, layer.dy + layer.spread - r + BOTTOM_BORDER)
    best = None
    for k in range(int(max(k_min, math.floor(ideal) - 2)), int(max(k_min, math.ceil(ideal))) + 3):
        if k < k_min:
            continue
        aligned = (((ex - corner.sx * (r + k)) % GRID == 0) + ((ey - corner.sy * (r + k)) % GRID == 0))
        score = (-aligned, abs(k - ideal), k)
        if best is None or score < best:
            best = score
    return best[2]


@dataclass(frozen=True)
class Geometry:
    pad: tuple                    # left, top, right, bottom: the shadow area around the window
    inner: tuple                  # how far the corner pieces reach into the window
    radius: float

    @property
    def width(self) -> float:     # the window drawn in decoration.svg
        return self.inner[0] + EDGE + self.inner[2]

    @property
    def height(self) -> float:
        return self.inner[1] + EDGE + self.inner[3]

    @property
    def margins(self) -> tuple:   # the piece sizes that FrameSvg reads: padding + inner part
        return tuple(p + i for p, i in zip(self.pad, self.inner))

    @property
    def frame_size(self) -> tuple:
        return (self.width + self.pad[0] + self.pad[2], self.height + self.pad[1] + self.pad[3])

    def pieces(self) -> dict:
        """Rectangle of every piece, in window coordinates."""
        (pl, pt, pr, pb), (il, it, ir, ib) = self.pad, self.inner
        w, h = self.width, self.height
        cols = ((-pl, il), (il, w - ir), (w - ir, w + pr))
        rows = ((-pt, it), (it, h - ib), (h - ib, h + pb))
        return {name: (cols[i % 3][0], rows[i // 3][0], cols[i % 3][1], rows[i // 3][1])
                for i, name in enumerate(PIECES)}


def geometry(pal: Palette) -> Geometry:
    layers = pal.shadow_active + pal.shadow_inactive
    reach = [3 * layer.sigma + layer.spread for layer in layers]
    pad = (ceil_grid(max([pal.hairline] + [r - layer.dx for r, layer in zip(reach, layers)])),
           ceil_grid(max([pal.hairline] + [r - layer.dy for r, layer in zip(reach, layers)])),
           ceil_grid(max([pal.hairline] + [r + layer.dx for r, layer in zip(reach, layers)])),
           ceil_grid(max([BOTTOM_BORDER] + [r + layer.dy for r, layer in zip(reach, layers)])))
    need = [pal.radius, TITLE_HEIGHT, pal.radius, BOTTOM_BORDER]
    for layer in layers:
        left, top, right, bottom = shape_edges(layer, 0, 0)
        for corner in CORNERS:
            reach_in = corner_radius(layer, pal.radius, corner) + corner_shift(layer, pal.radius, corner)
            ex, ey = (left if corner.sx < 0 else right), (top if corner.sy < 0 else bottom)
            # Distance from the window edge to the radial region's inner edges.
            x_in = -corner.sx * (ex - corner.sx * reach_in)
            y_in = -corner.sy * (ey - corner.sy * reach_in)
            side_x, side_y = (0 if corner.sx < 0 else 2), (1 if corner.sy < 0 else 3)
            need[side_x] = max(need[side_x], x_in)
            need[side_y] = max(need[side_y], y_in)
    return Geometry(pad=pad, inner=tuple(ceil_grid(v) for v in need), radius=pal.radius)


# --------------------------------------------------------------------------- SVG helpers

class Sheet:
    """Gradients of one SVG document, in document coordinates."""

    def __init__(self, idp: str) -> None:
        self.idp = idp
        self.defs: list = []

    def ref(self, name: str) -> str:
        return f"url(#{self.idp}{name})"

    def linear(self, name: str, p1: tuple, p2: tuple, stops: list) -> str:
        self.defs.append(
            f'<linearGradient id="{self.idp}{name}" gradientUnits="userSpaceOnUse" '
            f'x1="{num(p1[0])}" y1="{num(p1[1])}" x2="{num(p2[0])}" y2="{num(p2[1])}">'
            + "".join(stop_el(*s) for s in stops) + "</linearGradient>")
        return self.ref(name)

    def radial(self, name: str, centre: tuple, radius: float, stops: list,
               focus: tuple | None = None) -> str:
        focal = f' fx="{num(focus[0])}" fy="{num(focus[1])}"' if focus else ""
        self.defs.append(
            f'<radialGradient id="{self.idp}{name}" gradientUnits="userSpaceOnUse" '
            f'cx="{num(centre[0])}" cy="{num(centre[1])}" r="{num(radius)}"{focal}>'
            + "".join(stop_el(*s) for s in stops) + "</radialGradient>")
        return self.ref(name)


def stop_el(offset: float, rgb: tuple, alpha: float = 1.0) -> str:
    opacity = "" if alpha >= 1 else f' stop-opacity="{num(alpha, 4)}"'
    return f'<stop offset="{num(offset, 4)}" stop-color="{hexrgb(rgb)}"{opacity}/>'


def paint(fill, alpha: float = 1.0) -> str:
    colour = fill if isinstance(fill, str) else hexrgb(fill)
    return f'fill="{colour}"' + ("" if alpha >= 1 else f' fill-opacity="{num(alpha, 4)}"')


def rect_el(x0: float, y0: float, x1: float, y1: float, fill, alpha: float = 1.0) -> str:
    return (f'<rect x="{num(x0)}" y="{num(y0)}" width="{num(x1 - x0)}" height="{num(y1 - y0)}" '
            f'{paint(fill, alpha)}/>')


def bounds_el(x0: float, y0: float, x1: float, y1: float) -> str:
    """A transparent rectangle that gives a piece its exact bounds."""
    return rect_el(x0, y0, x1, y1, "#000000", 0.0)


def path_el(commands: list, fill, alpha: float = 1.0) -> str:
    return f'<path d="{" ".join(commands)}" {paint(fill, alpha)}/>'


def svg_document(width: float, height: float, title: str, defs: list, body: list,
                 standalone: bool = True) -> str:
    head = '<?xml version="1.0" encoding="UTF-8"?>\n' if standalone else ""
    return (head + f"<!-- {title}. Generated by tools/aurea_aurorae.py from the Áurea tokens; "
            "do not edit. -->\n"
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(width)}" height="{num(height)}" '
            f'viewBox="0 0 {num(width)} {num(height)}">\n'
            "<defs>\n" + "\n".join(defs) + "\n</defs>\n" + "\n".join(body) + "\n</svg>\n")


# --------------------------------------------------------------------------- the frame

def profile_stops(layer: Layer) -> list:
    """Stops of a straight shadow edge, from 3σ outside the shape (offset 0) to 3σ inside."""
    stops = []
    for j in range(STOPS):
        t = j / (STOPS - 1)
        alpha = 0.0 if j == 0 else layer.alpha * phic(3 - 6 * t)
        stops.append((t, layer.rgb, alpha))
    return stops


def radial_stops(layer: Layer, reach: float) -> list:
    """Stops of a corner, from the shifted centre (offset 0) to 3σ outside the arc (offset 1)."""
    outer = reach + 3 * layer.sigma
    z_centre = -reach / layer.sigma
    stops = [(0.0, layer.rgb, layer.alpha * phic(z_centre))]
    for j in range(STOPS):
        z = -3 + 6 * j / (STOPS - 1)
        if z <= z_centre + 1e-9:
            continue
        alpha = 0.0 if j == STOPS - 1 else layer.alpha * phic(z)
        stops.append(((reach + z * layer.sigma) / outer, layer.rgb, alpha))
    return stops


class Frame:
    """Draws one state of the frame (active or inactive) and splits it into the pieces."""

    def __init__(self, sheet: Sheet, geo: Geometry, pal: Palette, active: bool,
                 origin: tuple, prefix: str, tag: str) -> None:
        self.sheet, self.geo, self.pal, self.active = sheet, geo, pal, active
        self.origin, self.prefix, self.tag = origin, prefix, tag
        self.content = {name: [] for name in PIECES}
        self.rects = geo.pieces()

    # window coordinates -> document coordinates
    def x(self, value: float) -> float:
        return self.origin[0] + self.geo.pad[0] + value

    def y(self, value: float) -> float:
        return self.origin[1] + self.geo.pad[1] + value

    def rect(self, piece: str, x0: float, y0: float, x1: float, y1: float, fill, alpha: float = 1.0) -> None:
        px0, py0, px1, py1 = self.rects[piece]
        x0, y0, x1, y1 = max(x0, px0), max(y0, py0), min(x1, px1), min(y1, py1)
        if x1 > x0 and y1 > y0:
            self.content[piece].append(rect_el(self.x(x0), self.y(y0), self.x(x1), self.y(y1), fill, alpha))

    def path(self, piece: str, points: list, fill, alpha: float = 1.0, mirror: bool = False) -> None:
        """points: ("M"|"L", x, y), ("A", r, sweep, x, y) or ("Z",), in window coordinates;
        mirror reflects them across the window's vertical centre line."""
        w = self.geo.width
        commands = []
        for item in points:
            if item[0] == "Z":
                commands.append("Z")
                continue
            if item[0] == "A":
                _, r, sweep, x, y = item
                x, sweep = (w - x, 1 - sweep) if mirror else (x, sweep)
                commands.append(f"A {num(r)} {num(r)} 0 0 {sweep} {num(self.x(x))} {num(self.y(y))}")
                continue
            op, x, y = item
            x = w - x if mirror else x
            commands.append(f"{op} {num(self.x(x))} {num(self.y(y))}")
        self.content[piece].append(path_el(commands, fill, alpha))

    # ---- layers, bottom to top

    def around(self, corner: Corner, x: float, y: float) -> list:
        """The part of a top corner's piece that is outside the window, up to x and y inwards."""
        r, mirror = self.geo.radius, corner.sx > 0
        left, top = -self.geo.pad[2 if mirror else 0], -self.geo.pad[1]
        return [("M", left, top), ("L", x, top), ("L", x, 0), ("L", r, 0), ("A", r, 0, 0, r), ("L", 0, y),
                ("L", left, y), ("Z",)]

    def shadows(self) -> None:
        geo, sheet = self.geo, self.sheet
        layers = self.pal.shadow_active if self.active else self.pal.shadow_inactive
        for n, layer in enumerate(layers):
            left, top, right, bottom = shape_edges(layer, geo.width, geo.height)
            s3 = 3 * layer.sigma
            stops = profile_stops(layer)
            g = f"{self.tag}-shadow{n}"
            side = {
                "top": sheet.linear(f"{g}-top", (0, self.y(top - s3)), (0, self.y(top + s3)), stops),
                "bottom": sheet.linear(f"{g}-bottom", (0, self.y(bottom + s3)), (0, self.y(bottom - s3)), stops),
                "left": sheet.linear(f"{g}-left", (self.x(left - s3), 0), (self.x(left + s3), 0), stops),
                "right": sheet.linear(f"{g}-right", (self.x(right + s3), 0), (self.x(right - s3), 0), stops),
            }
            for piece in ("top", "bottom", "left", "right"):
                x0, y0, x1, y1 = self.rects[piece]
                # Glass would let the shadow below it show.
                self.rect(piece, x0, y0, x1, 0 if piece == "top" and self.pal.glass else y1, side[piece])
            for corner in CORNERS:
                r = corner_radius(layer, geo.radius, corner)
                reach = r + corner_shift(layer, geo.radius, corner)
                ex, ey = (left if corner.sx < 0 else right), (top if corner.sy < 0 else bottom)
                cx, cy = ex - corner.sx * reach, ey - corner.sy * reach
                radial = sheet.radial(f"{g}-{corner.name}", (self.x(cx), self.y(cy)),
                                      reach + s3, radial_stops(layer, reach))
                px0, py0, px1, py1 = self.rects[corner.name]
                out_x = (px0, cx) if corner.sx < 0 else (cx, px1)
                in_x = (cx, px1) if corner.sx < 0 else (px0, cx)
                out_y = (py0, cy) if corner.sy < 0 else (cy, py1)
                in_y = (cy, py1) if corner.sy < 0 else (py0, cy)
                horizontal = side["top" if corner.sy < 0 else "bottom"]
                vertical = side["left" if corner.sx < 0 else "right"]
                if self.pal.glass and corner.sy < 0:
                    mirror = corner.sx > 0
                    self.path(corner.name, self.around(corner, geo.width - cx if mirror else cx, cy), radial, mirror=mirror)
                    self.rect(corner.name, in_x[0], py0, in_x[1], 0, horizontal)
                    self.rect(corner.name, *((geo.width, cy, px1, py1) if mirror else (px0, cy, 0, py1)), vertical)
                    continue
                self.rect(corner.name, out_x[0], out_y[0], out_x[1], out_y[1], radial)
                self.rect(corner.name, in_x[0], py0, in_x[1], py1, horizontal)
                self.rect(corner.name, out_x[0], in_y[0], out_x[1], in_y[1], vertical)

    def outline(self) -> None:
        geo, pal = self.geo, self.pal
        w, h, r, hl = geo.width, geo.height, geo.radius, pal.hairline
        (il, it, ir, ib), colour, alpha = geo.inner, pal.outline, pal.outline_alpha
        for piece in ("topleft", "topright"):
            mirror = piece == "topright"
            edge = il if not mirror else ir
            inside = [("L", edge, 0), ("L", r, 0), ("A", r, 0, 0, r), ("L", 0, it)] if pal.glass else [("L", edge, it)]
            self.path(piece, [("M", -hl, it), ("L", -hl, r), ("A", r + hl, 1, r, -hl),
                              ("L", edge, -hl), *inside, ("Z",)], colour, alpha, mirror)
        self.rect("top", il, -hl, w - ir, 0, colour, alpha)
        self.rect("left", -hl, it, 0, h - ib, colour, alpha)
        self.rect("right", w, it, w + hl, h - ib, colour, alpha)
        # The bottom border row is the outline: the window seems to end one pixel higher.
        self.rect("bottomleft", -hl, h - ib, il, h, colour, alpha)
        self.rect("bottom", il, h - BOTTOM_BORDER, w - ir, h, colour, alpha)
        self.rect("bottomright", w - ir, h - ib, w + hl, h, colour, alpha)

    def body(self) -> None:
        geo, fill = self.geo, self.pal.body
        w, h = geo.width, geo.height
        for piece in PIECES:
            px0, py0, px1, py1 = self.rects[piece]
            self.rect(piece, max(px0, 0), max(py0, TITLE_HEIGHT), min(px1, w), min(py1, h - BOTTOM_BORDER), fill)

    def title_bar(self) -> None:
        geo, pal = self.geo, self.pal
        w, r, t = geo.width, geo.radius, TITLE_HEIGHT
        il, ir = geo.inner[0], geo.inner[2]
        fill, opacity = pal.bar, pal.bar_alpha[1]
        if self.active and pal.bar_top != pal.bar:
            fill = self.sheet.linear(f"{self.tag}-bar", (0, self.y(0)), (0, self.y(t)),
                                     [(0, pal.bar_top, pal.bar_alpha[0]), (1, pal.bar, opacity)])
            opacity = 1.0
        for piece in ("topleft", "topright"):
            mirror = piece == "topright"
            edge = il if not mirror else ir
            self.path(piece, [("M", 0, t), ("L", 0, r), ("A", r, 1, r, 0), ("L", edge, 0),
                              ("L", edge, t), ("Z",)], fill, opacity, mirror=mirror)
        self.rect("top", il, 0, w - ir, t, fill, opacity)
        # The highlight follows the top edge and fades along the corners.
        hl, alpha = pal.hairline, pal.highlight_alpha
        if self.active and alpha > 0:
            glow = self.sheet.linear(f"{self.tag}-highlight", (0, self.y(0)), (0, self.y(r)),
                                     [(0, pal.highlight, alpha), (0.5, pal.highlight, alpha * 0.3),
                                      (1, pal.highlight, 0.0)])
            for piece in ("topleft", "topright"):
                mirror = piece == "topright"
                edge = il if not mirror else ir
                self.path(piece, [("M", 0, r), ("A", r, 1, r, 0), ("L", edge, 0), ("L", edge, hl),
                                  ("L", r, hl), ("A", r - hl, 0, hl, r), ("Z",)], glow, mirror=mirror)
            self.rect("top", il, 0, w - ir, hl, pal.highlight, alpha)
        if pal.rule:
            for piece in ("topleft", "top", "topright"):
                self.rect(piece, 0, t - pal.hairline, w, t, pal.rule)

    def mask(self) -> list:
        """The shape that KWin blurs behind: the window. Only its title bar lets it be seen."""
        geo = self.geo
        for piece in ("topleft", "topright"):
            mirror = piece == "topright"
            edge, r = geo.inner[2 if mirror else 0], geo.radius
            self.path(piece, [("M", 0, geo.inner[1]), ("L", 0, r), ("A", r, 1, r, 0), ("L", edge, 0),
                              ("L", edge, geo.inner[1]), ("Z",)], BLACK, mirror=mirror)
        for piece in PIECES:
            if piece not in ("topleft", "topright"):
                self.rect(piece, 0, 0, geo.width, geo.height - BOTTOM_BORDER, BLACK)
        return self.elements()

    def groups(self) -> list:
        self.shadows()
        self.outline()
        self.body()
        self.title_bar()
        return self.elements()

    def elements(self) -> list:
        out = []
        for name in PIECES:
            x0, y0, x1, y1 = self.rects[name]
            out.append(f'<g id="{self.sheet.idp}{self.prefix}-{name}">'
                       + bounds_el(self.x(x0), self.y(y0), self.x(x1), self.y(y1))
                       + "".join(self.content[name]) + "</g>")
        return out


def decoration_svg(pal: Palette, idp: str = "", standalone: bool = True) -> str:
    geo = geometry(pal)
    sheet = Sheet(idp)
    fw, fh = geo.frame_size
    body = []
    body += Frame(sheet, geo, pal, True, (0, 0), "decoration", "active").groups()
    body += Frame(sheet, geo, pal, False, (0, fh + SHEET_GAP), "decoration-inactive", "inactive").groups()
    # Maximized: FrameSvg draws only the centre, stretched over the whole window, so the
    # title bar can only be flat.
    mx = fw + SHEET_GAP
    for n, name in enumerate(("decoration-maximized", "decoration-maximized-inactive")):
        y0 = n * (TITLE_HEIGHT + SHEET_GAP)
        body.append(f'<g id="{idp}{name}-center">' + bounds_el(mx, y0, mx + EDGE, y0 + TITLE_HEIGHT)
                    + rect_el(mx, y0, mx + EDGE, y0 + TITLE_HEIGHT, pal.bar, pal.bar_alpha[1]) + "</g>")
    height = 2 * fh + SHEET_GAP
    if pal.glass:
        body += Frame(sheet, geo, pal, True, (0, height + SHEET_GAP), "mask", "mask").mask()
        height += SHEET_GAP + fh
    hint_y = 2 * (TITLE_HEIGHT + SHEET_GAP)
    body.append(f'<rect id="{idp}hint-stretch-borders" x="{num(mx)}" y="{num(hint_y)}" width="4" height="4" '
                'fill="#000000" fill-opacity="0"/>')
    return svg_document(mx + EDGE, height,
                        f"{variant_label(pal.theme, pal.profile)}: window frame", sheet.defs, body, standalone)


# --------------------------------------------------------------------------- the lights

def glyph_points(kind: str) -> list:
    """Glyph strokes, relative to the light's centre: (points, closed) for each polyline.
    Whole-pixel offsets from a centre on a pixel centre keep the strokes crisp at 100 %."""
    if kind == "close":
        g = 2.25
        return [([(-g, -g), (g, g)], False), ([(g, -g), (-g, g)], False)]
    if kind == "minimize":
        return [([(-3, 0), (3, 0)], False)]
    if kind == "maximize":       # two corners moving apart: the window takes the screen
        return [([(-3, -0.5), (-3, -3), (-0.5, -3)], False), ([(3, 0.5), (3, 3), (0.5, 3)], False)]
    if kind == "restore":        # a small window: back to its own size
        return [([(-2, -2), (2, -2), (2, 2), (-2, 2)], True)]
    raise ValueError(kind)


def light_look(state: str, pal: Palette, light: Light) -> dict:
    """Colours and effects of a light in one of Aurorae's eight states."""
    inactive_window = state.endswith("inactive")
    bar = pal.bar if inactive_window else mix(pal.bar_top, pal.bar, LIGHT_Y / TITLE_HEIGHT)
    gray = pal.light_inactive
    kind = state.replace("-inactive", "")
    if state == "inactive":
        return {"fill": gray.fill, "ring": gray.ring, "glyph": None, "depth": False}
    if kind == "deactivated":
        o = pal.disabled_opacity
        return {"fill": quantize(mix(bar, gray.fill, o)), "ring": quantize(mix(bar, gray.ring, o)),
                "glyph": None, "depth": False}
    if kind == "pressed":
        return {"fill": quantize(mix(light.fill, BLACK, PRESSED_DARKEN)),
                "ring": quantize(mix(light.ring, BLACK, PRESSED_DARKEN)),
                "glyph": quantize(mix(light.glyph, BLACK, PRESSED_GLYPH)),
                "depth": not pal.flat, "gloss": 0.35}
    if kind == "hover" and pal.glyphs_always:
        return {"fill": quantize(mix(light.fill, WHITE, HOVER_TINT)), "ring": light.ring,
                "glyph": light.glyph, "depth": not pal.flat, "gloss": 0.6}
    glyph = light.glyph if (kind == "hover" or pal.glyphs_always) else None
    return {"fill": light.fill, "ring": light.ring, "glyph": glyph, "depth": not pal.flat, "gloss": 0.6}


def light_elements(sheet: Sheet, pal: Palette, kind: str, state: str, x0: float) -> list:
    light = pal.lights["maximize" if kind == "restore" else kind]
    look = light_look(state, pal, light)
    cx, cy, r = x0 + LIGHT_X, LIGHT_Y, LIGHT_DIAMETER / 2
    inner = r - pal.ring_width
    out = []
    if look["depth"]:
        # A soft contact shadow from shadow.control lifts the light off the bar.
        for n, layer in enumerate(pal.control_shadow):
            reach = r + layer.spread
            outer = reach + 3 * layer.sigma
            stops = [(0, layer.rgb, layer.alpha)]
            stops += [((reach + z * layer.sigma) / outer, layer.rgb, 0.0 if z >= 3 else layer.alpha * phic(z))
                      for z in (-3, -2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2, 3) if reach + z * layer.sigma > 0]
            drop = sheet.radial(f"{state}-drop{n}", (cx + layer.dx, cy + layer.dy), outer, stops)
            out.append(f'<circle cx="{num(cx + layer.dx)}" cy="{num(cy + layer.dy)}" r="{num(outer)}" '
                       f'{paint(drop)}/>')
    out.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}" {paint(look["ring"])}/>')
    if look["depth"]:
        fill = look["fill"]
        body = sheet.radial(f"{state}-body", (cx, cy - 2.5), 8.2,
                            [(0, quantize(mix(fill, WHITE, LIGHT_TINT))), (0.42, fill),
                             (0.82, quantize(mix(fill, BLACK, LIGHT_SHADE / 2))),
                             (1, quantize(mix(fill, BLACK, LIGHT_SHADE)))], focus=(cx, cy - 4.2))
        out.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(inner)}" {paint(body)}/>')
        gloss = sheet.linear(f"{state}-gloss", (cx, cy - 5.4), (cx, cy - 1.2),
                             [(0, WHITE, look["gloss"]), (1, WHITE, 0.0)])
        out.append(f'<ellipse cx="{num(cx)}" cy="{num(cy - 3.3)}" rx="3.6" ry="2.1" {paint(gloss)}/>')
        glow = sheet.linear(f"{state}-glow", (cx, cy + 2.0), (cx, cy + 5.3),
                            [(0, WHITE, 0.0), (1, WHITE, look["gloss"] * 0.4)])
        out.append(f'<ellipse cx="{num(cx)}" cy="{num(cy + 3.7)}" rx="3.3" ry="1.6" {paint(glow)}/>')
    else:
        out.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(inner)}" {paint(look["fill"])}/>')
    if look["glyph"] is not None:
        for line, closed in glyph_points(kind):
            d = " ".join(f"{'M' if i == 0 else 'L'} {num(cx + dx)} {num(cy + dy)}"
                         for i, (dx, dy) in enumerate(line)) + (" Z" if closed else "")
            out.append(f'<path d="{d}" fill="none" stroke="{hexrgb(look["glyph"])}" '
                       f'stroke-width="{num(pal.glyph_width)}" stroke-linecap="round" '
                       'stroke-linejoin="round"/>')
    return out


def button_svg(pal: Palette, kind: str, idp: str = "", standalone: bool = True) -> str:
    sheet = Sheet(idp)
    body = []
    for n, state in enumerate(STATES):
        x0 = n * BUTTON_WIDTH
        body.append(f'<g id="{idp}{state}-center">' + bounds_el(x0, 0, x0 + BUTTON_WIDTH, TITLE_HEIGHT)
                    + "".join(light_elements(sheet, pal, kind, state, x0)) + "</g>")
    return svg_document(len(STATES) * BUTTON_WIDTH, TITLE_HEIGHT,
                        f"{variant_label(pal.theme, pal.profile)}: {kind} light", sheet.defs, body, standalone)


# --------------------------------------------------------------------------- rc and metadata

def rc_text(pal: Palette) -> str:
    geo = geometry(pal)
    pl, pt, pr, pb = geo.pad
    general = [
        ("ActiveTextColor", triplet(pal.text_active)),
        ("InactiveTextColor", triplet(pal.text_inactive)),
        ("TitleAlignment", "Center"),
        ("TitleVerticalAlignment", "Center"),
        ("Animation", num(pal.duration)),
        ("DecorationPosition", "0"),
        ("ButtonGroupHover", "true"),
    ]
    layout = [
        ("BorderLeft", 0), ("BorderRight", 0), ("BorderBottom", BOTTOM_BORDER), ("BorderTop", 0),
        ("TitleEdgeTop", 0), ("TitleEdgeBottom", 0), ("TitleEdgeLeft", TITLE_EDGE), ("TitleEdgeRight", TITLE_EDGE),
        ("TitleEdgeTopMaximized", 0), ("TitleEdgeBottomMaximized", 0),
        ("TitleEdgeLeftMaximized", TITLE_EDGE), ("TitleEdgeRightMaximized", TITLE_EDGE),
        ("TitleBorderLeft", TITLE_GAP), ("TitleBorderRight", TITLE_GAP), ("TitleHeight", TITLE_HEIGHT),
        ("ButtonWidth", BUTTON_WIDTH), ("ButtonHeight", TITLE_HEIGHT), ("ButtonSpacing", 0),
        ("ButtonMarginTop", 0), ("ButtonMarginTopMaximized", 0), ("ExplicitButtonSpacer", SPACER),
        ("PaddingLeft", pl), ("PaddingRight", pr), ("PaddingTop", pt), ("PaddingBottom", pb),
    ]
    lines = [f"# {variant_label(pal.theme, pal.profile)}. Generated by tools/aurea_aurorae.py from the "
             "Áurea tokens; do not edit.", "[General]"]
    lines += [f"{key}={value}" for key, value in general]
    lines += ["", "[Layout]"] + [f"{key}={value}" for key, value in layout]
    return "\n".join(lines) + "\n"


def metadata_text(theme: str, profile: str | None) -> str:
    label = variant_label(theme, profile)
    return "\n".join([
        "[Desktop Entry]",
        f"Name={label}",
        f"Comment=Decoración de ventanas de LUCIUS con las tres luces, tema {cc.THEME_LABELS[theme]}"
        + (f", perfil {cc.PROFILE_LABELS[profile]}" if profile else ""),
        "X-KDE-PluginInfo-Author=Los autores de LUCIUS",
        f"X-KDE-PluginInfo-Name={variant_name(theme, profile)}",
        "X-KDE-PluginInfo-Version=1.0",
        "X-KDE-PluginInfo-License=CC-BY-SA-4.0 AND GPL-3.0-or-later",
        "X-KDE-PluginInfo-EnabledByDefault=true",
    ]) + "\n"


# --------------------------------------------------------------------------- preview

def preview_data(theme: str, profile: str | None, pal: Palette) -> dict:
    geo = geometry(pal)
    tokens = cc.build(theme, profile)

    def rgba(rgb: tuple, alpha: float) -> str:
        r, g, b = (round(c * 255) for c in rgb)
        return f"rgb({r} {g} {b} / {num(alpha)})" if alpha < 1 else hexrgb(rgb)

    def css(path: str) -> str:
        return rgba(*token_color(tokens, path))

    pieces = {}
    for prefix, origin_y in (("decoration", 0), ("decoration-inactive", geo.frame_size[1] + SHEET_GAP)):
        for name, (x0, y0, x1, y1) in geo.pieces().items():
            pieces[f"{prefix}-{name}"] = [x0 + geo.pad[0], y0 + geo.pad[1] + origin_y, x1 - x0, y1 - y0]
    return {
        "name": variant_name(theme, profile), "label": variant_label(theme, profile),
        "theme": theme, "radius": pal.radius, "pad": list(geo.pad), "margins": list(geo.margins), "pieces": pieces,
        "text": [hexrgb(pal.text_active), hexrgb(pal.text_inactive)],
        "bar": [rgba(pal.bar_top, pal.bar_alpha[0]), rgba(pal.bar, pal.bar_alpha[1])],
        "rule": hexrgb(pal.rule) if pal.rule else "transparent",
        "blur": [token_px(tokens, f"material.{MATERIAL}.blur"), tokens[f"material.{MATERIAL}.saturation"]["value"]],
        "client": {
            "base": css("color.background.base"), "sunken": css("color.background.sunken"),
            "text": css("color.text.primary"), "secondary": css("color.text.secondary"),
            "border": css("color.border.subtle"), "selection": css("color.selection.background"),
            "selectionText": css("color.selection.text"), "hover": css("color.surface.hover"),
        },
    }


def preview_html() -> str:
    data, sources = {}, []
    for theme, profile in VARIANTS:
        pal = palette(theme, profile)
        name = variant_name(theme, profile)
        data[name] = preview_data(theme, profile, pal)
        sources.append(decoration_svg(pal, f"{name}--", standalone=False))
        for kind in BUTTON_FILES:
            sources.append(button_svg(pal, kind, f"{name}--{kind}--", standalone=False))
    layout = {"titleHeight": TITLE_HEIGHT, "buttonWidth": BUTTON_WIDTH, "titleEdge": TITLE_EDGE,
              "titleGap": TITLE_GAP, "spacer": SPACER, "bottomBorder": BOTTOM_BORDER}
    return (PREVIEW_TEMPLATE
            .replace("@SOURCES@", "\n".join(sources))
            .replace("@DATA@", json.dumps(data, ensure_ascii=False, sort_keys=True))
            .replace("@LAYOUT@", json.dumps(layout, sort_keys=True)))


PREVIEW_TEMPLATE = """<!DOCTYPE html>
<!-- Generated by tools/aurea_aurorae.py from the Áurea tokens; do not edit. -->
<html lang="es">
<head>
<meta charset="utf-8">
<title>Decoración de ventanas de LUCIUS (Aurorae)</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: #e9e6ef; color: #1b1a2b; font: 14px/1.43 Inter, sans-serif; padding: 32px; }
h1 { font: 700 28px/1.2 Inter, sans-serif; letter-spacing: -0.02em; }
.lead { color: #5a5970; margin: 6px 0 28px; max-width: 980px; }
.sources { position: absolute; width: 0; height: 0; overflow: hidden; }
.board { display: inline-block; padding: 24px; margin-bottom: 32px; border-radius: 18px; background: #f7f5fa; }
.board > h2 { font: 600 20px/1.3 Inter, sans-serif; margin: 0 0 16px 4px; }
.grid { display: grid; grid-template-columns: repeat(2, 580px); gap: 20px 24px; }
.scene { position: relative; width: 580px; height: 380px; border-radius: 14px; overflow: hidden; }
.caption-label { font: 600 13px/1.3 Inter, sans-serif; color: #5a5970; margin: 8px 0 0 4px; }
.sky-dia { background: radial-gradient(60% 50% at 78% 18%, #fff6e3 0%, transparent 60%),
  linear-gradient(172deg, #f6e3cf 0%, #efd6e6 28%, #d6e1ff 60%, #a9c2ff 100%); }
.sky-noche { background: radial-gradient(1.2px 1.2px at 12% 18%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 32% 42%, #fff 50%, transparent 51%),
  radial-gradient(1.4px 1.4px at 58% 12%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 88% 22%, #fff 50%, transparent 51%),
  radial-gradient(50% 40% at 70% 85%, rgb(120 90 200 / .35), transparent 70%),
  linear-gradient(176deg, #070a1a 0%, #111842 55%, #2a2152 100%); }
.win { position: absolute; }
.behind { position: absolute; left: 0; top: 0; right: 0; }
.piece, .light { position: absolute; display: block; overflow: visible; }
.title { position: absolute; display: flex; align-items: center; justify-content: center;
  font: 700 15px/1 Inter, sans-serif; letter-spacing: -0.13px; white-space: nowrap; overflow: hidden; }
.client { position: absolute; display: grid; grid-template-columns: 150px 1fr; overflow: hidden;
  font: 13px/1.4 Inter, sans-serif; letter-spacing: -0.05px; }
.side { padding: 10px 8px; border-right: 1px solid var(--border); background: var(--sunken); }
.side p { font: 600 11px/1.3 Inter, sans-serif; color: var(--secondary); margin: 4px 8px 6px; }
.side li { list-style: none; padding: 4px 8px; border-radius: 7px; color: var(--text); }
.side li.sel { background: var(--selection); color: var(--selection-text); font-weight: 600; }
.main { padding: 14px 18px; background: var(--base); color: var(--text); }
.main h3 { font: 700 17px/1.3 Inter, sans-serif; letter-spacing: -0.2px; margin-bottom: 2px; }
.main .meta { color: var(--secondary); font-size: 12px; margin-bottom: 10px; }
.row { display: flex; justify-content: space-between; padding: 6px 10px; border-radius: 7px; }
.row:nth-child(odd) { background: var(--hover); }
.row span:last-child { color: var(--secondary); }
.lights-grid { display: grid; grid-template-columns: 170px repeat(7, 200px); gap: 12px; align-items: center; }
.lights-grid .head { font: 600 13px/1.3 Inter, sans-serif; color: #5a5970; text-align: center; }
.lights-grid .head.left { text-align: left; }
.strip { position: relative; width: 200px; height: 72px; border-radius: 10px; overflow: hidden; }
.error { background: #b00020; color: #fff; padding: 12px; font-weight: 700; margin-bottom: 12px; }
</style>
</head>
<body>
<h1>Decoración de ventanas de LUCIUS</h1>
<p class="lead">Los cuatro temas Aurorae de <code>theme/aurorae/</code>, montados como lo hace KWin:
las nueve piezas de <code>decoration.svg</code> se estiran alrededor de una ventana de prueba, con las
luces de <code>close.svg</code>, <code>minimize.svg</code>, <code>maximize.svg</code> y
<code>restore.svg</code>. El título usa Inter Bold de 15 px, como <code>typography.window-title</code>;
en Plasma, KWin usa la fuente de títulos del sistema. Los cielos del fondo son provisionales.</p>
<div id="errors"></div>
<div class="sources" aria-hidden="true">
@SOURCES@
</div>
<div id="boards"></div>
<script>
const DATA = @DATA@;
const LAYOUT = @LAYOUT@;
const SVGNS = "http://www.w3.org/2000/svg";
const PIECES = ["topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright"];
const errors = [];

function el(tag, cls, parent) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (parent) parent.appendChild(node);
  return node;
}

// The bounds of every piece, measured the way KSvg does: from the element's bounding box.
function bbox(id) {
  const node = document.getElementById(id);
  if (!node) { errors.push("falta el elemento " + id); return [0, 0, 1, 1]; }
  const b = node.getBBox();
  return [b.x, b.y, b.width, b.height];
}

function use(id, box, x, y, w, h, parent, cls) {
  const svg = document.createElementNS(SVGNS, "svg");
  svg.setAttribute("class", cls || "piece");
  svg.setAttribute("viewBox", box.join(" "));
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("width", w);
  svg.setAttribute("height", h);
  svg.style.left = x + "px";
  svg.style.top = y + "px";
  const ref = document.createElementNS(SVGNS, "use");
  ref.setAttribute("href", "#" + id);
  svg.appendChild(ref);
  parent.appendChild(svg);
}

function client(v, parent, x, y, w, h) {
  const c = DATA[v].client;
  const node = el("div", "client", parent);
  Object.assign(node.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  for (const [key, value] of Object.entries({ base: c.base, sunken: c.sunken, text: c.text,
      secondary: c.secondary, border: c.border, selection: c.selection, "selection-text": c.selectionText,
      hover: c.hover })) node.style.setProperty("--" + key, value);
  node.innerHTML = '<aside class="side"><p>Favoritos</p><ul><li>Inicio</li><li class="sel">Documentos</li>' +
    '<li>Descargas</li><li>Imágenes</li><li>Música</li></ul></aside>' +
    '<main class="main"><h3>Documentos</h3><div class="meta">4 elementos</div>' +
    '<div class="row"><span>Proyecto Alba.odt</span><span>hoy</span></div>' +
    '<div class="row"><span>Presupuesto 2027.ods</span><span>ayer</span></div>' +
    '<div class="row"><span>Notas de diseño.md</span><span>lunes</span></div>' +
    '<div class="row"><span>Capturas</span><span>carpeta</span></div></main>';
}

// ButtonsOnLeft=XIA puts close first; the Windows profile, ButtonsOnRight=IAX, puts it last.
function lights(v, parent, x0, state, maximized, right) {
  const third = maximized ? "restore" : "maximize";
  (right ? ["minimize", third, "close"] : ["close", "minimize", third]).forEach((kind, i) => {
    const id = v + "--" + kind + "--" + state + "-center";
    use(id, bbox(id), x0 + i * LAYOUT.buttonWidth, 0, LAYOUT.buttonWidth, LAYOUT.titleHeight, parent, "light");
  });
}

// One decorated window, w x h including the title bar, with its top-left corner at (x, y).
function decorated(v, parent, x, y, w, h, opts) {
  const d = DATA[v];
  const t = LAYOUT.titleHeight;
  const win = el("div", "win", parent);
  Object.assign(win.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  // What KWin does behind the glass of the title bar.
  const blur = "blur(" + d.blur[0] + "px) saturate(" + d.blur[1] + ")";
  Object.assign(el("div", "behind", win).style, { height: t + "px", backdropFilter: blur, webkitBackdropFilter: blur,
    borderRadius: opts.maximized ? "0" : d.radius + "px " + d.radius + "px 0 0" });
  if (opts.maximized) {
    // FrameSvg stretches the maximized centre over the whole window.
    const id = v + "--" + (opts.active ? "decoration-maximized" : "decoration-maximized-inactive") + "-center";
    use(id, bbox(id), 0, 0, w, h, win);
  } else {
    const prefix = opts.active ? "decoration" : "decoration-inactive";
    const [pl, pt, pr, pb] = d.pad;
    const fw = w + pl + pr, fh = h + pt + pb;
    const boxes = {};
    for (const name of PIECES) {
      const id = v + "--" + prefix + "-" + name;
      boxes[name] = bbox(id);
      const expected = d.pieces[prefix + "-" + name];
      if (boxes[name].some((value, i) => Math.abs(value - expected[i]) > 0.01))
        errors.push(id + ": " + boxes[name].join(",") + " en lugar de " + expected.join(","));
    }
    const L = boxes.topleft[2], T = boxes.topleft[3], R = boxes.topright[2], B = boxes.bottomleft[3];
    const cols = [[0, L], [L, fw - R], [fw - R, fw]], rows = [[0, T], [T, fh - B], [fh - B, fh]];
    PIECES.forEach((name, i) => {
      const [c0, c1] = cols[i % 3], [r0, r1] = rows[Math.floor(i / 3)];
      use(v + "--" + prefix + "-" + name, boxes[name], c0 - pl, r0 - pt, c1 - c0, r1 - r0, win);
    });
  }
  client(v, win, 0, t, w, h - t - (opts.maximized ? 0 : LAYOUT.bottomBorder));
  const title = el("div", "title", win);
  const left = LAYOUT.titleEdge + LAYOUT.spacer + LAYOUT.titleGap;
  Object.assign(title.style, { left: left + "px", top: "0", width: (w - 2 * left) + "px", height: t + "px",
    color: d.text[opts.active ? 0 : 1] });
  title.textContent = opts.title || "Documentos";
  const x0 = opts.right ? w - LAYOUT.titleEdge - LAYOUT.spacer : LAYOUT.titleEdge;
  lights(v, win, x0, opts.state || (opts.active ? "active" : "inactive"), opts.maximized, opts.right);
  return win;
}

function scene(v, grid, label, opts) {
  const wrap = el("div", "", grid);
  const box = el("div", "scene sky-" + DATA[v].theme, wrap);
  if (opts.maximized) decorated(v, box, 0, 0, 580, 380, opts);
  else decorated(v, box, 80, 56, 420, 230, opts);
  el("p", "caption-label", wrap).textContent = label;
}

function board(id, title, scenes) {
  const node = el("section", "board", document.getElementById("boards"));
  node.id = id;
  el("h2", "", node).textContent = title;
  const grid = el("div", "grid", node);
  for (const [v, label, opts] of scenes) scene(v, grid, label, opts);
}

for (const v of ["lucius-dia", "lucius-noche"]) {
  board("tablero-" + DATA[v].theme, DATA[v].label, [
    [v, "Activa", { active: true }],
    [v, "Sin foco: barra sin brillo, luces grises y título secundario", { active: false, title: "Notas" }],
    [v, "Puntero sobre las luces: aparecen los símbolos", { active: true, state: "hover" }],
    [v, "Maximizada: sin sombra ni esquinas", { active: true, maximized: true }],
  ]);
}
board("tablero-luz-pura", "Luz pura: anillos más gruesos, contorno opaco y símbolos siempre visibles", [
  ["lucius-dia-luz-pura", "LUCIUS Día · Luz pura, activa", { active: true }],
  ["lucius-dia-luz-pura", "LUCIUS Día · Luz pura, sin foco", { active: false, title: "Notas" }],
  ["lucius-noche-luz-pura", "LUCIUS Noche · Luz pura, activa", { active: true }],
  ["lucius-noche-luz-pura", "LUCIUS Noche · Luz pura, sin foco", { active: false, title: "Notas" }],
]);

board("tablero-windows", "Perfil Windows: las luces a la derecha, en el orden de Windows", [
  ["lucius-dia", "LUCIUS Día, activa", { active: true, right: true }],
  ["lucius-noche", "LUCIUS Noche, con el puntero sobre las luces", { active: true, right: true, state: "hover" }],
]);

// The lights, twice their size, in every state, on their own title bar colours.
(function () {
  const node = el("section", "board", document.getElementById("boards"));
  node.id = "tablero-luces";
  el("h2", "", node).textContent = "Las luces en cada estado (al doble de tamaño)";
  const grid = el("div", "lights-grid", node);
  const states = [["active", "Activa", false], ["hover", "Puntero encima", false],
    ["pressed", "Pulsada", false], ["inactive", "Sin foco", false],
    ["hover-inactive", "Sin foco, encima", false], ["deactivated", "Desactivada", false],
    ["hover", "Maximizada, encima", true]];
  el("div", "head left", grid);
  for (const [, label] of states) el("div", "head", grid).textContent = label;
  for (const v of Object.keys(DATA)) {
    const d = DATA[v];
    el("div", "head left", grid).textContent = d.label;
    for (const [state, , maximized] of states) {
      const strip = el("div", "strip sky-" + d.theme, grid);
      const bar = el("div", "", strip);
      const inactive = state.endsWith("inactive");
      Object.assign(bar.style, { position: "absolute", left: "0", top: "0", width: "100px", height: "36px",
        transformOrigin: "0 0", transform: "scale(2)",
        background: inactive || maximized ? d.bar[1] : "linear-gradient(" + d.bar[0] + ", " + d.bar[1] + ")",
        boxShadow: maximized ? "none" : "inset 0 -1px 0 " + d.rule });
      lights(v, bar, LAYOUT.titleEdge, state, maximized);
    }
  }
})();

if (errors.length) {
  const box = document.getElementById("errors");
  box.className = "error";
  box.textContent = "Las piezas no cuadran: " + errors.join("; ");
  console.error(errors.join("\\n"));
}
document.body.dataset.ready = "1";
</script>
</body>
</html>
"""


# --------------------------------------------------------------------------- files

def generate() -> dict:
    """Every generated file, as {path relative to theme/aurorae: bytes}."""
    files = {}
    for theme, profile in VARIANTS:
        pal = palette(theme, profile)
        name = variant_name(theme, profile)
        files[f"{name}/decoration.svg"] = decoration_svg(pal)
        for kind in BUTTON_FILES:
            files[f"{name}/{kind}.svg"] = button_svg(pal, kind)
        files[f"{name}/{name}rc"] = rc_text(pal)
        files[f"{name}/metadata.desktop"] = metadata_text(theme, profile)
    files[PREVIEW] = preview_html()
    return {path: text.encode("utf-8") for path, text in sorted(files.items())}


def theme_dirs() -> list:
    return [variant_name(theme, profile) for theme, profile in VARIANTS]


def stale(out: Path = OUT) -> list:
    """Generated files that are missing or differ under out, and extra files in the theme folders."""
    files = generate()
    problems = []
    for path, content in files.items():
        target = out / path
        if not target.is_file():
            problems.append(f"{path} (missing)")
        elif target.read_bytes() != content:
            problems.append(f"{path} (differs)")
    for folder in theme_dirs():
        if (out / folder).is_dir():
            for extra in sorted((out / folder).iterdir()):
                if f"{folder}/{extra.name}" not in files:
                    problems.append(f"{folder}/{extra.name} (not generated)")
    return problems


def write(out: Path = OUT) -> list:
    files = generate()
    for folder in theme_dirs():
        if (out / folder).is_dir():
            for extra in (out / folder).iterdir():
                if f"{folder}/{extra.name}" not in files and extra.is_file():
                    extra.unlink()
    for path, content in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return list(files)


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="do not write; exit with code 1 if a committed file is stale")
    parser.add_argument("--out", type=Path, default=OUT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.check:
            problems = stale(args.out)
            for problem in problems:
                print(f"stale: {problem}")
            if problems:
                print("Run python3 tools/aurea_aurorae.py and commit the result.")
                return 1
            print(f"{len(generate())} files up to date")
            return 0
        written = write(args.out)
    except cc.TokenError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {len(written)} files to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
