#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write the glass of Áurea for the style plugin of the applications (shell/cristal/).

The plugin is C++ and paints the glass of the menus and of the bars, so it needs the numbers of
the tokens: how opaque the glass is, its lines of light and the shadow around it. They are the
same that tools/aurea_build.py gives to what Plasma opens, so the menu of an application and
the one of a panel cannot drift apart.

Usage (from the repository root, Python 3.9 or newer, standard library only):

    python3 tools/aurea_cristal.py           # writes shell/cristal/src/material.h
    python3 tools/aurea_cristal.py --check   # exit 1 if it is out of date
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aurea_build import GENERATED, LICENSE, MATERIAL, SPDX, Look, num  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "shell" / "cristal" / "src" / "material.h"
NAMES = {"dia": "day", "noche": "night"}

HEAD = """// {spdx}: {license}
// {generated}
#pragma once

#include <QRgb>

#include <array>

namespace Cristal
{{
/** One layer of a shadow: a blurred copy of the shape, `y` pixels below it. */
struct ShadowLayer
{{
    double y;
    double sigma;
    double spread;
    QRgb colour;
}};

/** The glass of a theme. The colours carry their alpha. */
struct Material
{{
    double tint; // how opaque it is
    QRgb rim;
    QRgb highlight;
    QRgb reflection;
    QRgb edge;
    QRgb textOnGlass; // what is not the main text
    std::array<ShadowLayer, {layers}> shadow; // the first one is on top
}};
"""


def argb(rgb: tuple, alpha: float = 1.0) -> str:
    return "0x" + "".join(f"{round(value * 255):02x}" for value in (alpha, *rgb))


def material(look: Look) -> str:
    layers = look.shadow("menu")
    if any(layer.dx for layer in layers):
        raise ValueError("the shadow of the menus goes to one side, and the plugin draws it straight down")
    shadow = "".join(f"        ShadowLayer{{{num(la.dy)}, {num(la.sigma)}, {num(la.spread)}, {argb(la.rgb, la.alpha)}}},\n"
                     for la in layers)
    colours = [argb(*look.rgba(f"border.{name}")) for name in ("glass-rim", "glass-highlight", "glass-reflection", "edge")]
    return (f"inline constexpr Material {NAMES[look.theme]}{{\n    {num(look.rgba(f'surface.{MATERIAL}')[1])},\n    "
            + ",\n    ".join([*colours, argb(look.rgb("text.on-glass"))]) + f",\n    {{\n{shadow}    }},\n}};\n")


def header() -> str:
    looks = [Look.of(theme) for theme in NAMES]
    day = looks[0]
    return (HEAD.format(spdx=SPDX, license=LICENSE, generated=GENERATED.replace("aurea_build", "aurea_cristal"),
                        layers=len(day.shadow("menu")))
            + "\n" + "\n".join(material(look) for look in looks)
            + f"\ninline constexpr int menuRadius = {num(day.radius('menu'))};\n"
            + f"inline constexpr int tooltipRadius = {num(day.radius('control'))};\n}}\n")


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the file is missing or out of date")
    parser.add_argument("--out", type=Path, default=OUT, help="where to write it (default: shell/cristal/src/material.h)")
    args = parser.parse_args(argv)
    text = header()
    current = args.out.is_file() and args.out.read_text(encoding="utf-8") == text
    if args.check:
        print("up to date" if current else "Run: python3 tools/aurea_cristal.py", file=sys.stdout if current else sys.stderr)
        return 0 if current else 1
    if not current:
        args.out.write_text(text, encoding="utf-8")
    print(f"{'unchanged' if current else 'wrote'}: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
