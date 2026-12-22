# Applets de los paneles

Dos piezas pequeñas de QML que KDE no trae y que las [maquetas](../../design/aurea/maquetas/) piden. Se instalan en `/usr/share/plasma/plasmoids/`, y la primera sesión las coloca sola ([`tools/aurea_build.py`](../../tools/aurea_build.py)).

| Applet | Dónde está | Qué hace |
|---|---|---|
| `org.lucius.appname` | Cénit, entre el logotipo y los menús | El nombre de la aplicación en uso, en negrita y con los mismos márgenes que sus menús. Sin ninguna ventana en uso dice «Escritorio», con la palabra que ya tiene KDE en cada idioma |
| `org.lucius.separator` | Nimbo, antes de la papelera | Una línea de 1 px que separa las aplicaciones de la papelera |

No tienen ajustes y toman los colores del tema, así que cambian solos entre Día y Noche.

Licencia: GPL-3.0-or-later. Este README, CC BY-SA 4.0 ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
