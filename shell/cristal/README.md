# El cristal de las aplicaciones

> Un estilo de Qt pequeño que pone de cristal los menús, las ayudas y las barras de las aplicaciones de KDE. Los botones, las listas y todo lo demás los sigue dibujando [Union con la hoja de Áurea](../../docs/adr/ADR-007-estilo-de-aplicaciones.md). Lo pidió el responsable el 23-12-2026.

## Qué es de cristal

| Qué | Dónde | Por qué ahí |
|---|---|---|
| Menús, listas desplegables y ayudas | Todas las aplicaciones de QtWidgets del sistema, el escritorio y los menús de las ventanas | Son del mismo cristal que los paneles de Plasma |
| Barra de herramientas y barra lateral | El gestor de archivos y el editor de texto | Hacen una sola pieza con la barra de título |

Sigue opaco lo que se lee o se edita: los archivos, los documentos, los diálogos y las páginas de ajustes. También las ventanas de las demás aplicaciones, porque cada una se comprueba antes de añadirla a la lista de `src/windowglass.cpp`. Las aplicaciones de Flatpak traen su propio estilo.

Sin tarjeta gráfica KWin no desenfoca, y entonces todo queda opaco, como antes: un cristal sin desenfoque no se lee.

## Cómo encaja

Qt carga el estilo que se llama «Union», y ese nombre no se puede cambiar: KDE lo busca para que las aplicaciones de Qt Quick usen el mismo. Por eso este complemento ocupa su lugar en la imagen, y el de KDE pasa a `/usr/lib64/lucius/` ([`65-cristal.sh`](../../image/build/65-cristal.sh)). Al arrancar lo carga y le pasa todo lo que no es cristal. Si no lo encuentra, usa Breeze.

| Pieza | Qué hace | Archivos |
|---|---|---|
| Complemento | Responde al nombre «Union» y carga el estilo de KDE | `src/plugin.*`, `src/cristal.json` |
| Estilo | Dibuja el fondo de menús, ayudas y barras; lo demás se lo deja al de KDE | `src/cristalstyle.*` |
| Menús | Pide a KWin el desenfoque con las esquinas redondas y la sombra | `src/popupglass.*`, `src/shadow.*` |
| Ventanas | Qué partes de la ventana son de cristal, y qué programas | `src/windowglass.*` |
| Material | Tinte, borde, brillo y sombra de Día y de Noche, sacados de los tokens | `src/glass.*`, `src/material.h`, que genera [`tools/aurea_cristal.py`](../../tools/aurea_cristal.py) |
| `cristal-check` | Dice qué estilo usa de verdad una aplicación. La imagen no se construye si no responde «CristalStyle over UnionStyle» | `src/check.cpp` |

## Probarlo

```bash
python3 tools/aurea_cristal.py --check     # material.h coincide con los tokens
cmake -S shell/cristal -B build/cristal -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/cristal
ctest --test-dir build/cristal --output-on-failure
```

Necesita Qt 6.8 y KWindowSystem 6. Las pruebas corren dos veces: con el desenfoque y sin él. La variable `LUCIUS_CRISTAL` lo elige a mano: `force` pone el cristal aunque KWin diga que no puede, y `0` lo quita.

En la máquina virtual de la CI se mira que se ve algo detrás de un menú y de la barra lateral, y que está desenfocado, de día y de noche ([`desktop-tour.sh`](../../tests/vm/desktop-tour.sh)).

## Limitaciones

- Las aplicaciones de Qt Quick, como Ajustes, solo tienen de cristal la barra de título: su fondo lo dibuja cada página.
- La barra de estado de los dos programas forma parte de lo que enseñan, y sigue opaca.
- Depende de Union, que KDE todavía desarrolla. Para volver a Breeze basta con `widgetStyle=Breeze` en `/etc/xdg/kdeglobals`: se pierde el cristal de esta carpeta, y el de los paneles y las barras de título se mantiene.
