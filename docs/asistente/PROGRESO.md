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
| A5 | Panel y overlay | Pendiente |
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
| A2.2 | El formato compacto, con la medida de los tokens de pantallas típicas, y una entrega al laboratorio de IA con el formato y ejemplos sintéticos | medium | En curso: la v1 se probó en la VM; la [v2](FORMATO-PANTALLA.md) corrige lo que se vio y falta medirla allí |
| A2.3 | La geometría de las ventanas y las coordenadas de pantalla, con un script de KWin | high | Pendiente |
| A2.4 | La copia viva: se actualiza con los eventos de AT-SPI y produce los cambios, con la latencia medida (objetivo: menos de 50 ms) | xhigh | Pendiente |
| A2.5 | Capturas con ScreenShot2 de KWin, solo de las zonas que cambian, con las contraseñas tapadas, reducidas y codificadas | high | Pendiente |
| Cierre | `uriel ask` con la pantalla, en la VM con el servidor de prueba, y la revisión de la fase | medium | Pendiente |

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
