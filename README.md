# LUCIUS

Sistema operativo para creadores: el diseño y la fluidez de Mac, la libertad y la compatibilidad de Windows, y **Uriel**, un asistente de IA que funciona con el modelo que elijas (Claude por defecto). Su nombre viene del latín *lux*, “luz”, y su identidad es angelical.

Este repositorio empieza con el **prompt maestro** para diseñarlo y construirlo con ayuda de IA.

## Archivos

| Archivo | Para qué sirve |
|---|---|
| [prompts/LUCIUS_PROMPT_MAESTRO.md](prompts/LUCIUS_PROMPT_MAESTRO.md) | La especificación completa y el acuerdo de trabajo con la IA. Se pega entero. |
| [prompts/LUCIUS_PROMPTS_POR_FASE.md](prompts/LUCIUS_PROMPTS_POR_FASE.md) | Prompts cortos para avanzar fase a fase, más tres extras (revisión, errores, iconos). |

## Cómo usarlo

**Con Claude Code, para construirlo:** abre este repositorio y escribe:

> Lee prompts/LUCIUS_PROMPT_MAESTRO.md y haz tu primera tarea (Fase 0 · Génesis).

**Con Claude en la web o en la app:** crea un proyecto llamado LUCIUS, pega el prompt maestro en sus instrucciones (o como primer mensaje), elige el modelo más capaz que tengas disponible y avanza con los prompts por fase cuando apruebes cada entrega.

## Decisiones clave

- **Kernel Linux:** el único camino realista para soportar el hardware actual; es lo que hacen SteamOS, ChromeOS y Android.
- **Fedora Atomic + KDE Plasma con bootc:** sistema inmutable con actualizaciones atómicas y vuelta atrás, y el escritorio más personalizable, transformado en el escritorio propio de LUCIUS.
- **Windows:** juegos y apps con Proton y Wine; lo que no funcione (Adobe, juegos con antitrampas de kernel) mediante una máquina virtual integrada o doble arranque.
- **Diseño propio (lenguaje Áurea):** inspirado en macOS, sin copiar recursos ni marcas de Apple o Microsoft.

## Nota para la fase de Uriel

Para probar Uriel con Claude necesitarás credenciales de Claude Console: `ant auth login` (inicio de sesión en el navegador) o, si lo prefieres, una clave API. Ejecútalo tú en tu terminal y no pegues claves en el chat. Si Claude Code te avisa de que su propio `/login` está caducando o ha caducado, ejecuta `/login` antes de seguir: si no, Claude Code puede pasar a usar esa sesión de Console sin preguntar, lo que envía la conversación a esa organización y la factura allí.
