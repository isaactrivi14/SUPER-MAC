#!/usr/bin/env python3
"""Puerta de contraste Áurea en el peor fondo, sobre archivos reales.

Lee tokens/aurea-v1.json Y los esquemas generados color-schemes/*.colors
(no hex supuestos): para Día, Noche y Esencial compone el cristal
(88 % / 82 % / 100 %) sobre Cielo del tema, blanco extremo y negro
extremo, y exige WCAG 2.2 AA (4,5:1) para texto, texto inactivo,
acentos y selección (fondo de selección leído del esquema generado).
Controles: a 50 % de opacidad Día/Noche deben fallar; si no fallan,
la puerta no detecta y sale con error. Solo biblioteca estándar.
"""
from __future__ import annotations

import configparser
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AA = 4.5


def hex_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(float(int(h[i:i + 2], 16)) for i in (0, 2, 4))  # type: ignore[return-value]


def _lin(c255: float) -> float:
    c = c255 / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def contraste(a, b) -> float:
    def lum(rgb):
        r, g, bl = (_lin(c) for c in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def componer(base, alfa, fondo):
    return tuple(alfa * c + (1.0 - alfa) * f for c, f in zip(base, fondo))


def rgb_csv(s: str):
    return tuple(float(x) for x in s.split(","))


def main() -> int:
    tokens = json.loads((ROOT / "tokens" / "aurea-v1.json").read_text(encoding="utf-8"))
    fallos: list[str] = []
    total = pasados = 0
    for clave, tema in tokens["themes"].items():
        esquema = configparser.ConfigParser(interpolation=None)
        esquema.optionxform = str
        ruta = ROOT / "color-schemes" / f"{tema['schemeId']}.colors"
        if not esquema.read(ruta, encoding="utf-8"):
            fallos.append(f"{clave}: no se pudo leer {ruta.name}")
            continue
        # Selección desde el archivo generado, no desde tokens.
        sel_bg = rgb_csv(esquema["Colors:Selection"]["BackgroundNormal"])
        sel_fg = rgb_csv(esquema["Colors:Selection"]["ForegroundNormal"])
        cristal = hex_rgb(tema["glass"]["base"])
        alfa = float(tema["glass"]["opacity"])
        fondos = {
            "cielo": hex_rgb(tema["cielo"][0]),
            "blanco": (255.0, 255.0, 255.0),
            "negro": (0.0, 0.0, 0.0),
        }
        textos = {"texto": tema["text"], "inactivo": tema["textInactive"],
                  **tema["accents"]}
        peor = 99.0
        for nombre, hx in textos.items():
            for fondo_nombre, fondo in fondos.items():
                r = contraste(hex_rgb(hx), componer(cristal, alfa, fondo))
                peor = min(peor, r)
                total += 1
                if r >= AA:
                    pasados += 1
                else:
                    fallos.append(f"{clave} {nombre} {hx} sobre {fondo_nombre}: {r:.2f}:1")
        r_sel = contraste(sel_fg, sel_bg)
        total += 1
        if r_sel >= AA:
            pasados += 1
        else:
            fallos.append(f"{clave} selección (esquema generado): {r_sel:.2f}:1")
        print(f"{clave}: cristal {alfa:.0%} peor texto {peor:.2f}:1 "
              f"selección {r_sel:.2f}:1")
        # Control negativo: 50 % debe romper AA en Día/Noche.
        if alfa < 1.0:
            rompe = any(
                contraste(hex_rgb(hx), componer(cristal, 0.50, fondo)) < AA
                for hx in textos.values() for fondo in fondos.values()
            )
            print(f"{clave}: control 50% {'falla como debe' if rompe else 'NO FALLA'}")
            if not rompe:
                fallos.append(f"{clave}: control 50% no detecta fallo")
    print(f"puerta_contraste: {pasados}/{total} AA")
    for f in fallos:
        print("FAIL", f)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
