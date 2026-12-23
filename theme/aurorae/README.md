# Decoración de ventanas de LUCIUS (Aurorae)

La entrega E7 de la [Fase 1](../../docs/fases/FASE-1-ALBA.md): la barra de título con las tres luces, como cuatro temas de Aurorae, el motor de decoraciones SVG de KWin. Los genera [`tools/aurea_aurorae.py`](../../tools/aurea_aurorae.py) a partir de los [tokens de Áurea](../../design/aurea/README.md): LUCIUS Día, LUCIUS Noche y sus perfiles Luz pura.

![LUCIUS Día: ventana activa, sin foco, con el puntero sobre las luces y maximizada](preview/dia.webp)

![LUCIUS Noche: los mismos cuatro estados](preview/noche.webp)

Más capturas en [`preview/`](preview/): [Luz pura](preview/luz-pura.webp), [el perfil Windows](preview/perfil-windows.webp) y [las luces en cada estado](preview/luces.webp).

## Archivos

| Ruta | Qué es |
|---|---|
| `lucius-dia/`, `lucius-noche/`, `lucius-dia-luz-pura/` y `lucius-noche-luz-pura/` | Un tema cada una. `decoration.svg`: el marco en nueve piezas, para la ventana activa y la inactiva, y las barras de la ventana maximizada. `close.svg`, `minimize.svg`, `maximize.svg` y `restore.svg`: las luces, en los ocho estados de Aurorae. `lucius-<tema>rc`: las medidas y los colores del título. `metadata.desktop`: el nombre que muestra Plasma |
| [`preview.html`](preview.html) | Vista previa: monta las piezas como lo hace KWin alrededor de una ventana de prueba, en cada tema y estado |
| [`preview/`](preview/) | Las capturas de la vista previa, en WebP |

Todo, salvo este README y las capturas, es generado: no se edita a mano. Si cambian los tokens, se regenera y se sube en el mismo commit.

```sh
python3 tools/aurea_aurorae.py            # escribe los temas y la vista previa
python3 tools/aurea_aurorae.py --check    # código de salida 1 si algún archivo está desfasado
python3 -m unittest discover -s tools -v  # incluye tools/test_aurea_aurorae.py
```

Los tests, que la CI pasa en «Tests de las herramientas», fallan si los archivos subidos no coinciden con una generación nueva. Comprueban también los identificadores de cada SVG, cómo encajan las piezas, las claves del rc, que el margen de la sombra baste y el contraste de las luces y del título en cada estado.

## Medidas

| Elemento | Valor |
|---|---|
| Barra de título | 36 px de alto, de cristal: `color.surface.glass`, con un brillo muy suave arriba. No lleva línea debajo, para que siga en la barra de herramientas. En Luz pura es opaca y sí la lleva: 1 px de `color.border.subtle`. Es múltiplo de 4, y no 38 px, para que el borde de la barra caiga en píxeles enteros también al 125, 150 y 175 %, como los cortes entre las piezas del marco |
| Esquinas | 20 px arriba (`radius.window`); rectas abajo (ver [Limitaciones](#limitaciones)) |
| Luces | 13 px, a 8 px entre sí y la primera a 20 px del borde. Quedan centradas en la barra, con 11 px arriba y abajo. Cada luz responde en una zona de 21 × 36 px |
| Contorno | 1 px de `color.border.subtle` alrededor de la ventana; abajo ocupa el píxel de borde que deja `NoSides` |
| Brillo | 1 px de `color.border.glass-highlight` en el borde superior, que se apaga a lo largo de las esquinas |
| Sombra | Las capas de `shadow.window.active` y `shadow.window.inactive`, cada una como un desenfoque gaussiano (σ = desenfoque / 2) hecho con degradados. El margen, de 72 px a los lados, 56 arriba y 88 abajo, deja que se apague del todo |
| Desenfoque | KWin desenfoca lo que hay detrás de la barra dentro de las piezas `mask-` de `decoration.svg`, que tienen la forma de la ventana. Debajo del cristal no hay sombra ni contorno, porque se verían |
| Título | Centrado en la ventana: el hueco `_` de la derecha (`ExplicitButtonSpacer=63`) mide lo mismo que las tres luces. `color.text.primary` con foco y `color.text.on-glass` sin él; en Luz pura, `color.text.secondary` |

La sombra se comparó en Chromium con una `box-shadow` de CSS con los mismos tokens, sobre un fondo gris: la diferencia máxima es de 6 niveles sobre 255, y la media, de 0,3, al 100 y al 125 %.

## Estados

| Estado | Luces | Barra |
|---|---|---|
| Activa | En color (`color.window-control.*`), con relieve: un degradado radial más claro arriba, un brillo y una sombra de contacto (`shadow.control`) | Degradado suave y brillo superior |
| Puntero sobre las luces | Aparecen los símbolos en las tres a la vez (`ButtonGroupHover`): una cruz, un guion, dos esquinas que se separan para maximizar y una ventana pequeña para restaurar | Igual |
| Pulsada | Más oscura, y el símbolo también, para no bajar de 3:1 | Igual |
| Sin foco | Grises (`color.window-control.inactive.*`) y planas; con el puntero encima vuelven sus colores y símbolos | Plana, sin brillo |
| Desactivada | Gris al 40 % (`opacity.disabled`) | Igual |
| Maximizada | Las mismas, con `restore.svg` en lugar de `maximize.svg` | Plana, sin sombra ni esquinas |

En **Luz pura**, los anillos miden 1,5 px (crecen como `border-width.focus`, de 2 a 3 px), el contorno y la línea salen opacos de sus tokens y todo es plano: la barra, sin degradado ni brillo, y las luces, sin relieve ni sombra, para que cada color sea el que comprueba [`contrast.json`](../../design/aurea/contrast.json). Además, los símbolos se ven siempre, porque el color no debe ser la única pista (WCAG 1.4.1), y con el puntero encima la luz se aclara.

## Instalación en la imagen

1. Las cuatro carpetas `lucius-*` se copian en `/usr/share/aurorae/themes/`. Aurorae busca los temas en `aurorae/themes/` de las carpetas de datos y se salta las que no tienen `metadata.desktop`.
2. El tema se elige en `kwinrc`, por ejemplo en `/etc/xdg/kwinrc` para todos los usuarios:

```ini
[org.kde.kdecoration2]
library=org.kde.kwin.aurorae.v2
theme=__aurorae__svg__lucius-dia
BorderSizeAuto=false
BorderSize=NoSides
ButtonsOnLeft=XIA
ButtonsOnRight=_
```

Las claves están comprobadas en el código de KWin 6.7.5 y de Aurorae 6.7.5:

| Clave | Por qué |
|---|---|
| `library=org.kde.kwin.aurorae.v2` | El motor SVG actual de Aurorae. Con `org.kde.kwin.aurorae` y un tema `__aurorae__svg__…`, KWin reescribe esta clave al arrancar |
| `theme=__aurorae__svg__lucius-dia` | Aurorae nombra así cada tema SVG: el prefijo y el nombre de la carpeta |
| `BorderSizeAuto=false` | Vale `true` por defecto, y entonces KWin usa el borde que recomienda la decoración. Aurorae no recomienda ninguno, así que quedaría en `Normal` |
| `BorderSize=NoSides` | Sin bordes laterales y con 1 px abajo, donde va el contorno. Para redimensionar, Aurorae añade a los lados y arriba una franja invisible; abajo queda ese píxel. Los demás tamaños también funcionan: el borde se pinta del color de la ventana |
| `ButtonsOnLeft=XIA` | Cerrar, minimizar y maximizar, en ese orden |
| `ButtonsOnRight=_` | Un hueco del ancho de las luces, que centra el título |

Las letras de los botones son: `M` menú de la ventana, `N` menú de la aplicación, `S` en todos los escritorios, `H` ayuda, `I` minimizar, `A` maximizar, `X` cerrar, `F` siempre encima, `B` siempre debajo, `E` excluir de las capturas y `_` hueco.

- **Perfil Windows:** `ButtonsOnLeft=_` y `ButtonsOnRight=IAX`. Las luces pasan a la derecha, con cerrar al final, y el título sigue centrado.
- **Fuente del título:** KWin no la toma del tema, sino de la fuente de títulos del sistema (`QFontDatabase::systemFont(TitleFont)`). Para seguir `typography.window-title`, la fuente de los títulos de ventana de Plasma tiene que ser Inter Bold de 15 px, que son 11,25 pt a 96 ppp.

## Limitaciones

- **Esquinas inferiores rectas.** Aurorae no recorta la ventana: la aplicación pinta hasta el borde, y redondear abajo pediría un borde de al menos 6 px (0,293 × 20 px) del color de la ventana. KWin 6.7.5 sí recorta las esquinas de la ventana entera cuando la decoración le da un radio (`KDecoration3::Decoration::borderRadius`), pero Aurorae no lo usa.
- **Maximizada.** Aurorae estira el centro de `decoration-maximized` por toda la barra, así que solo puede ser plana.
- **Sin tarjeta gráfica no hay desenfoque.** KWin lo apaga, y la barra queda translúcida sobre lo que haya detrás; el título se sigue leyendo a 4,5:1 o más. Plasma sí tiene piezas opacas para ese caso; Aurorae, no.
- **Sombra.** Aurorae la recorta del marco, la rasteriza a escala 1 y solo la vuelve a generar al cambiar el foco o al maximizar. Después de redimensionar, KWin estira la anterior hasta el siguiente cambio de foco, y las esquinas de la sombra se deforman un poco. En pantallas HiDPI, el contorno de los lados y de arriba, que forma parte de la sombra, se ve algo más suave.
- **Escalas fraccionarias.** Todas las piezas miden múltiplos de 4 px, pero las líneas de 1 px pueden verse suaves al 125, 150 o 175 %.
- **Ventanas muy pequeñas.** Por debajo de 88 × 80 px, las piezas de las esquinas se solapan.
- **Otros botones.** Solo hay SVG para cerrar, minimizar y maximizar o restaurar. Los demás no aparecen aunque se pongan en `ButtonsOnLeft`, salvo el menú, que muestra el icono de la ventana.
- **Animación.** Aurorae v2 lee `Animation` (los 120 ms de `transition.hover`) pero no anima: los cambios son instantáneos.
- **ppp forzados.** Si se fuerzan los ppp de las fuentes, Aurorae multiplica las medidas del rc por ppp / 96, pero no los SVG, y el marco deja de cuadrar. Para agrandar la interfaz se usa la escala de la pantalla.

Falta probarlo en la VM de la CI, con capturas, y medir allí su rendimiento. Si los 20 px dan problemas, bajan a 12 px desde los tokens hasta Éter, como dice el [README de Áurea](../../design/aurea/README.md).

## Plan B: decoración nativa

Si Aurorae no rinde o estas limitaciones pesan, se adelanta la decoración nativa prevista para la Fase 2: un plugin de KDecoration3 en C++. Con él, KWin 6.7.5 recorta las cuatro esquinas de la ventana con el radio que le da la decoración, puede dibujar el contorno (`borderOutline`) a la escala de la pantalla, y la decoración puede poner la línea bajo la barra también al maximizar y animar las luces. Los tokens y las medidas de este generador valen igual.

## Vista previa

[`preview.html`](preview.html) se abre en cualquier navegador. Mide las piezas por su caja, como KSvg, las estira como FrameSvg y avisa en rojo si algo no cuadra. Las capturas son del 22-12-2026, con Chromium a escala 2.
