#!/usr/bin/env python3
"""Generate design/aurea/preview.html, a visual preview of the Áurea tokens.

Every colour, radius, shadow, material and duration in the page comes from the token
files (core + Día or Noche), exported as CSS custom properties. Only the skies behind
the mock desktops are placeholders: the real Cielos wallpapers arrive in Phase 1.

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

STUDIOS = [("foto", "Foto"), ("video", "Video"), ("musica", "Música"), ("juegos", "Juegos"),
           ("codigo", "Código"), ("ia", "IA"), ("contenido", "Contenido")]

DOCK = [("Arca", "var(--palette-celeste-500)", True), ("Edén", "var(--palette-oro-aureola)", True),
        ("Terminal", "#2b2a3d", False), ("Foto", "var(--palette-prisma-foto-base)", False),
        ("Video", "var(--palette-prisma-video-base)", True),
        ("Música", "var(--palette-prisma-musica-base)", False),
        ("Juegos", "var(--palette-prisma-juegos-base)", False),
        ("Código", "var(--palette-prisma-codigo-base)", True),
        ("IA", "var(--palette-prisma-ia-base)", False), ("Ajustes", "#8d8b9e", False)]


def desktop(theme: str, profile: str | None = None) -> str:
    dia = theme == "dia"
    label = ("Día" if dia else "Noche") + (f" · {cc.PROFILE_LABELS[profile]}" if profile else "")
    classes = f"theme-{theme}" + (f" {profile}" if profile else "")
    sidebar = "".join(
        f'<li class="{"sel" if name == "Documentos" else ""}">{name}</li>'
        for name in ("Inicio", "Escritorio", "Documentos", "Imágenes", "Música", "Videos"))
    studios = "".join(
        f'<li><span class="dot" style="background:var(--color-prism-{key}-accent)"></span>'
        f'<span style="color:var(--color-prism-{key}-text)">{name}</span></li>'
        for key, name in STUDIOS[:4])
    rows = "".join(
        f'<div class="row"><span class="fname">{n}</span><span class="meta">{m}</span></div>'
        for n, m in (("Guion del corto.odt", "hoy, 10:42"), ("Storyboard.kra", "ayer"),
                     ("Banda sonora.flac", "12 dic"), ("Presupuesto.ods", "3 dic")))
    dock = "".join(
        f'<div class="app"><div class="icon" style="--c:{c}"><span>{name[0]}</span></div>'
        f'{"<i class=halo></i>" if running else ""}</div>' for name, c, running in DOCK)
    overlay = (
        """<div class="menu">
          <div class="item">Nueva ventana<span>Super+N</span></div>
          <div class="item">Abrir…<span>Super+O</span></div>
          <div class="sep"></div>
          <div class="item hl">Pregúntale a Uriel<span>Super+U</span></div>
          <div class="item">Cerrar ventana<span>Super+W</span></div>
        </div>""" if dia else
        """<div class="lux">
          <div class="lux-field"><span class="halo-dot"></span>Busca o pregúntale a Uriel…</div>
          <div class="lux-row sel">Preparar para edición · 12 clips de la tarjeta SD</div>
          <div class="lux-row">Abrir Resolve con el proyecto «Alba»</div>
        </div>""")
    return f"""
<section class="{classes}">
  <h2>{label}</h2>
  <div class="desk">
    <div class="sky sky-{theme}"></div>
    <header class="cenit veil">
      <b class="logo">LUC<span class="i">I</span>US</b><b>Arca</b><span>Archivo</span><span>Edición</span>
      <span>Ver</span><span>Ir</span><span>Ventana</span><span>Ayuda</span>
      <span class="spacer"></span><span class="status">Wi-Fi</span><span class="status">100 %</span>
      <span class="uriel-halo" title="Uriel"></span><span>lun 21 dic · 18:42</span>
    </header>
    <div class="win">
      <aside class="side">
        <div class="lights"><i class="l close"></i><i class="l min"></i><i class="l max"></i></div>
        <p class="sect">Favoritos</p><ul>{sidebar}</ul>
        <p class="sect">Estudios</p><ul>{studios}</ul>
      </aside>
      <main class="content">
        <div class="toolbar"><h3>Documentos</h3><span class="meta">4 elementos · 312 GB libres</span></div>
        <div class="card">{rows}</div>
        <div class="controls">
          <label class="field focus"><span>Nombre del proyecto</span><input value="Proyecto Alba"></label>
          <label class="check"><i class="box"></i>Guardar copia con Guardián</label>
        </div>
        <div class="badges">
          <span class="badge success">Copia completada</span>
          <span class="badge warning">Batería baja</span>
          <span class="badge error">Sin conexión</span>
        </div>
        <div class="actions"><a href="#">Ver en Lux</a><span class="spacer"></span>
          <button class="btn">Cancelar</button><button class="btn primary">Compartir</button></div>
      </main>
    </div>
    {overlay}
    <div class="notif glass-thick">
      <div class="n-head"><span class="halo-dot"></span><b>Uriel</b><span class="meta">ahora</span></div>
      <p>He creado los proxies de 12 clips y los he guardado en «Alba/Proxies».</p>
      <button class="btn primary sm">Abrir Resolve</button>
    </div>
    <nav class="nimbo veil">{dock}</nav>
  </div>
</section>"""


def swatches(tokens: dict, theme: str) -> str:
    cells = []
    for path, token in tokens.items():
        if not path.startswith("color.") or token["type"] != "color":
            continue
        if path.split(".")[1] in ("prism", "window-control", "nacar", "accent-option"):
            continue
        value = token["value"]
        alpha = value.get("alpha", 1)
        hexv = value.get("hex", "").upper() + (f" · {round(alpha * 100)} %" if alpha < 1 else "")
        cells.append(f'<div class="sw"><i style="background:{css_color(value)}"></i>'
                     f'<b>{path.removeprefix("color.")}</b><span>{hexv}</span></div>')
    return f'<div class="theme-{theme} swatches">' + "".join(cells) + "</div>"


def type_scale() -> str:
    names = ["clock", "display", "title1", "title2", "lux", "title3", "subhead", "window-title",
             "body-strong", "body", "control", "footnote", "caption", "section", "code"]
    prose = "La luz guía; la interfaz se aparta"
    code = "let luz = uriel.ask(&quot;¿por qué va lento?&quot;)"
    samples = {"code": code, "clock": "18:42", "section": "Favoritos · Estudios"}
    rows = "".join(
        f'<div class="ts"><span class="tn">{n}</span>'
        f'<span style="font:var(--typography-{n});letter-spacing:var(--typography-{n}-tracking)">'
        f'{samples.get(n, prose)}</span></div>' for n in names)
    return f'<div class="theme-dia typescale">{rows}</div>'


MATERIALS = [("glass", "Cristal", "El más transparente: deja ver el Cielo"),
             ("veil", "Velo", "Por defecto: todo el texto, a 4,5:1 sobre cualquier fondo"),
             ("glass-thick", "Cristal denso", "Menús, avisos y diálogos"),
             ("solid", "Sólido", "Opaco; también Esencial y Luz pura")]


def materials(tokens: dict, theme: str) -> str:
    def numbers(key: str) -> str:
        blur = tokens[f"material.{key}.blur"]["value"]["value"]
        saturation = tokens[f"material.{key}.saturation"]["value"]
        alpha = tokens[f"material.{key}.tint"]["value"].get("alpha", 1)
        if not blur:
            return "opaco · sin desenfoque"
        return f"tinte al {round(alpha * 100)} % · desenfoque {blur:g} px · saturación {round(saturation * 100)} %"
    cards = "".join(
        f'<div class="mat {key}"><b>{name}</b><span class="meta">{text}</span>'
        f'<span class="matnum">{numbers(key)}</span></div>'
        for key, name, text in MATERIALS)
    return (f'<div class="theme-{theme} matrow"><div class="sky sky-{theme}"></div>'
            f'<div class="stripes"></div>{cards}</div>')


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
    return f'<div class="theme-{theme} accrow">{rows}</div>'


def radii() -> str:
    return (
        '<div class="theme-dia radrow">'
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
body { background: #e7e3db; color: #1b1a2b; font: 400 14px/1.45 Inter, "Inter Variable", system-ui, sans-serif;
  padding: 32px; }
h1 { font: 700 28px/1.2 Inter, sans-serif; letter-spacing: -0.02em; }
.lead { color: #5a5970; margin: 6px 0 28px; max-width: 900px; }
h2 { font: 600 20px/1.3 Inter, sans-serif; margin: 0 0 12px; color: #1b1a2b; }
section { margin-bottom: 36px; }
.desk { position: relative; width: 1200px; height: 760px; border-radius: 18px; overflow: hidden;
  font: var(--typography-body); letter-spacing: var(--typography-body-tracking);
  color: var(--color-text-primary); box-shadow: 0 20px 60px rgb(0 0 0 / .25); }
.sky { position: absolute; inset: 0; }
.sky-dia { background:
  radial-gradient(60% 50% at 78% 18%, #fff6e3 0%, transparent 60%),
  linear-gradient(172deg, #f6e3cf 0%, #efd6e6 28%, #d6e1ff 60%, #a9c2ff 100%); }
.sky-noche { background:
  radial-gradient(1.2px 1.2px at 12% 18%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 32% 42%, #fff 50%, transparent 51%),
  radial-gradient(1.4px 1.4px at 58% 12%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 72% 36%, #fff 50%, transparent 51%),
  radial-gradient(1.2px 1.2px at 88% 22%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 22% 72%, #fff 50%, transparent 51%),
  radial-gradient(1px 1px at 80% 64%, #fff 50%, transparent 51%),
  radial-gradient(50% 40% at 70% 85%, rgb(120 90 200 / .35), transparent 70%),
  linear-gradient(176deg, #070a1a 0%, #111842 55%, #2a2152 100%); }
.glass { background: var(--material-glass-tint);
  backdrop-filter: blur(var(--material-glass-blur)) saturate(var(--material-glass-saturation));
  box-shadow: inset 0 1px 0 var(--material-glass-highlight); }
.veil { background: var(--material-veil-tint);
  backdrop-filter: blur(var(--material-veil-blur)) saturate(var(--material-veil-saturation));
  box-shadow: inset 0 1px 0 var(--material-veil-highlight); }
.solid { background: var(--material-solid-tint); box-shadow: inset 0 1px 0 var(--material-solid-highlight); }
.glass-thick { background: var(--material-glass-thick-tint);
  backdrop-filter: blur(var(--material-glass-thick-blur)) saturate(var(--material-glass-thick-saturation));
  box-shadow: inset 0 1px 0 var(--material-glass-thick-highlight), var(--shadow-menu); }
.cenit { position: absolute; top: 0; left: 0; right: 0; height: 30px; display: flex; align-items: center;
  gap: var(--space-4); padding: 0 var(--space-4); border-bottom: 1px solid var(--color-border-subtle);
  font: var(--typography-body); }
.cenit b { font-weight: 600; }
.logo { position: relative; letter-spacing: .14em; font-weight: 700 !important; }
.logo .i { position: relative; }
.logo .i::before { content: ""; position: absolute; left: 50%; top: -3px; width: 8px; height: 3px;
  transform: translateX(-60%); border-radius: 50%; border: 1.5px solid var(--palette-oro-aureola); }
.spacer { flex: 1; }
.status { color: var(--color-text-secondary); }
.uriel-halo { width: 14px; height: 14px; border-radius: 50%; border: 2px solid var(--color-text-gold);
  box-shadow: 0 0 10px var(--color-focus-halo); }
.win { position: absolute; left: 290px; top: 186px; width: 790px; height: 456px; display: grid;
  grid-template-columns: 210px 1fr; border-radius: var(--radius-window); overflow: hidden;
  background: var(--color-background-base); box-shadow: var(--shadow-window-active), 0 0 0 1px var(--color-border-subtle); }
.win::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  box-shadow: inset 0 1px 0 var(--color-border-glass-highlight); }
.side { background: var(--color-background-sunken); padding: var(--space-3) var(--space-3);
  border-right: 1px solid var(--color-border-subtle); }
.lights { display: flex; gap: 8px; padding: 4px 4px 18px; }
.l { width: 12px; height: 12px; border-radius: 50%; display: inline-grid; place-items: center;
  font: 700 9px/1 Inter, sans-serif; font-style: normal; }
.l.close { background: var(--color-window-control-close-fill); box-shadow: inset 0 0 0 1px var(--color-window-control-close-ring); color: var(--color-window-control-close-glyph); }
.l.min { background: var(--color-window-control-minimize-fill); box-shadow: inset 0 0 0 1px var(--color-window-control-minimize-ring); color: var(--color-window-control-minimize-glyph); }
.l.max { background: var(--color-window-control-maximize-fill); box-shadow: inset 0 0 0 1px var(--color-window-control-maximize-ring); color: var(--color-window-control-maximize-glyph); }
.l.off { background: var(--color-window-control-inactive-fill); box-shadow: inset 0 0 0 1px var(--color-window-control-inactive-ring); }
.sect { font: var(--typography-caption); color: var(--color-text-secondary); font-weight: 600;
  margin: var(--space-3) var(--space-2) var(--space-1); }
ul { list-style: none; }
li { padding: 5px var(--space-2); border-radius: var(--radius-control); display: flex; align-items: center; gap: 8px; }
li.sel { background: var(--color-selection-background); color: var(--color-selection-text); font-weight: 600; }
.dot { width: 8px; height: 8px; border-radius: 50%; }
.content { padding: var(--space-4) var(--space-6); display: flex; flex-direction: column; gap: var(--space-4); }
.toolbar { display: flex; align-items: baseline; gap: var(--space-3); }
.toolbar h3 { font: var(--typography-title2); letter-spacing: var(--typography-title2-tracking); }
.meta { color: var(--color-text-secondary); font: var(--typography-footnote); }
.card { background: var(--color-background-raised); border-radius: var(--radius-sheet);
  box-shadow: var(--shadow-control), 0 0 0 1px var(--color-border-subtle); padding: var(--space-1) 0; }
.row { display: flex; justify-content: space-between; padding: 9px var(--space-4); }
.row + .row { border-top: 1px solid var(--color-border-subtle); }
.row:nth-child(2) { background: var(--color-surface-hover); }
.controls { display: flex; gap: var(--space-6); align-items: end; }
.field { display: flex; flex-direction: column; gap: 6px; font: var(--typography-footnote); color: var(--color-text-secondary); }
.field input { font: var(--typography-body); color: var(--color-text-primary); width: 240px; height: 30px;
  padding: 0 10px; border-radius: var(--radius-control); border: 1px solid var(--color-border-control);
  background: var(--color-background-raised); outline: none; }
.field.focus input { border-color: var(--color-focus-ring);
  box-shadow: 0 0 0 var(--border-width-focus-offset) var(--color-background-base),
              0 0 0 calc(var(--border-width-focus-offset) + var(--border-width-focus)) var(--color-focus-ring),
              0 0 var(--motion-signature-halo-blur) 2px var(--color-focus-halo); }
.check { display: flex; align-items: center; gap: 8px; padding-bottom: 6px; }
.box { width: 16px; height: 16px; border-radius: 4px; background: var(--color-accent-fill); position: relative; }
.box::after { content: ""; position: absolute; left: 5px; top: 2px; width: 4px; height: 8px;
  border: solid var(--color-text-on-accent); border-width: 0 2px 2px 0; transform: rotate(45deg); }
.badges { display: flex; gap: var(--space-2); }
.badge { padding: 3px 10px; border-radius: var(--radius-full); font: var(--typography-footnote); font-weight: 600; }
.badge.success { background: var(--color-state-success-fill); color: var(--color-state-success-on-fill); }
.badge.warning { background: var(--color-state-warning-fill); color: var(--color-state-warning-on-fill); }
.badge.error { background: var(--color-state-error-fill); color: var(--color-state-error-on-fill); }
.actions { display: flex; align-items: center; gap: var(--space-2); margin-top: auto; }
a { color: var(--color-text-link); text-decoration: none; font-weight: 500; }
.btn { font: var(--typography-body); font-weight: 500; height: 30px; padding: 0 16px; border-radius: var(--radius-control);
  border: 1px solid var(--color-border-control); background: var(--color-background-raised); color: var(--color-text-primary);
  box-shadow: var(--shadow-control); transition: background var(--transition-hover); }
.btn.primary { background: var(--color-accent-fill); color: var(--color-text-on-accent); border-color: transparent; }
.btn.sm { height: 26px; padding: 0 12px; font: var(--typography-footnote); font-weight: 600; }
.menu { position: absolute; left: 136px; top: 34px; width: 250px; padding: 6px; border-radius: var(--radius-menu);
  background: var(--material-glass-thick-tint);
  backdrop-filter: blur(var(--material-glass-thick-blur)) saturate(var(--material-glass-thick-saturation));
  box-shadow: inset 0 1px 0 var(--material-glass-thick-highlight), var(--shadow-menu), 0 0 0 1px var(--color-border-subtle); }
.menu .item { display: flex; justify-content: space-between; padding: 5px 10px; border-radius: 6px; }
.menu .item span { color: var(--color-text-secondary); font: var(--typography-footnote); }
.menu .item.hl { background: var(--color-accent-fill); color: var(--color-text-on-accent); }
.menu .item.hl span { color: var(--color-text-on-accent); }
.menu .sep { height: 1px; background: var(--color-border-subtle); margin: 5px 8px; }
.lux { position: absolute; left: 330px; top: 120px; width: 600px; border-radius: var(--radius-sheet); padding: 10px;
  background: linear-gradient(calc(var(--material-nacar-angle) * 1deg), var(--material-nacar-gradient));
  box-shadow: var(--shadow-window-active), 0 0 0 1px var(--color-border-subtle); }
.lux-field { display: flex; align-items: center; gap: 12px; font: var(--typography-title3);
  letter-spacing: var(--typography-title3-tracking); padding: 12px 10px; color: var(--color-text-secondary); }
.lux-row { padding: 10px 12px; border-radius: var(--radius-control); }
.lux-row.sel { background: var(--color-accent-fill); color: var(--color-text-on-accent); }
.halo-dot { width: 14px; height: 14px; border-radius: 50%; border: 2px solid var(--color-text-gold);
  box-shadow: 0 0 10px var(--color-focus-halo); display: inline-block; flex: none; }
.notif { position: absolute; right: 24px; top: 48px; width: 300px; padding: 12px 14px; border-radius: var(--radius-sheet);
  display: flex; flex-direction: column; gap: 8px; }
.n-head { display: flex; align-items: center; gap: 8px; }
.n-head .meta { margin-left: auto; }
.notif p { color: var(--color-text-primary); }
.nimbo { position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%); display: flex; gap: 10px;
  padding: 8px 12px 12px; border-radius: var(--radius-dock);
  box-shadow: inset 0 1px 0 var(--material-glass-highlight), var(--shadow-dock), 0 0 0 1px var(--color-border-subtle); }
.app { position: relative; }
.icon { width: 48px; height: 48px; border-radius: 13px; display: grid; place-items: center;
  background: linear-gradient(180deg, color-mix(in srgb, var(--c) 70%, white), var(--c));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / .55), 0 2px 6px rgb(0 0 0 / .18); }
.icon span { color: #fff; font: 700 20px/1 Inter, sans-serif; text-shadow: 0 1px 2px rgb(0 0 0 / .25); }
.halo { position: absolute; left: 50%; bottom: -8px; width: 8px; height: 3px; transform: translateX(-50%);
  border-radius: 2px; background: var(--color-text-gold); box-shadow: 0 0 6px var(--color-focus-halo); }
.swatches { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; width: 1200px; padding: 16px;
  border-radius: 14px; background: var(--color-background-base); color: var(--color-text-primary); }
.sw { display: flex; flex-direction: column; gap: 2px; font: var(--typography-caption); }
.sw i { height: 34px; border-radius: 8px; box-shadow: inset 0 0 0 1px var(--color-border-subtle); }
.sw b { font-weight: 600; overflow-wrap: anywhere; }
.sw span { color: var(--color-text-secondary); }
.typescale { width: 1200px; padding: 16px 20px; border-radius: 14px; background: var(--color-background-raised); color: var(--color-text-primary); }
.ts { display: flex; align-items: baseline; gap: 20px; padding: 6px 0; }
.tn { width: 110px; flex: none; font: var(--typography-caption); color: var(--color-text-secondary); }
.note { color: #5a5970; font-size: 13px; margin-top: 8px; }
.matrow { position: relative; display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; width: 1200px;
  padding: 28px; border-radius: 14px; overflow: hidden; }
.stripes { position: absolute; inset: 0; background:
  repeating-linear-gradient(90deg, #000 0 136px, #fff 136px 272px); }
.mat { position: relative; display: flex; flex-direction: column; gap: 4px; min-height: 120px; padding: 16px;
  border-radius: var(--radius-widget); color: var(--color-text-primary); font: var(--typography-body); }
.mat b { font: var(--typography-title3); letter-spacing: var(--typography-title3-tracking); }
.mat .meta, .mat .matnum { color: var(--color-text-secondary); font: var(--typography-footnote); }
.mat.glass-thick { box-shadow: inset 0 1px 0 var(--material-glass-thick-highlight); }
.accrow { display: flex; flex-direction: column; gap: 10px; width: 1200px; padding: 16px 20px; border-radius: 14px;
  background: var(--color-background-base); color: var(--color-text-primary); }
.acc { display: flex; align-items: center; gap: 14px; }
.an { width: 80px; font: var(--typography-body-strong); }
.ab { border: 0; border-radius: var(--radius-control); padding: 6px 14px; background: var(--a-fill); color: var(--a-on);
  font: var(--typography-control); letter-spacing: var(--typography-control-tracking); }
.ab.hover { background: var(--a-hover); }
.ab.pressed { background: var(--a-pressed); }
.abox { width: 16px; height: 16px; border-radius: 4px; background: var(--a-fill); display: inline-grid; place-items: center; }
.abox::after { content: ""; width: 8px; height: 4px; margin-top: -3px; border-left: 2px solid var(--a-on);
  border-bottom: 2px solid var(--a-on); transform: rotate(-45deg); }
.alink { color: var(--a-text); font: var(--typography-body); text-decoration: none; }
.achip { padding: 3px 10px; border-radius: var(--radius-full); background: var(--a-subtle); color: var(--color-text-primary);
  font: var(--typography-footnote); }
.radrow { display: flex; gap: 24px; align-items: flex-start; width: 1200px; padding: 20px; border-radius: 14px;
  background: var(--color-background-sunken); color: var(--color-text-primary); }
.rad { display: flex; flex-direction: column; gap: 6px; min-width: 210px; background: var(--color-background-raised);
  box-shadow: 0 0 0 1px var(--color-border-subtle); font: var(--typography-footnote); }
.rad > span { color: var(--color-text-secondary); padding-left: 4px; }
.rad.in { min-width: 0; background: var(--color-background-sunken); }
.rad.in2 { min-width: 0; padding: 10px; background: var(--color-accent-subtle); box-shadow: none; }
"""


def main() -> int:
    try:
        css_dia, tokens_dia = theme_css("dia")
        css_noche, tokens_noche = theme_css("noche")
        css_dia_luz, _ = theme_css("dia", "luz-pura")
        css_noche_luz, _ = theme_css("noche", "luz-pura")
    except cc.TokenError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    page = f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Áurea v1 · vista previa</title>
<!-- Generated by tools/preview_tokens.py from design/aurea/tokens. Do not edit by hand. -->
<style>
{css_dia}
{css_noche}
{css_dia_luz}
{css_noche_luz}
{CSS}
</style>
</head>
<body>
<h1>Áurea v1 · vista previa</h1>
<p class="lead">Escritorio de muestra construido solo con los tokens de diseño: colores, tipografía, radios,
sombras, materiales y duraciones. Cénit y Nimbo usan Velo, el material por defecto. Los cielos del fondo son
provisionales hasta los Cielos reales. Cénit, Nimbo, Lux y las ventanas son maquetas, no el software final.</p>
{desktop("dia")}
{desktop("noche")}
<section><h2>Materiales · Día</h2>{materials(tokens_dia, "dia")}
<p class="note">Sobre negro y blanco puros: en Día el peor fondo es el negro, y en Noche, el blanco. Velo, Cristal denso y Sólido mantienen
todo el texto a 4,5:1; en Cristal, el texto secundario baja hasta 3:1 y solo se usa para textos no esenciales.</p></section>
<section><h2>Materiales · Noche</h2>{materials(tokens_noche, "noche")}</section>
<section><h2>Acentos · Día</h2>{accents("dia")}</section>
<section><h2>Acentos · Noche</h2>{accents("noche")}</section>
<section><h2>Radios concéntricos</h2>{radii()}
<p class="note">El radio de dentro es el de fuera menos el margen que los separa: ventana 20 − 8 = tarjeta 12;
tarjeta 12 − 4 = control 8; Nimbo 28 − 10 = icono 18.</p></section>
{desktop("dia", "luz-pura")}
{desktop("noche", "luz-pura")}
<p class="note">Luz pura es el perfil de alto contraste: superficies opacas, texto a 7:1 y texto grande y
componentes a 4,5:1, con el anillo de foco más grueso y los separadores visibles.</p>
<section><h2>Colores con función · Día</h2>{swatches(tokens_dia, "dia")}</section>
<section><h2>Colores con función · Noche</h2>{swatches(tokens_noche, "noche")}</section>
<section><h2>Escala tipográfica</h2>{type_scale()}
<p class="note">Inter para la interfaz y JetBrains Mono para el código (si no está instalada, el navegador usa otra monoespaciada).</p></section>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT.relative_to(cc.ROOT)} ({len(page)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
