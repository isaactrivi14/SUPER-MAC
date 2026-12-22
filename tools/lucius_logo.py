#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the LUCIUS logo: a world, the first light behind it, and the name.

The symbol is geometry: one circle (the world) and the space between two circles (the
light), with rounded tips. The same numbers feed the SVG files of design/marca/ and the
3D icon of tools/aurea3d.py, so they cannot drift apart. The name uses the outlines
of Inter Display SemiBold (SIL Open Font License 1.1), with our own spacing and round
dot, stored below as path data: no font is needed to generate or to show the logo.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/lucius_logo.py              # write design/marca/*.svg
    python3 tools/lucius_logo.py --check      # exit 1 if the committed SVGs differ
    python3 tools/lucius_logo.py --out DIR    # write (or check) another directory
    python3 tools/lucius_logo.py --metrics    # print the construction measurements
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path as FilePath
from typing import Callable, Dict, List, Optional, Sequence, Tuple

ROOT = FilePath(__file__).resolve().parent.parent
OUT = ROOT / "design" / "marca"

Point = Tuple[float, float]

# --------------------------------------------------------------------------- colours
TINTA = "#16181F"        # palette.dia.tinta: the world and the name on light backgrounds
TINTA_CLARA = "#F4F2FA"  # palette.noche.tinta-clara: the same on dark backgrounds
# The light, from its thickest point to its tips. Decorative: never for text.
LUZ_DIA = ("#FFB91F", "#EE7D00")
LUZ_NOCHE = ("#FFD35C", "#FF8F0F")
# The tile of the icon, from top to bottom: night, dawn and the first sun. The colours
# follow circles whose centre is HORIZON sides of the tile below its centre.
ALBA = ((0.0, "#1C2459"), (0.2, "#343075"), (0.4, "#5A469A"), (0.62, "#9569AB"),
        (0.82, "#DA8FA7"), (1.0, "#F8C7A6"))
HORIZON = 1.28
ICON_SYMBOL = 0.616   # width of the symbol, in sides of the tile


# ----------------------------------------------------------------------------- paths

class Path:
    """A path of moves, lines and cubics, in page coordinates (y grows downwards)."""

    def __init__(self, commands: Optional[List[tuple]] = None) -> None:
        self.commands: List[tuple] = commands or []

    def move(self, x: float, y: float) -> "Path":
        self.commands.append(("M", (x, y)))
        return self

    def line(self, x: float, y: float) -> "Path":
        self.commands.append(("L", (x, y)))
        return self

    def curve(self, a: Point, b: Point, end: Point) -> "Path":
        self.commands.append(("C", a, b, end))
        return self

    def close(self) -> "Path":
        self.commands.append(("Z",))
        return self

    def arc(self, cx: float, cy: float, r: float, start: float, end: float) -> "Path":
        """Circular arc as cubics of 90 degrees at most; the pen must be at its start."""
        parts = max(1, math.ceil(abs(end - start) / 90 - 1e-9))
        step = math.radians((end - start) / parts)
        k = 4 / 3 * math.tan(step / 4)
        for i in range(parts):
            a = math.radians(start) + i * step
            b = a + step
            x0, y0 = cx + r * math.cos(a), cy + r * math.sin(a)
            x1, y1 = cx + r * math.cos(b), cy + r * math.sin(b)
            self.curve((x0 - k * r * math.sin(a), y0 + k * r * math.cos(a)),
                       (x1 + k * r * math.sin(b), y1 - k * r * math.cos(b)), (x1, y1))
        return self

    def map(self, f: Callable[[Point], Point]) -> "Path":
        return Path([(c[0], *[f(p) for p in c[1:]]) for c in self.commands])

    def scaled(self, k: float, dx: float = 0.0, dy: float = 0.0) -> "Path":
        return self.map(lambda p: (p[0] * k + dx, p[1] * k + dy))

    def polygons(self, steps: int = 24) -> List[List[Point]]:
        """The outlines as polygons, for the 3D tile, the bounding box and the tests."""
        out: List[List[Point]] = []
        current: List[Point] = []
        for command in self.commands:
            kind, points = command[0], command[1:]
            if kind == "M":
                current = [points[0]]
            elif kind == "L":
                current.append(points[0])
            elif kind == "C":
                p0, (a, b, p1) = current[-1], points
                for i in range(1, steps + 1):
                    t, u = i / steps, 1 - i / steps
                    current.append(tuple(u ** 3 * p0[j] + 3 * u * u * t * a[j]
                                         + 3 * u * t * t * b[j] + t ** 3 * p1[j]
                                         for j in (0, 1)))
            else:
                if math.dist(current[0], current[-1]) < 1e-6:
                    current.pop()
                out.append(current)
        return out

    def bounds(self) -> Tuple[float, float, float, float]:
        points = [p for polygon in self.polygons(48) for p in polygon]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return min(xs), min(ys), max(xs), max(ys)

    def d(self, digits: int = 2) -> str:
        def number(v: float) -> str:
            text = f"{v:.{digits}f}".rstrip("0").rstrip(".")
            return "0" if text in ("-0", "") else text
        return "".join(c[0] + " ".join(f"{number(p[0])} {number(p[1])}" for p in c[1:])
                       for c in self.commands)


def disc(cx: float, cy: float, r: float) -> Path:
    return Path().move(cx + r, cy).arc(cx, cy, r, 0, 360).close()


def superellipse(cx: float, cy: float, size: float, n: float = 5.0, parts: int = 48) -> Path:
    """|x|^n + |y|^n = 1 as smooth cubics: the outline of every LUCIUS icon tile."""
    def at(a: float) -> Point:
        c, s = math.cos(a), math.sin(a)
        r = size / 2 * (abs(c) ** n + abs(s) ** n) ** (-1 / n)
        return cx + r * c, cy + r * s

    def slope(a: float, h: float = 1e-5) -> Point:
        p, q = at(a - h), at(a + h)
        return (q[0] - p[0]) / (2 * h), (q[1] - p[1]) / (2 * h)

    step = 2 * math.pi / parts
    path = Path().move(*at(0))
    for i in range(parts):
        a, b = i * step, (i + 1) * step
        p0, p1, t0, t1 = at(a), at(b), slope(a), slope(b)
        path.curve((p0[0] + t0[0] * step / 3, p0[1] + t0[1] * step / 3),
                   (p1[0] - t1[0] * step / 3, p1[1] - t1[1] * step / 3), p1)
    return path.close()


# ---------------------------------------------------------------------------- symbol

@dataclass(frozen=True)
class Eclipse:
    """The symbol, with the world at the origin. Lengths in units of the drawing."""
    world: float     # radius of the world
    gap: float       # dark ring between the world and the light
    light: float     # thickest point of the light
    grow: float      # outer radius of the light minus its inner radius
    tip: float       # radius of the rounded tips
    angle: float = -45.0  # where the light comes from (page degrees: up and right)

    @property
    def inner(self) -> float:
        return self.world + self.gap

    @property
    def outer(self) -> float:
        return self.inner + self.grow

    @property
    def lift(self) -> float:
        """How far the outer circle moves towards the light."""
        return self.light - self.grow

    @property
    def tip_centre(self) -> Point:
        """Centre of a tip, which touches the inner circle outside and the outer one inside."""
        a, b = self.inner + self.tip, self.outer - self.tip
        x = (a * a - b * b + self.lift * self.lift) / (2 * self.lift)
        return x, math.sqrt(a * a - x * x)

    def thickness(self, angle: float) -> float:
        """Space between the two circles at `angle` (radians from the axis of the light)."""
        side = self.lift * math.sin(angle)
        return self.lift * math.cos(angle) + math.sqrt(self.outer ** 2 - side ** 2) - self.inner

    def light_path(self) -> Path:
        """The light: outside the inner circle, inside the outer one, with rounded tips."""
        lift, (x, y) = self.lift, self.tip_centre
        near, far = math.degrees(math.atan2(y, x)), math.degrees(math.atan2(y, x - lift))
        start = math.radians(-far)
        path = Path().move(lift + self.outer * math.cos(start), self.outer * math.sin(start))
        path.arc(lift, 0, self.outer, -far, far)
        path.arc(x, y, self.tip, far, near + 180)
        path.arc(0, 0, self.inner, near, -near)
        path.arc(x, -y, self.tip, 180 - near, 360 - far)
        path.close()
        c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
        return path.map(lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c))

    def frame(self) -> Tuple[float, float, float, float]:
        """Bounding box of the world and the light together."""
        x0, y0, x1, y1 = self.light_path().bounds()
        r = self.world
        return min(x0, -r), min(y0, -r), max(x1, r), max(y1, r)


# The symbol, and its drawing for 24 px and below: more air, a thicker light, and
# outlines that fall on whole pixels in a 16 px box (1 px of margin on every side).
SIMBOLO = Eclipse(world=30.0, gap=6.5, light=17.5, grow=4.0, tip=0.9)
PEQUENO = Eclipse(world=5.0, gap=1.25, light=3.682, grow=0.5, tip=0.35)


def symbol(mark: Eclipse, x: float, y: float, size: float) -> Tuple[Path, Path]:
    """The world and the light, filling the square of side `size` at (x, y)."""
    x0, y0, x1, y1 = mark.frame()
    k = size / max(x1 - x0, y1 - y0)
    dx = x + size / 2 - (x0 + x1) / 2 * k
    dy = y + size / 2 - (y0 + y1) / 2 * k
    return disc(dx, dy, mark.world * k), mark.light_path().scaled(k, dx, dy)


# ------------------------------------------------------------------------------ name
# Outlines of Inter Display SemiBold 4 (Copyright 2016 The Inter Project Authors, SIL
# Open Font License 1.1), in font units, y up. The dot of the i is replaced by a circle.
UPM, CAP = 2048, 1490
GLYPHS: Dict[str, Tuple[int, str]] = {
    "L": (1126, "M124 0H1079V229H388V1490H124Z"),
    "u": (1173, "M488 -21C634 -21 741 43 813 162V0H1061V1056H808V459C808 279 710 200 577 200"
                "C442 200 364 281 364 436V1056H112V396C112 125 267 -21 488 -21Z"),
    "c": (1115, "M579 -24C846 -24 1040 148 1058 379H809C785 262 714 186 582 186"
                "C416 186 318 319 318 527C318 736 417 870 582 870C713 870 792 791 811 678"
                "H1058C1036 913 844 1080 579 1080C270 1080 63 853 63 527C63 201 270 -24 579 -24Z"),
    "i": (476, "M112 0H364V1056H112Z"),
    "s": (1034, "M526 -25C787 -25 974 105 974 311C974 466 877 558 668 602L478 641"
                "C390 660 338 699 338 762C338 834 406 890 517 890C632 890 709 821 711 727"
                "H948C942 944 767 1079 511 1079C253 1079 86 948 86 754C86 594 192 491 394 449"
                "L574 412C663 393 718 356 718 292C718 217 644 164 522 164C396 164 322 223 311 326"
                "H62C78 99 269 -25 526 -25Z"),
}
DOT = (238.0, 1352.0, 150.0)   # centre and radius of the dot of the i
TRACK = -0.02 * UPM            # tight, as in a headline


def glyph(source: str) -> Path:
    """Path data with M, L, H, V, C and Z, absolute, to a Path."""
    path, cursor = Path(), (0.0, 0.0)
    for kind, args in re.findall(r"([MLHVCZ])([^MLHVCZ]*)", source):
        n = [float(v) for v in args.split()]
        if kind == "Z":
            path.close()
            continue
        if kind == "H":
            cursor = (n[0], cursor[1])
        elif kind == "V":
            cursor = (cursor[0], n[0])
        elif kind == "C":
            for i in range(0, len(n), 6):
                path.curve((n[i], n[i + 1]), (n[i + 2], n[i + 3]), (n[i + 4], n[i + 5]))
            cursor = (n[-2], n[-1])
            continue
        else:
            cursor = (n[0], n[1])
        (path.move if kind == "M" else path.line)(*cursor)
    return path


def name(x: float, baseline: float, cap: float, text: str = "Lucius") -> List[Path]:
    """The letters of the name; `x` is the left edge of the L and `cap`, its height."""
    k = cap / CAP
    pen = -glyph(GLYPHS[text[0]][1]).bounds()[0]
    letters = []
    for ch in text:
        advance, source = GLYPHS[ch]
        path = glyph(source)
        if ch == "i":
            path.commands += disc(*DOT).commands
        letters.append(path.map(lambda p, pen=pen: (x + (p[0] + pen) * k, baseline - p[1] * k)))
        pen += advance + TRACK
    return letters


# ------------------------------------------------------------------------------- svg

def document(width: float, height: float, body: Sequence[str], title: str,
             defs: Sequence[str] = ()) -> str:
    w, h = f"{width:g}", f"{height:g}"
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" role="img" aria-label="{title}">', f"  <title>{title}</title>"]
    if defs:
        lines += ["  <defs>", *[f"    {d}" for d in defs], "  </defs>"]
    return "\n".join([*lines, *[f"  {b}" for b in body], "</svg>", ""])


def fill(path: Path, paint: str, extra: str = "") -> str:
    return f'<path d="{path.d()}" fill="{paint}"{extra}/>'


def stops(colours: Sequence[Tuple[float, str]]) -> str:
    return "".join(f'<stop offset="{p:g}" stop-color="{c}"/>' for p, c in colours)


def light_gradient(ident: str, world: Path, light: Path, colours: Tuple[str, str]) -> str:
    """From the thickest point of the light, towards the opposite side of the world."""
    x0, y0, x1, y1 = light.bounds()
    wx0, wy0, wx1, wy1 = world.bounds()
    cx, cy, r = (wx0 + wx1) / 2, (wy0 + wy1) / 2, (wx1 - wx0) / 2
    d = max(x1 - cx, cy - y0) * 0.86
    e = r * 0.5
    return (f'<linearGradient id="{ident}" gradientUnits="userSpaceOnUse" x1="{cx + d:.2f}" '
            f'y1="{cy - d:.2f}" x2="{cx - e:.2f}" y2="{cy + e:.2f}">'
            f"{stops([(0, colours[0]), (1, colours[1])])}</linearGradient>")


def symbol_svg(ink: str, luz: Optional[Tuple[str, str]], title: str) -> str:
    """The symbol alone in a box of 512, with a margin of 16 (it is already centred)."""
    world, light = symbol(SIMBOLO, 16, 16, 480)
    if luz is None:
        return document(512, 512, [fill(world, ink), fill(light, ink)], title)
    return document(512, 512, [fill(world, ink), fill(light, "url(#luz)")], title,
                    [light_gradient("luz", world, light, luz)])


def small_svg(ink: str) -> str:
    world, light = symbol(PEQUENO, 1, 1, 14)
    return document(16, 16, [fill(world, ink), fill(light, ink)], "LUCIUS")


# Lockup: the symbol is 1.34 times the cap height and centred on it; the space between
# them is 0.42; the margin around everything, 0.12.
RATIO, SPACE, MARGIN = 1.34, 0.42, 0.12


def lockup(cap: float) -> Tuple[float, float, Path, Path, List[Path]]:
    size, pad = cap * RATIO, cap * MARGIN
    world, light = symbol(SIMBOLO, pad, pad, size)
    letters = name(pad + size + cap * SPACE, pad + size / 2 + cap / 2, cap)
    return round(letters[-1].bounds()[2] + pad), round(size + 2 * pad), world, light, letters


def lockup_svg(ink: str, luz: Optional[Tuple[str, str]], cap: float = 200.0) -> str:
    width, height, world, light, letters = lockup(cap)
    body = [fill(world, ink), fill(light, ink if luz is None else "url(#luz)"),
            *[fill(letter, ink) for letter in letters]]
    defs = [] if luz is None else [light_gradient("luz", world, light, luz)]
    return document(width, height, body, "LUCIUS", defs)


def icon_svg(size: float, side: float, mark: Eclipse, share: float, relief: bool = True) -> str:
    """The icon: the tile at dawn with the symbol. The 3D one, for 128 px and above, is
    rendered from the same numbers by tools/aurea3d.py."""
    middle = size / 2
    tile = superellipse(middle, middle, side)
    width = side * share
    world, light = symbol(mark, middle - width / 2, middle - width / 2, width)
    x0, y0, x1, y1 = world.bounds()
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    near, far = (HORIZON - 0.5) * side, (HORIZON + 0.5) * side
    dawn = [((near + (1 - p) * (far - near)) / far, c) for p, c in reversed(ALBA)]
    defs = [f'<radialGradient id="alba" gradientUnits="userSpaceOnUse" cx="{middle:g}" '
            f'cy="{middle + HORIZON * side:.2f}" r="{far:.2f}">'
            f"{stops([(round(p, 4), c) for p, c in dawn])}</radialGradient>",
            light_gradient("luz", world, light, ("#FFDC78", "#FF8F14"))]
    body = [fill(tile, "url(#alba)")]
    if not relief:
        return document(size, size, [*body, fill(light, "url(#luz)"), fill(world, "#FFFFFF")],
                        "LUCIUS", defs)
    glow = "#FFB07A"
    defs += [
        f'<radialGradient id="resplandor" gradientUnits="userSpaceOnUse" cx="{cx + r * .35:.2f}" '
        f'cy="{cy - r * .35:.2f}" r="{r * 2:.2f}"><stop offset="0.4" stop-color="{glow}" '
        f'stop-opacity="0.5"/><stop offset="0.7" stop-color="{glow}" stop-opacity="0.16"/>'
        f'<stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="mundo" gradientUnits="userSpaceOnUse" cx="{cx - r * .3:.2f}" '
        f'cy="{cy - r * .4:.2f}" r="{r * 1.5:.2f}">'
        f'{stops([(0, "#FFFFFF"), (0.5, "#F4F2F8"), (1, "#C9C4D6")])}</radialGradient>',
    ]
    body += [fill(tile, "url(#resplandor)"), fill(light, "url(#luz)"), fill(world, "url(#mundo)")]
    return document(size, size, body, "LUCIUS", defs)


def construction_svg() -> str:
    """The construction sheet: the two circles of the light, the world and the axis."""
    size, scale = 1000.0, 7.4
    x0, y0, x1, y1 = SIMBOLO.frame()
    ox, oy = size / 2 - (x0 + x1) / 2 * scale, size / 2 - (y0 + y1) / 2 * scale
    c, s = math.cos(math.radians(SIMBOLO.angle)), math.sin(math.radians(SIMBOLO.angle))
    lx, ly = ox + SIMBOLO.lift * c * scale, oy + SIMBOLO.lift * s * scale
    world = disc(ox, oy, SIMBOLO.world * scale)
    light = SIMBOLO.light_path().scaled(scale, ox, oy)

    def ring(cx: float, cy: float, r: float) -> str:
        return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="{TINTA}" '
                f'stroke-width="2" stroke-dasharray="8 8" stroke-opacity="0.55"/>')

    def dot(cx: float, cy: float) -> str:
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="7" fill="{TINTA}"/>'

    reach = 62 * scale
    body = [f'<rect width="{size:g}" height="{size:g}" fill="#FFFFFF"/>',
            fill(world, TINTA, ' fill-opacity="0.14"'), fill(light, LUZ_DIA[0], ' fill-opacity="0.75"'),
            ring(ox, oy, SIMBOLO.world * scale), ring(ox, oy, SIMBOLO.inner * scale),
            ring(lx, ly, SIMBOLO.outer * scale),
            f'<path d="M{ox - reach * c * .62:.2f} {oy - reach * s * .62:.2f}'
            f'L{ox + reach * c:.2f} {oy + reach * s:.2f}" fill="none" stroke="{TINTA}" '
            f'stroke-width="2" stroke-opacity="0.55"/>', dot(ox, oy), dot(lx, ly)]
    return document(size, size, body, "Construcción del símbolo de LUCIUS")


FILES: Dict[str, Callable[[], str]] = {
    "simbolo-dia.svg": lambda: symbol_svg(TINTA, LUZ_DIA, "LUCIUS"),
    "simbolo-noche.svg": lambda: symbol_svg(TINTA_CLARA, LUZ_NOCHE, "LUCIUS"),
    "simbolo-tinta.svg": lambda: symbol_svg(TINTA, None, "LUCIUS"),
    "simbolo-claro.svg": lambda: symbol_svg(TINTA_CLARA, None, "LUCIUS"),
    "simbolo-16.svg": lambda: small_svg(TINTA),
    "logotipo-dia.svg": lambda: lockup_svg(TINTA, LUZ_DIA),
    "logotipo-noche.svg": lambda: lockup_svg(TINTA_CLARA, LUZ_NOCHE),
    "logotipo-tinta.svg": lambda: lockup_svg(TINTA, None),
    "logotipo-claro.svg": lambda: lockup_svg(TINTA_CLARA, None),
    "icono.svg": lambda: icon_svg(512, 464, SIMBOLO, ICON_SYMBOL),
    "icono-16.svg": lambda: icon_svg(16, 16, PEQUENO, 0.75, relief=False),
    "construccion.svg": construction_svg,
}


# ------------------------------------------------------------------------------ main

def metrics() -> str:
    x0, y0, x1, y1 = SIMBOLO.frame()
    width = x1 - x0
    rows = [("Radio del mundo", SIMBOLO.world), ("Separación", SIMBOLO.gap),
            ("Grosor máximo de la luz", SIMBOLO.light), ("Radio de las puntas", SIMBOLO.tip),
            ("Radio interior de la luz", SIMBOLO.inner), ("Radio exterior de la luz", SIMBOLO.outer),
            ("Desplazamiento de la luz", SIMBOLO.lift), ("Ancho total", width)]
    lines = [f"{label}: {value:.2f} ({value / width * 100:.1f} % del ancho)" for label, value in rows]
    w, h, *_ = lockup(100)
    return "\n".join([*lines, f"Logotipo con mayúscula de 100: {w:g} × {h:g}"])


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--check", action="store_true", help="fail if a file differs")
    parser.add_argument("--out", type=FilePath, default=OUT, help="output directory")
    parser.add_argument("--metrics", action="store_true", help="print the measurements")
    args = parser.parse_args(argv)
    if args.metrics:
        print(metrics())
        return 0
    stale = []
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
    for filename, build in FILES.items():
        path, text = args.out / filename, build()
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(filename)
        else:
            path.write_text(text, encoding="utf-8", newline="\n") if sys.version_info >= (3, 10) \
                else path.write_bytes(text.encode("utf-8"))
    for filename in stale:
        print(f"stale: {filename}", file=sys.stderr)
    print(f"{len(FILES)} files, {len(stale)} stale")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
