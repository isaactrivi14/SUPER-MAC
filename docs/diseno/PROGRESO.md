# Progreso de diseño y experiencia (Áurea)

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y la fuente de verdad actual de los tokens, en [Áurea v0](../../design/aurea/README.md).

## Estado

| Fase | Qué | Esfuerzo recomendado | Estado |
|---|---|---|---|
| D0 | Plan de diseño, inventario y crítica honesta de Áurea v1 | high | ✅ Propuesta lista el 21-12-2026 en `gemini/diseno`; espera tu aprobación |
| D1 | Cierre de Áurea v1 y migración a tokens (`design/aurea/tokens/`) | high | Pendiente |
| D2 | Marca y piezas de escritorio de la Fase 1 (E4, E6 y E7) | high | Pendiente |
| D3 | Arranque, login, cursores Pluma, iconos, sonidos y 4 Cielos (E8 y E9) | high | Pendiente |
| D4 | Experiencia de Uriel: todos los estados en Día, Noche y Sólido (entrega #2 · A5) | high | Pendiente |
| D5 | Prototipos del escritorio de la Fase 2 · Cielo | high | Pendiente |
| D6 | Revisión visual de las capturas de la VM e iteración (CA5) | medium | Pendiente |

## D0 · Plan de diseño, inventario y crítica de Áurea v1 — 21-12-2026

Se redacta el plan completo del carril de diseño y experiencia sin modificar todavía ningún token ni crear diseños nuevos, atendiendo al arranque del proyecto y a la entrega abierta [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2).

- **Qué cambió:**
  - `docs/diseno/PLAN.md`, nuevo: inventario exacto de Áurea v0 (fuente de verdad: 239 tokens resueltos por tema, 100 pares de contraste, 0 fallos) y Áurea v1 (propuesta: 5 maquetas, 13 iconos 3D, 2 Cielos); crítica honesta con macOS 26/27 como listón basada en la inspección directa de las capturas WebP, iconos y Cielos; huecos para Fase 1 (E4, E6–E9, CA5), Fase 2 y entrega #2 (Uriel A5); fases D1–D6; entregas entre carriles; dependencias propuestas con licencia; y cinco preguntas con recomendación.
  - `docs/diseno/PROGRESO.md`, nuevo (este archivo).
- **Cómo probarlo:** es solo documentación en `docs/diseno/` (licencia `CC-BY-SA-4.0` según `REUSE.toml`). No cambia tokens ni la imagen.
- **Pruebas:** `python3 tools/check_links.py` (enlaces internos) y comprobación de estructura antes de subir; `reuse lint` se verifica en local si está instalado o en la CI («Comprobaciones»).
- **Resultados:** inspección visual completada sobre las cinco capturas de `design/aurea/v1/capturas/` y sobre `uriel.webp`, `arca.webp`, `eden.webp`, `cielo-alba.webp` y `cielo-noche.webp`. Detectadas incoherencias concretas (p. ej., `Alt + Espacio` en el widget de Uriel frente a `Super + Espacio`/`Super + U`, aureola de `uriel.webp` pegada a la esfera, `cielo-noche.webp` demasiado cálido, logotipo aún provisional en `inicio-de-sesion.webp`, ruido en refracción de `cielo-alba.webp` y ausencia de indicadores de app abierta en Nimbo).
- **Limitaciones:** no se ha modificado ningún token ni se ha ejecutado `aurea3d.py` ni el prototipo de Uriel porque la tarea actual es solo planificar y esperar aprobación.
- **Siguiente paso:** tras tu aprobación y respuestas a las cinco preguntas de [PLAN.md](PLAN.md#7-preguntas-para-el-responsable-máximo-5), empezar **D1 · Cierre de Áurea v1 y tokens** con nivel de esfuerzo **high**.

## Cómo retomar

En Antigravity, en la rama `gemini/diseno`: «Lee AGENTS.md y GEMINI.md, revisa GitHub y continúa donde lo dejamos».
