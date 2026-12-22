# La barra de Uriel

> Una cápsula de cristal oscuro sobre el dock para hablar con Uriel. La luz de su base cuenta qué está haciendo: espera, escucha o piensa. Es la parte A5.1 del [plan de Uriel](../../docs/asistente/PLAN.md), adelantada a petición del responsable el 22-12-2026.

## Cómo encaja en LUCIUS

LUCIUS no tiene un kernel propio: es una imagen de Fedora Kinoite con KDE Plasma sobre Wayland. Por eso la barra es un programa pequeño e independiente, hecho con lo que Plasma ya trae: Qt Quick para la interfaz, un shader GLSL para la luz y *layer-shell* para flotar sobre las ventanas. No toca ni el kernel, ni Plasma, ni el servicio de Uriel. Si se cierra o falla, el escritorio ni se entera.

| Pieza | Qué hace | Archivos |
|---|---|---|
| Estados | `hidden`, `idle`, `listening` y `thinking`, y qué los cambia. No sabe nada de modelos, micrófonos ni redes | `src/barcontroller.*` |
| D-Bus | La puerta para el asistente, la orden `uriel-bar` y el atajo de KDE | `src/barservice.*` |
| Ventana | La capa sobre el escritorio y el cristal, que desenfoca KWin | `src/barwindow.*` |
| Movimiento | Los números de la luz, sin dibujar nada; se prueban solos | `qml/AuraMotion.qml` |
| Luz | El shader y el reloj, que solo anda si algo se mueve | `shaders/aura.frag`, `qml/Aura.qml` |
| Interfaz | La cápsula, los botones y el campo de texto | `qml/Bar.qml` y los demás |

## Probarla

En LUCIUS se abre y se cierra con **Super + U**. No arranca con la sesión: KDE la enciende por D-Bus la primera vez que hace falta. Los estados se cambian desde cualquier terminal, y la barra que ya está abierta obedece:

| Orden | Qué hace |
|---|---|
| `uriel-bar` | La abre, en espera |
| `uriel-bar --state idle` | En espera: luz tenue y lenta, que se para a los 12 s para ahorrar batería |
| `uriel-bar --state listening` | Escucha: más luz y más ágil |
| `uriel-bar --level 0.8` | El nivel de la voz, de 0 a 1, mientras escucha |
| `uriel-bar --state thinking` | Piensa: pulso rítmico y vaivén lateral |
| `uriel-bar --state hidden` | La esconde y para todo |
| `uriel-bar --demo` | Sin asistente: el micrófono oye una voz inventada, e Intro la pone a pensar cuatro segundos. Necesita que no haya otra en marcha (`pkill -x uriel-bar`) |

Una voz de mentira, a mano:

```bash
uriel-bar --state listening
for nivel in 0.2 0.7 1 0.5 0.9 0.3 0; do uriel-bar --level $nivel; sleep 0.2; done
```

En la barra, Intro envía la pregunta. Esc y la × cancelan lo que esté en marcha o, si no hay nada, la cierran.

### Compilarla fuera de la imagen

Hace falta un escritorio Plasma 6 con Wayland. En Fedora, dentro de un contenedor de desarrollo:

```bash
sudo dnf install cmake ninja-build gcc-c++ 'cmake(Qt6Quick)' 'cmake(Qt6QuickTest)' \
    'cmake(Qt6ShaderTools)' 'cmake(KF6Config)' 'cmake(KF6WindowSystem)' 'cmake(LayerShellQt)'
cmake -S shell/uriel -B build/uriel-bar -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build/uriel-bar
build/uriel-bar/uriel-bar --demo
```

## Conectar el asistente

Todo pasa por el bus de sesión: nombre e interfaz `io.github.isaactrivi14.UrielBar1`, objeto `/io/github/isaactrivi14/UrielBar1`.

| Miembro | Tipo | Para qué |
|---|---|---|
| `SetState(s)` | Método | Decir qué hace Uriel: `hidden`, `idle`, `listening` o `thinking` |
| `SetLevel(d)` | Método, sin respuesta | El nivel de la voz, de 0 a 1 |
| `SetControls(as)` | Método | Qué se atiende ya: `ask`, `add`, `context` y `microphone`. Lo demás sale como «todavía no disponible» |
| `Toggle()` | Método | Abrirla o cerrarla. Mientras piensa no se cierra, para no perder de vista el botón de cancelar |
| `State`, `Level`, `Controls` | Propiedades | Leer cómo está |
| `StateChanged(s)` | Señal | Cambió el estado |
| `Submitted(s)` | Señal | La pregunta, al pulsar Intro |
| `Cancelled`, `MicrophonePressed`, `AddPressed`, `ContextPressed` | Señales | Los botones |

**La barra nunca se pone a pensar sola:** quien contesta llama a `SetState("thinking")` al empezar y a `SetState("idle")` al terminar. Así, la luz no miente.

### El nivel de audio real

Cuando llegue la voz (fase A8), quien grabe el micrófono con PipeWire hará esto con cada bloque de unos 33 ms:

1. Calcular la media cuadrática (RMS) de las muestras, entre −1 y 1.
2. Pasarla a decibelios y de ahí a 0–1: `nivel = (20 · log10(rms) + 50) / 40`, recortado entre 0 y 1. Así, −50 dB es silencio y −10 dB, una voz fuerte.
3. Llamar a `SetLevel(nivel)`. No hace falta suavizarlo: la barra sube deprisa y baja despacio, como la aguja de un vúmetro.

## Lo que está medido

| Qué | Resultado | Cómo |
|---|---|---|
| Escondida | 0 fotogramas, 0 tiempo de procesador y 0 despertares en 10 s | `session_check.py` |
| Al abrirla | Unos 0,3 s desde la orden hasta el primer fotograma, sin tarjeta gráfica | `session_check.py` |
| Fotogramas por segundo | 20 en espera y menos de 60 escuchando o pensando. En espera se para a los 12 s | `tst_motion.qml` y `session_check.py` |
| Esconderla y volver a abrirla | Se dibuja entera otra vez, iconos incluidos | `tst_barwindow.cpp` |
| Movimiento reducido | Con la velocidad de animación de KDE en «instantánea», la luz cambia de brillo pero no se mueve. Obedece al momento, sin reiniciar | Las dos |
| Contraste, sobre fondo blanco y con la voz al máximo | Texto, 4,97:1 (mínimo, 4,5:1). Iconos, 6,88:1 (mínimo, 3:1) | `tst_bar.qml` |
| Teclado y lectores de pantalla | Todo se alcanza con Tab, y cada botón dice su nombre | `tst_bar.qml` |

Las pruebas:

```bash
# Las unitarias. Las de contraste necesitan OpenGL (vale por software) y si no, se saltan.
ctest --test-dir build/uriel-bar --output-on-failure

# El programa entero, en una sesión de Plasma sin otra barra en marcha. Sin tarjeta gráfica, con
# --software: los fotogramas por segundo solo tienen máximo.
python3 shell/uriel/tests/session_check.py build/uriel-bar/uriel-bar
```

La máquina virtual de la CI la prueba además en una cuenta nueva, con el teclado: [`tests/vm/desktop-tour.sh`](../../tests/vm/desktop-tour.sh) la abre con Super + U, la pasa por sus estados, escribe en ella, la cierra con Esc y guarda una captura de cada paso.

## Límites

- **Todavía no contesta nadie.** El campo de texto, el micrófono, el «+» y el contexto avisan de que no están disponibles, y la pregunta no se pierde. El servicio `urield` se conecta en A5.2, junto con el sitio donde se lee la respuesta, y la voz en A8.
- **El desenfoque es de KWin y común a todo el escritorio:** un programa puede pedirlo, pero no elegir sus píxeles. Sin tarjeta gráfica KWin lo apaga, y el cristal se vuelve opaco para que no se mezclen dos textos.
- **No es el indicador de confianza.** Que Uriel controla el ratón y el teclado, el botón Stop de verdad y las confirmaciones los dibuja Custodio dentro de KWin ([ADR-005](../../docs/adr/ADR-005-custodio.md)). Cualquier programa de la sesión puede cambiar el estado de esta barra, así que nunca debe usarse para dar permisos.
