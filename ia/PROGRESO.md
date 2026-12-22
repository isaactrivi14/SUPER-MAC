# Progreso del laboratorio de IA en Kaggle

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y las reglas, en [ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md).

## Estado

| Fase | Qué | Esfuerzo recomendado | Estado |
|---|---|---|---|
| K0 | Plan del laboratorio, verificación de cuota Kaggle y dependencias | high | ✅ Propuesta lista el 21-12-2026 en `gemini/ia`; espera tu aprobación |
| K1 | Estructura de `ia/`, suite sintética v0 y validador de métricas | high | Pendiente |
| K2 | Evaluación base en Kaggle (`GPU T4 x2`) de los candidatos de la sección 7.6 | high | Pendiente |
| K3 | Decisión y, si compensa, ajuste fino QLoRA | xhigh | Pendiente |
| K4 | Exportación GGUF para Ollama y validación post-cuantización | high | Pendiente |
| K5 | Entrega de resultados/modelos a Claude Code y alineación con A2/A4 | medium | Pendiente |

## Registro de resultados

Todavía no se ha ejecutado ningún experimento en Kaggle. Cuando arranquen K2–K4, cada entrada añadirá fecha, GPU, modelo (y hash/revisión), versión del código, semilla y cifras reproducibles.

## K0 · Plan del laboratorio de IA — 21-12-2026

Se redacta el plan completo del laboratorio de IA en Kaggle sin lanzar ningún notebook ni descargar modelos, siguiendo [ADR-004](../docs/adr/ADR-004-uriel-coste-cero.md) y [ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md).

- **Qué cambió:**
  - `ia/PLAN.md`, nuevo: métricas de calidad y velocidad relativa para los candidatos de la sección 7.6 (`Qwen3.5 0.8B/2B/4B/9B` y `Gemma 4 E2B/E4B/26B A4B`, más la propuesta opcional de `Gemma 4 12B Unified`); flujo reproducible con notebooks privados y datos 100 % sintéticos; criterio cuantitativo de cuándo compensa afinar y flujo de vuelta a GGUF/Ollama; guía paso a paso de Kaggle (válida desde el móvil) con los límites verificados a 21-12-2026; fases K1–K5; entregas con Claude Code; dependencias con licencias; y cinco preguntas con recomendación (incluyendo el dilema de ubicación del token frente a ADR-006).
  - `ia/PROGRESO.md`, nuevo (este archivo).
- **Datos de Kaggle verificados el 21-12-2026:**
  - **Retirada de la P100:** Kaggle retiró la NVIDIA Tesla P100 el **15-09-2026**. La GPU gratuita actual es **`GPU T4 x2`** (dos tarjetas separadas de 16 GB VRAM cada una; los modelos > 16 GB como `Gemma 4 26B A4B` deben repartirse entre ambas).
  - **Cuota:** ~30 h/semana de GPU (reinicio sábados 00:00 UTC) y ~20 h/semana de `TPU v5e-8`; sesiones de hasta 12 h en GPU, 4 CPU, ~29–30 GB RAM, 20 GB en `/kaggle/working` y hasta 200 GB en datasets privados.
  - **Tokens de API:** Kaggle distingue hoy el nuevo token (`KGAT_...`, en *Settings → API Tokens → Generate New Token*) y la credencial clásica `kaggle.json` (*Legacy API Credentials*). Ambos quedan prohibidos en el chat y en el repositorio (`.gitignore` ya ignora `kaggle.json` y `.kaggle/`).
  - **Licencias verificadas:** `Qwen3.5` (0.8B, 2B, 4B, 9B) y `Gemma 4` (E2B, E4B, 12B, 26B A4B) publicados bajo **Apache 2.0**.
- **Cómo probarlo:** es solo documentación en `ia/`. No modifica `services/` ni la imagen.
- **Pruebas:** `python3 tools/check_links.py` (enlaces internos) y `reuse lint` (licencias según `REUSE.toml`, donde `ia/**` hereda `GPL-3.0-or-later`).
- **Limitaciones:** no se ha comprobado el entorno real de Kaggle ni las cuotas específicas de la cuenta del responsable (falta cuenta verificada por SMS y decidir dónde vive el token). Tampoco hay aún datos del PC del responsable ni el formato definitivo AT-SPI de A2.2.
- **Siguiente paso:** tras tu aprobación y respuestas a las cinco preguntas de [PLAN.md](PLAN.md#8-preguntas-para-el-responsable-máximo-5), empezar **K1 · Estructura y suite sintética v0** con nivel de esfuerzo **high**.

## Cómo retomar

En Antigravity, en la rama `gemini/ia`: «Lee AGENTS.md y GEMINI.md, revisa GitHub y continúa donde lo dejamos».
