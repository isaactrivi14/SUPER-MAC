# Tema de Plasma de LUCIUS

Todo lo de esta carpeta lo genera [`tools/aurea_build.py`](../../tools/aurea_build.py) a partir de los [tokens de Áurea](../../design/aurea/README.md); no se edita a mano. Qué es cada color y cómo se prueba está en [El tema Áurea en KDE](../../docs/diseno/TEMA.md).

| Carpeta | Qué es | Dónde se instala |
|---|---|---|
| `color-schemes/` | Los esquemas Áurea Día y Áurea Noche | `/usr/share/color-schemes/` |
| `desktoptheme/` | El cristal de los paneles, menús, avisos y ayudas | `/usr/share/plasma/desktoptheme/` |
| `look-and-feel/` | Los dos temas globales, con los paneles de la primera sesión | `/usr/share/plasma/look-and-feel/` |
| `union/` | El estilo de los botones, campos y listas de las aplicaciones | `/usr/share/union/styles/` |
| `konsole/` | La terminal: cristal oscuro, con sus dieciséis colores | `/usr/share/konsole/` |
| `wallpapers/` | La ficha del fondo «Alba y Noche», que cambia con el tema; la imagen le añade los dos [cielos](../../design/aurea/v1/README.md) | `/usr/share/wallpapers/` |

```sh
python3 tools/aurea_build.py            # escribe los archivos
python3 tools/aurea_build.py --check    # código de salida 1 si algo está desfasado
```

Licencia: GPL-3.0-or-later; los dibujos SVG, CC BY-SA 4.0 ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
