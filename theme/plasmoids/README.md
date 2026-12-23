# Applets de los paneles

Tres piezas pequeñas de QML que las [maquetas](../../design/aurea/maquetas/) piden y KDE no da. Se instalan en `/usr/share/plasma/plasmoids/`, y la primera sesión las coloca sola ([`tools/aurea_build.py`](../../tools/aurea_build.py)).

| Applet | Dónde está | Qué hace |
|---|---|---|
| `org.lucius.appname` | Cénit, entre el logotipo y los menús | El nombre de la aplicación en uso, en negrita y con los mismos márgenes que sus menús. Sin ninguna ventana en uso dice «Escritorio», con la palabra que ya tiene KDE en cada idioma |
| `org.lucius.clock` | Cénit, en la esquina de la derecha | La fecha y la hora, con la letra de los menús, y el calendario de KDE al pulsarlas. El reloj de KDE calcula su tamaño con los milímetros del monitor: en un portátil sale la mitad más grande que los menús, y en una pantalla grande, diminuto |
| `org.lucius.separator` | Nimbo, antes de la papelera | Una línea de 1 px que separa las aplicaciones de la papelera |

No tienen ajustes y toman los colores del tema, así que cambian solos entre Día y Noche. La fecha va en el orden de cada idioma, y la hora, como la escribe cada región.

El reloj de KDE hace más cosas: otras zonas horarias, los eventos del calendario y copiar la fecha. Quien las necesite lo tiene a mano: botón derecho sobre el reloj, «Mostrar alternativas…», «Reloj digital».

Licencia: GPL-3.0-or-later. Este README, CC BY-SA 4.0 ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
