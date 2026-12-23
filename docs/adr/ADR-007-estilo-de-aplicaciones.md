# ADR-007 · Estilo de las aplicaciones

- **Estado:** Propuesto
- **Fecha:** 22-12-2026
- **Decide:** el responsable del producto

## Contexto

Los botones, campos, listas e interruptores de las aplicaciones los dibuja el «estilo» de KDE, no el tema de Plasma ni los colores. Para que el escritorio real se parezca a las maquetas hay que cambiar ese estilo, y tiene que valer para las dos familias de aplicaciones de KDE: las de Qt Quick y Kirigami (Ajustes, Edén) y las de QtWidgets (Dolphin, Konsole, KWrite).

Plasma 6.8 ya trae **Union**, su motor de estilos nuevo, que lee hojas de estilo CSS y sirve para las dos familias.

## Opciones

1. **Union con una hoja propia**, generada a partir de los tokens.
2. **Breeze**, el estilo de siempre, solo con los colores de Áurea.
3. **Kvantum**, un estilo de terceros que se dibuja con SVG.
4. **Un estilo propio en C++.**

## Comparación

Cada criterio, de 1 a 5; el total es la suma ponderada.

| Criterio | Peso | Union | Breeze | Kvantum | Propio en C++ |
|---|---:|---:|---:|---:|---:|
| Parecido con las maquetas | 35 % | 4 | 2 | 4 | 5 |
| Mismo aspecto en Qt Quick y QtWidgets | 25 % | 5 | 4 | 1 | 2 |
| Estabilidad | 20 % | 3 | 5 | 4 | 2 |
| Trabajo y mantenimiento | 20 % | 4 | 5 | 3 | 1 |
| **Total** | | **4,1** | **3,7** | **3,1** | **2,9** |

- Union no necesita paquetes nuevos y se genera como el resto del tema. KDE avisa de que está en desarrollo, y por eso baja en estabilidad.
- Breeze es lo más seguro, pero sus botones no son los del diseño: no se le pueden cambiar las formas.
- Kvantum es una dependencia nueva y no llega a las aplicaciones de Qt Quick.
- Un estilo en C++ lo permite todo, a cambio de mantener dos implementaciones, una por familia.

## Decisión propuesta

**Union con la hoja de Áurea**, y Breeze como plan B. Se elige en `/etc/xdg/kdeglobals` con `widgetStyle=Union` y `unionStyle=aurea`; volver a Breeze es cambiar una línea, y los colores y los iconos se mantienen.

Antes de darla por buena hay que verla en la máquina virtual de la CI, con Dolphin, Ajustes, Konsole y KWrite.

**El cristal** (23-12-2026). Union no puede pedir a KWin que desenfoque lo que hay detrás de un menú o de una barra. Lo hace un complemento propio de unas mil líneas de C++, [`shell/cristal/`](../../shell/cristal/README.md), que se pone delante de Union, dibuja solo el fondo de cristal y le deja todo lo demás. Es mucho menos que la opción 4, que tendría que dibujar cada control. Si Union falla, el complemento usa Breeze.

## Consecuencias

- **A favor:** un solo archivo, sacado de los tokens, cambia todas las aplicaciones de KDE a la vez.
- **En contra:** Union no tiene degradados ni sombras interiores, y no distingue los botones de los extremos de un grupo; algunos detalles de las maquetas se simplifican. Cada versión de Plasma puede cambiar los nombres de sus elementos, y hay que repasar las capturas.

## Cuándo revisarla

Si las capturas de la VM muestran fallos que la hoja no puede arreglar, si KDE abandona Union o si Plasma cambia de estilo por defecto.
