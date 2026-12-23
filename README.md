# LUCIUS

Sistema operativo para creadores: el diseño y la fluidez de Mac, la libertad y la compatibilidad de Windows, y **Uriel**, un asistente de IA que ve la pantalla y actúa en tiempo real, gratis, con modelos locales o gratuitos. Su nombre viene del latín *lux*, “luz”, y su identidad es angelical.

Este repositorio contiene el **prompt maestro** para diseñarlo y construirlo con ayuda de IA, y el trabajo de cada fase.

![El escritorio de LUCIUS de día: la barra Cénit arriba, el gestor de archivos con sus barras de cristal y las preferencias, con las tres luces a la izquierda, y el dock Nimbo con los iconos en 3D](docs/capturas/escritorio-dia.webp)

*LUCIUS de verdad, el 23-12-2026: capturas de la prueba en una máquina virtual que la CI hace en cada cambio.*

| | |
|---|---|
| ![La pantalla de arranque: el Eclipse sobre un fondo índigo](docs/capturas/arranque.webp) | ![El asistente del primer arranque, con las tarjetas de Día y Noche](docs/capturas/primer-arranque.webp) |
| Al encender | La primera vez: Día o Noche |
| ![El escritorio de noche, con el gestor de archivos delante de la terminal de cristal](docs/capturas/escritorio-noche.webp) | ![La barra de Uriel, con una petición escrita, sobre las ventanas](docs/capturas/barra-de-uriel.webp) |
| De noche | La barra de Uriel, con Super + U |
| ![El menú del escritorio, de cristal, sobre el Cielo de noche](docs/capturas/menu-de-cristal.webp) | ![La pantalla de bloqueo, con la hora y el campo de la contraseña](docs/capturas/bloqueo.webp) |
| Un menú de cristal | Al volver |

## Estado

**Fase 1 · Alba en curso** (la Fase 0 se aprobó el 21-12-2026). La CI construye la imagen de LUCIUS, la arranca en una máquina virtual y recorre su escritorio, que ya tiene su tema, sus iconos y la barra de Uriel. Falta publicarla y firmarla. Dónde estamos, qué falta y qué necesito de ti: [docs/ESTADO.md](docs/ESTADO.md).

## Archivos

| Archivo | Para qué sirve |
|---|---|
| [prompts/LUCIUS_PROMPT_MAESTRO.md](prompts/LUCIUS_PROMPT_MAESTRO.md) | La especificación completa y el acuerdo de trabajo con la IA. Se pega entero. |
| [prompts/LUCIUS_PROMPTS_POR_FASE.md](prompts/LUCIUS_PROMPTS_POR_FASE.md) | Prompts cortos para avanzar fase a fase, más tres extras (revisión, errores, iconos). |
| [prompts/LUCIUS_PROMPT_ASISTENTE_IA.md](prompts/LUCIUS_PROMPT_ASISTENTE_IA.md) | La especificación del asistente Uriel: ve la pantalla, actúa y funciona gratis. |
| [AGENTS.md](AGENTS.md) | Cómo se reparten el trabajo los dos agentes de IA: Claude Code (sistema, Uriel e integración) y Gemini en Antigravity (diseño y experiencia). |
| [prompts/LUCIUS_PROMPT_GEMINI.md](prompts/LUCIUS_PROMPT_GEMINI.md) | El prompt que se pega en Antigravity para que Gemini empiece su carril. |
| [docs/ESTADO.md](docs/ESTADO.md) | Dónde está el proyecto, para retomarlo en cualquier conversación. |
| [docs/VISION.md](docs/VISION.md) | La visión en diez líneas y los supuestos. |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Las capas del sistema y sus componentes, con diagramas. |
| [docs/INSPIRACION-MACOS.md](docs/INSPIRACION-MACOS.md) | Lo mejor de macOS (diseño, funciones y optimización) y cómo llega a LUCIUS. |
| [docs/adr/](docs/adr/README.md) | Las decisiones de arquitectura, empezando por la base del sistema (ADR-001). |
| [design/aurea/](design/aurea/README.md) | El lenguaje de diseño Áurea: tokens Día y Noche, contraste y vista previa. |
| [design/marca/](design/marca/README.md) | El Eclipse: el símbolo, el nombre y el icono de LUCIUS. |
| [design/aurea/v1/](design/aurea/v1/README.md) | Áurea v1 «Luz y cristal»: las primeras maquetas, los iconos y los Cielos en 3D. |
| [docs/diseno/TEMA.md](docs/diseno/TEMA.md) | Cómo se convierte el diseño en el escritorio de verdad, sobre KDE Plasma. |
| [pruebas/](pruebas/README.md) | Las diez pruebas de rendimiento de LUCIUS frente a Windows, con una sola orden. Todavía no se han hecho en ningún PC. |
| [docs/rendimiento/PLAN.md](docs/rendimiento/PLAN.md) | Qué se cambiaría para que LUCIUS sea más rápido, en qué orden y qué medida decide cada cambio. |
| [docs/ESTRUCTURA.md](docs/ESTRUCTURA.md) | Cómo se organiza el repositorio y en qué fase aparece cada parte. |
| [docs/fases/FASE-1-ALBA.md](docs/fases/FASE-1-ALBA.md) | El plan de la Fase 1, con sus criterios de aceptación y el progreso. |
| [docs/asistente/PLAN.md](docs/asistente/PLAN.md) | El plan del asistente Uriel, con sus preguntas; el avance, en [PROGRESO.md](docs/asistente/PROGRESO.md). |
| [shell/uriel/](shell/uriel/README.md) | La barra de Uriel: cómo se abre, cómo se prueban sus estados y cómo se conecta. |
| [docs/enlace/PLAN.md](docs/enlace/PLAN.md) | El plan para enviar archivos entre LUCIUS, iPhone, Mac y Android. |
| [docs/nube/PLAN.md](docs/nube/PLAN.md) | El plan para usar LUCIUS en un PC en la nube. |
| [docs/guias/clave-de-firma.md](docs/guias/clave-de-firma.md) | Cómo crear la clave que firma las imágenes (una sola vez, en tu PC). |
| [image/](image/Containerfile) | La receta de la imagen del sistema y los scripts que corren al construirla. |
| [CHANGELOG.md](CHANGELOG.md) | Los cambios de cada fase y, más adelante, de cada versión. |

## Cómo usarlo

**Con Claude Code, para seguir construyéndolo:** abre este repositorio y escribe:

> Lee prompts/LUCIUS_PROMPT_MAESTRO.md y docs/ESTADO.md y continúa donde lo dejamos.

**Con Gemini en Antigravity, para el diseño:** abre este repositorio y pega el prompt de [prompts/LUCIUS_PROMPT_GEMINI.md](prompts/LUCIUS_PROMPT_GEMINI.md). Antigravity carga solo las reglas de `AGENTS.md` y `GEMINI.md`.

**Con Claude en la web o en la app:** crea un proyecto llamado LUCIUS, pega el prompt maestro en sus instrucciones (o como primer mensaje) junto con `docs/ESTADO.md`, elige el modelo más capaz que tengas disponible y avanza con los prompts por fase cuando apruebes cada entrega.

**Para comprobar los tokens de diseño** (en tu PC o en el contenedor, desde la raíz del repositorio, con Python 3.9 o posterior):

```bash
python3 tools/check_contrast.py
python3 -m unittest discover -s tools -v
```

Si todo va bien, el primero termina con `Theme parity: ok` y el segundo con `OK`.

## Decisiones clave

- **Kernel Linux:** el único camino realista para soportar el hardware actual; es lo que hacen SteamOS, ChromeOS y Android.
- **Fedora Atomic + KDE Plasma con bootc:** sistema inmutable con actualizaciones atómicas y vuelta atrás, y el escritorio más personalizable, transformado en el escritorio propio de LUCIUS. Detalle y alternativas en el [ADR-001](docs/adr/ADR-001-base-del-sistema.md) (aceptado).
- **Windows:** juegos y apps con Proton y Wine; lo que no funcione (Adobe, juegos con antitrampas de kernel) mediante una máquina virtual integrada o doble arranque.
- **Imágenes firmadas:** cada imagen se firma con cosign y el sistema instalado comprueba la firma antes de actualizarse ([ADR-002](docs/adr/ADR-002-firma-de-imagenes.md)).
- **Diseño propio (lenguaje Áurea):** macOS es la inspiración principal, sin copiar recursos ni marcas de Apple o Microsoft ([qué se toma de macOS](docs/INSPIRACION-MACOS.md)).
