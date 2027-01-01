#!/usr/bin/env python3
"""Puerta ejecutable de contraste en el peor fondo + barrido Día/Noche (LUCIUS).

Bloque 1, carril Tina diseño/experiencia. Solo local, solo biblioteca estándar.

Qué comprueba
-------------
1. Cada par texto/superficie de Áurea compuesto (alfa del cristal sobre el
   fondo, sin desenfoque: cota pesimista) sobre tres fondos —Cielo del tema,
   blanco extremo y negro extremo— en Día y Noche, con la opacidad
   reglamentaria (88 % Día / 82 % Noche) y con opacidades de control
   (50 % y 86 %) para demostrar que la puerta detecta fallos.
   Umbral WCAG 2.2 AA texto normal: 4.5:1.
   Código de salida != 0 si algo con la opacidad reglamentaria falla.
   (En Noche el 86 % no es «menor» que el 82 % reglamentario: se ejecuta
   igual como control y se etiqueta como tal.)
2. Barrido de la transición Día/Noche: fundido decorativo ease-in-out
   (cubic-bezier 0.42,0,0.58,1) a 160 ms y 240 ms, intercambio atómico de
   superficie/borde en p=0.5, fondo decorativo interpolado en OKLCH
   (conversión sRGB<->OKLCH de Ottosson, interpolación L/C/h por el arco
   corto, recorte a gama sRGB al volver). Separación =
   max(superficie raised, borde dense) contra el fondo interpolado.
   Se miden los ms bajo 3:1 y bajo 2:1 contra los umbrales 80/25 ms.

Supuestos declarados (los documentos locales no fijan todos los tokens)
-----------------------------------------------------------------------
- Acentos Día dados: Celeste #2459D6, Rosa #B8284A, Violeta #6B3FC9,
  Grafito #4A5060. Variantes claras Noche derivadas 2026-12-30 por
  búsqueda OKLCH (mismo tono ±3°, croma máxima en gama, peor fondo
  >=4.75:1 a 82 %): Celeste #8CB4FF, Rosa #FF95A5, Violeta #BBA7FF,
  Grafito #ACB4C6. Son pastel por necesidad matemática: a 82 % sobre
  blanco extremo la superficie se aclara y solo texto muy claro pasa AA.
  Pendiente fijarlas en tokens reales del repo y revisión visual.
- Borde dense dado: Día #8A889F, Noche #6E7699.
- Cristal Día blanco #FFFFFF y Noche #1B1826 (supuesto ya declarado en
  criterio-contraste-peor-fondo.md; el de Noche hay que fijarlo en tokens).
- Primario/secundario: hex no consta en local; se usan representantes
  calibrados por la luminancia implícita en las cifras previas del criterio
  (Día 86 % sobre negro: primario 12.84:1, secundario 5.00:1; Noche 84 %
  sobre blanco: primario 9.58:1, secundario 5.29:1):
  Día #151824 / #545968, Noche #F4F2FB / #B9B5CC.
- Superficie raised: Día #FFFFFF y Noche #1E1B2E, deducidas de que el
  borde dense da contra su superficie 3.44:1 (Día) y 3.77:1 (Noche),
  cifras previas que este script reproduce como autocomprobación.
- Cielo supuesto: Día #DCE7F5, Noche #141126.
- Fondo decorativo de la transición supuesto: Día #F7F8FC -> Noche #0E0D16
  (token de fondo casi blanco/casi negro). Se incluye una sensibilidad con
  el Cielo azulado como fondo decorativo: la conclusión depende de este
  supuesto y hay que correr la puerta contra los tokens reales del repo.
"""
from __future__ import annotations

import math
import sys

AA = 4.5
UMBRAL_MS_BAJO_3 = 80.0
UMBRAL_MS_BAJO_2 = 25.0
MUESTRAS = 20000


# ---------- color básico ----------
def hex_a_rgb(h: str) -> tuple[float, float, float]:
    return tuple(float(int(h[i:i + 2], 16)) for i in (1, 3, 5))  # type: ignore[return-value]


def _lineal(c255: float) -> float:
    c = c255 / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminancia(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_lineal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = luminancia(a), luminancia(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def componer(cristal, alfa: float, fondo):
    return tuple(alfa * c + (1.0 - alfa) * f for c, f in zip(cristal, fondo))


# ---------- OKLCH (Ottosson) ----------
def srgb_a_oklch(rgb255) -> tuple[float, float, float]:
    r, g, b = (_lineal(c) for c in rgb255)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (x ** (1.0 / 3.0) for x in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360.0


def _codificar(c_lineal: float) -> float:
    c = 12.92 * c_lineal if c_lineal <= 0.0031308 else 1.055 * c_lineal ** (1 / 2.4) - 0.055
    return max(0.0, min(255.0, c * 255.0))  # recorte a gama sRGB


def oklch_a_srgb(L: float, C: float, h: float):
    hr = math.radians(h)
    A, B = C * math.cos(hr), C * math.sin(hr)
    l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3
    m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3
    s = (L - 0.0894841775 * A - 1.2914855480 * B) ** 3
    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(_codificar(x) for x in (r, g, b))


def interpolar_oklch(desde, hasta, p: float):
    l1, c1, h1 = srgb_a_oklch(desde)
    l2, c2, h2 = srgb_a_oklch(hasta)
    dh = ((h2 - h1 + 180.0) % 360.0) - 180.0  # arco corto
    return oklch_a_srgb(l1 + (l2 - l1) * p, c1 + (c2 - c1) * p, h1 + dh * p)


def ease_in_out(u: float) -> float:
    """cubic-bezier(0.42, 0, 0.58, 1): resuelve x(t)=u por bisección."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        t = (lo + hi) / 2.0
        x = 3 * (1 - t) ** 2 * t * 0.42 + 3 * (1 - t) * t * t * 0.58 + t ** 3
        if x < u:
            lo = t
        else:
            hi = t
    t = (lo + hi) / 2.0
    return 3 * (1 - t) * t * t + t ** 3


# ---------- datos ----------
ACENTOS_DIA = {
    "Celeste": "#2459D6",
    "Rosa": "#B8284A",
    "Violeta": "#6B3FC9",
    "Grafito": "#4A5060",
}
ACENTOS_NOCHE = {
    "Celeste": "#8CB4FF",
    "Rosa": "#FF95A5",
    "Violeta": "#BBA7FF",
    "Grafito": "#ACB4C6",
}
ACENTOS = ACENTOS_DIA  # compatibilidad autocomprobaciones Día
TEMAS = {
    "Día": {
        "cristal": "#FFFFFF",
        "opacidad_reglamentaria": 0.88,
        "cielo": "#DCE7F5",
        "textos": {"primario*": "#151824", "secundario*": "#545968", **ACENTOS_DIA},
        "raised": "#FFFFFF",
        "borde_dense": "#8A889F",
        "fondo_decorativo": "#F7F8FC",
    },
    "Noche": {
        "cristal": "#1B1826",
        "opacidad_reglamentaria": 0.82,
        "cielo": "#141126",
        "textos": {"primario*": "#F4F2FB", "secundario*": "#B9B5CC", **ACENTOS_NOCHE},
        "raised": "#1E1B2E",
        "borde_dense": "#6E7699",
        "fondo_decorativo": "#0E0D16",
    },
}
OPACIDADES_CONTROL = (0.86, 0.50)
BLANCO = hex_a_rgb("#FFFFFF")
NEGRO = hex_a_rgb("#000000")


def autocomprobaciones() -> None:
    print("== Autocomprobaciones contra cifras previas ==")
    for tema, esperado in (("Día", 3.44), ("Noche", 3.77)):
        t = TEMAS[tema]
        r = contraste(hex_a_rgb(t["borde_dense"]), hex_a_rgb(t["raised"]))
        print(f"  borde dense vs raised {tema}: {r:.2f}:1 (previo {esperado:.2f}:1)")
        assert abs(r - esperado) < 0.02, (tema, r)
    surf = componer(BLANCO, 0.86, NEGRO)
    r = contraste(hex_a_rgb(ACENTOS["Celeste"]), surf)
    print(f"  Celeste Día 86% sobre negro: {r:.2f}:1 (previo 4.38:1)")
    assert abs(r - 4.38) < 0.02, r
    print("  OK (* = hex supuesto calibrado, ver docstring)\n")


def puerta_contraste() -> list[str]:
    print("== 1. Contraste en el peor fondo (AA 4.5:1) ==")
    fallos_reglamentarios: list[str] = []
    for tema, t in TEMAS.items():
        cristal = hex_a_rgb(t["cristal"])
        fondos = {
            f"Cielo {t['cielo']}*": hex_a_rgb(t["cielo"]),
            "blanco": BLANCO,
            "negro": NEGRO,
        }
        opacidades = [t["opacidad_reglamentaria"], *OPACIDADES_CONTROL]
        print(f"Tema {tema} · cristal {t['cristal']}")
        for alfa in opacidades:
            reglamentaria = alfa == t["opacidad_reglamentaria"]
            etiqueta = "REGLAMENTARIA" if reglamentaria else "control"
            if tema == "Noche" and alfa == 0.86:
                etiqueta = "control (no es menor que 82%)"
            print(f"  opacidad {alfa:.0%} [{etiqueta}]")
            print(f"    {'texto':<22}" + "".join(f"{nombre:>16}" for nombre in fondos))
            n_pass = n_total = 0
            for nombre_texto, hex_texto in t["textos"].items():
                texto = hex_a_rgb(hex_texto)
                celdas = []
                for nombre_fondo, fondo in fondos.items():
                    r = contraste(texto, componer(cristal, alfa, fondo))
                    ok = r >= AA
                    n_pass += ok
                    n_total += 1
                    marca = "PASS" if ok else "FAIL"
                    if ok and r < 4.75:
                        marca = "WARN"  # pasa AA con margen ridículo
                    celdas.append(f"{r:>9.2f} {marca:<6}")
                    if reglamentaria and not ok:
                        fallos_reglamentarios.append(
                            f"{tema} {nombre_texto} {hex_texto} sobre {nombre_fondo}: {r:.2f}:1"
                        )
                print(f"    {nombre_texto + ' ' + hex_texto:<22}" + "".join(celdas))
            print(f"    -> {n_pass}/{n_total} PASS")
        print()
    return fallos_reglamentarios


def barrido(desde_hex: str, hasta_hex: str) -> dict:
    """Fracción de tiempo bajo 3:1 y 2:1, y separación mínima."""
    desde, hasta = hex_a_rgb(desde_hex), hex_a_rgb(hasta_hex)
    raised = {k: hex_a_rgb(v["raised"]) for k, v in TEMAS.items()}
    borde = {k: hex_a_rgb(v["borde_dense"]) for k, v in TEMAS.items()}
    bajo3 = bajo2 = 0
    minima, u_min, p_min = float("inf"), 0.0, 0.0
    for i in range(MUESTRAS):
        u = (i + 0.5) / MUESTRAS          # fracción de tiempo
        p = ease_in_out(u)                # progreso eased
        fondo = interpolar_oklch(desde, hasta, p)
        tema = "Día" if p < 0.5 else "Noche"  # intercambio atómico en p=0.5
        separacion = max(
            contraste(raised[tema], fondo),
            contraste(borde[tema], fondo),
        )
        bajo3 += separacion < 3.0
        bajo2 += separacion < 2.0
        if separacion < minima:
            minima, u_min, p_min = separacion, u, p
    return {
        "frac3": bajo3 / MUESTRAS,
        "frac2": bajo2 / MUESTRAS,
        "minima": minima,
        "u_min": u_min,
        "p_min": p_min,
    }


def transicion() -> None:
    print("== 2. Barrido transición Día/Noche (ease-in-out, OKLCH, swap p=0.5) ==")
    referencia_cris = {160: (77.1, 8.2), 240: (115.7, 12.4)}
    escenarios = [
        ("principal: fondo decorativo supuesto "
         f"{TEMAS['Día']['fondo_decorativo']}* -> {TEMAS['Noche']['fondo_decorativo']}*",
         TEMAS["Día"]["fondo_decorativo"], TEMAS["Noche"]["fondo_decorativo"], True),
        ("sensibilidad: si el fondo decorativo fuera el Cielo azulado supuesto "
         f"{TEMAS['Día']['cielo']}* -> {TEMAS['Noche']['cielo']}*",
         TEMAS["Día"]["cielo"], TEMAS["Noche"]["cielo"], False),
    ]
    for nombre, desde, hasta, es_principal in escenarios:
        r = barrido(desde, hasta)
        print(f"  {nombre}")
        print(f"    separación mínima {r['minima']:.2f}:1 en p={r['p_min']:.3f} "
              f"(u={r['u_min']:.3f} del tiempo; previo: 1.86:1 en t≈0.22)")
        for duracion in (160, 240):
            ms3, ms2 = duracion * r["frac3"], duracion * r["frac2"]
            veredicto = "PASS" if ms3 <= UMBRAL_MS_BAJO_3 and ms2 <= UMBRAL_MS_BAJO_2 else "FAIL"
            linea = (f"    {duracion} ms: {ms3:.1f} ms bajo 3:1 (umbral 80) · "
                     f"{ms2:.1f} ms bajo 2:1 (umbral 25) -> {veredicto}")
            if es_principal:
                ref3, ref2 = referencia_cris[duracion]
                linea += (f" | Cris: {ref3:.1f}/{ref2:.1f} ms "
                          f"(Δ {ms3 - ref3:+.1f}/{ms2 - ref2:+.1f})")
            print(linea)
    print()


def main() -> int:
    autocomprobaciones()
    fallos = puerta_contraste()
    transicion()
    print("== Veredicto puerta (solo opacidad reglamentaria) ==")
    if fallos:
        print(f"  FAIL: {len(fallos)} pares reglamentarios bajo AA 4.5:1:")
        for f in fallos:
            print(f"    - {f}")
        return 1
    print("  PASS: todos los pares reglamentarios cumplen AA en los tres fondos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
