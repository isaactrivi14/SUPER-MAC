# Evidencia local — Áurea KDE revisión 2 (sin GitHub, sin tocar el original)

Comando: `python3 verificar.py --mutaciones` → **65/65 PASS**, exit 0.
Mutaciones 4/4 detectadas con FAIL específico + exit 1 en cada copia rota
(selección Día 2,93:1; cristal panel 0,88→0,50; Cielo inexistente en
defaults; splash Noche con color ajeno).

Contrastes mínimos medidos sobre los archivos (WCAG, peor fondo para cristal):

| Tema | Selección | Peor texto esquema (140 pares) | Peor sobre cristal |
|---|---|---|---|
| Día | 6,04:1 (antes 2,93) | 5,03:1 | 4,60:1 (celeste, alfa 0,88) |
| Noche | 8,49:1 (antes 1,88) | 7,02:1 | 4,75:1 (violeta, alfa 0,82) |
| Esencial | 9,38:1 | 6,44:1 | 7,33:1 (opaco) |

Generación: `generar.py` produce 45 archivos derivados desde
`tokens/aurea-v1.json`; `--check` sin deriva. Instalación sandbox:
DESTDIR+PREFIX=/usr → 45 archivos en `staging/usr/share` (con SDDM);
`--user` sin SDDM; PREFIX relativo rechazado.

No probado: Plasma real, ISO/Hyper-V, Celeron, greeter SDDM, render
FrameSvg/blur KWin. Paleta Esencial y selección nueva = cambio de canon
pendiente de Isaac.
