# SPDX-License-Identifier: GPL-3.0-or-later
"""The report of a run: one page for the computer, a short one for the phone, and its chart."""
from __future__ import annotations

import math
import statistics
from html import escape
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .catalogue import FULL, MISSING, PARTIAL
from .compare import APART, DRAWS, LOSES, OURS, WINDOWS, WINS, Comparison, Result, Row

LEVELS = {FULL: "completo", PARTIAL: "parcial", MISSING: "no corre"}
THIN = "\u202f"  # the space of the numbers, that does not break the line


# ------------------------------------------------------------------- numbers
def number(value: float, unit: str = "") -> str:
    """With three digits that say something, as they are written in Spanish."""
    decimals = 0 if value == 0 or abs(value) >= 100 else 2 - math.floor(math.log10(abs(value)))
    text = f"{value:,.{min(decimals, 4)}f}".replace(",", " ").replace(".", ",").replace(" ", THIN)
    if "," in text:
        text = text.rstrip("0").rstrip(",")
    return f"{text}{THIN}{unit}" if unit else text


def percent(difference: float) -> str:
    size = abs(difference) * 100
    text = f"{size:.0f}" if size >= 10 else f"{size:.1f}".replace(".", ",").replace(",0", "")
    sign = "" if text == "0" else "+" if difference > 0 else "\u2212"
    return f"{sign}{text}{THIN}%"


def share(value: float) -> str:
    return percent(value).lstrip("+")


def joined(items: List[str]) -> str:
    return " y ".join([", ".join(items[:-1]), items[-1]]) if len(items) > 1 else "".join(items)


# ----------------------------------------------------------------- sentences
def quoted(result: Result) -> str:
    return f"«{result.test.label}»"


def named(results: List[Result], most: int = 3) -> str:
    names = [f"{quoted(result)} ({percent(result.difference)})" for result in results[:most]]
    rest = len(results) - most
    return joined(names + (["una más" if rest == 1 else f"otras {rest}"] if rest > 0 else []))


def inside(label: str) -> str:
    """A label in the middle of a sentence: only its first letter changes, because of «3D» or «TCP»."""
    return label if label[:2].isupper() or label.startswith(("FPS", "7-Zip")) else label[:1].lower() + label[1:]


def sentences(comparison: Comparison) -> List[str]:
    """Where LUCIUS wins, where it loses, and how far the comparison can be trusted."""
    counted, wins, loses, draws = comparison.counted, comparison.of(WINS), comparison.of(LOSES), comparison.of(DRAWS)
    if not counted:
        return ["Todavía no hay ninguna prueba con resultados de los dos sistemas."]
    if comparison.rehearsal:  # nobody wins: these numbers could be taken for real ones
        return [f"Es un ensayo corto: solo demuestra que todo corre. Han corrido en los dos sistemas {len(counted)} de las 10 pruebas, "
                "y sus números no dicen cuál es más rápido."]
    total = comparison.overall
    first = f"LUCIUS gana en {len(wins)} de las {len(counted)} pruebas que se pueden comparar" + (f": {named(wins)}." if wins else ".")
    if total is not None:
        first += f" En conjunto, la diferencia es de {percent(total)}."
    second = f"Pierde en {len(loses)}: {named(loses)}." if loses else "No pierde en ninguna."
    if draws:
        second = second[:-1] + f", y empata en {len(draws)}: {joined([quoted(result) for result in draws])}."
    varied = [result.variation for result in counted if not result.test.once]
    third = f"Entran {len(counted)} de las 10 pruebas"
    if varied:
        third += f", y entre repeticiones la nota de cada una varía un {share(statistics.median(varied))}"
    unstable = [quoted(result) for result in counted if result.unstable]
    third += f"; {joined(unstable)} no se {'estabiliza' if len(unstable) == 1 else 'estabilizan'}, así que ahí hay que fiarse menos." \
        if unstable else "."
    return [first, second, third]


# --------------------------------------------------------------------- chart
WIDTH, LEFT, RIGHT, STEP, BAR, TOP = 440, 6, 434, 44, 16, 30
TIP = 46  # what a number needs beside its bar


def _ticks(low: float, high: float) -> List[float]:
    """Differences for the axis: in steps of ten for small ones, doubling for big ones."""
    if max(abs(low), abs(high)) <= 0.5:
        return [step / 10 for step in range(-3, 5) if low <= math.log2(1 + step / 10) <= high]
    return [2.0 ** power - 1 for power in range(math.floor(low), math.ceil(high) + 1) if low <= power <= high]


def chart(comparison: Comparison) -> str:
    """A bar for each test, to the right if LUCIUS is better. Twice better and half as good measure the same."""
    results = comparison.counted
    sizes = [math.log2(result.quotient) for result in results]
    low, high = min([*sizes, 0]) - 0.08, max([*sizes, 0]) + 0.08
    low, high = min(low, -0.16), max(high, 0.16)
    room_left = TIP if any(size < 0 for size in sizes) else 0
    room_right = TIP if any(size >= 0 for size in sizes) else 0
    scale = (RIGHT - room_right - LEFT - room_left) / (high - low)

    def x(size: float) -> float:
        return LEFT + room_left + (size - low) * scale

    bottom = TOP + STEP * len(results)
    parts = [f'<svg class="chart" viewBox="0 0 {WIDTH} {bottom + 24}" role="group" aria-label="Diferencia de cada prueba">',
             f'<text class="side" x="{x(0) - 8:.1f}" y="14" text-anchor="end">Windows mejor</text>',
             f'<text class="side" x="{x(0) + 8:.1f}" y="14">LUCIUS mejor</text>']
    ticks = _ticks(low, high)
    for tick in ticks:
        place = x(math.log2(1 + tick))
        parts.append(f'<line class="{"zero" if tick == 0 else "grid"}" x1="{place:.1f}" x2="{place:.1f}" y1="22" y2="{bottom}"/>')
        parts.append(f'<text class="tick" x="{place:.1f}" y="{bottom + 16}" text-anchor="middle">{percent(tick)}</text>')
    for position, (result, size) in enumerate(zip(results, sizes)):
        y = TOP + STEP * position
        kind = {WINS: "better", LOSES: "worse"}.get(result.verdict, "tie")
        end, side = x(size), 1 if size >= 0 else -1
        length = max(abs(end - x(0)), 1.5)
        curve = min(4.0, length)
        path = (f"M{x(0):.1f} {y + 18} h{side * (length - curve):.1f} q{side * curve:.1f} 0 {side * curve:.1f} {curve:.1f} "
                f"v{BAR - 2 * curve:.1f} q0 {curve:.1f} {-side * curve:.1f} {curve:.1f} h{-side * (length - curve):.1f} z")
        tip = x(0) + side * (length + 6)
        details = "|".join(f"{row.metric.label}: {number(row.sides[WINDOWS].median)} → {number(row.sides[OURS].median, row.metric.unit)}"
                           for row in result.rows if row.metric.main and row.quotient is not None)
        value = percent(result.difference)
        parts.append(
            f'<g class="mark" tabindex="0" role="img" aria-label="{escape(result.test.label)}: {value}, {escape(result.verdict)}" '
            f'data-value="{value}" data-name="{escape(result.test.label)}" data-details="{escape(details)}">'
            f'<rect class="hit" x="0" y="{y}" width="{WIDTH}" height="{STEP}"/>'
            f'<text class="name" x="{LEFT}" y="{y + 12}">{escape(result.test.label)}</text>'
            f'<path class="{kind}" d="{path}"/>'
            f'<text class="value" x="{tip:.1f}" y="{y + 18 + BAR / 2 + 4.5:.1f}" text-anchor="{"start" if side > 0 else "end"}">{value}</text></g>')
    return "".join(parts) + "</svg>"


CHART_STYLE = """
.chart text { font: 12.5px Inter, "Segoe UI", system-ui, sans-serif; fill: var(--ink-2); }
.chart .name, .chart .value { fill: var(--ink); paint-order: stroke; stroke: var(--surface); stroke-width: 4px; stroke-linejoin: round; }
.chart .value { font-weight: 600; font-variant-numeric: tabular-nums; }
.chart .tick, .chart .side { font-size: 11.5px; }
.chart .grid { stroke: var(--hairline); stroke-width: 1; }
.chart .zero { stroke: var(--ink-2); stroke-width: 1; }
.chart .hit { fill: transparent; }
.chart .better { fill: var(--better); }
.chart .worse { fill: var(--worse); }
.chart .tie { fill: var(--tie); }
"""
LIGHT = "--surface: #ffffff; --ink: #191919; --ink-2: #5f5f5f; --hairline: #e4e4e4; --better: #257de0; --worse: #ec4647; --tie: #8a8a8a;"
DARK = "--surface: #191919; --ink: #efefef; --ink-2: #a6a6a6; --hairline: #383838; --better: #338ced; --worse: #eb6263; --tie: #8a8a8a;"


def picture(comparison: Comparison) -> str:
    """The chart alone, for the short report: a phone shows it inside a Markdown file."""
    if not comparison.counted:
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>\n'
    drawing = chart(comparison)
    opening = drawing[:drawing.index(">") + 1].replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ')
    return (f"{opening}<style>svg {{ {LIGHT} }} {CHART_STYLE}</style>"
            f'<rect width="100%" height="100%" fill="#ffffff"/>{drawing[drawing.index(">") + 1:]}\n')


# ---------------------------------------------------------------- conditions
CONDITIONS: Tuple[Tuple[str, str, bool], ...] = (  # key, label, and whether it has to be the same one
    ("sistema", "Sistema", False), ("version", "Versión", False), ("revision", "Commit", False), ("nucleo", "Núcleo del sistema", False),
    ("procesador", "Procesador", True), ("hilos", "Hilos del procesador", True), ("frecuencia_media", "Frecuencia con carga (MHz)", False),
    ("frecuencia_minima", "Frecuencia más baja con carga (MHz)", False), ("memoria_mb", "Memoria (MiB)", False),
    ("gpu", "Gráfica usada", False), ("gpu_controlador", "Controlador de la gráfica", False), ("vulkan", "Vulkan", False),
    ("minecraft_api", "Minecraft dibujó con", True), ("minecraft_gpu", "Minecraft usó la gráfica", False),
    ("minecraft_ventana", "Tamaño de la ventana de Minecraft", True), ("minecraft_vista", "Distancia de visión en Minecraft", True),
    ("pantalla", "Resolución", True), ("refresco", "Refresco (Hz)", True), ("cargador", "Con el cargador", True),
    ("perfil_de_energia", "Plan de energía", False), ("gobernador", "Gobernador de la frecuencia", False),
    ("disco_de_arranque", "Disco de arranque", False), ("sistema_de_archivos", "Sistema de archivos propio", False),
    ("controlador_usb", "Controlador del USB", False), ("arranque_seguro", "Arranque seguro", True),
    ("protecciones", "Protecciones", False), ("protecciones_del_procesador", "Protecciones del procesador", False),
    ("reloj_desvio", "Desvío del reloj (%)", False), ("maquina_virtual", "Máquina virtual", True),
    ("programas", "Cómo se hicieron los programas", True),
)


def told(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, float):
        return number(value)
    if isinstance(value, dict):
        return "; ".join(f"{name}: {told(item)}" for name, item in value.items()) or "—"
    if isinstance(value, list):
        return "; ".join(told(item) for item in value) or "—"
    return str(value)


def condition_rows(comparison: Comparison) -> List[Tuple[str, str, str, bool]]:
    rows = []
    windows, ours = comparison.conditions[WINDOWS], comparison.conditions[OURS]
    for key, label, same in CONDITIONS:
        if key in windows or key in ours:
            texts = told(windows.get(key)), told(ours.get(key))
            rows.append((label, *texts, same and texts[0] != texts[1]))
    return rows


def unequal(comparison: Comparison) -> List[str]:
    """Everything that was not the same for both, in sentences."""
    found = ["Windows arranca de su disco interno, y LUCIUS del USB: la prueba de arranque compara eso.",
             "Los archivos pequeños van en el sistema de archivos de cada uno: NTFS en Windows y Btrfs en LUCIUS, los dos en el USB."]
    found += [f"{label}: {windows} en Windows y {ours} en LUCIUS." for label, windows, ours, wrong in condition_rows(comparison) if wrong]
    for system, name in ((WINDOWS, "Windows"), (OURS, "LUCIUS")):
        if comparison.state.get(f"inquieto_{system}"):
            found.append(f"El procesador de {name} no llegó a estar tranquilo antes de empezar.")
    if comparison.state.get("windows_de"):
        found.append(f"Los números de Windows son de la corrida {comparison.state['windows_de']}.")
    for result in comparison.results:
        found += [f"{result.test.label}: {note}." for note in result.notes]
    return found


def suspects(comparison: Comparison) -> List[str]:
    """Causes that explain several tests at once: they are looked at before blaming each part."""
    windows, ours = comparison.conditions[WINDOWS], comparison.conditions[OURS]
    medians = {(row.metric.name, system): side.median for result in comparison.results for row in result.rows for system, side in row.sides.items()}
    found = []
    if ours.get("frecuencia_media") and windows.get("frecuencia_media") and ours["frecuencia_media"] < 0.9 * windows["frecuencia_media"]:
        found.append(f"El procesador no sube igual: {number(ours['frecuencia_media'])} MHz con carga en LUCIUS y "
                     f"{number(windows['frecuencia_media'])} en Windows.")
    gains = {system: medians[("mips_todos", system)] / medians[("mips_1", system)] for system in (OURS, WINDOWS)
             if medians.get(("mips_1", system)) and medians.get(("mips_todos", system))}
    if len(gains) == 2 and gains[OURS] < 0.9 * gains[WINDOWS]:
        found.append(f"LUCIUS aprovecha menos los núcleos: con todos los hilos multiplica por {number(gains[OURS])}, y Windows por {number(gains[WINDOWS])}.")
    for system, name in ((OURS, "LUCIUS"), (WINDOWS, "Windows")):
        drift = comparison.conditions[system].get("reloj_desvio")
        if drift is not None and abs(drift) > 0.1:
            found.append(f"El reloj de {name} se desvía un {number(drift)} %: sus tiempos no son de fiar hasta que se corrija.")
    if ours.get("gpu_tipo") == "por software":
        found.append("LUCIUS dibuja con el procesador, sin usar la gráfica.")
    if ours.get("controlador_usb") == "usb-storage" and windows.get("controlador_usb", "").lower() == "uaspstor":
        found.append("LUCIUS usa el USB sin UASP, y Windows con él.")
    return found


# --------------------------------------------------------------------- pages
def improvements(comparison: Comparison) -> List[Tuple[str, str, str]]:
    """What to improve, the measure behind it and how to check it. Written after looking at the numbers."""
    return [(item["mejora"], item["medicion"], item["comprobacion"]) for item in comparison.interpretation.get("mejoras", [])]


def first_places(comparison: Comparison) -> List[str]:
    return [f"{result.test.label}, {inside(row.metric.label)}: {number(row.sides[OURS].median, row.metric.unit)} frente a "
            f"{number(row.sides[WINDOWS].median, row.metric.unit)} en Windows ({percent(value - 1)})."
            for value, result, row in comparison.worst()]


def _cells(row: Row) -> Tuple[str, str, str, str]:
    windows, ours = (number(row.sides[system].median, row.metric.unit) if system in row.sides else "—" for system in (WINDOWS, OURS))
    varies = max(side.variation for side in row.sides.values())
    ranges = "; ".join(f"{name}: de {number(min(side.values))} a {number(max(side.values))}, {len(side.values)} "
                       f"{'vez' if len(side.values) == 1 else 'veces'}"
                       for name, side in (("Windows", row.sides.get(WINDOWS)), ("LUCIUS", row.sides.get(OURS))) if side)
    return windows, ours, share(varies) if any(len(side.values) > 1 for side in row.sides.values()) else "—", ranges


def _table(results: Iterable[Result]) -> str:
    lines = []
    for result in results:
        kind = {WINS: "better", LOSES: "worse", DRAWS: "tie"}[result.verdict]
        lines.append(
            f'<tbody><tr class="test"><th scope="rowgroup" colspan="3">{result.test.number}. {escape(result.test.label)}</th>'
            f'<td><span class="key {kind}"></span>{percent(result.difference)}</td><td>{escape(result.verdict)}</td><td>{LEVELS[result.level]}</td>'
            f'<td>{"una vez" if result.test.once else share(result.variation) + (" · inestable" if result.unstable else "")}</td></tr>')
        for row in result.rows:
            windows, ours, varies, ranges = _cells(row)
            extra = "" if row.metric.main else ' class="extra"'
            lines.append(f'<tr{extra} title="{escape(ranges)}"><th scope="row">{escape(row.metric.label)}</th><td>{windows}</td><td>{ours}</td>'
                         f'<td>{percent(row.quotient - 1) if row.quotient is not None else "—"}</td><td></td><td></td><td>{varies}</td></tr>')
        lines.append("</tbody>")
    return ('<div class="wide"><table><thead><tr><th scope="col">Prueba</th><th scope="col">Windows</th><th scope="col">LUCIUS</th>'
            '<th scope="col">Diferencia</th><th scope="col">Gana</th><th scope="col">Nivel</th><th scope="col">Variación</th></tr></thead>'
            + "".join(lines) + "</table></div>")


def _apart(comparison: Comparison) -> List[str]:
    return [f"{result.test.number}. {result.test.label} ({LEVELS[result.level]}): {'; '.join(result.reasons) or 'sin medidas en común'}."
            for result in comparison.of(APART)]


def _items(texts: Iterable[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(text)}</li>" for text in texts) + "</ul>"


PAGE_STYLE = """
:root { color-scheme: light; %(light)s }
@media (prefers-color-scheme: dark) { :root { color-scheme: dark; %(dark)s } }
body { margin: 0; background: var(--surface); color: var(--ink); font: 16px/1.55 Inter, "Segoe UI", system-ui, sans-serif; }
main { max-width: 56rem; margin: 0 auto; padding: 2.5rem 1.25rem 4rem; }
h1 { font-size: 1.75rem; line-height: 1.2; margin: 0 0 .25rem; }
h2 { font-size: 1.2rem; margin: 2.75rem 0 .75rem; }
.when, .extra, .note { color: var(--ink-2); }
.warning { border-left: 3px solid var(--worse); padding: .25rem 0 .25rem .9rem; }
.chart { display: block; width: 100%%; max-width: 38rem; height: auto; }
.mark:hover path, .mark:focus path { filter: brightness(1.12); }
.mark:focus-visible { outline: 2px solid var(--better); outline-offset: 2px; border-radius: 4px; }
.wide { overflow-x: auto; }
table { border-collapse: collapse; width: 100%%; font-size: .9rem; font-variant-numeric: tabular-nums; }
th, td { text-align: right; padding: .3rem .6rem; font-weight: 400; vertical-align: top; }
th:first-child { text-align: left; padding-left: 0; }
thead th { color: var(--ink-2); font-size: .8rem; border-bottom: 1px solid var(--hairline); }
.test th, .test td { font-weight: 600; padding-top: .9rem; }
tbody tr:not(.test) th { padding-left: 1.1rem; }
.key { display: inline-block; width: .6rem; height: .6rem; border-radius: 2px; margin-right: .45rem; }
.key.better { background: var(--better); } .key.worse { background: var(--worse); } .key.tie { background: var(--tie); }
.conditions td { text-align: left; overflow-wrap: anywhere; }
.conditions .wrong td, .conditions .wrong th { font-weight: 600; }
li { margin: .35rem 0; }
#tip { position: fixed; display: none; background: var(--ink); color: var(--surface); border-radius: 8px; padding: .5rem .75rem;
  font-size: .85rem; max-width: 22rem; pointer-events: none; }
#tip strong { display: block; font-size: 1rem; }
#tip span { display: block; }
""" % {"light": LIGHT, "dark": DARK}

SCRIPT = """
const tip = document.getElementById("tip");
const show = (mark, x, y) => {
  tip.replaceChildren();
  const add = (kind, text) => { const line = document.createElement(kind); line.textContent = text; tip.append(line); };
  add("strong", mark.dataset.value + " · " + mark.dataset.name);
  mark.dataset.details.split("|").forEach((text) => add("span", text));
  tip.style.display = "block";
  tip.style.left = Math.min(x + 14, innerWidth - tip.offsetWidth - 8) + "px";
  tip.style.top = Math.min(y + 14, innerHeight - tip.offsetHeight - 8) + "px";
};
for (const mark of document.querySelectorAll(".mark")) {
  mark.addEventListener("pointermove", (event) => show(mark, event.clientX, event.clientY));
  mark.addEventListener("focus", () => { const box = mark.getBoundingClientRect(); show(mark, box.left, box.bottom - 14); });
  for (const name of ["pointerleave", "blur"]) mark.addEventListener(name, () => { tip.style.display = "none"; });
}
"""


def page(comparison: Comparison) -> str:
    parts = ['<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
             f"<title>LUCIUS frente a Windows, {escape(comparison.name)}</title><style>{PAGE_STYLE}{CHART_STYLE}</style></head><body><main>",
             f"<h1>LUCIUS frente a Windows{' (ensayo)' if comparison.rehearsal else ''}</h1>", f'<p class="when">Corrida {escape(comparison.name)}, en el mismo equipo y con los mismos programas.</p>']
    if comparison.rehearsal:
        parts.append('<p class="warning"><strong>Es un ensayo.</strong> Solo demuestra que todo corre: los números no valen.</p>')
    parts += [f"<p>{escape(text)}</p>" for text in sentences(comparison)]
    parts += [f"<p>{escape(text)}</p>" for text in comparison.interpretation.get("texto", [])]
    if comparison.counted:
        parts += ["<h2>La diferencia de cada prueba</h2>", chart(comparison),
                  '<p class="note">A la derecha, LUCIUS va mejor. El doble de bueno y la mitad de bueno miden lo mismo. En gris, los empates: '
                  "menos del 3 %, o menos de lo que varían las repeticiones, o menos del 10 % en lo que se mide una sola vez.</p>",
                  "<h2>Las pruebas</h2>",
                  '<p class="note">Cada valor es la mediana de las repeticiones. La diferencia de una prueba es la media geométrica de sus medidas; '
                  "las que están en gris solo se enseñan.</p>", _table(comparison.counted)]
    if comparison.of(APART):
        parts += ["<h2>Las que no se pueden comparar</h2>", _items(_apart(comparison))]
    if improvements(comparison):
        parts.append("<h2>Las mejoras con más efecto</h2><ol>" + "".join(
            f"<li><strong>{escape(what)}</strong> {escape(why)} <em>Cómo comprobarlo:</em> {escape(check)}</li>"
            for what, why, check in improvements(comparison)) + "</ol>")
    elif first_places(comparison):
        parts += ["<h2>Dónde mirar primero</h2>", '<p class="note">Las medidas en las que LUCIUS pierde más. Falta interpretarlas.</p>',
                  _items(first_places(comparison))]
    if suspects(comparison):
        parts += ["<h2>Causas que pueden explicar varias a la vez</h2>", _items(suspects(comparison))]
    parts += ["<h2>Lo que no fue igual</h2>", _items(unequal(comparison)), "<h2>Condiciones</h2>",
              '<div class="wide"><table class="conditions"><thead><tr><th></th><td>Windows</td><td>LUCIUS</td></tr></thead><tbody>',
              *(f'<tr{" class=wrong" if wrong else ""}><th scope="row">{escape(label)}</th><td>{escape(windows)}</td><td>{escape(ours)}</td></tr>'
                for label, windows, ours, wrong in condition_rows(comparison)),
              f'</tbody></table></div></main><div id="tip" role="status"></div><script>{SCRIPT}</script></body></html>\n']
    return "".join(parts)


def short(comparison: Comparison) -> str:
    lines = [f"# LUCIUS frente a Windows, {comparison.name}{' (ensayo)' if comparison.rehearsal else ''}", ""]
    for text in [*sentences(comparison), *comparison.interpretation.get("texto", [])]:
        lines += [text, ""]
    if comparison.counted:
        lines += ["![Diferencia de cada prueba](grafica.svg)", "", "| Prueba | Windows | LUCIUS | Diferencia | Nivel | Variación |",
                  "|---|---|---|---|---|---|"]
        for result in comparison.counted:
            row = next(row for row in result.rows if row.metric.main and row.quotient is not None)
            windows, ours, _, _ = _cells(row)
            varies = "una vez" if result.test.once else share(result.variation)
            draw = " (empate)" if result.verdict == DRAWS else ""
            lines.append(f"| {result.test.label} | {windows} | {ours} | {percent(result.difference)}{draw} | {LEVELS[result.level]} | {varies} |")
        lines += ["", "Los valores son los de la primera medida de cada prueba, y la diferencia es la de todas juntas. El detalle está en `informe.html`."]
    if comparison.of(APART):
        lines += ["", "## Las que no se pueden comparar", "", *(f"- {text}" for text in _apart(comparison))]
    if improvements(comparison):
        lines += ["", "## Las mejoras con más efecto", ""]
        lines += [f"{position}. **{what}** {why} Cómo comprobarlo: {check}" for position, (what, why, check) in enumerate(improvements(comparison), 1)]
    elif first_places(comparison):
        lines += ["", "## Dónde mirar primero", "", *(f"- {text}" for text in first_places(comparison))]
    if suspects(comparison):
        lines += ["", "## Causas que pueden explicar varias a la vez", "", *(f"- {text}" for text in suspects(comparison))]
    lines += ["", "## Lo que no fue igual", "", *(f"- {text}" for text in unequal(comparison))]
    return "\n".join(lines) + "\n"
