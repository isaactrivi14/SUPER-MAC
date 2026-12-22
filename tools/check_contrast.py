#!/usr/bin/env python3
"""Validate the Áurea design tokens and check WCAG 2.2 contrast.

The tokens follow the DTCG 2025.10 format (https://www.designtokens.org/). This script:

1. loads the core tokens plus one theme (Día or Noche) and, optionally, one profile
   override (Esencial, or Luz pura, the high-contrast profile), merging them in that
   order; a profile may only change tokens that core and the theme already define;
2. validates the structure of every token (types, colour objects, dimensions,
   durations, cubic Béziers) and resolves every alias, failing on cycles or
   references to missing tokens;
3. checks that both themes define exactly the same token paths;
4. computes the contrast of every pair listed in design/aurea/contrast.json,
   compositing translucent colours over the declared backdrop. Luz pura raises the
   minimums: 7:1 where WCAG asks for 4.5:1, and 4.5:1 where it asks for 3:1.

Usage (from the repository root):

    python3 tools/check_contrast.py              # summary; exit code 1 on any failure
    python3 tools/check_contrast.py --verbose    # every pair
    python3 tools/check_contrast.py --markdown   # Markdown report

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS_DIR = ROOT / "design" / "aurea" / "tokens"
PAIRS_FILE = ROOT / "design" / "aurea" / "contrast.json"

THEMES = ("dia", "noche")
PROFILES = (None, "esencial", "luz-pura")
THEME_LABELS = {"dia": "Día", "noche": "Noche"}
PROFILE_LABELS = {None: "Estándar", "esencial": "Esencial", "luz-pura": "Luz pura"}
# Esencial is one file for both themes; Luz pura has one file per theme.
PROFILE_FILES = {"esencial": "esencial.tokens.json", "luz-pura": "luz-pura-{theme}.tokens.json"}
# Luz pura asks for WCAG AAA text contrast (7:1) and 4.5:1 for large text and components.
RAISED_MINIMUMS = {"luz-pura": {4.5: 7.0, 3.0: 4.5}}

KNOWN_TYPES = {
    "color", "dimension", "fontFamily", "fontWeight", "duration", "cubicBezier",
    "number", "strokeStyle", "border", "transition", "shadow", "gradient", "typography",
}
FONT_WEIGHT_NAMES = {
    "thin", "hairline", "extra-light", "ultra-light", "light", "normal", "regular",
    "book", "medium", "semi-bold", "demi-bold", "bold", "extra-bold", "ultra-bold",
    "black", "heavy", "extra-black", "ultra-black",
}
ALIAS_RE = re.compile(r"^\{([^{}]+)\}$")


class TokenError(Exception):
    """A structural problem in the token files."""


# --------------------------------------------------------------------------- loading

def load_json(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise TokenError(f"{path.relative_to(ROOT)}: invalid JSON ({exc})") from exc


def is_token(node: object) -> bool:
    return isinstance(node, dict) and "$value" in node


def merge(base: dict, override: dict) -> dict:
    """Deep-merge two token trees. A token in `override` replaces the whole token."""
    out = copy.deepcopy(base)
    for key, value in override.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict) \
                and not is_token(out[key]) and not is_token(value):
            out[key] = merge(out[key], value)
        elif key in out and is_token(value) and isinstance(out[key], dict) and is_token(out[key]):
            replaced = copy.deepcopy(value)
            # An override may omit $type; keep the original one.
            if "$type" not in replaced and "$type" in out[key]:
                replaced["$type"] = out[key]["$type"]
            out[key] = replaced
        else:
            out[key] = copy.deepcopy(value)
    return out


def flatten(tree: dict, path: tuple[str, ...] = (), inherited_type: str | None = None,
            out: dict | None = None) -> dict:
    """Return {dotted.path: {"type": str, "value": object}} for every token in the tree."""
    out = {} if out is None else out
    group_type = tree.get("$type", inherited_type)
    for key, node in tree.items():
        if key.startswith("$"):
            continue
        if any(ch in key for ch in "{}."):
            raise TokenError(f"invalid token or group name {'.'.join(path + (key,))!r}")
        if not isinstance(node, dict):
            raise TokenError(f"{'.'.join(path + (key,))}: expected an object")
        if is_token(node):
            token_type = node.get("$type", group_type)
            dotted = ".".join(path + (key,))
            if token_type is None:
                raise TokenError(f"{dotted}: no $type (declare it on the token or a parent group)")
            if token_type not in KNOWN_TYPES:
                raise TokenError(f"{dotted}: unknown $type {token_type!r}")
            out[dotted] = {"type": token_type, "value": node["$value"]}
        else:
            flatten(node, path + (key,), group_type, out)
    return out


# --------------------------------------------------------------------------- resolving

def alias_target(value: object) -> str | None:
    if isinstance(value, str):
        match = ALIAS_RE.match(value)
        if match:
            return match.group(1)
    return None


def resolve_value(value: object, tokens: dict, stack: tuple[str, ...]) -> object:
    target = alias_target(value)
    if target is not None:
        if target in stack:
            raise TokenError("alias cycle: " + " -> ".join(stack + (target,)))
        if target not in tokens:
            raise TokenError(f"{stack[-1]}: alias to missing token {{{target}}}")
        return resolve_value(tokens[target]["value"], tokens, stack + (target,))
    if isinstance(value, dict):
        return {k: resolve_value(v, tokens, stack) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve_value(v, tokens, stack) for v in value]
    return value


def resolve_all(tokens: dict) -> dict:
    resolved = {}
    for path, token in tokens.items():
        target = alias_target(token["value"])
        if target is not None and target in tokens and tokens[target]["type"] != token["type"]:
            raise TokenError(f"{path}: {token['type']} token aliases {target}, "
                             f"which is {tokens[target]['type']}")
        resolved[path] = {"type": token["type"],
                          "value": resolve_value(token["value"], tokens, (path,))}
    return resolved


# --------------------------------------------------------------------------- validation

def check_number(path: str, value: object, low: float | None = None,
                 high: float | None = None) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TokenError(f"{path}: expected a number, got {value!r}")
    if low is not None and value < low or high is not None and value > high:
        raise TokenError(f"{path}: {value} is outside [{low}, {high}]")


def check_color(path: str, value: object) -> None:
    if not isinstance(value, dict):
        raise TokenError(f"{path}: colour must be an object with colorSpace and components")
    if value.get("colorSpace") != "srgb":
        raise TokenError(f"{path}: only the srgb colour space is used in Áurea v0")
    comps = value.get("components")
    if not isinstance(comps, list) or len(comps) != 3:
        raise TokenError(f"{path}: components must be a list of three numbers")
    for comp in comps:
        check_number(path, comp, 0, 1)
    check_number(path, value.get("alpha", 1), 0, 1)
    hex_value = value.get("hex")
    if hex_value is not None:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_value):
            raise TokenError(f"{path}: hex must look like #rrggbb")
        from_hex = [int(hex_value[i:i + 2], 16) for i in (1, 3, 5)]
        from_comps = [round(c * 255) for c in comps]
        if from_hex != from_comps:
            raise TokenError(f"{path}: hex {hex_value} does not match components {comps}")


def check_dimension(path: str, value: object) -> None:
    if not isinstance(value, dict) or value.get("unit") not in ("px", "rem"):
        raise TokenError(f"{path}: dimension must be {{value, unit: px|rem}}")
    check_number(path, value.get("value"))


def check_duration(path: str, value: object) -> None:
    if not isinstance(value, dict) or value.get("unit") not in ("ms", "s"):
        raise TokenError(f"{path}: duration must be {{value, unit: ms|s}}")
    check_number(path, value.get("value"), 0)


def check_token(path: str, token_type: str, value: object) -> None:
    if token_type == "color":
        check_color(path, value)
    elif token_type == "dimension":
        check_dimension(path, value)
    elif token_type == "duration":
        check_duration(path, value)
    elif token_type == "number":
        check_number(path, value)
    elif token_type == "fontWeight":
        if isinstance(value, str):
            if value not in FONT_WEIGHT_NAMES:
                raise TokenError(f"{path}: unknown font weight name {value!r}")
        else:
            check_number(path, value, 1, 1000)
    elif token_type == "fontFamily":
        names = value if isinstance(value, list) else [value]
        if not names or not all(isinstance(n, str) and n for n in names):
            raise TokenError(f"{path}: fontFamily must be a string or a list of strings")
    elif token_type == "cubicBezier":
        if not isinstance(value, list) or len(value) != 4:
            raise TokenError(f"{path}: cubicBezier must be [x1, y1, x2, y2]")
        for i, number in enumerate(value):
            check_number(path, number, 0 if i in (0, 2) else None, 1 if i in (0, 2) else None)
    elif token_type == "shadow":
        layers = value if isinstance(value, list) else [value]
        for layer in layers:
            if not isinstance(layer, dict):
                raise TokenError(f"{path}: shadow layer must be an object")
            check_color(path, layer.get("color"))
            for key in ("offsetX", "offsetY", "blur", "spread"):
                check_dimension(f"{path}.{key}", layer.get(key))
    elif token_type == "gradient":
        if not isinstance(value, list) or len(value) < 2:
            raise TokenError(f"{path}: gradient needs at least two stops")
        for stop in value:
            check_color(path, stop.get("color"))
            check_number(path, stop.get("position"), 0, 1)
    elif token_type == "typography":
        for key in ("fontFamily", "fontSize", "fontWeight", "letterSpacing", "lineHeight"):
            if key not in value:
                raise TokenError(f"{path}: typography is missing {key}")
        check_token(f"{path}.fontFamily", "fontFamily", value["fontFamily"])
        check_dimension(f"{path}.fontSize", value["fontSize"])
        check_token(f"{path}.fontWeight", "fontWeight", value["fontWeight"])
        check_dimension(f"{path}.letterSpacing", value["letterSpacing"])
        check_number(f"{path}.lineHeight", value["lineHeight"], 0.5, 3)
    elif token_type == "transition":
        check_duration(f"{path}.duration", value.get("duration"))
        check_duration(f"{path}.delay", value.get("delay"))
        check_token(f"{path}.timingFunction", "cubicBezier", value.get("timingFunction"))


# --------------------------------------------------------------------------- colour maths

def parse_literal(hex_value: str) -> tuple[list[float], float]:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_value):
        raise TokenError(f"backdrop {hex_value!r} must be #rrggbb or a token path")
    return [int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5)], 1.0


def rgba(ref: str, resolved: dict) -> tuple[list[float], float]:
    if ref.startswith("#"):
        return parse_literal(ref)
    if ref not in resolved:
        raise TokenError(f"contrast pair references missing token {ref}")
    if resolved[ref]["type"] != "color":
        raise TokenError(f"contrast pair references {ref}, which is not a colour")
    value = resolved[ref]["value"]
    return list(value["components"]), float(value.get("alpha", 1))


def over(top: tuple[list[float], float], bottom: list[float]) -> list[float]:
    """Source-over compositing in gamma-encoded sRGB, as KWin and browsers blend."""
    comps, alpha = top
    return [c * alpha + b * (1 - alpha) for c, b in zip(comps, bottom)]


def luminance(rgb: list[float]) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: list[float], b: list[float]) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def to_hex(rgb: list[float]) -> str:
    return "#" + "".join(f"{round(c * 255):02X}" for c in rgb)


# --------------------------------------------------------------------------- checks

def profile_file(theme: str, profile: str) -> Path:
    return TOKENS_DIR / PROFILE_FILES[profile].format(theme=theme)


def minimum(pair_minimum: float, profile: str | None) -> float:
    return RAISED_MINIMUMS.get(profile, {}).get(pair_minimum, pair_minimum)


def build(theme: str, profile: str | None) -> dict:
    tree = load_json(TOKENS_DIR / "core.tokens.json")
    tree = merge(tree, load_json(TOKENS_DIR / f"{theme}.tokens.json"))
    if profile:
        known = set(flatten(tree))
        override = load_json(profile_file(theme, profile))
        tree = merge(tree, override)
        added = sorted(set(flatten(tree)) - known)
        if added:
            raise TokenError(f"profile {profile_file(theme, profile).name} adds tokens that core and "
                             f"the theme do not define: {', '.join(added)}")
    tokens = flatten(tree)
    resolved = resolve_all(tokens)
    for path, token in resolved.items():
        check_token(path, token["type"], token["value"])
    return resolved


def theme_parity() -> list[str]:
    paths = {}
    for theme in THEMES:
        paths[theme] = set(flatten(load_json(TOKENS_DIR / f"{theme}.tokens.json")))
    only_dia = sorted(paths["dia"] - paths["noche"])
    only_noche = sorted(paths["noche"] - paths["dia"])
    problems = [f"only in Día: {p}" for p in only_dia]
    problems += [f"only in Noche: {p}" for p in only_noche]
    return problems


def run_pairs(theme: str, profile: str | None, resolved: dict, spec: dict) -> list[dict]:
    backdrops = spec["backdrops"][theme]
    rows = []
    for pair in spec["pairs"]:
        # "over" is a backdrop keyword (base, worst), a token path or a literal #rrggbb.
        over_key = pair.get("over", "base")
        backdrop_ref = backdrops.get(over_key, over_key)
        backdrop_rgb, backdrop_alpha = rgba(backdrop_ref, resolved)
        if backdrop_alpha < 1:
            raise TokenError(f"backdrop {backdrop_ref} must be opaque")
        backdrop = backdrop_rgb
        bg = over(rgba(pair["bg"], resolved), backdrop)
        fg = over(rgba(pair["fg"], resolved), bg)
        ratio = contrast(fg, bg)
        rows.append({
            "use": pair["use"], "fg": pair["fg"], "bg": pair["bg"],
            "over": pair.get("over", "base"), "fg_hex": to_hex(fg), "bg_hex": to_hex(bg),
            "ratio": ratio, "min": minimum(pair["min"], profile),
            "ok": ratio + 1e-9 >= minimum(pair["min"], profile),
        })
    return rows


def short(path: str) -> str:
    return path.removeprefix("color.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verbose", action="store_true", help="print every pair")
    parser.add_argument("--markdown", action="store_true", help="print a Markdown report")
    args = parser.parse_args()

    try:
        spec = load_json(PAIRS_FILE)
        parity = theme_parity()
        results = {}
        counts = {}
        for theme in THEMES:
            for profile in PROFILES:
                resolved = build(theme, profile)
                counts[(theme, profile)] = len(resolved)
                results[(theme, profile)] = run_pairs(theme, profile, resolved, spec)
    except TokenError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    failures = sum(not row["ok"] for rows in results.values() for row in rows)

    if args.markdown:
        print("# Contraste de Áurea v1\n")
        print("Informe generado con `python3 tools/check_contrast.py --markdown`. "
              "No lo edites a mano.\n")
        print("Mínimos de WCAG 2.2 AA: 4,5:1 para texto normal y 3:1 para texto grande "
              "y para componentes de la interfaz (bordes, iconos, foco). "
              "«Peor fondo» compone el cristal sobre negro (Día) o blanco (Noche). "
              "Luz pura, el perfil de alto contraste, sube los mínimos a 7:1 para texto "
              "y a 4,5:1 para texto grande y componentes.\n")
        print("| Tema | Perfil | Tokens | Pares | Fallos | Peor margen |")
        print("|---|---|---:|---:|---:|---|")
        for (theme, profile), rows in results.items():
            worst = min(rows, key=lambda r: r["ratio"] / r["min"])
            fails = sum(not r["ok"] for r in rows)
            print(f"| {THEME_LABELS[theme]} | {PROFILE_LABELS[profile]} | "
                  f"{counts[(theme, profile)]} | {len(rows)} | {fails} | "
                  f"{worst['ratio']:.2f}:1 (mín. {worst['min']}) · {worst['use']} |")
        print(f"\nParidad Día/Noche: "
              f"{'sin diferencias' if not parity else '; '.join(parity)}.\n")
        for (theme, profile), rows in results.items():
            if profile is not None:
                continue
            print(f"## {THEME_LABELS[theme]} · {PROFILE_LABELS[profile]}\n")
            print("| Uso | Texto o elemento | Fondo | Resultado |")
            print("|---|---|---|---|")
            for r in rows:
                if r["over"] == "worst":
                    backdrop = " (peor fondo)"
                elif r["over"] != "base":
                    backdrop = f" sobre `{short(r['over'])}`"
                else:
                    backdrop = ""
                mark = "✅" if r["ok"] else "❌"
                print(f"| {r['use']} | `{short(r['fg'])}` {r['fg_hex']} | "
                      f"`{short(r['bg'])}`{backdrop} {r['bg_hex']} | "
                      f"{mark} {r['ratio']:.2f}:1 (mín. {r['min']}) |")
            print()
    else:
        for (theme, profile), rows in results.items():
            fails = [r for r in rows if not r["ok"]]
            worst = min(rows, key=lambda r: r["ratio"] / r["min"])
            print(f"{THEME_LABELS[theme]:5s} · {PROFILE_LABELS[profile]:8s}: "
                  f"{counts[(theme, profile)]} tokens, {len(rows)} pairs, {len(fails)} failed; "
                  f"tightest {worst['ratio']:.2f}:1 (min {worst['min']}) — {worst['use']}")
            for r in rows if args.verbose else fails:
                status = "ok  " if r["ok"] else "FAIL"
                where = "" if r["over"] == "base" else f" over {short(r['over'])}"
                print(f"   {status} {r['ratio']:5.2f}:1 (min {r['min']})  {r['use']}: "
                      f"{short(r['fg'])} {r['fg_hex']} on {short(r['bg'])} {r['bg_hex']}{where}")
        print("Theme parity:", "ok" if not parity else "; ".join(parity))

    return 1 if failures or parity else 0


if __name__ == "__main__":
    sys.exit(main())
