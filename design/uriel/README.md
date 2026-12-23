# Uriel, de cerca

El prototipo de la experiencia de Uriel: cómo se ve y cómo se comporta cuando contesta, mira la pantalla, señala, actúa y pide permiso. Responde a la entrega [#2](https://github.com/isaactrivi14/super-mac/issues/2) y sirve de plano para las fases A3 (Custodio) y A5 (panel) del [plan del asistente](../../docs/asistente/PLAN.md#5-plan-de-fases).

**Es un diseño, no el programa.** Se abre en un navegador, sin internet, y todo lo que sale en su pantalla es inventado: los archivos, las horas y las respuestas. En LUCIUS, hoy, existe la [barra](../../shell/uriel/README.md), que todavía no contesta.

![Los once momentos, de día](capturas/momentos-dia.webp)

## Cómo se prueba

Abre [`index.html`](index.html) y elige una petición en la barra, escribe la tuya o salta a un momento de la lista. Arriba se cambia entre Día y Noche, Cristal y Sólido, y con movimiento o sin él.

La dirección puede abrir un momento concreto: `index.html#actua,noche,solido`. Detrás del nombre se admiten `dia` o `noche`, `solido`, `calma` (movimiento reducido) y `foto` (se queda quieto, para las capturas).

Para probarlo en el móvil o enviárselo a alguien, `python3 tools/aurea_uriel.py --single uriel.html` deja todo en un solo archivo.

## La idea

**De arriba habla el sistema. De abajo, Uriel.**

- **Abajo está Uriel**, una aplicación más: su barra, sus respuestas y sus dibujos sobre la pantalla. Cristal oscuro con el aura azul.
- **Arriba está Custodio**, que vive en KWin ([ADR-005](../../docs/adr/ADR-005-custodio.md)): la luz que avisa de que Uriel mira o actúa, el Stop y las preguntas. Cristal oscuro con una línea de oro, igual de día que de noche.

Así, para saber si puedes fiarte de una pregunta, basta con mirar de dónde viene. Uriel nunca ocupa el sitio de Custodio, y Custodio nunca usa el azul de la barra más que para decir «está mirando».

## Los momentos

| Momento | Quién lo dibuja | Cuándo entra | Cómo se sale | La barra de verdad (`SetState`) |
|---|---|---|---|---|
| **La barra** (`barra`) | Uriel | Super + U | Esc, la cruz o Super + U | `idle` |
| **Contesta** (`respuesta`) | Uriel | Una pregunta que no necesita la pantalla | Esc | `thinking` mientras llega; luego, `idle` |
| **Mira la pantalla** (`mira`) | Custodio | La pregunta habla de la pantalla y Uriel la lee | «Dejar de mirar», o Esc dos veces. Se apaga sola al acabar | `thinking`; luego, `idle` |
| **Señala** (`senala`) | Uriel | La respuesta es un sitio de la pantalla | Esc, o al moverse la ventana | `idle` |
| **Avisa antes** (`revision`) | Custodio | Nivel Revisión: un cambio que se puede deshacer | «Cancelar», o Esc dos veces. A los 5 s, actúa | `hidden` |
| **Actúa** (`actua`) | Custodio | Uriel mueve el puntero o escribe | Tu ratón o tu teclado lo pausan. «Detener» o Esc dos veces lo terminan | `hidden` |
| **Te deja el control** (`pausa`) | Custodio | Cualquier input físico mientras actúa | «Seguir» o «Terminar» | `hidden` |
| **Lo que ha hecho** (`hecho`) | Uriel | Ha terminado, o lo has parado | Esc. Ofrece «Deshacer» y el registro | `idle` |
| **Pide permiso** (`confirma`) | Custodio | Nivel Confirmación: lo que no tiene vuelta atrás | «Cancelar», que ya está elegido, o Esc | `hidden` |
| **Sale de tu equipo** (`nube`) | Custodio | Has encendido la nube gratuita (A6) y esta pregunta iría a ella | «Contestar aquí», que ya está elegido, o Esc | `hidden` |
| **Cuando algo falla** (`errores`) | Uriel | Sin servidor de modelos, sin modelo o con la guardia de coste en contra | El botón que lo arregla, o Esc | `idle` |

### Las preguntas de Custodio

- **La pantalla entera se oscurece** y gana un borde de oro. Solo ocurre en estas preguntas, así que no se confunden con la ventana de una aplicación.
- **El primer segundo no cuenta.** Si estabas haciendo clic o escribiendo cuando aparece, no contestas sin querer.
- **La respuesta segura ya está elegida**, y Esc la usa.
- **Borrar se mantiene pulsado un segundo.** Un clic suelto no borra nada.
- **Solo cuentan tu ratón y tu teclado.** El botón «Que lo intente Uriel» del prototipo enseña qué pasa si lo intenta él: Custodio descarta el clic y lo dice.
- **Nunca piden una contraseña.** Ninguna pieza de Custodio tiene un campo de texto, y un test lo vigila.

### El aviso de los cinco segundos

- No te quita el teclado: puedes seguir escribiendo en tu ventana.
- El tiempo se para con el ratón encima, para que leer despacio no sea aceptar.
- «En esta sesión» y «Siempre» quitan la espera solo para ese tipo de cambio, y también necesitan tu ratón o tu teclado.
- También lo dibuja Custodio, y no Uriel: si fuera una ventana normal, el puntero de Uriel podría pulsar sus botones.

### Tu constelación (propuesta para A3)

Cada cuenta tiene un dibujo de estrellas propio, que se crea al estrenarla. Solo Custodio lo guarda y solo él lo enseña, en sus preguntas. Una página web que imite la ventana no puede saber cuál es la tuya.

Protege de las páginas web y de las aplicaciones aisladas. **No protege de un programa sin aislar que corra con tu misma cuenta**, que podría hacer una captura mientras la pregunta está abierta. En A3 hay que comprobar si KWin permite dejarla fuera de las capturas.

## Medidas y materiales

Para una pantalla de 1600 × 900. Los valores que no están aquí salen de los [tokens](../aurea/README.md).

| Pieza | Medida | Material |
|---|---|---|
| Barra de Uriel | 640 px de ancho, 60 px de alto; crece hacia arriba. A 118 px del borde de abajo, encima de Nimbo | `rgb(16 20 38 / 84 %)`, desenfoque de 26 px, radio 30 |
| Luz de Custodio | 540 × 58 px, a 40 px del borde de arriba, centrada | `rgb(14 17 40 / 86 %)`, desenfoque de 32 px, radio 29 |
| Aviso de cinco segundos | 440 px de ancho | El de la luz |
| Preguntas | 520 px de ancho, a 84 px del borde de arriba | `rgb(14 17 40 / 94 %)`: más denso, porque se lee con calma |
| Fondo de las preguntas | Pantalla entera | `rgb(5 7 20 / 62 %)` y un borde de oro de 3 px |
| Halo de la ventana | 2 px y un resplandor de 34 px | Azul si mira, oro si actúa, neutro en pausa |

El color de la luz dice qué pasa: **azul** `#6bccff`, mira; **oro** `#e6c46a`, actúa; **gris claro** `#cfcbe0`, espera. Siempre va acompañado de una frase, así que no hace falta distinguir los colores.

La barra de verdad es algo más transparente (72 %) porque solo lleva una línea. Al crecer con la respuesta pasa al 84 %, para que el texto se lea sobre cualquier ventana. El contraste mínimo de cualquier texto, con blanco o con negro detrás, es de 4,5:1, y lo comprueba un test. En Sólido no hay transparencias.

## Movimiento

| Qué | Duración | Curva |
|---|---|---|
| Aparecer, desaparecer y cambiar de contenido | 150 ms (`motion.duration.crossfade`) | — |
| Bajar la luz, crecer la barra, cambiar de tamaño | 320 ms (`motion.duration.emphasis`) | `motion.easing.decelerate` |
| El puntero de Uriel, de un sitio a otro | 480 ms | La firma «Pluma» |
| La luz, mientras mira o actúa | Respira, con la firma «Respiración» | `motion.easing.breathe` |
| Las palabras de la respuesta | Según llegan. La barra ya tiene su tamaño final, para que nada salte | — |

La luz es **una sola pieza que cambia de forma**: de aviso a acción y de acción a pausa no desaparece, se transforma. Por eso «Terminar» cae exactamente donde estaba «Detener».

Con «movimiento reducido» nada viaja: las piezas aparecen en su sitio, la respuesta sale de una vez y la luz no respira. Se respeta la preferencia del sistema.

## Accesibilidad

- Todo se maneja con el teclado, y el foco se ve.
- La luz es un `status`: el lector de pantalla dice «Uriel actúa en Arca» sin quitarte el foco. Las preguntas son un `alertdialog` y sí lo piden.
- El dibujo que señala es un adorno: la respuesta siempre dice con palabras dónde está lo que buscas («Es la cuarta fila»).
- Los botones de la luz y de las preguntas miden 36 px de alto: el Stop nunca es más pequeño que los demás.

## Cómo se construye en LUCIUS

| Pieza | Con qué | Fase |
|---|---|---|
| La barra que crece y contesta | [`shell/uriel/`](../../shell/uriel/README.md), que ya usa layer-shell: el cuerpo crece hacia arriba y la línea de texto no se mueve | A5.2 |
| El dibujo que señala | Otra superficie de layer-shell, de pantalla completa y con la región de entrada vacía, para que los clics la atraviesen | A5.3 |
| La luz, el Stop, el aviso y las preguntas | Custodio, un complemento de KWin: dibuja con `OffscreenQuickScene` y distingue el input físico del emulado con `InputEventFilter`, por el dispositivo de cada evento | A3 |
| El halo de la ventana | Un efecto de KWin sobre la geometría de la ventana, dentro de Custodio | A3.4 |
| El puntero de Uriel | Custodio lo dibuja donde llega el input emulado. Tu cursor no se mueve hasta que lo mueves tú | A3.2 |
| «Deshacer» y el registro | La bitácora de `urield` | A3.6 y A4 |

Dos cosas por comprobar al construirlo:

- **«Uriel mira»**: leer la pantalla por accesibilidad no pasa por KWin, así que ese aviso depende de que `urield` lo pida. Las capturas (A2.5) sí pasan por KWin, y ahí Custodio puede avisar por su cuenta.
- **La tarjeta gráfica**: el desenfoque de la luz es una franja pequeña, pero el halo y el fondo de las preguntas ocupan la pantalla entera. Hay que medirlos en un equipo modesto, y en Sólido no llevan desenfoque.

En la barra de verdad saldrían tres sugerencias como mucho, elegidas por lo que tienes abierto. El prototipo enseña seis para poder abrir todos los caminos.

## Archivos

| Archivo | Qué es |
|---|---|
| [`tools/aurea_uriel.py`](../../tools/aurea_uriel.py) | Genera `index.html` con el escritorio del [kit](../aurea/kit/index.html), y tiene los textos de cada momento |
| `uriel.css`, `uriel.js` | El estilo y el comportamiento, escritos a mano y sin bibliotecas |
| `capturas/` | Los once momentos [de día](capturas/momentos-dia.webp) y [de noche](capturas/momentos-noche.webp), y dos en grande: [actúa](capturas/actua-dia.webp) y [pide permiso](capturas/confirma-noche.webp) |
| [`tools/test_aurea_uriel.py`](../../tools/test_aurea_uriel.py) | Que la página esté al día, que cada momento esté en esta guía, el contraste, que nada venga de internet y las reglas de Custodio |

Después de cambiar un texto: `python3 tools/aurea_uriel.py` y `python3 -m unittest discover -s tools`.
