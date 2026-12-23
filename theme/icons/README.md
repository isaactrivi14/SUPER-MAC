# Iconos de LUCIUS

Los [renders 3D de Áurea](../../design/aurea/v1/README.md) en los tamaños del tema de iconos: 24 dibujos, de 16 a 256 px, y el logotipo también a 512, para la última página del asistente de primer arranque. `manifest.json` guarda la huella de cada render y de cada tamaño, para que los tests avisen si un render cambia y sus tamaños no.

El tema completo, con los iconos de línea y todos los nombres que pide KDE, se escribe al construir la imagen con [`tools/aurea_icons.py`](../../tools/aurea_icons.py). Cómo se reparten está en [El tema Áurea en KDE](../../docs/diseno/TEMA.md#iconos).

```sh
python3 tools/aurea_icons.py --out DIR    # escribe el tema; solo la biblioteca estándar
python3 tools/aurea_icons.py --tiles      # vuelve a dibujar esta carpeta; necesita Pillow
python3 tools/aurea_icons.py --check      # código de salida 1 si está desfasada
```

Licencia: CC BY-SA 4.0 ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
