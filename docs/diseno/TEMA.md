# El tema Áurea en KDE

> Cómo llega el diseño al escritorio real: qué archivos hay, quién los genera y cómo se prueban. Última revisión: 22-12-2026.

Los [tokens de Áurea](../../design/aurea/README.md) son la única fuente de verdad. Cuatro generadores los convierten en los archivos que lee KDE, y nada de lo generado se edita a mano.

| Qué se ve | Archivos | Generador |
|---|---|---|
| Colores, paneles, menús y avisos de Plasma, el tema global y los botones de las aplicaciones | [`theme/plasma/`](../../theme/plasma/README.md) | [`tools/aurea_build.py`](../../tools/aurea_build.py) |
| Iconos | [`theme/icons/`](../../theme/icons/README.md) | [`tools/aurea_icons.py`](../../tools/aurea_icons.py) y [`tools/aurea_glyphs.py`](../../tools/aurea_glyphs.py) |
| Barra de título y las tres luces | [`theme/aurorae/`](../../theme/aurorae/README.md) | [`tools/aurea_aurorae.py`](../../tools/aurea_aurorae.py) |
| Símbolo de LUCIUS | [`design/marca/`](../../design/marca/README.md) | [`tools/lucius_logo.py`](../../tools/lucius_logo.py) |
| Barra de herramientas del gestor de archivos | [`theme/apps/`](../../theme/apps/README.md) | Escrita a mano a partir de la de Dolphin |
| Fondos | [`design/aurea/v1/cielos/`](../../design/aurea/v1/README.md) | [`tools/aurea3d.py`](../../tools/aurea3d.py) |

```sh
python3 tools/aurea_build.py && python3 tools/aurea_aurorae.py   # si cambian los tokens
python3 tools/aurea_icons.py --tiles                             # si cambian los renders (necesita Pillow)
python3 -m unittest discover -s tools                            # falla si algo subido está desfasado
```

## Colores

| Grupo de KDE | Token | Dónde se ve |
|---|---|---|
| `Window` | `background.base` | Fondo de las ventanas y las barras laterales |
| `View` | `background.raised`; la fila alterna, con `control.well` | Listas, documentos y campos de texto |
| `Header` | La barra de título de la decoración | Barras de herramientas |
| `Button` | `control.surface-top` y `control.surface-bottom`, mezclados | Botones |
| `Selection` | `accent.fill` con `text.on-accent` | Fila elegida y texto marcado |
| `Tooltip` y `Complementary` | `background.raised` y los de Noche | Ayudas, y lo que va sobre el fondo de pantalla |

El texto secundario de una fila elegida va al 90 % de opacidad: al 82 % se quedaba en 4,05:1 de noche, y lo detectó un test.

## Botones y controles

Los dibuja **Union**, el motor de estilos nuevo de KDE, con una hoja de estilos: [`theme/plasma/union/aurea/`](../../theme/plasma/union/aurea/). Es la misma para las aplicaciones de Qt Quick, Kirigami y QtWidgets, y por qué se eligió está en [ADR-007](../adr/ADR-007-estilo-de-aplicaciones.md). Sigue las medidas del [kit de interfaz](../../design/aurea/kit/index.html): botones de 28 px con esquinas de 8, interruptores de 38 × 22 y filas de 30 px, o de 28 en las barras laterales.

Union no tiene degradados ni sombras interiores, y una regla no distingue el primer botón de un grupo del último. Por eso, en las barras de herramientas cada botón es su propia cápsula, cuando en las maquetas van agrupados.

## Paneles

- **Cénit** es un panel de Plasma de 30 px con el menú global. **Nimbo** es otro de 80 px, flotante y centrado, con los iconos cada 66 px. Los crea el tema global en la primera sesión.
- El cristal son las nueve piezas de cada SVG: tinte, borde, brillo, reflejo y sombra. Plasma usa las de `translucent/` cuando KWin desenfoca lo que hay detrás, y las de `solid/` cuando una ventana toca el panel.
- Los márgenes van por cada borde de la pantalla. Sin ellos, Plasma toma el tamaño de la esquina y dibuja la papelera a 22 px.

## Iconos

Un solo tema, `aurea`, para Día y Noche: KDE tiñe los de línea con los colores del momento.

| Familia | Cómo es | Ejemplos |
|---|---|---|
| Aplicaciones y tipos de archivo | Los renders 3D, de 16 a 256 px | Arca, Terminal, vídeo, comprimido |
| Lugares y discos | De línea y en el color de acento hasta 31 px; en 3D desde 32 | Documentos, Papelera, disco externo |
| Acciones, estados y bandeja | De línea, en el color del texto | Buscar, copiar, Wi-Fi, volumen |
| Módulos de los Ajustes | Baldosa de color con el símbolo en blanco | Pantalla, Bluetooth, Energía |

Son 1051 dibujos y 2314 nombres más que apuntan a ellos. Lo que falte sale de Breeze.

## Banco de pruebas

Las capturas se hacen con KWin y Plasma 6.7.5 dentro de una pantalla virtual, con Union 6.8.4 compilado de su código. La imagen de LUCIUS lleva Plasma 6.8.4, así que la prueba que vale es la de la máquina virtual de la CI.

## Limitaciones

- KDE avisa de que Union está en desarrollo. Si algo falla, basta con poner `widgetStyle=Breeze` en `/etc/xdg/kdeglobals`: los colores y los iconos se mantienen.
- Las esquinas de abajo de las ventanas son rectas: Aurorae no puede recortarlas. Hace falta una decoración propia en C++.
- La barra lateral de cristal de las maquetas, con las tres luces dentro, necesita un gestor de archivos propio. Está previsto para una fase posterior.
