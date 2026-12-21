# Progreso del asistente Uriel

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y la especificación, en [el prompt del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md).

## Estado

| Fase | Qué | Estado |
|---|---|---|
| A0 | Auditoría y plan | ✅ Aprobada el 21-12-2026 |
| A1 | Modelo local, `uriel ask` y `uriel bench` | En curso, en la rama `asistente-ia` |
| A2 | Percepción viva | Pendiente |
| A3 | Control y seguridad | Pendiente |
| A4 | Bucle rápido y herramientas (demo del MVP) | Pendiente |
| A5 | Panel y overlay | Pendiente |
| A6 | Nube gratuita opcional | Pendiente |
| A7 | Habilidades aprendidas y Live API | Pendiente |
| A8 | Voz | Pendiente |
| A9 | Extras | Pendiente; te consulto antes |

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

En Claude Code, en este repositorio: «Lee `prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`, `docs/asistente/PLAN.md` y `docs/asistente/PROGRESO.md`, y continúa donde lo dejamos».
