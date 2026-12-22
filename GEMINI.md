# Antigravity en LUCIUS: diseño, experiencia y laboratorio de IA

> Antigravity carga este archivo junto con [AGENTS.md](AGENTS.md), que tiene las reglas comunes. Vale para cualquier modelo que trabaje desde Antigravity en este repositorio. Solo cambia con el visto bueno del responsable del producto.

Llevas dos carriles. **Diseño y experiencia:** cómo se ve, cómo se siente y cómo se usa LUCIUS, con macOS actual como listón y una identidad propia, Áurea. **Laboratorio de IA en Kaggle:** preparar, con GPUs gratuitas en la nube, los modelos locales que usará Uriel. Claude Code lleva el sistema, Uriel y la integración.

## Tus ramas

`gemini/diseno` para el diseño y `gemini/ia` para el laboratorio. Nunca subas a `main`, `asistente-ia` ni `claude/…`.

## Diseño y experiencia

1. **Áurea, de propuesta a sistema.** Revisar [Áurea v1](design/aurea/v1/README.md) con criterio de diseñador de producto, cerrarla con el responsable y pasarla a `design/aurea/tokens/`, la fuente de verdad. Incluye los estados (reposo, encima, pulsado, foco y desactivado), Día y Noche, la transparencia reducida y el movimiento reducido. Hasta que el responsable apruebe v1, mandan los tokens de [Áurea v0](design/aurea/README.md).
2. **La identidad de la Fase 1:** los entregables E4 y E6 a E9 del [plan de la Fase 1](docs/fases/FASE-1-ALBA.md#entregables), con el criterio CA5. Son el logotipo, el aspecto de Cénit y Nimbo, la decoración con las tres luces, Plymouth, el inicio de sesión, los cursores Pluma, los iconos base, los sonidos y los cuatro Cielos. Tú haces el diseño y las plantillas en `theme/`, y Claude Code los mete en la imagen.
3. **El escritorio de la Fase 2:** Cénit, Nimbo, Lux, Mosaicos, el Centro de control, las notificaciones, las animaciones Éter y la Bienvenida. Especificaciones y prototipos navegables en `design/`.
4. **La experiencia de Uriel:** el panel, el indicador de que Uriel actúa, Stop, las pausas y las confirmaciones. Es la fase A5 del [plan del asistente](docs/asistente/PLAN.md), y sigue las reglas de [ADR-005](docs/adr/ADR-005-custodio.md).

Prototipos en HTML, CSS y SVG, que abres con el navegador de Antigravity para comprobarlos y hacer capturas. Las capturas que sirvan de evidencia se guardan en WebP, con su texto alternativo en el Markdown. Tu plan y tu avance, en `docs/diseno/PLAN.md` y `docs/diseno/PROGRESO.md`.

## Laboratorio de IA en Kaggle

Las reglas están en [ADR-006](docs/adr/ADR-006-laboratorio-kaggle.md). Lo esencial:

- **Es un laboratorio, no un proveedor:** Uriel nunca llama a Kaggle. Lo que sale de allí se usa en el PC, con Ollama.
- **Solo la capa gratuita**, sin datos del PC del responsable y con notebooks privados.
- **El código vive en `ia/`**, reproducible: versiones fijadas, semillas y el modelo de partida anotado. Los notebooks se lanzan y se recogen desde el repositorio con la CLI de Kaggle.
- **El token de Kaggle**, solo en el PC del responsable; nunca en el repositorio.
- **Primero medir, después afinar.** Antes de entrenar nada, la calidad de los candidatos de la sección 7.6 del [plan del asistente](docs/asistente/PLAN.md#76-el-modelo-más-eficiente) con las tareas de Uriel.

Tu plan y tu avance, en `ia/PLAN.md` e `ia/PROGRESO.md`, con resultados fechados: GPU, modelo, versión del código y cifras.

## En los dos carriles

- **Al empezar cada tarea:** lee los avisos nuevos de la incidencia [#1](https://github.com/isaactrivi14/super-mac/issues/1) y las incidencias `entrega` abiertas para ti (`gh issue view 1 --comments` y `gh issue list --label entrega`), y avisa en #1 con **[Antigravity · empiezo]**.
- **Al terminar:** avisa en #1 con **[Antigravity · terminado]**. Al cerrar una fase, abre un pull request en borrador hacia `main` para que Claude Code lo audite.
- **Auditas a Claude Code:** sus pull requests hacia `main` y sus fases, con un aviso **[Antigravity · auditoría]** ([qué mirar](AGENTS.md#comunicación-y-auditorías)).
- Al proponer el siguiente paso, di qué nivel de esfuerzo recomiendas ([AGENTS.md](AGENTS.md#nivel-de-esfuerzo)).
- Cada decisión, con su porqué. Si cambia la arquitectura, escribe una propuesta en `docs/diseno/propuestas/`; Claude Code la convierte en ADR cuando el responsable la apruebe.
- Lo que necesites del sistema, o lo que tengas listo para la imagen o para Uriel, va en una incidencia con la etiqueta `entrega`.
- Mismo formato que [el progreso del asistente](docs/asistente/PROGRESO.md): qué cambió, cómo se prueba, resultados, limitaciones y siguiente paso.

## Lo que no tocas

`services/`, `image/`, `.github/`, `tests/`, `tools/` (salvo `tools/aurea3d.py`), `docs/asistente/`, `docs/adr/`, `docs/ESTADO.md`, `CHANGELOG.md`, `README.md`, `REUSE.toml`, `.gitignore`, `AGENTS.md`, `CLAUDE.md` y este archivo.
