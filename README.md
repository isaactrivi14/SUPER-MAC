# LUCIUS

Sistema operativo para creadores: el diseño y la fluidez de Mac, la libertad y la compatibilidad de Windows, y **Uriel**, un asistente de IA que funciona con el modelo que elijas (Claude por defecto). Su nombre viene del latín *lux*, “luz”, y su identidad es angelical.

Este repositorio contiene el **prompt maestro** para diseñarlo y construirlo con ayuda de IA, y el trabajo de cada fase.

![Maqueta de Áurea Día: barra Cénit, menú de cristal, una ventana, una notificación de Uriel y el dock Nimbo](design/aurea/preview/dia.png)

*Maqueta generada a partir de los tokens de diseño Áurea v0. Todavía no es el sistema real.*

## Estado

**Fase 0 · Génesis entregada, pendiente de aprobación.** La Fase 1 · Alba, la primera imagen arrancable, está planificada. Dónde estamos, qué falta y las preguntas abiertas: [docs/ESTADO.md](docs/ESTADO.md).

## Archivos

| Archivo | Para qué sirve |
|---|---|
| [prompts/LUCIUS_PROMPT_MAESTRO.md](prompts/LUCIUS_PROMPT_MAESTRO.md) | La especificación completa y el acuerdo de trabajo con la IA. Se pega entero. |
| [prompts/LUCIUS_PROMPTS_POR_FASE.md](prompts/LUCIUS_PROMPTS_POR_FASE.md) | Prompts cortos para avanzar fase a fase, más tres extras (revisión, errores, iconos). |
| [docs/ESTADO.md](docs/ESTADO.md) | Dónde está el proyecto, para retomarlo en cualquier conversación. |
| [docs/VISION.md](docs/VISION.md) | La visión en diez líneas y los supuestos. |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Las capas del sistema y sus componentes, con diagramas. |
| [docs/adr/](docs/adr/README.md) | Las decisiones de arquitectura, empezando por la base del sistema (ADR-001). |
| [design/aurea/](design/aurea/README.md) | El lenguaje de diseño Áurea: tokens Día y Noche, contraste y vista previa. |
| [docs/ESTRUCTURA.md](docs/ESTRUCTURA.md) | Cómo se organiza el repositorio y en qué fase aparece cada parte. |
| [docs/fases/FASE-1-ALBA.md](docs/fases/FASE-1-ALBA.md) | El plan de la Fase 1, con sus criterios de aceptación. |
| [CHANGELOG.md](CHANGELOG.md) | Los cambios de cada fase y, más adelante, de cada versión. |

## Cómo usarlo

**Con Claude Code, para seguir construyéndolo:** abre este repositorio y escribe:

> Lee prompts/LUCIUS_PROMPT_MAESTRO.md y docs/ESTADO.md y continúa donde lo dejamos.

**Con Claude en la web o en la app:** crea un proyecto llamado LUCIUS, pega el prompt maestro en sus instrucciones (o como primer mensaje) junto con `docs/ESTADO.md`, elige el modelo más capaz que tengas disponible y avanza con los prompts por fase cuando apruebes cada entrega.

**Para comprobar los tokens de diseño** (en tu PC o en el contenedor, desde la raíz del repositorio, con Python 3.9 o posterior):

```bash
python3 tools/check_contrast.py
python3 -m unittest discover -s tools -v
```

Si todo va bien, el primero termina con `Theme parity: ok` y el segundo con `OK`.

## Decisiones clave

- **Kernel Linux:** el único camino realista para soportar el hardware actual; es lo que hacen SteamOS, ChromeOS y Android.
- **Fedora Atomic + KDE Plasma con bootc:** sistema inmutable con actualizaciones atómicas y vuelta atrás, y el escritorio más personalizable, transformado en el escritorio propio de LUCIUS. Detalle y alternativas en el [ADR-001](docs/adr/ADR-001-base-del-sistema.md) (propuesto).
- **Windows:** juegos y apps con Proton y Wine; lo que no funcione (Adobe, juegos con antitrampas de kernel) mediante una máquina virtual integrada o doble arranque.
- **Diseño propio (lenguaje Áurea):** inspirado en macOS, sin copiar recursos ni marcas de Apple o Microsoft.

## Nota para la fase de Uriel

Para probar Uriel con Claude necesitarás credenciales de Claude Console: `ant auth login` (inicio de sesión en el navegador) o, si lo prefieres, una clave API. Ejecútalo tú en tu terminal y no pegues claves en el chat. Si Claude Code te avisa de que su propio `/login` está caducando o ha caducado, ejecuta `/login` antes de seguir: si no, Claude Code puede pasar a usar esa sesión de Console sin preguntar, lo que envía la conversación a esa organización y la factura allí.
