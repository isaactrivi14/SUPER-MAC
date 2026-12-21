# Progreso del asistente Uriel

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y la especificación, en [el prompt del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md).

## Estado

| Fase | Qué | Estado |
|---|---|---|
| A0 | Auditoría y plan | ✅ Entregada el 21-12-2026. **Espera tu aprobación** |
| A1 | Modelo local y `uriel ask` | Pendiente |
| A2 | Percepción | Pendiente |
| A3 | Control y seguridad | Pendiente |
| A4 | Bucle del agente y herramientas (demo del MVP) | Pendiente |
| A5 | Panel y overlay | Pendiente |
| A6 | Nube gratuita opcional | Pendiente |
| A7 | Tiempo real y habilidades aprendidas | Pendiente |
| A8 | Voz | Pendiente |
| A9 | Extras | Pendiente; te consulto antes |

## A0 · Auditoría y plan — 21-12-2026

- **Qué cambió:** `docs/asistente/PLAN.md` y este archivo, nuevos. La especificación está, sin cambios, en `prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`. ESTADO, CHANGELOG, ESTRUCTURA y ARQUITECTURA la mencionan.
- **Cómo probarlo:** no hay nada que arrancar, porque es solo documentación y la imagen no cambia. La referencia es la prueba de arranque del commit `2e8fbea` (ejecución 50852821229 del workflow «Imagen»): arrancó hasta la sesión gráfica sin unidades fallidas.
- **Pruebas:** `python3 tools/check_links.py` (enlaces y anclas de la documentación) y `reuse lint` (licencias), en verde.
- **Métricas:** ninguna todavía. Los tokens se miden desde A1 y la suite de evaluación llega en A4.
- **Limitaciones:** desde el entorno de Claude Code no se abren varias webs oficiales (Hugging Face, Google, OpenRouter, Ollama y KDE). Sus datos vienen del buscador, están marcados así en las fuentes del plan y se vuelven a leer antes de la fase que los necesita.
- **Siguiente paso:** tus respuestas a las cinco preguntas del plan. Con ellas escribo el ADR-004 y el ADR-005 y, si apruebas el plan, empiezo A1.1.

## Cómo retomar

En Claude Code, en este repositorio: «Lee `prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`, `docs/asistente/PLAN.md` y `docs/asistente/PROGRESO.md`, y continúa donde lo dejamos».
