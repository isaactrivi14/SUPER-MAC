# Progreso del asistente Uriel

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y la especificación, en [el prompt del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md).

## Estado

| Fase | Qué | Estado |
|---|---|---|
| A0 | Auditoría y plan | ✅ Aprobada el 21-12-2026 |
| A1 | Modelo local, `uriel ask` y `uriel bench` | ✅ Terminada el 21-12-2026, en la rama `asistente-ia`; espera tu revisión |
| A2 | Percepción viva | En curso desde el 21-12-2026, en la rama `asistente-ia` |
| A3 | Control y seguridad | Pendiente |
| A4 | Bucle rápido y herramientas (demo del MVP) | Pendiente |
| A5 | Panel y overlay | Pendiente; de A5.1 está hecha [la barra](#a51--la-barra-de-uriel--22-12-2026), que pediste el 22-12-2026 |
| A6 | Nube gratuita opcional | Pendiente |
| A7 | Habilidades aprendidas y Live API | Pendiente |
| A8 | Voz | Pendiente |
| A9 | Extras | Pendiente; te consulto antes |

## A2 · Percepción viva — en curso

Uriel lee la pantalla por el árbol de accesibilidad (AT-SPI) y mantiene una copia viva que se actualiza sola. Criterio de la fase: `uriel ask "¿qué hay en mi pantalla?"` describe bien las ventanas y los textos visibles, y la copia viva se actualiza tras cada cambio, con el tiempo medido ([plan](PLAN.md#5-plan-de-fases)).

**Decisiones al empezar (21-12-2026):**

- **AT-SPI con proxies propios de zbus 6, sin dependencias nuevas.** La biblioteca `atspi` 0.30, la de Odilia, depende de zbus 5, y Uriel usa zbus 6: meterla duplicaría la pila de D-Bus, con dos versiones que no se entienden entre sí. Las interfaces de AT-SPI son estables y vienen descritas en los XML de at-spi2-core, así que bastan unos proxies con el zbus que ya está aprobado.
- **Las pruebas, con una sesión gráfica de verdad.** En la VM de la CI no hay nadie con la sesión iniciada. Por SSH se arranca KWin en modo virtual (`kwin_wayland --virtual`) con Konsole o Dolphin y la accesibilidad activada, y Uriel lee su árbol. En el contenedor de Claude Code, para ir más rápido: Xvfb, at-spi2-core y una app de GTK, sin tocar el sistema.
- **La geometría de las ventanas, con un script de KWin** (A2.3), como hacen kwin-mcp y Accerciser. Custodio la sustituye en A3.

| Paso | Qué | Esfuerzo recomendado | Estado |
|---|---|---|---|
| A2.1 | El lector AT-SPI de la ventana activa (rol, nombre, valor, estados y acciones) y la orden `uriel screen`, probados en el contenedor y en la VM | high | ✅ 21-12-2026 |
| A2.2 | El formato compacto, con la medida de los tokens de pantallas típicas, y una entrega al laboratorio de IA con el formato y ejemplos sintéticos | medium | ✅ 22-12-2026: [formato v2](FORMATO-PANTALLA.md), medido en la VM con tres apps de KDE |
| A2.3 | La geometría de las ventanas y las coordenadas de pantalla, con un script de KWin | high | ✅ 22-12-2026: [dónde está cada cosa](#a23--dónde-está-cada-cosa--22-12-2026), con los clics comprobados en la VM |
| A2.4 | La copia viva: se actualiza con los eventos de AT-SPI y produce los cambios, con la latencia medida (objetivo: menos de 50 ms) | xhigh | ⏳ Hecho el [formato de los cambios](FORMATO-PANTALLA.md#los-cambios) y medido lo que avisan las aplicaciones ([diseño](#a24--la-copia-viva--preparada)). Para escribir la copia falta tu permiso para una dependencia |
| A2.5 | Capturas con ScreenShot2 de KWin, solo de las zonas que cambian, con las contraseñas tapadas, reducidas y codificadas | high | [Preparada](#a25--las-capturas--preparada) |
| Cierre | `uriel ask` con la pantalla, en la VM con el servidor de prueba, y la revisión de la fase | medium | ⏳ [`uriel ask` ya mira la pantalla](#preguntar-por-la-pantalla--22-12-2026), también en la VM. La revisión, al terminar A2.4 y A2.5 |

### A2.1 y A2.2 · Leer la pantalla y contarla con pocos tokens — 22-12-2026

Uriel ya lee la ventana activa y la lista de ventanas abiertas, y las escribe como texto corto para el modelo. Todavía no se actualiza sola (A2.4). `uriel ask` la usa desde el [22-12-2026](#preguntar-por-la-pantalla--22-12-2026).

- **Qué cambió:**
  - `services/uriel-screen`, nuevo: el lector AT-SPI con proxies propios de zbus 6 (`atspi.rs`), el [formato compacto v2](FORMATO-PANTALLA.md) (`compact.rs`) y las tablas de roles y estados, generadas con `gen_tables.py`.
  - `urield`: enciende la accesibilidad de la sesión al arrancar y lee la pantalla cuando se le pide. Su registro solo guarda cuentas y tiempos, nunca textos.
  - `uriel screen`, con tres salidas: para personas, `--compact` y `--json`.
  - `services/tests/atspi.sh` y `atspi-app.py`: la prueba con una ventana de GTK 3 de contenido conocido.
  - `tests/vm/uriel-checks.sh`: Konsole, Dolphin y Preferencias del sistema dentro de un KWin virtual, en la VM de la CI.
  - En `ia/`, la suite sintética del laboratorio usa el mismo formato, y un test compara los dos escritores.
- **Cómo probarlo:**

  | Dónde | Orden | Qué deberías ver |
  |---|---|---|
  | `services/`, con Rust 1.89 o posterior | `cargo test --workspace --locked` | `test result: ok` en cada bloque: 4, 36, 10 y 18 tests |
  | `services/`, con Xvfb, at-spi2-core, GTK 3 y PyGObject | `cargo build --workspace --locked && tests/atspi.sh` | 21 líneas `ATSPI … ok` y `ATSPI: todo bien` |
  | GitHub Actions | Workflow «Imagen», paso «Prueba de arranque en máquina virtual» | `Uriel: 25 de 25 comprobaciones bien` y, en el registro, las tres pantallas en el formato compacto |
  | LUCIUS | `uriel screen` y `uriel screen --compact` | La ventana que tengas delante, como lista de elementos |

- **Resultados:**
  - A2.1: Imagen 50931792281 (commit `6199e4a`), en verde: 20 de 20 comprobaciones en la VM. `uriel screen` lee Konsole a través de KWin 6.8.4.
  - A2.2, formato v1: Imagen 50939436327 y Comprobaciones 50939436463 (commit `a44cbcb`), en verde. Las tres pantallas de KDE enseñaron cuatro cosas que gastaban tokens o perdían texto.
  - A2.2, formato v2, que las corrige: Imagen 50952905444 y Comprobaciones 50952905454 (commit `03f9a15`), en verde: **21 de 21 comprobaciones** en la VM.
- **Métricas:**
  - Lo que ocupa cada pantalla en tokens (`o200k_base`), de la v1 a la v2: Konsole, de 154 a 105; Dolphin, de 304 a 221; Preferencias del sistema, de 753 a 560. Es entre un 26 % y un 32 % menos ([tabla](FORMATO-PANTALLA.md#lo-que-ocupa)).
  - Lo que se tarda en leerlas en la VM de la CI, con 2 CPU y sin GPU: la primera lectura de Konsole, 300 ms, y las siguientes, de 35 a 83 ms, con alguna de 295 ms mientras la app terminaba de abrirse; Dolphin, de 17 a 68 ms; Preferencias del sistema, con 92 elementos, 39 ms.
- **Limitaciones:**
  - Una ventana con varias vistas puede tener dos elementos `focused`: pasa en Dolphin, con la lista de archivos y el panel de lugares.
  - Preferencias del sistema abre dos ventanas auxiliares sin título, que salían como `win … "" filler`. Desde A2.3 no salen, porque KWin no las tiene en la pantalla.
  - No está comprobado si los nombres de las acciones cambian con el escritorio en español: estas medidas son con la VM en inglés. Desde el 22-12-2026 LUCIUS sale en español de fábrica, y la prueba de la VM lee ya dos aplicaciones en ese idioma.
  - Las apps que no publican su árbol de accesibilidad, como muchos juegos, no se ven. Para eso son las capturas de A2.5.
  - Los tokens son de un vocabulario de referencia. Los de Qwen y Gemma los medirá el laboratorio (K2).
### A2.3 · Dónde está cada cosa — 22-12-2026

Uriel sabe en qué punto de la pantalla está cada ventana, y también cada botón, texto o archivo de la que se está usando. En Wayland una aplicación no sabe dónde está su ventana: solo lo sabe KWin. Por eso `urield` le pone a KWin un guion pequeño que le cuenta las ventanas cada vez que algo cambia, y suma las dos cosas. Es lo que necesita A4 para usar el ratón.

- **Qué cambió:**
  - `services/uriel-screen/src/kwin.js`, nuevo: el guion. Solo mira: no mueve, no cierra ni activa nada. `urield` lo quita al terminar.
  - `services/uriel-screen/src/kwin.rs`, nuevo: carga el guion, guarda la última lista, une cada ventana del árbol de accesibilidad con la de KWin (por el proceso, el título, el tamaño y si está activa) y pasa los sitios de dentro de la ventana a sitios de la pantalla. Si los tamaños no cuadran, no da ninguno: mejor ninguno que uno equivocado.
  - `atspi.rs` pregunta además el rectángulo de cada elemento. Qt cuenta los de un diálogo dibujado dentro de la ventana desde la esquina del diálogo, y eso también está resuelto.
  - `uriel screen` dice el tamaño y el sitio de cada ventana, y con `--json`, el `rect` de cada elemento: `[x, y, ancho, alto]` en píxeles lógicos del escritorio, los mismos para todas las pantallas. El [formato compacto](FORMATO-PANTALLA.md) no cambia, porque el modelo nombra los elementos por su número.
  - **Con la barra de Uriel abierta, Uriel lee la ventana en la que estabas trabajando**, no su propia barra. Lo mismo con el teclado en pantalla.
  - La lista de ventanas es lo que hay de verdad en la pantalla: entran las de las aplicaciones sin árbol, como los juegos, y salen las que Plasma tiene preparadas y escondidas.
  - `services/tests/atspi.sh` tiene un KWin de mentira (`fake_kwin.py`) y se ejecuta ya en la CI, en el job «Uriel (Rust)».
  - En la VM, `tests/vm/desktop-tour.sh` pregunta a Uriel dónde está una carpeta y **hace clic allí con el ratón de la máquina virtual**, también con la pantalla al 150 %.
- **Cómo probarlo:**

  | Dónde | Orden | Qué deberías ver |
  |---|---|---|
  | `services/`, con Rust 1.89 o posterior | `cargo test --workspace --locked` | `test result: ok` en cada bloque: 4, 41, 10 y 38 tests |
  | `services/`, con Xvfb, at-spi2-core, GTK 3 y PyGObject | `cargo build --workspace --locked && tests/atspi.sh` | 50 líneas `ATSPI … ok` y `ATSPI: todo bien` |
  | LUCIUS | `uriel screen` | `* «Proyectos — Dolphin» — dolphin (activa), de 1010 × 850 en 190,90` |
  | LUCIUS | `uriel screen --json` | Un `"rect":[x,y,ancho,alto]` en cada elemento que se ve |

- **Ensayo en el contenedor de Claude Code,** con Plasma 6.7.5 y KWin de verdad: los rectángulos caen encima de cada botón, archivo y carpeta de Dolphin, y de los botones de un diálogo dentro de otra ventana, al 100 % y al 150 %. Cuatro clics de cuatro abren lo que Uriel dijo.
- **En la VM de la CI,** con Plasma 6.8.4 (Imagen 51176683207 y 51213403517, en verde): Uriel da el sitio de 17 de los 19 elementos de Konsole; los otros dos no se ven. En Dolphin, el ratón de la máquina virtual hace clic donde Uriel dice y se abre lo que tiene que abrirse: cuatro de cuatro, con la pantalla al 100 % y al 150 %.
- **Métricas** (KWin 6.7.5, 4 CPU, sin GPU):
  - La primera lista llega 10 ms después de pedirla, y un cambio, a los 16 ms.
  - Cada lista le cuesta a KWin 0,18 ms con 10 ventanas y 0,45 ms con 20. Mientras se arrastra una ventana se envían 20 por segundo, así que son como mucho 9 ms de procesador por segundo. Sin cambios no se envía nada.
- **Decisiones:**
  - Sin dependencias nuevas. `urield` no vigila si KWin se reinicia: se lo pregunta al bus antes de cada lectura, que tarda menos de un milisegundo.
  - `urield` solo escucha al KWin en el que cargó el guion. Si otro programa intenta decir dónde están las ventanas, recibe «Access denied».
- **Limitaciones:**
  - **No es una frontera de seguridad:** cualquier programa de la sesión puede cargar guiones en KWin. Custodio lo sustituye en A3 ([ADR-005](../adr/ADR-005-custodio.md)).
  - Los sitios son los del momento de la lectura. Que se actualicen solos es A2.4.
  - Los menús abiertos de las aplicaciones de Qt no están entre sus ventanas, así que aún no se leen. Va en A2.4, con los eventos.
  - Una aplicación en Flatpak se une con su ventana solo por el título, porque habla con el bus de accesibilidad a través de otro proceso.
  - El centro de un elemento no siempre es la parte que responde: en el panel de lugares de Dolphin, el primero de cada grupo incluye el nombre del grupo. Por eso en A4 las acciones de accesibilidad van antes que el ratón.
  - De una ventana sin árbol se sabe que existe, su título y su sitio, pero no lo que tiene dentro. Para eso son las capturas de A2.5.
- **Siguiente paso:** A2.4, la copia viva de la pantalla: que se actualice sola con cada cambio, en menos de 50 ms. Esfuerzo recomendado: **xhigh**.

### A2.4 · La copia viva — preparada

La copia tiene que cambiar sola cuando cambia la pantalla, en menos de 50 ms, para que Uriel vea enseguida lo que ha hecho su última acción. Antes de escribirla he grabado qué avisan tres aplicaciones de KDE por AT-SPI cuando se usan con el teclado y el ratón (Plasma 6.7.5 y Qt 6.11.2, en el contenedor de Claude Code):

| Aplicación | Qué hice | Avisos | El primero llega a los | El último, a los |
|---|---|---|---|---|
| Dolphin | Moverme, abrir una carpeta, volver, buscar, abrir el menú y otra ventana | De 0 a 54 por tecla | 5–15 ms; al abrir otra ventana, 228 ms | 7–411 ms: el foco se mueve a los 105–135 ms, y la barra de estado cambia a los 345–365 ms |
| KWrite | Escribir «hola mundo» | De 14 a 41 por letra | 6–10 ms | 7–114 ms |
| Preferencias del sistema | Abrir una página | 651 y 1671 | 6–7 ms | 1 s |

De ahí sale el diseño:

- **Un aviso solo dice dónde mirar.** Se vuelve a leer esa parte del árbol, no la pantalla entera, y los avisos repetidos se juntan: Qt manda el mismo hasta tres veces.
- **No basta con los avisos.** Dolphin no dice nada de los archivos de la carpeta que abre (solo cambia el nombre de la lista), y Qt no avisa cuando algo se mueve. Por eso, al calmarse la ráfaga, una lectura entera comprueba la copia, y los sitios se preguntan justo al usarlos.
- **Los menús abiertos de Qt,** que no cuelgan de su ventana, sí avisan de que se muestran, y el aviso dice cuál es. Así se leerán.
- **Con límites:** una ráfaga de miles de avisos no puede ocupar más que una lectura.
- **Solo mientras hace falta.** Las aplicaciones avisan únicamente si alguien se lo pide, y Uriel lo pide solo mientras trabaja.

**Lo que falta decidir:** recibir los avisos necesita `futures-core`, una pieza pequeña (MIT o Apache-2.0) que ya va dentro de Uriel, porque la usa `zbus`. Habría que declararla como dependencia propia. No entra código nuevo en el programa, pero la regla es pedirte permiso antes.

### A2.5 · Las capturas — preparada

Leído en el código de KWin 6.8.4, el de la imagen, y comparado con el de la 6.7.5. **Sin probar en la VM.**

- **Cualquier programa de tu sesión puede capturar la pantalla, sin permiso y sin que se vea.** Hasta la 6.7, KWin comprobaba quién lo pedía. En la 6.8.4 esa comprobación ya no está: solo queda su nombre, en una cabecera. No lo ha abierto LUCIUS ni lo usa Uriel todavía, pero importa por dos cosas:
  - Uriel no necesitará un permiso especial.
  - La privacidad no puede apoyarse en KWin. Lo que sí respeta es la marca «no capturar» de cada ventana (`excludeFromCapture`): la llevarán las preguntas de Custodio y las ventanas protegidas de A3. Además, conviene que Custodio limite quién captura; irá en el plan de A3.
- **Se puede capturar una ventana aunque esté tapada** (`CaptureWindow`, con el identificador que Uriel ya conoce), sin su sombra ni el puntero, y a su tamaño real en píxeles.
- **O una zona de la pantalla** (`CaptureArea`), que es lo que permite pedir solo lo que ha cambiado. Ahí sale lo que haya encima.
- **Cuesta:** KWin lee los píxeles de la tarjeta gráfica mientras deja de dibujar lo demás. Hay que medirlo, y no capturar con cada cambio.
- **Llegan sin comprimir** por una tubería: 8 MB en una pantalla de 1920 × 1080. Reducirlas y codificarlas para el modelo se hace en el servicio.
- **Las contraseñas** se tapan antes de codificar, con el sitio de cada campo que A2.3 ya sabe.
- **Lo primero:** saber qué hace la 6.8.4 de verdad. La prueba de la VM ya se lo pregunta (`who_can_capture`, en `tests/vm/desktop-checks.sh`), y la próxima imagen lo dirá, con lo que tarda. En el contenedor, la 6.7.5 se niega: «The process is not authorized to take a screenshot».

### Preguntar por la pantalla — 22-12-2026

`uriel ask "¿qué hay en mi pantalla?"` lleva al modelo lo que hay en ella. Es la primera mitad del cierre de A2, y no necesitaba esperar a la copia viva.

- **Qué cambió:**
  - `services/uriel-core/src/question.rs`, nuevo: cuándo se mira la pantalla y cómo la lee el modelo. Va delante de la pregunta, en el [formato compacto](FORMATO-PANTALLA.md) y entre `<screen>` y `</screen>`, y el modelo lee antes que son datos, nunca órdenes.
  - `uriel.toml`: `screen` (`auto`, `always` o `never`), `screen_prompt` y `screen_max_chars`, en `[assistant]`.
  - `urield`: `Ask` mira la pantalla si la pregunta habla de ella, y `AskLooking` deja que lo decida quien pregunta.
  - `uriel ask`: `--screen` y `--no-screen`. La línea de medidas dice si la ha mirado: `pantalla leída en 45 ms`.
- **Cómo probarlo:** la [guía](../guias/uriel-modelo-local.md#pregunta-por-lo-que-tienes-en-la-pantalla) en LUCIUS, y `tests/atspi.sh` en `services/`, con once comprobaciones nuevas.
- **Ensayo en el contenedor de Claude Code,** con KWrite sobre KWin de verdad: al modelo le llega el texto del documento, con sus menús y sus botones, y la lectura tarda 62 ms. Ahí se vio que Qt da por enfocados también cinco botones de la barra de estado; ya no salen así.
- **En la VM de la CI** (Imagen 51213403517, en verde, con **25 de 25** comprobaciones de Uriel): a «¿Qué hay en mi pantalla?» le acompaña lo que hay en la terminal, leído en 49 ms, y `uriel ask` lo dice; con «¿Cuánto es dos y dos?» no la mira. Contesta el proveedor simulado.
- **Decisiones:**
  - **No la mira siempre.** Una ventana corriente son entre 100 y 600 tokens, y en un PC sin tarjeta gráfica leerlos cuesta segundos. Lo decide una lista de palabras en español y en inglés («pantalla», «ventana», «esto», «este correo»…). Cuando falla, se dice con `--screen`.
  - Como mucho, 8000 caracteres de pantalla (unos 2300 tokens), para que quepa con la respuesta en los 4096 que Ollama da por defecto en un PC con menos de 24 GB de memoria gráfica ([su documentación](https://docs.ollama.com/context-length)). Si no cabe, se quitan los últimos elementos de la ventana y se dice cuántos.
  - Si no se puede leer, el modelo lo sabe y tiene que decirlo, en vez de inventárselo.
- **Limitaciones:** está probado que al modelo le llega lo que hay en la pantalla, y nada de las contraseñas. **Lo bien que lo cuenta depende del modelo, y no se ha medido con ninguno:** en la CI no hay modelos. Eso es K2, en el laboratorio, o tu PC con Ollama.

## A5.1 · La barra de Uriel — 22-12-2026

Una cápsula flotante de cristal oscuro, con un aura azul que cuenta lo que hace Uriel: espera, escucha o piensa. Se abre y se cierra con Super + U. La pediste el 22-12-2026 con una especificación propia, así que se adelanta a su fase. **Es la interfaz: todavía no contesta nadie**, y la barra lo dice si alguien pregunta.

- **Qué es LUCIUS por dentro, para esto:** una imagen de Fedora Kinoite con KDE Plasma sobre Wayland, sin kernel propio, con Qt Quick y aceleración gráfica. No había ninguna capa flotante, y a Uriel solo se llegaba por la terminal. De las rutas de la especificación, es la de «entorno Linux nativo»: una capa *layer-shell* con un shader GLSL.
- **Qué cambió:**
  - `shell/uriel/`, nuevo: el programa `uriel-bar`, en C++ y QML, sin dependencias que Plasma no traiga ya. Cómo encaja, las órdenes y el D-Bus están en [su README](../../shell/uriel/README.md).
  - `image/Containerfile` (etapa `shell-build`) e `image/build/60-uriel-bar.sh`: se compila, pasa sus pruebas y se instala al construir la imagen. El compilador no entra en el sistema.
  - `tests/vm/desktop-tour.sh` la prueba en la VM con el teclado.
- **Cómo se conecta Uriel (A5.2):** la barra avisa con la señal `Submitted` y espera; quien contesta llama a `SetState("thinking")` y, al acabar, a `SetState("idle")`. El nivel del micrófono (A8) entra por `SetLevel`.
- **Decisiones:**
  - El servicio `urield` no sabe nada de la barra, ni la barra de `urield`. Así se puede cambiar una sin tocar el otro, y si la barra falla, Uriel sigue.
  - No es el indicador de confianza: eso lo dibuja Custodio ([ADR-005](../adr/ADR-005-custodio.md)).
- **Pruebas en el contenedor de Claude Code:** 44 comprobaciones de la interfaz, el D-Bus y el contraste, 3 de la ventana y 22 del programa entero en una sesión de Plasma. Escondida gasta 0 fotogramas, 0 tiempo de procesador y 0 despertares en 10 s. Con la voz al máximo y fondo blanco, el texto mantiene 4,97:1.
- **En la VM de la CI** (Imagen 51168335495, en verde): se abre con Super + U encima de las ventanas, con el cristal desenfocado de verdad; espera a 20 fotogramas por segundo, escucha a 50 y piensa a 58, y escondida no gasta nada ([captura](../capturas/barra-de-uriel.webp)).
- **Falta:** contestar y enseñar la respuesta (A5.2), la voz (A8) y el icono en Cénit (A5.4).

## A1 · Modelo local, `uriel ask` y `uriel bench` — 21-12-2026

Uriel ya responde preguntas en la terminal con un modelo de tu PC, a coste 0, y mide qué modelo va más rápido. Todavía no ve la pantalla ni la maneja: eso llega en A2 a A4. Cómo probarlo con un modelo de verdad: [guía](../guias/uriel-modelo-local.md).

```mermaid
sequenceDiagram
    participant T as uriel ask
    participant D as urield, en el bus de sesión
    participant M as Servidor de modelos local
    T->>D: Ask("hola")
    D->>D: Lee la configuración, y la guardia de coste comprueba la dirección y el modelo
    D->>M: POST /v1/chat/completions, en streaming
    M-->>D: El texto, a trozos
    loop Hasta el final de la respuesta
        T->>D: Next(número)
        D-->>T: El texto nuevo
    end
    D-->>T: Fin y medidas, coste 0
```

- **Qué cambió:**
  - `services/`, nuevo: un workspace de Cargo con tres crates.
    - `uriel-core`: la configuración en dos capas (`/usr/share/uriel/uriel.toml` y `~/.config/uriel/uriel.toml`), la guardia de coste, la cascada de proveedores, el cliente con streaming para servidores compatibles con OpenAI, el proveedor simulado, la precarga del modelo y las métricas locales.
    - `urield`: el servicio de usuario en el bus de sesión (`io.github.isaactrivi14.Uriel1`), con su unidad de systemd y su archivo de activación de D-Bus. Arranca con la sesión para precargar el modelo.
    - `uriel-cli`: la orden `uriel`, con `ask`, `status` y `bench`, y la ayuda y los errores en español.
    - `tests/e2e.sh`, `tests/fake_openai.py` (un servidor de modelos de prueba) y `deny.toml`.
  - `image/Containerfile` (etapa `uriel-build`) e `image/build/40-uriel.sh`, con sus tests en `tests/image/`.
  - `tests/vm/boot-test.sh` y `tests/vm/uriel-checks.sh`: la prueba de la VM comprueba Uriel.
  - `.github/workflows/checks.yml`: el job «Uriel (Rust)».
  - `docs/guias/uriel-modelo-local.md`, nueva.
- **La guardia de coste**, que la configuración no puede apagar ([ADR-004](../adr/ADR-004-uriel-coste-cero.md)):
  - Solo servidores de tu PC o de tu red: loopback, 10/8, 172.16/12, 192.168/16, enlace local y fc00::/7. Un nombre de host vale solo si todas sus direcciones son locales, y Uriel se conecta a las direcciones comprobadas.
  - Sin proxy, sin redirecciones y sin `https://` hasta A6.
  - Solo modelos de la lista blanca, y nunca los «cloud» de Ollama.
  - No existe ningún proveedor de pago que configurar: `cascade` solo admite `local` y `mock`.
- **Cómo probarlo:**

  | Dónde | Orden | Qué deberías ver |
  |---|---|---|
  | `services/`, con Rust 1.89 o posterior | `cargo fmt --all --check` y `cargo clippy --workspace --all-targets --locked -- -D warnings` | Sin salida de error |
  | `services/` | `cargo test --workspace --locked` | `test result: ok` en cada bloque: 4, 36 y 10 tests |
  | `services/`, con `dbus-run-session`, `busctl` y `python3` | `cargo build --workspace --locked && tests/e2e.sh` | 23 líneas `E2E … ok` y `e2e: todo bien` |
  | `services/`, con cargo-deny 0.22.3 | `cargo deny --manifest-path Cargo.toml check` | `advisories ok, bans ok, licenses ok, sources ok` |
  | Raíz del repositorio | `python3 -m unittest discover -s tests/image -v` | `Ran 12 tests` y `OK` |
  | GitHub Actions | Workflow «Imagen», paso «Prueba de arranque en máquina virtual» | En el resumen, «Uriel (servidor de prueba, coste 0)»: «12 de 12 bien»; en el registro, 12 líneas `URIEL-CHECK … ok` |
  | LUCIUS, con Ollama | `uriel bench` y `uriel ask "hola"` | La [guía](../guias/uriel-modelo-local.md) |

- **Resultados:**
  - En el contenedor de Claude Code: todo lo anterior en verde, salvo la VM, que necesita KVM y aquí no hay.
  - Comprobaciones de la CI, ejecución 50911197033 (commit `b0add3b`): los seis jobs en verde. El de Uriel tardó 1 min 24 s.
  - Imagen, ejecución 50911197010 (commit `b0add3b`), en verde. Uriel se compila dentro de la construcción con el Rust de Fedora 45 (rustc 1.100.1), en 1 min 46 s: la construcción pasa de 10,3 a 15,7 min. La imagen sigue en 8,5 GB.
  - En esa ejecución, LUCIUS arranca en la VM (UEFI, KVM, 2 CPU y 4 GB) hasta `graphical.target` en 73 s, sin unidades fallidas, y **Uriel pasa 12 de 12 comprobaciones**:
    - está instalado, y `urield` arranca con la sesión, a los 38 s del encendido;
    - `uriel ask "hola"` responde con el proveedor simulado, y también desde el servidor de prueba del PC anfitrión, por `10.0.2.2`, con su línea de medidas;
    - `uriel status` y `uriel bench` funcionan;
    - la guardia rechaza una dirección pública y un modelo «cloud»;
    - las métricas no guardan texto, y el servicio sigue en marcha, sin ningún pánico en su registro.
  - El informe, la captura y las peticiones que recibió el servidor de prueba están en el artefacto `prueba-de-arranque-lucius` de la ejecución, durante 30 días. El registro del job tiene la sección «Uriel» entera.
- **Métricas:**
  - Lo que añade Uriel, medido con el servidor de prueba y los binarios de release en el contenedor de Claude Code (20 preguntas): el primer token sale de `urield` en 0–1 ms, y la orden `uriel ask` entera, con el arranque del proceso y D-Bus, tarda 7,5 ms de mediana (8 ms en el percentil 90). El tiempo real lo pone el modelo.
  - En la VM de la CI, el primer token del servidor de prueba del anfitrión llegó a los 11 ms, contando la red de QEMU, y a los 8 ms en `uriel bench`. Los tokens por segundo de la VM no significan nada: el servidor de prueba manda todo el texto de golpe.
  - Binarios de release: `uriel` 4,6 MB y `urield` 4,3 MB.
  - Tokens: el prompt de sistema tiene 20 palabras, y cada pregunta va sola, sin historial. Los tokens exactos los da el servidor en cada respuesta (`prompt_tokens` y `completion_tokens`, en `~/.local/state/uriel/metrics.jsonl`).
  - El modelo real, todavía sin medir: falta tu PC. `uriel bench` da el primer token y los tokens por segundo de cada modelo; el objetivo de A1 es un primer token de menos de 300 ms con el modelo caliente ([sección 7.5 del plan](PLAN.md#75-objetivos-que-se-miden)).
  - La suite de evaluación llega en A4.
- **Limitaciones:**
  - Ningún modelo real ha respondido todavía: la CI y este contenedor no tienen modelo ni GPU, y el coste cero descarta usar uno de pago para probar. La prueba automática usa el proveedor simulado y un servidor que imita el streaming de Ollama.
  - `reasoning_effort: "none"`, los campos `reasoning` y `reasoning_content` y los nombres de los modelos de la lista blanca vienen de la documentación y de informes de desarrolladores; desde aquí no se abre la web de Ollama. Si un servidor rechaza los campos opcionales, Uriel repite la petición sin ellos y lo recuerda.
  - Cada pregunta es independiente: todavía no hay conversación con memoria.
  - `uriel status` no comprueba si el servidor de modelos está en marcha: muestra la configuración y el último modelo elegido.
  - `uriel bench` mide preguntas cortas. Lo que tarda el modelo en leer una pantalla entera se mide en A2.
  - Algunos errores raros de la línea de órdenes salen en inglés, porque vienen de clap.
  - La VM solo arranca en la CI: este contenedor no tiene KVM.
- **Siguiente paso:** A2 · Percepción viva, aprobada y empezada el 21-12-2026 (arriba).

## Aprobación del plan — 21-12-2026

- **Respuestas:** las recomendaciones de las cinco preguntas. Coste cero estricto ([ADR-004](../adr/ADR-004-uriel-coste-cero.md)); Ollama en Windows mientras pruebas en una VM; A1 y A2 en paralelo con la Fase 1; Custodio como complemento de KWin ([ADR-005](../adr/ADR-005-custodio.md)); el código, en la rama `asistente-ia`, y las dependencias de A1, aprobadas.
- **Petición nueva:** que Uriel vea y maneje la pantalla en tiempo real, lo más rápido posible, con un modelo local eficiente. Está en la [sección 7 del plan](PLAN.md#7-tiempo-real): la copia viva de la pantalla se adelanta a A2, el bucle rápido a A4, y A1 añade `uriel bench`.
- **Cambios en otros documentos:** el prompt maestro, la visión y la arquitectura pasan a coste cero.
- **Pendiente de ti:** los datos de tu PC, para elegir el modelo.

## A0 · Auditoría y plan — 21-12-2026

- **Qué cambió:** `docs/asistente/PLAN.md` y este archivo, nuevos. La especificación está, sin cambios, en `prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`. ESTADO, CHANGELOG, ESTRUCTURA y ARQUITECTURA la mencionan.
- **Cómo probarlo:** no hay nada que arrancar, porque es solo documentación y la imagen no cambia. La referencia es la prueba de arranque del commit `2e8fbea` (ejecución 50852821229 del workflow «Imagen»): arrancó hasta la sesión gráfica sin unidades fallidas.
- **Pruebas:** `python3 tools/check_links.py` (enlaces y anclas de la documentación) y `reuse lint` (licencias), en verde.
- **Métricas:** ninguna todavía. Los tokens se miden desde A1 y la suite de evaluación llega en A4.
- **Limitaciones:** desde el entorno de Claude Code no se abren varias webs oficiales (Hugging Face, Google, OpenRouter, Ollama y KDE). Sus datos vienen del buscador, están marcados así en las fuentes del plan y se vuelven a leer antes de la fase que los necesita.
- **Siguiente paso:** tus respuestas a las cinco preguntas del plan; llegaron el mismo día (arriba).

## Cómo retomar

En Claude Code, en este repositorio y en la rama `asistente-ia`: «Lee `prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`, `docs/asistente/PLAN.md` y `docs/asistente/PROGRESO.md`, y continúa donde lo dejamos».
