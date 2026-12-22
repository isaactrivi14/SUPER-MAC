#!/usr/bin/env python3
"""Generate design/aurea/preview.html, a visual preview of the Áurea tokens.

A sheet with the materials, accents, shadows, radii, type scale and functional colours.
Every value in it comes from the token files (core + Día or Noche), exported as CSS custom
properties. The components and the desktops built with them are in design/aurea/kit and
design/aurea/maquetas, written by tools/aurea_kit.py.

Usage (from the repository root):

    python3 tools/preview_tokens.py      # writes design/aurea/preview.html

Open the result in any browser. Only the Python standard library is used.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_contrast as cc  # noqa: E402  (token loading, merging and alias resolution)

OUT = cc.ROOT / "design" / "aurea" / "preview.html"


# --------------------------------------------------------------------------- token -> CSS

def css_color(value: dict) -> str:
    r, g, b = (round(c * 255) for c in value["components"])
    alpha = value.get("alpha", 1)
    return f"rgb({r} {g} {b} / {alpha:g})" if alpha < 1 else f"#{r:02x}{g:02x}{b:02x}"


def css_unit(value: dict) -> str:
    return f"{value['value']:g}{value['unit']}"


def css_value(token_type: str, value: object) -> str | None:
    if token_type == "color":
        return css_color(value)
    if token_type in ("dimension", "duration"):
        return css_unit(value)
    if token_type == "cubicBezier":
        return "cubic-bezier(" + ", ".join(f"{x:g}" for x in value) + ")"
    if token_type in ("number", "fontWeight"):
        return f"{value:g}" if isinstance(value, (int, float)) else str(value)
    if token_type == "fontFamily":
        names = value if isinstance(value, list) else [value]
        return ", ".join(f'"{n}"' if " " in n else n for n in names)
    if token_type == "shadow":
        layers = value if isinstance(value, list) else [value]
        return ", ".join(
            f"{'inset ' if layer.get('inset') else ''}{css_unit(layer['offsetX'])} "
            f"{css_unit(layer['offsetY'])} {css_unit(layer['blur'])} "
            f"{css_unit(layer['spread'])} {css_color(layer['color'])}" for layer in layers)
    if token_type == "gradient":
        return ", ".join(f"{css_color(s['color'])} {s['position'] * 100:g}%" for s in value)
    if token_type == "typography":
        family = css_value("fontFamily", value["fontFamily"])
        return (f"{value['fontWeight']} {css_unit(value['fontSize'])}/"
                f"{value['lineHeight']:g} {family}")
    if token_type == "transition":
        return (f"{css_unit(value['duration'])} "
                f"{css_value('cubicBezier', value['timingFunction'])} {css_unit(value['delay'])}")
    return None


def theme_css(theme: str, profile: str | None = None) -> tuple[str, dict]:
    tokens = cc.build(theme, profile)
    lines = []
    for path, token in sorted(tokens.items()):
        css = css_value(token["type"], token["value"])
        if css is None:
            continue
        name = "--" + path.replace(".", "-")
        lines.append(f"  {name}: {css};")
        if token["type"] == "typography":
            lines.append(f"  {name}-tracking: {css_unit(token['value']['letterSpacing'])};")
    selector = f".theme-{theme}" + (f".{profile}" if profile else "")
    return f"{selector} {{\n" + "\n".join(lines) + "\n}", tokens


# --------------------------------------------------------------------------- page parts

THEMES = (("dia", "Día"), ("noche", "Noche"))


def swatches(tokens: dict, theme: str) -> str:
    cells = []
    for path, token in tokens.items():
        if not path.startswith("color.") or token["type"] != "color":
            continue
        if path.split(".")[1] in ("prism", "window-control", "nacar", "accent-option"):
            continue
        value = token["value"]
        alpha = value.get("alpha", 1)
        hexv = value.get("hex", "").upper() + (f" al {round(alpha * 100)} %" if alpha < 1 else "")
        cells.append(f'<div class="sw"><i style="background:{css_color(value)}"></i>'
                     f'<b>{path.removeprefix("color.")}</b><span>{hexv}</span></div>')
    return f'<div class="theme-{theme} sheet swatches">' + "".join(cells) + "</div>"


def type_scale() -> str:
    names = ["clock", "display", "title1", "title2", "lux", "title3", "subhead", "window-title",
             "body-strong", "body", "control", "footnote", "caption", "section", "code"]
    prose = "La luz guía; la interfaz se aparta"
    code = "let luz = uriel.ask(&quot;¿por qué va lento?&quot;)"
    samples = {"code": code, "clock": "18:42", "section": "Favoritos"}
    rows = "".join(
        f'<div class="ts"><span class="tn">{n}</span>'
        f'<span style="font:var(--typography-{n});letter-spacing:var(--typography-{n}-tracking)">'
        f'{samples.get(n, prose)}</span></div>' for n in names)
    return f'<div class="theme-dia sheet">{rows}</div>'


MATERIALS = [("glass-thin", "Cristal fino", "Cénit, Nimbo, widgets y bases de panel. Solo texto principal"),
             ("glass", "Cristal", "Barras laterales, módulos y Lux. Deja ver el Cielo"),
             ("veil", "Velo", "Por defecto: todo el texto a 4,5:1 sobre cualquier fondo"),
             ("glass-thick", "Cristal denso", "Ventanas, menús y diálogos"),
             ("solid", "Sólido", "Opaco; también en Esencial y Luz pura")]


def materials(tokens: dict, theme: str) -> str:
    def numbers(key: str) -> str:
        blur = tokens[f"material.{key}.blur"]["value"]["value"]
        saturation = tokens[f"material.{key}.saturation"]["value"]
        alpha = tokens[f"material.{key}.tint"]["value"].get("alpha", 1)
        if not blur:
            return "Opaco, sin desenfoque"
        return f"Tinte al {round(alpha * 100)} %, desenfoque de {blur:g} px y saturación al {round(saturation * 100)} %"
    cards = "".join(
        f'<div class="mat {key}"><b>{name}</b><span class="meta">{text}</span>'
        f'<span class="meta num">{numbers(key)}</span></div>'
        for key, name, text in MATERIALS)
    return f'<div class="theme-{theme} matrow"><div class="stripes"></div>{cards}</div>'


ACCENTS = [("celeste", "Celeste"), ("rosa", "Rosa"), ("violeta", "Violeta"), ("grafito", "Grafito"), ("oro", "Oro")]


def accents(theme: str) -> str:
    rows = "".join(
        f'<div class="acc" style="--a-fill:var(--color-accent-option-{k}-fill);'
        f'--a-hover:var(--color-accent-option-{k}-fill-hover);--a-pressed:var(--color-accent-option-{k}-fill-pressed);'
        f'--a-on:var(--color-accent-option-{k}-on-fill);--a-text:var(--color-accent-option-{k}-text);'
        f'--a-subtle:var(--color-accent-option-{k}-subtle)">'
        f'<span class="an">{n}</span><button class="ab">Compartir</button><button class="ab hover">Encima</button>'
        f'<button class="ab pressed">Pulsado</button><i class="abox"></i><a class="alink" href="#">Ver en Lux</a>'
        f'<span class="achip">Seleccionado</span></div>' for k, n in ACCENTS)
    return f'<div class="theme-{theme} sheet accrow">{rows}</div>'


SHADOWS = [("control", "Control"), ("button", "Botón"), ("button-primary", "Botón principal"), ("knob", "Tirador"),
           ("toolbar-group", "Grupo de la barra"), ("sidebar", "Barra lateral"), ("panel", "Panel"), ("menu", "Menú"),
           ("dock", "Nimbo"), ("window-inactive", "Ventana sin foco"), ("window-active", "Ventana activa")]


def shadows(theme: str) -> str:
    cells = "".join(
        f'<div class="dep"><i style="box-shadow:0 0 0 var(--border-width-edge) var(--color-border-edge),var(--shadow-{key})"></i>'
        f'<b>{name}</b><span>{"shadow." + key.replace("window-", "window.")}</span></div>' for key, name in SHADOWS)
    return f'<div class="theme-{theme} sheet deprow">{cells}</div>'


def radii() -> str:
    return (
        '<div class="theme-dia sheet radrow">'
        '<div class="rad" style="border-radius:var(--radius-window);padding:8px"><span>ventana 20</span>'
        '<div class="rad in" style="border-radius:var(--radius-card);padding:4px"><span>tarjeta 12</span>'
        '<div class="rad in2" style="border-radius:var(--radius-control)">control 8</div></div></div>'
        '<div class="rad" style="border-radius:var(--radius-dock);padding:10px"><span>Nimbo 28</span>'
        '<div class="rad in2" style="border-radius:var(--radius-dock-item);height:60px">icono 18</div></div>'
        '<div class="rad" style="border-radius:var(--radius-menu);padding:4px"><span>menú 12</span>'
        '<div class="rad in2" style="border-radius:var(--radius-control)">elemento 8</div></div>'
        '<div class="rad" style="border-radius:var(--radius-widget);padding:12px"><span>widget 26</span>'
        '<div class="rad in2" style="border-radius:14px">dentro 14</div></div>'
        '</div>')


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { width: 1280px; padding: 40px; background: #f6f4fa; color: #16181f; -webkit-font-smoothing: antialiased;
  font: 400 14px/1.45 Inter, "Inter Variable", system-ui, sans-serif; }
h1 { font: 700 34px/1.15 "Inter Display", Inter, sans-serif; letter-spacing: -.02em; }
.lead { margin: 10px 0 36px; max-width: 760px; color: #454b5a; text-wrap: pretty; }
.lead a { color: #2459d6; }
h2 { margin: 0 0 12px 2px; font: 600 19px/1.3 "Inter Display", Inter, sans-serif; letter-spacing: -.01em; }
section { margin-bottom: 36px; }
.note { margin: 10px 2px 0; max-width: 820px; color: #545a69; font-size: 13px; text-wrap: pretty; }
.sheet { width: 1200px; padding: 20px 24px; border-radius: 20px; background: var(--color-background-base);
  color: var(--color-text-primary); box-shadow: 0 0 0 .5px rgb(40 24 70 / .14); }
.meta { color: var(--color-text-secondary); font: var(--typography-footnote); }
.swatches { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; }
.sw { display: flex; flex-direction: column; gap: 2px; font: var(--typography-caption); }
.sw i { height: 34px; border-radius: 8px; box-shadow: inset 0 0 0 1px var(--color-border-subtle); }
.sw b { margin-top: 3px; font-weight: 600; overflow-wrap: anywhere; }
.sw span { color: var(--color-text-secondary); }
.ts { display: flex; align-items: baseline; gap: 20px; padding: 6px 0; }
.tn { width: 110px; flex: none; font: var(--typography-caption); color: var(--color-text-secondary); }
.matrow { position: relative; display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; width: 1200px;
  padding: 28px; border-radius: 20px; overflow: hidden; }
.stripes { position: absolute; inset: 0; background: repeating-linear-gradient(90deg, #000 0 120px, #fff 120px 240px); }
.mat { position: relative; display: flex; flex-direction: column; gap: 4px; min-height: 164px; padding: 16px;
  border-radius: 20px; color: var(--color-text-primary); }
.mat b { font: var(--typography-title3); letter-spacing: var(--typography-title3-tracking); }
.mat .num { margin-top: auto; font: var(--typography-caption); font-variant-numeric: tabular-nums; }
.glass-thin { background: var(--material-glass-thin-tint); box-shadow: inset 0 1px 0 var(--material-glass-thin-highlight);
  backdrop-filter: blur(var(--material-glass-thin-blur)) saturate(var(--material-glass-thin-saturation)); }
.glass-thin .meta { color: var(--color-text-primary); }
.glass { background: var(--material-glass-tint); box-shadow: inset 0 1px 0 var(--material-glass-highlight);
  backdrop-filter: blur(var(--material-glass-blur)) saturate(var(--material-glass-saturation)); }
.veil { background: var(--material-veil-tint); box-shadow: inset 0 1px 0 var(--material-veil-highlight);
  backdrop-filter: blur(var(--material-veil-blur)) saturate(var(--material-veil-saturation)); }
.glass-thick { background: var(--material-glass-thick-tint); box-shadow: inset 0 1px 0 var(--material-glass-thick-highlight);
  backdrop-filter: blur(var(--material-glass-thick-blur)) saturate(var(--material-glass-thick-saturation)); }
.solid { background: var(--material-solid-tint); box-shadow: inset 0 1px 0 var(--material-solid-highlight); }
.accrow { display: flex; flex-direction: column; gap: 12px; }
.acc { display: flex; align-items: center; gap: 14px; }
.an { width: 80px; font: var(--typography-body-strong); }
.ab { height: 28px; border: 0; border-radius: var(--radius-control); padding: 0 14px; background: var(--a-fill); color: var(--a-on);
  font: var(--typography-control); letter-spacing: var(--typography-control-tracking); }
.ab.hover { background: var(--a-hover); }
.ab.pressed { background: var(--a-pressed); }
.abox { width: 16px; height: 16px; border-radius: 5px; background: var(--a-fill); display: inline-grid; place-items: center; }
.abox::after { content: ""; width: 8px; height: 4px; margin-top: -3px; border-left: 2px solid var(--a-on);
  border-bottom: 2px solid var(--a-on); transform: rotate(-45deg); }
.alink { color: var(--a-text); font: var(--typography-body); text-decoration: none; }
.achip { padding: 3px 10px; border-radius: var(--radius-full); background: var(--a-subtle); color: var(--color-text-primary);
  font: var(--typography-footnote); }
.deprow { display: grid; grid-template-columns: repeat(6, 1fr); gap: 34px 28px; padding: 28px 28px 24px; overflow: hidden; }
.dep { display: flex; flex-direction: column; font: var(--typography-caption); }
.dep i { height: 64px; margin-bottom: 18px; border-radius: 12px; background: var(--color-background-raised); }
.dep b { font-weight: 600; }
.dep span { color: var(--color-text-secondary); }
.radrow { display: flex; gap: 24px; align-items: flex-start; background: var(--color-background-sunken); }
.rad { display: flex; flex-direction: column; gap: 6px; min-width: 210px; background: var(--color-background-raised);
  box-shadow: 0 0 0 1px var(--color-border-subtle); font: var(--typography-footnote); }
.rad > span { color: var(--color-text-secondary); padding-left: 4px; }
.rad.in { min-width: 0; background: var(--color-background-sunken); }
.rad.in2 { min-width: 0; padding: 10px; background: var(--color-accent-subtle); box-shadow: none; }
"""


def main() -> int:
    try:
        css, tokens = zip(*(theme_css(theme) for theme, _ in THEMES))
    except cc.TokenError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    def both(title: str, build, note: str = "") -> str:
        """One section per theme; the note goes below the Día one."""
        return "\n".join(
            f'<section id="{title.split()[0].lower()}-{theme}"><h2>{title} · {label}</h2>{build(values, theme)}'
            f'{f"""<p class="note">{note}</p>""" if note and theme == "dia" else ""}</section>'
            for (theme, label), values in zip(THEMES, tokens))

    newline = "\n"
    page = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Áurea v1 · tokens</title>
<!-- Generated by tools/preview_tokens.py from design/aurea/tokens. Do not edit by hand. -->
<style>
{newline.join(css)}
{CSS}
</style>
</head>
<body>
<h1>Tokens de Áurea v1</h1>
<p class="lead">Materiales, acentos, sombras, radios, tipografía y colores, tal como están en los archivos de tokens.
Los componentes están en el <a href="kit/index.html">kit de interfaz</a>, y los escritorios, en las
<a href="maquetas/escritorio-dia.html">maquetas</a>.</p>
{both("Materiales", materials, "Sobre negro y blanco puros: en Día el peor fondo es el negro, y en Noche, el blanco. "
      "Velo, Cristal denso y Sólido mantienen todo el texto a 4,5:1. En Cristal, el texto secundario baja hasta 3:1 y solo se usa "
      "para información no esencial. Cristal fino lleva solo texto principal.")}
{both("Acentos", lambda _, theme: accents(theme))}
{both("Sombras", lambda _, theme: shadows(theme), "Cada una lleva un borde fino (border.edge), que define la forma sin oscurecer la sombra.")}
<section id="radios"><h2>Radios concéntricos</h2>{radii()}
<p class="note">El radio de dentro es el de fuera menos el margen que los separa: ventana 20 − 8 = tarjeta 12;
tarjeta 12 − 4 = control 8; Nimbo 28 − 10 = icono 18.</p></section>
<section id="tipografia"><h2>Escala tipográfica</h2>{type_scale()}
<p class="note">Inter para la interfaz y JetBrains Mono para el código (si no está instalada, el navegador usa otra monoespaciada).</p></section>
{both("Colores", swatches)}
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(cc.ROOT)} ({len(page)} characters)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
