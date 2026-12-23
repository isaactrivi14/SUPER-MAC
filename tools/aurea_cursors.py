#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draws «Pluma», the cursors of LUCIUS: white, with a soft outline and a slight halo.

Each shape is described once, as a function that says how far a point is from its edge. From it
come the two formats that a desktop needs, so they cannot drift apart:

- cursors_scalable/NAME/*.svg: what KWin draws at any size (KDE's «SVG cursor format»);
- cursors/NAME: Xcursor files, for the applications of X11 and the ones that draw their own.

The arrow is a feather: two faces with the light from the upper left, like everything in Áurea,
and its quill between them. What waits is the Eclipse, with its light going around the world.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/aurea_cursors.py CARPETA            writes the theme in CARPETA/pluma
    python3 tools/aurea_cursors.py CARPETA --svg      only the SVG files, which are quick
"""
from __future__ import annotations

import argparse
import json
import math
import struct
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Sequence, Tuple

SPDX = "SPDX-License-Identifier"  # apart from its value, so that reuse does not read the templates
LICENSE = "CC-BY-SA-4.0"

Point = Tuple[float, float]
Shape = Callable[[float, float], float]  # how far the edge is: negative inside, positive outside

CANVAS = 32      # side of every drawing...
NOMINAL = 24     # ...of a cursor that calls itself of 24, the usual size
SIZES = (24, 36, 48, 72, 96)  # the ones of the Xcursor files
GRID, MARGIN = 0.25, 5  # of the search for the edges, and how far it goes around the canvas
FRAMES, DELAY = 24, 50  # one turn of the Eclipse in 1.2 s

INK = (0x16, 0x18, 0x2A)      # the outline and the halo
LIGHT = (0xFF, 0xFF, 0xFF)    # the face that looks at the light
SHADE = (0xDC, 0xE1, 0xF3)    # the face that does not
QUILL = (0x9A, 0xA4, 0xCC)
GOLD, DAWN = (0xF0, 0xC8, 0x5E), (0xFF, 0xF1, 0xC9)
ROSE = (0xE8, 0x4A, 0x5F)     # what cannot be done
OUTLINE, OUTLINE_ALPHA = 0.95, 0.84
HALO = ((2.9, 0.035), (2.4, 0.045), (1.9, 0.055), (1.4, 0.065))  # how far it goes and how strong
HALO_DROP = 0.7               # it falls a little, because the light comes from above


# ------------------------------------------------------------------------ shapes
def circle(x: float, y: float, radius: float) -> Shape:
    return lambda px, py: math.hypot(px - x, py - y) - radius


def capsule(a: Point, b: Point, radius: float, end: float = -1) -> Shape:
    """A line with round ends; with `end`, it goes from one radius to the other."""
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    long = dx * dx + dy * dy
    last = radius if end < 0 else end

    def distance(px: float, py: float) -> float:
        share = min(1.0, max(0.0, ((px - ax) * dx + (py - ay) * dy) / long)) if long else 0.0
        return math.hypot(px - ax - share * dx, py - ay - share * dy) - radius - (last - radius) * share

    return distance


def box(x: float, y: float, wide: float, tall: float, radius: float) -> Shape:
    """A box with round corners around its centre."""
    half_w, half_h = wide / 2 - radius, tall / 2 - radius

    def distance(px: float, py: float) -> float:
        dx, dy = abs(px - x) - half_w, abs(py - y) - half_h
        return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - radius

    return distance


def polygon(points: Sequence[Point], radius: float = 0.0) -> Shape:
    """A closed polygon with its corners rounded outwards."""
    edges = [(ax, ay, bx - ax, by - ay, 1 / ((bx - ax) ** 2 + (by - ay) ** 2)) for (ax, ay), (bx, by) in zip(points, list(points[1:]) + [points[0]])]

    def distance(px: float, py: float) -> float:
        best, inside = math.inf, False
        for ax, ay, dx, dy, over in edges:
            wx, wy = px - ax, py - ay
            share = (wx * dx + wy * dy) * over
            share = 0.0 if share < 0 else 1.0 if share > 1 else share
            ox, oy = wx - share * dx, wy - share * dy
            away = ox * ox + oy * oy
            if away < best:
                best = away
            if (ay > py) != (ay + dy > py) and px < ax + dx * wy / dy:
                inside = not inside
        return (-math.sqrt(best) if inside else math.sqrt(best)) - radius

    return distance


def ring(x: float, y: float, radius: float, half: float) -> Shape:
    return lambda px, py: abs(math.hypot(px - x, py - y) - radius) - half


def union(*shapes: Shape) -> Shape:
    return lambda px, py: min(shape(px, py) for shape in shapes)


def melt(soft: float, *shapes: Shape) -> Shape:
    """A union whose inner corners are rounded, like fingers that come out of a hand."""
    def distance(px: float, py: float) -> float:
        total = shapes[0](px, py)
        for shape in shapes[1:]:
            other = shape(px, py)
            near = max(soft - abs(total - other), 0.0) / soft
            total = min(total, other) - near * near * soft / 4
        return total

    return distance


def both(*shapes: Shape) -> Shape:
    return lambda px, py: max(shape(px, py) for shape in shapes)


def without(shape: Shape, hole: Shape) -> Shape:
    return lambda px, py: max(shape(px, py), -hole(px, py))


def turned(shape: Shape, degrees: float, x: float = 16, y: float = 16) -> Shape:
    """The same shape, turned clockwise around a point."""
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return lambda px, py: shape(x + (px - x) * cos + (py - y) * sin, y - (px - x) * sin + (py - y) * cos)


def moved(shape: Shape, dx: float, dy: float) -> Shape:
    return lambda px, py: shape(px - dx, py - dy)


def side(a: Point, b: Point) -> Shape:
    """Everything at the right of someone who walks from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy)
    return lambda px, py: ((px - a[0]) * dy - (py - a[1]) * dx) / long


def curve(a: Point, b: Point, bend: float, steps: int = 7) -> List[Point]:
    """From a to b (without b), bending towards the left of someone who walks it."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    long = math.hypot(dx, dy)
    middle = ((a[0] + b[0]) / 2 + dy / long * bend * 2, (a[1] + b[1]) / 2 - dx / long * bend * 2)
    points = []
    for step in range(steps):
        t = step / steps
        points.append(tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * middle[i] + t * t * b[i] for i in (0, 1)))
    return points


# ------------------------------------------------------------------------ paint
@dataclass(frozen=True)
class Fill:
    """A shape with a colour, or with two that go from the upper left to the lower right."""

    shape: Shape
    colour: Tuple[int, int, int]
    alpha: float = 1.0
    other: Tuple[int, int, int] = ()

    def at(self, x: float, y: float) -> Tuple[float, ...]:
        if not self.other:
            return self.colour
        share = min(1.0, max(0.0, (x + y) / 2 / CANVAS))
        return tuple(a + (b - a) * share for a, b in zip(self.colour, self.other))


@dataclass(frozen=True)
class Cursor:
    """What a cursor carries: its outline goes around `body`, and the fills go over it."""

    body: Shape
    spot: Point
    fills: Tuple[Fill, ...]
    names: Tuple[str, ...] = ()  # the other names that programs ask for
    turning: Callable[[float], Tuple[Fill, ...]] = field(default=None, compare=False)  # of one that moves: what goes on top, by its angle


def white(shape: Shape) -> Fill:
    return Fill(shape, LIGHT, other=SHADE)


# --- the feather
TIP: Point = (5.0, 4.0)
LEAN = math.radians(68)  # where it points from: down and a little to the right
ROUND = 0.75


def along(far: float, aside: float) -> Point:
    """A point of the feather: how far from its tip and how far to its right."""
    return (TIP[0] + far * math.cos(LEAN) + aside * math.sin(LEAN), TIP[1] + far * math.sin(LEAN) - aside * math.cos(LEAN))


def feather() -> Tuple[Shape, Tuple[Fill, ...]]:
    top, left, notch, right = along(ROUND, 0), along(18.6, -6.1), along(14.9, 0), along(18.6, 6.1)
    body = polygon(curve(top, right, 0.55) + curve(right, notch, 0.35, 4) + curve(notch, left, 0.35, 4) + curve(left, top, 0.55), ROUND)
    fold = side(along(0, 0), along(20, 0))
    return body, (Fill(body, LIGHT), Fill(both(body, lambda x, y: -fold(x, y)), SHADE),
                  Fill(capsule(along(8.2, 0), along(14.6, 0), 0.10, 0.42), QUILL))


# --- the small signs that go next to the feather
def sign(*marks: Shape) -> Callable[[Tuple[int, int, int], Tuple[int, int, int]], Tuple[Shape, Tuple[Fill, ...]]]:
    plate = circle(23.2, 23.2, 5.6)
    return lambda colour, ink: (plate, (Fill(plate, colour), *(Fill(mark, ink) for mark in marks)))


def with_sign(plate: Shape, extra: Tuple[Fill, ...], *names: str) -> Cursor:
    body, fills = feather()
    return Cursor(union(body, plate), TIP, fills + extra, names)


def arrow_sign(x: float, y: float, size: float, degrees: float) -> Shape:
    """A small arrow that goes to the right before it is turned."""
    return turned(union(capsule((x - size, y), (x + size, y), 0.62), capsule((x + size, y), (x + size * 0.25, y - size * 0.75), 0.62),
                        capsule((x + size, y), (x + size * 0.25, y + size * 0.75), 0.62)), degrees, x, y)


# --- arrows of two heads
def head(reach: float) -> Shape:
    """The head of a double arrow that ends at this distance to the right of the centre."""
    return polygon([(16 + reach - 0.5, 16), (16 + reach - 5.0, 11.9), (16 + reach - 5.0, 20.1)], 0.5)


def double(degrees: float, *names: str) -> Cursor:
    line = union(box(16, 16, 12, 2.5, 0.4), head(11), turned(head(11), 180))
    body = turned(line, degrees)
    return Cursor(body, (16, 16), (white(body),), names)


def divided(degrees: float, *names: str) -> Cursor:
    """Two arrows that push a wall."""
    body = turned(union(head(11), turned(head(11), 180), box(16, 16, 2.4, 19, 0.8)), degrees)
    return Cursor(body, (16, 16), (white(body),), names)


# --- hands
def hand(fingers: Sequence[Tuple[Point, Point, float]], thumb: Tuple[Point, Point, float], palm: Shape, folds: Sequence[Tuple[Point, Point]],
         *names: str, spot: Point) -> Cursor:
    whole = melt(1.8, melt(0.4, palm, *(capsule(*finger) for finger in fingers)), capsule(*thumb))
    return Cursor(whole, spot, (white(whole), *(Fill(capsule(*fold, 0.26), QUILL) for fold in folds)), names)


def pointing() -> Cursor:
    fingers = (((13.0, 5.8), (13.0, 18.5), 1.85), ((16.75, 12.7), (16.75, 18.5), 1.78), ((20.3, 13.5), (20.3, 18.5), 1.70), ((23.55, 14.9), (23.55, 19.0), 1.50))
    folds = (((14.9, 15.2), (14.9, 18.9)), ((18.55, 15.6), (18.55, 18.9)), ((22.02, 16.6), (22.02, 18.9)))
    return hand(fingers, ((8.0, 17.2), (12.6, 22.8), 1.75), box(18.1, 21.9, 13.9, 9.8, 4.5), folds, "hand1", "hand2", "pointing_hand", "9d800788f1b08800ae810202380a0822",
                "e29285e634086352946a0e7090d73106", spot=(13.0, 4.2))


def open_hand() -> Cursor:
    fingers = (((10.0, 9.8), (12.4, 18.5), 1.55), ((14.4, 7.0), (15.1, 18.5), 1.62), ((18.9, 7.4), (18.3, 18.5), 1.62), ((23.0, 10.2), (21.4, 18.5), 1.48))
    return hand(fingers, ((6.2, 16.9), (11.8, 22.4), 1.65), box(16.9, 21.4, 12.0, 10.2, 4.6), (), "openhand", spot=(16, 16))


def closed_hand() -> Cursor:
    fingers = (((11.7, 13.6), (11.7, 18.5), 1.80), ((15.35, 12.5), (15.35, 18.5), 1.85), ((19.0, 12.9), (19.0, 18.5), 1.80), ((22.4, 14.3), (22.4, 18.5), 1.60))
    folds = (((13.52, 15.2), (13.52, 18.4)), ((17.2, 15.0), (17.2, 18.4)), ((20.8, 15.9), (20.8, 18.4)))
    return hand(fingers, ((8.0, 18.6), (12.0, 21.8), 1.75), box(16.95, 21.0, 14.0, 9.6, 4.4), folds, "closedhand", "dnd-move", "dnd-none", "move",
                "4498f0e0c1937ffe01fd06f973665830", "9081237383d90e509aa00f00170e968f", "fcf21c00b30f7e3f83fe0dfd12e71cff", spot=(16, 16))


# --- the Eclipse
def eclipse(x: float, y: float, size: float) -> Tuple[Shape, Callable[[float], Tuple[Fill, ...]]]:
    """A dark world with the light behind it. The light goes around."""
    disc = circle(x, y, size)

    def at(degrees: float) -> Tuple[Fill, ...]:
        turn = math.radians(degrees)
        lean = size * 0.20
        world = circle(x - lean * math.cos(turn), y - lean * math.sin(turn), size * 0.74)
        glow = circle(x + size * 0.62 * math.cos(turn), y + size * 0.62 * math.sin(turn), size * 0.52)
        return Fill(disc, GOLD), Fill(both(disc, glow), DAWN), Fill(world, INK)

    return disc, at


def waiting() -> Cursor:
    disc, at = eclipse(16, 16, 9.4)
    return Cursor(disc, (16, 16), (), ("watch",), at)


def working() -> Cursor:
    body, fills = feather()
    disc, at = eclipse(23.4, 9.2, 5.4)
    return Cursor(union(body, disc), TIP, fills, ("half-busy", "left_ptr_watch", "00000000000000020006000e7e9ffc3f", "08e8e1c95fe2fc01f976f1e063a24ccd",
                                                  "3ecb610c1bf2410f44200f48c40d3599"), at)


# --- text, precision and the rest
def beam(degrees: float, *names: str) -> Cursor:
    """The bar that goes between two letters."""
    ends = [capsule((16 + aside * 0.5, y), (16 + aside * 3.1, y + away), 0.62) for y, away in ((7.9, -0.35), (24.1, 0.35)) for aside in (-1, 1)]
    body = turned(melt(0.5, box(16, 16, 1.45, 16.4, 0.3), *ends), degrees)
    return Cursor(body, (16, 16), (Fill(body, LIGHT),), names)


def cross() -> Cursor:
    arms = [turned(box(16, 8.6, 1.5, 7.6, 0.6), degrees) for degrees in (0, 90, 180, 270)]
    body = union(circle(16, 16, 0.95), *arms)
    return Cursor(body, (16, 16), (Fill(body, LIGHT),), ("cross", "tcross"))


def cell() -> Cursor:
    body = union(box(16, 16, 5.0, 16, 1.0), box(16, 16, 16, 5.0, 1.0))
    return Cursor(body, (16, 16), (white(body),), ("plus",))


def everywhere() -> Cursor:
    heads = [turned(polygon([(26.0, 16), (22.2, 12.7), (22.2, 19.3)], 0.5), degrees) for degrees in (0, 90, 180, 270)]
    body = union(box(16, 16, 14, 2.4, 0.4), box(16, 16, 2.4, 14, 0.4), *heads)
    return Cursor(body, (16, 16), (white(body),), ("fleur", "size_all"))


def forbidden_mark(x: float, y: float, size: float) -> Shape:
    """A ring with its bar."""
    bar = size * 0.7071
    return union(ring(x, y, size, size * 0.17), capsule((x - bar, y - bar), (x + bar, y + bar), size * 0.17))


def forbidden() -> Cursor:
    disc = circle(16, 16, 9.0)
    return Cursor(disc, (16, 16), (white(disc), Fill(forbidden_mark(16, 16, 6.5), ROSE)), ("circle", "crossed_circle", "03b6e0fcb3499374a867c041f52298f0"))


def lens(more: bool) -> Cursor:
    glass = circle(14, 14, 8.0)
    body = union(glass, capsule((20.4, 20.4), (25.4, 25.4), 2.0))
    marks = [capsule((10.6, 14), (17.4, 14), 0.85)] + ([capsule((14, 10.6), (14, 17.4), 0.85)] if more else [])
    return Cursor(body, (14, 14), (white(body), Fill(ring(14, 14, 6.6, 0.45), QUILL), *(Fill(mark, INK) for mark in marks)))


@lru_cache(maxsize=None)
def cursors() -> Dict[str, Cursor]:
    x, y = 23.2, 23.2
    plus = union(capsule((x - 2.6, y), (x + 2.6, y), 0.72), capsule((x, y - 2.6), (x, y + 2.6), 0.72))
    hook = [(x + 1.75 * math.cos(math.radians(turn)), y - 1.35 + 1.75 * math.sin(math.radians(turn))) for turn in range(-190, 61, 25)] + [(x, y + 1.15)]
    question = union(*(capsule(a, b, 0.62) for a, b in zip(hook, hook[1:])), circle(x, y + 3.05, 0.78))
    menu = union(*(capsule((x - 2.5, y + line), (x + 2.5, y + line), 0.58) for line in (-2.1, 0.0, 2.1)))
    link = arrow_sign(x, y, 2.7, -45)
    body, fills = feather()
    paper = (LIGHT, INK)
    return {
        "default": Cursor(body, TIP, fills, ("arrow", "left_ptr", "top_left_arrow")),
        "help": with_sign(*sign(question)(*paper), "left_ptr_help", "question_arrow", "whats_this", "5c6cd98b3f3ebcb1f9c7f1c204630408", "d9ce0ab605698f320427677b458ad60b"),
        "context-menu": with_sign(*sign(menu)(*paper)),
        "copy": with_sign(*sign(plus)(*paper), "dnd-copy", "1081e37283d90000800003c07f3ef6bf", "6407b0e94181790501fd1e167b474872", "b66166c04f8c3109214a4fbd64a50fc8"),
        "alias": with_sign(*sign(link)(*paper), "link", "3085a0e285430894940527032f8b26df", "640fb0e74195791501fd1ed57b41487f", "a2a266d0498c3104214a47bd64ab0fc8"),
        "no-drop": with_sign(*sign(forbidden_mark(x, y, 3.3))(LIGHT, ROSE), "dnd-no-drop", "forbidden"),
        "progress": working(),
        "wait": waiting(),
        "pointer": pointing(),
        "grab": open_hand(),
        "grabbing": closed_hand(),
        "text": beam(0, "ibeam", "xterm"),
        "vertical-text": beam(90),
        "crosshair": cross(),
        "cell": cell(),
        "all-scroll": everywhere(),
        "not-allowed": forbidden(),
        "zoom-in": lens(True),
        "zoom-out": lens(False),
        "ew-resize": double(0, "e-resize", "w-resize", "size_hor", "size-hor", "h_double_arrow", "sb_h_double_arrow", "left_side", "right_side", "028006030e0e7ebffc7f7070c0600140"),
        "ns-resize": double(90, "n-resize", "s-resize", "size_ver", "size-ver", "v_double_arrow", "sb_v_double_arrow", "top_side", "bottom_side", "00008160000006810000408080010102"),
        "nwse-resize": double(45, "nw-resize", "se-resize", "size_fdiag", "size-fdiag", "top_left_corner", "bottom_right_corner", "c7088f0f3e6c8088236ef8e1e3e70000"),
        "nesw-resize": double(-45, "ne-resize", "sw-resize", "size_bdiag", "size-bdiag", "top_right_corner", "bottom_left_corner", "fcf1c3c7cd4491d801f1e1c78f100000"),
        "col-resize": divided(0, "split_h", "14fef782d02440884392942c11205230"),
        "row-resize": divided(90, "split_v", "2870a09082c103050810ffdffffe0204"),
    }


# ------------------------------------------------------------------------ the edges, for the SVG
def trace(shape: Shape, level: float = 0.0) -> List[List[Point]]:
    """The lines where the shape is at this distance of its edge (marching squares)."""
    count = round((CANVAS + 2 * MARGIN) / GRID) + 1
    grid = [[shape(column * GRID - MARGIN, row * GRID - MARGIN) - level for column in range(count)] for row in range(count)]
    follow: Dict[Tuple[Tuple[int, int], ...], Tuple[Tuple[int, int], ...]] = {}  # by the sides of the grid that it crosses

    def cut(a: Tuple[int, int], b: Tuple[int, int]) -> Point:
        """Where the edge crosses the side between two corners."""
        first, second = grid[a[1]][a[0]], grid[b[1]][b[0]]
        share = first / (first - second)
        return ((a[0] + (b[0] - a[0]) * share) * GRID - MARGIN, (a[1] + (b[1] - a[1]) * share) * GRID - MARGIN)

    for row in range(count - 1):
        upper, lower = grid[row], grid[row + 1]
        for column in range(count - 1):
            inside = (upper[column] < 0, upper[column + 1] < 0, lower[column + 1] < 0, lower[column] < 0)
            if all(inside) or not any(inside):
                continue
            corners = ((column, row), (column + 1, row), (column + 1, row + 1), (column, row + 1))
            sides = [tuple(sorted((corners[i], corners[(i + 1) % 4]))) for i in range(4)]
            leaves = [i for i in range(4) if inside[i] and not inside[(i + 1) % 4]]
            enters = [i for i in range(4) if not inside[i] and inside[(i + 1) % 4]]
            if len(leaves) == 2 and sum(grid[y][x] for x, y in corners) < 0:  # two opposite corners, joined in the middle
                enters.reverse()
            for leave, enter in zip(leaves, enters):
                follow[sides[leave]] = sides[enter]
    loops = []
    while follow:
        first, place = follow.popitem()
        loop = [cut(*first)]
        while place != first:
            loop.append(cut(*place))
            place = follow.pop(place)
        loops.append(simplify([point for index, point in enumerate(loop) if math.dist(point, loop[index - 1]) > 1e-6]))
    return sorted(loop for loop in loops if len(loop) > 2)


def simplify(loop: List[Point], error: float = 0.012) -> List[Point]:
    """Takes out the points that a straight line already goes through (Douglas-Peucker)."""
    start = loop.index(min(loop))
    loop = loop[start:] + loop[:start]
    far = max(range(len(loop)), key=lambda i: math.dist(loop[i], loop[0]))

    def reduce(points: List[Point]) -> List[Point]:
        if len(points) < 3:
            return points[:-1]
        distance = capsule(points[0], points[-1], 0.0)
        worst = max(range(1, len(points) - 1), key=lambda i: distance(*points[i]))
        if distance(*points[worst]) <= error:
            return points[:1]
        return reduce(points[:worst + 1]) + reduce(points[worst:])

    return reduce(loop[:far + 1]) + reduce(loop[far:] + loop[:1])


def path(shape: Shape, level: float = 0.0, drop: float = 0.0) -> str:
    def number(value: float) -> str:
        return f"{value:.2f}".rstrip("0").rstrip(".")

    return "".join("M" + "L".join(f"{number(x)} {number(y + drop)}" for x, y in loop) + "Z" for loop in trace(shape, level))


def hexa(colour: Sequence[float]) -> str:
    return "#" + "".join(f"{round(value):02x}" for value in colour)


def svg_fills(fills: Sequence[Fill], known: Dict[int, str]) -> List[str]:
    lines = []
    for fill in fills:
        data = known.setdefault(id(fill.shape), path(fill.shape))
        paint = "url(#luz)" if fill.other else hexa(fill.colour)
        lines.append(f'  <path fill="{paint}" fill-rule="evenodd" d="{data}"/>')
    return lines


def svg(cursor: Cursor) -> List[str]:
    """One drawing, or one for each moment of a cursor that moves."""
    head_lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS}" height="{CANVAS}" viewBox="0 0 {CANVAS} {CANVAS}">',
                  f"  <!-- {SPDX}: {LICENSE} -->",
                  f'  <linearGradient id="luz" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{CANVAS}" y2="{CANVAS}">'
                  f'<stop offset="0" stop-color="{hexa(LIGHT)}"/><stop offset="1" stop-color="{hexa(SHADE)}"/></linearGradient>']
    edges = [f'  <path fill="{hexa(INK)}" fill-opacity="{alpha}" fill-rule="evenodd" d="{path(cursor.body, far, HALO_DROP)}"/>' for far, alpha in HALO]
    edges.append(f'  <path fill="{hexa(INK)}" fill-opacity="{OUTLINE_ALPHA}" fill-rule="evenodd" d="{path(cursor.body, OUTLINE)}"/>')
    known: Dict[int, str] = {}
    still = head_lines + edges + svg_fills(cursor.fills, known)
    if not cursor.turning:
        return ["\n".join(still + ["</svg>", ""])]
    return ["\n".join(still + svg_fills(cursor.turning(360 * frame / FRAMES - 90), {}) + ["</svg>", ""]) for frame in range(FRAMES)]


# ------------------------------------------------------------------------ pixels, for Xcursor
def grid_of(shape: Shape, size: int, drop: float = 0.0) -> List[float]:
    """How far the edge is from the centre of every pixel, in pixels."""
    side_px = CANVAS * size // NOMINAL
    scale = size / NOMINAL
    return [shape((column + 0.5) / scale, (row + 0.5) / scale - drop) * scale for row in range(side_px) for column in range(side_px)]


def cover(distance: float) -> float:
    return 0.0 if distance >= 0.5 else 1.0 if distance <= -0.5 else 0.5 - distance


def lay(pixels: List[List[float]], coverage: Sequence[float], alpha: float, colour: Callable[[int], Sequence[float]]) -> None:
    """Paints over the pixels, that keep their colour already multiplied by their alpha."""
    for index, part in enumerate(coverage):
        if part <= 0:
            continue
        strong = part * alpha
        red, green, blue = colour(index)
        pixel = pixels[index]
        keep = 1 - strong
        pixel[0] = pixel[0] * keep + red * strong
        pixel[1] = pixel[1] * keep + green * strong
        pixel[2] = pixel[2] * keep + blue * strong
        pixel[3] = pixel[3] * keep + strong


def paint(cursor: Cursor, size: int) -> List[bytes]:
    """The pictures of a cursor at one size, as Xcursor wants them: BGRA, already multiplied."""
    side_px, scale = CANVAS * size // NOMINAL, size / NOMINAL
    pixels = [[0.0, 0.0, 0.0, 0.0] for _ in range(side_px * side_px)]
    halo = grid_of(cursor.body, size, HALO_DROP)
    for far, alpha in HALO:
        lay(pixels, [cover(value - far * scale) for value in halo], alpha, lambda _: INK)
    lay(pixels, [cover(value - OUTLINE * scale) for value in grid_of(cursor.body, size)], OUTLINE_ALPHA, lambda _: INK)

    def fill(target: List[List[float]], what: Fill) -> None:
        def colour(index: int) -> Sequence[float]:
            return what.at((index % side_px + 0.5) / scale, (index // side_px + 0.5) / scale)

        lay(target, [cover(value) for value in grid_of(what.shape, size)], what.alpha, colour)

    for what in cursor.fills:
        fill(pixels, what)

    def packed(source: List[List[float]]) -> bytes:
        return b"".join(bytes((round(blue), round(green), round(red), round(alpha * 255))) for red, green, blue, alpha in source)

    if not cursor.turning:
        return [packed(pixels)]
    frames = []
    for frame in range(FRAMES):
        moment = [list(pixel) for pixel in pixels]
        for what in cursor.turning(360 * frame / FRAMES - 90):
            fill(moment, what)
        frames.append(packed(moment))
    return frames


def xcursor(cursor: Cursor, sizes: Sequence[int] = SIZES) -> bytes:
    """A whole Xcursor file: its header, its index and one block for each picture.

    The ones that move carry half of their moments: few programs still read these files, and
    each picture of 96 takes 64 KB."""
    images = []
    for size in sizes:
        side_px, scale = CANVAS * size // NOMINAL, size / NOMINAL
        for picture in paint(cursor, size)[::2]:
            spot = [min(side_px - 1, int(value * scale)) for value in cursor.spot]
            block = struct.pack("<9I", 36, 0xFFFD0002, size, 1, side_px, side_px, *spot, 2 * DELAY if cursor.turning else 0) + picture
            images.append((size, block))
    place = 16 + 12 * len(images)
    index = b""
    for size, block in images:
        index += struct.pack("<3I", 0xFFFD0002, size, place)
        place += len(block)
    return struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(images)) + index + b"".join(block for _, block in images)


# ------------------------------------------------------------------------ the theme
INDEX = f"""\
# {SPDX}: {LICENSE}
[Icon Theme]
Name=Pluma
Comment=Los cursores de LUCIUS
Example=default
Inherits=Breeze_Light,breeze_cursors
"""


def drawings(name: str) -> List[str]:
    return svg(cursors()[name])


def pictures(name: str) -> bytes:
    return xcursor(cursors()[name])


def write(folder: Path, only_svg: bool = False, names: Sequence[str] = ()) -> None:
    theme = folder / "pluma"
    scalable, classic = theme / "cursors_scalable", theme / "cursors"
    scalable.mkdir(parents=True, exist_ok=True)
    (theme / "index.theme").write_text(INDEX, encoding="utf-8")
    names = names or list(cursors())
    with ProcessPoolExecutor() as pool:
        lines = pool.map(drawings, names)
        blocks = pool.map(pictures, names) if not only_svg else [b""] * len(names)
        for name, frames, block in zip(names, lines, blocks):
            cursor = cursors()[name]
            place = scalable / name
            place.mkdir(exist_ok=True)
            entries = []
            for number, drawing in enumerate(frames, 1):
                file = f"{name}-{number:02d}.svg" if len(frames) > 1 else f"{name}.svg"
                (place / file).write_text(drawing, encoding="utf-8")
                entries.append({"filename": file, "nominal_size": NOMINAL, "hotspot_x": cursor.spot[0], "hotspot_y": cursor.spot[1],
                                **({"delay": DELAY} if len(frames) > 1 else {})})
            (place / "metadata.json").write_text(json.dumps(entries, indent=1) + "\n", encoding="utf-8")
            if block:
                classic.mkdir(exist_ok=True)
                (classic / name).write_bytes(block)
            for other in cursor.names:
                for home in (scalable, classic) if block else (scalable,):
                    link = home / other
                    link.unlink(missing_ok=True)
                    link.symlink_to(name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, metavar="CARPETA")
    parser.add_argument("--svg", action="store_true", help="solo los SVG, sin los archivos de X11")
    options = parser.parse_args()
    write(options.folder, options.svg)
    print(f"{len(cursors())} cursores y {sum(len(cursor.names) for cursor in cursors().values())} nombres más, en {options.folder / 'pluma'}")


if __name__ == "__main__":
    main()
