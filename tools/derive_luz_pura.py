#!/usr/bin/env python3
"""Derive Luz pura, the high-contrast profile of Áurea, from the standard tokens.

Luz pura makes every surface opaque, like «Reducir transparencia», and raises the
contrast minimums: 7:1 for text and 4.5:1 for large text and components. For each
theme this script starts from core + theme with opaque surfaces and, while any pair of
design/aurea/contrast.json misses the raised minimum, moves the colour that is too
weak: the fill under on-fill text, otherwise the foreground. A colour keeps its hue
and saturation and moves only in HLS lightness, away from what it sits on, in steps of
0.005; fills move together with their hover and pressed shades. The chosen accent,
links and the focus ring follow Celeste, and separators take the control border.

In Noche, white text at 7:1 and a fill at 4.5:1 do not fit in one colour, so the fills
start from the light shade of each accent and state, with dark text.

Usage (from the repository root):

    python3 tools/derive_luz_pura.py          # print the overrides it would write
    python3 tools/derive_luz_pura.py --write  # write luz-pura-dia and luz-pura-noche

The files can be tuned by hand afterwards: tools/check_contrast.py is what checks
them. Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contrast as cc  # noqa: E402  (token loading, merging, resolving and contrast)

MARGIN = 0.05  # Every pair ends at least this far above its raised minimum.
STEP = 0.005
MAX_ROUNDS = 400
FILLS = ("fill", "fill-hover", "fill-pressed")
ACCENTS = ("celeste", "rosa", "violeta", "grafito", "oro")
OPAQUE_SURFACES = ("glass", "glass-thin", "glass-thick", "veil")
THEME_TEXT = {"dia": "Día", "noche": "Noche"}
NIGHT_TEXT = "{palette.noche.medianoche}"
NIGHT_STATES = {"success": "{palette.estado.exito.claro}", "error": "{palette.estado.error.claro}"}


def flat_to_tree(flat: dict[str, str]) -> dict:
    tree: dict = {}
    for path, value in flat.items():
        node = tree
        *groups, name = path.split(".")
        for group in groups:
            node = node.setdefault(group, {})
        node[name] = {"$value": color_value(value) if value.startswith("#") else value}
    return tree


def color_value(hex_value: str) -> dict:
    components = [round(int(hex_value[i:i + 2], 16) / 255, 4) for i in (1, 3, 5)]
    return {"colorSpace": "srgb", "components": components, "hex": hex_value.lower()}


def resolve(theme: str, overrides: dict[str, str]) -> dict:
    tree = cc.load_json(cc.TOKENS_DIR / "core.tokens.json")
    tree = cc.merge(tree, cc.load_json(cc.TOKENS_DIR / f"{theme}.tokens.json"))
    tree = cc.merge(tree, flat_to_tree(overrides))
    return cc.resolve_all(cc.flatten(tree))


def hex_of(resolved: dict, path: str) -> str:
    return resolved[path]["value"]["hex"].upper()


def lighten(hex_value: str, delta: float) -> str:
    r, g, b = (int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    lightness = min(1.0, max(0.0, lightness + delta))
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue, lightness, saturation))


def weak_pairs(theme: str, overrides: dict[str, str], spec: dict) -> tuple[dict, list[dict]]:
    resolved = resolve(theme, overrides)
    rows = cc.run_pairs(theme, "luz-pura", resolved, spec)
    return resolved, [row for row in rows if row["ratio"] < row["min"] + MARGIN]


def to_move(row: dict) -> str:
    if row["fg"].endswith(".on-fill") or row["fg"] == "color.text.on-accent":
        return row["bg"]
    return row["fg"]


def with_shades(path: str) -> list[str]:
    head, _, last = path.rpartition(".")
    return [f"{head}.{name}" for name in FILLS] if last in FILLS else [path]


def starting_fills(theme: str) -> dict[str, str]:
    """In Noche, light fills with dark text (see the module docstring)."""
    if theme != "noche":
        return {}
    out = {"color.text.on-accent": NIGHT_TEXT}
    for accent in ACCENTS:
        head = f"color.accent-option.{accent}"
        for name, shade in zip(FILLS, ("noche", "noche-encima", "noche-pulsado")):
            out[f"{head}.{name}"] = "{palette.acento.%s.%s}" % (accent, shade)
        out[f"{head}.on-fill"] = NIGHT_TEXT
    for state, value in NIGHT_STATES.items():
        out[f"color.state.{state}.fill"] = value
        out[f"color.state.{state}.on-fill"] = NIGHT_TEXT
    return out


def derive(theme: str, spec: dict) -> dict[str, str]:
    overrides = {f"color.surface.{name}": "{color.surface.solid}" for name in OPAQUE_SURFACES}
    for name in ("base", "fill", "fill-hover", "fill-pressed", "subtle"):
        overrides[f"color.accent.{name}"] = "{color.accent-option.celeste.%s}" % name
    overrides["color.text.link"] = "{color.accent-option.celeste.text}"
    overrides["color.focus.ring"] = "{color.accent-option.celeste.base}"
    overrides.update(starting_fills(theme))
    overrides["color.border.subtle"] = hex_of(resolve(theme, overrides), "color.border.control")
    for _ in range(MAX_ROUNDS):
        resolved, weak = weak_pairs(theme, overrides, spec)
        if not weak:
            return overrides
        moved: set[str] = set()
        for row in weak:
            target = to_move(row)
            if target in moved:
                continue
            other = row["fg"] if target == row["bg"] else row["bg"]
            base = cc.rgba("color.background.base", resolved)[0]
            darker = (cc.luminance(cc.rgba(target, resolved)[0])
                      < cc.luminance(cc.over(cc.rgba(other, resolved), base)))
            for path in with_shades(target):
                if path in resolved and path not in moved:
                    overrides[path] = lighten(hex_of(resolved, path), -STEP if darker else STEP)
                    moved.add(path)
        for accent in ACCENTS:
            fill = f"color.accent-option.{accent}.fill"
            if overrides.get(fill, "{").startswith("#"):
                overrides[f"color.accent-option.{accent}.base"] = "{%s}" % fill
                text = f"color.accent-option.{accent}.text"
                if not overrides.get(text, "{").startswith("#"):
                    overrides[text] = "{%s}" % fill
    raise SystemExit(f"{theme}: Luz pura did not converge in {MAX_ROUNDS} rounds")


def profile_tree(theme: str, overrides: dict[str, str], spec: dict) -> dict:
    start = resolve(theme, starting_fills(theme))
    # Colours in a text pair (4.5:1 in WCAG AA) are raised to 7:1; the others to 4.5:1.
    needs_text = {to_move(pair) for pair in spec["pairs"] if pair["min"] >= 4.5}
    tree = {
        "$description": (
            f"Perfil Luz pura (alto contraste) para {THEME_TEXT[theme]}. También aplica «Reducir "
            "transparencia»: superficies opacas, texto a 7:1 y texto grande y componentes a 4,5:1. "
            f"Se combina encima de core y de {theme}.tokens.json. Los colores derivados conservan "
            "el tono y solo cambian de claridad (tools/derive_luz_pura.py)."),
    }
    tree.update(flat_to_tree(overrides))
    for path, value in overrides.items():
        node = tree
        for group in path.split(".")[:-1]:
            node = node[group]
        token = node[path.split(".")[-1]]
        if value.startswith("#"):
            ratio = "7:1" if path in needs_text else "4,5:1"
            token["$description"] = f"Derivado para {ratio} desde {hex_of(start, path)}"
        elif path.startswith("color.surface."):
            token["$description"] = "Superficie opaca del mismo tono"
        elif value.startswith("{palette.") and path.endswith(".fill"):
            token["$description"] = "Tono claro, con texto oscuro"
    tree["color"]["border"]["subtle"]["$description"] = "Separadores visibles: el borde de controles estándar"
    tree["material"] = {
        name: {"blur": {"$value": {"value": 0, "unit": "px"}}, "saturation": {"$value": 1},
               "noise": {"$value": 0}} for name in OPAQUE_SURFACES}
    tree["border-width"] = {"focus": {"$value": {"value": 3, "unit": "px"},
                                      "$description": "Anillo de foco más grueso"}}
    return tree


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="write the profile files")
    args = parser.parse_args()
    spec = cc.load_json(cc.PAIRS_FILE)
    for theme in cc.THEMES:
        overrides = derive(theme, spec)
        start = resolve(theme, starting_fills(theme))
        colours = {p: v for p, v in overrides.items() if v.startswith("#")}
        print(f"{THEME_TEXT[theme]}: {len(overrides)} overrides, {len(colours)} derived colours")
        for path, value in sorted(colours.items()):
            print(f"  {path:45s} {hex_of(start, path)} -> {value}")
        if args.write:
            out = cc.profile_file(theme, "luz-pura")
            tree = profile_tree(theme, overrides, spec)
            out.write_text(json.dumps(tree, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"wrote {out.relative_to(cc.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
