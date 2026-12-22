# Ajustes de las aplicaciones

Lo que LUCIUS cambia en aplicaciones de KDE sin tocar su código. Se instala en `/usr/share/`, con las mismas carpetas.

| Archivo | Qué cambia |
|---|---|
| `kxmlgui5/dolphin/dolphinui.rc` | La barra de herramientas de Dolphin: atrás, adelante, la ruta, las tres vistas, buscar y el menú. Los menús son los de Dolphin 26.08. |

KDE lee este archivo en lugar del que Dolphin lleva dentro mientras su `version` no sea menor. Si una versión nueva de Dolphin la sube, vuelve a verse la barra original: hay que traer sus menús y poner el mismo número.

Licencia: la de Dolphin, GPL-2.0-or-later. Este README, CC BY-SA 4.0 ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
