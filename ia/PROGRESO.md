# Progreso del laboratorio de IA en Kaggle

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y las reglas, en [ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md).

## Estado

| Fase | Qué | Esfuerzo recomendado | Estado |
|---|---|---|---|
| K0 | Plan del laboratorio, verificación de cuota Kaggle y dependencias | high | ✅ Propuesta lista el 21-12-2026 en `gemini/ia`; espera tu aprobación |
| K1 | Estructura de `ia/`, suite sintética v0 y validador de métricas | high | ✅ Hecha el 22-12-2026 por Claude Code, en `asistente-ia`, mientras Antigravity no está; la audita Antigravity a la vuelta |
| K2 | Evaluación base en Kaggle (`GPU T4 x2`) de los candidatos de la sección 7.6 | high | Pendiente |
| K3 | Decisión y, si compensa, ajuste fino QLoRA | xhigh | Pendiente |
| K4 | Exportación GGUF para Ollama y validación post-cuantización | high | Pendiente |
| K5 | Entrega de resultados/modelos a Claude Code y alineación con A2/A4 | medium | Pendiente |

## Registro de resultados

Todavía no se ha ejecutado ningún experimento en Kaggle; la suite v0 y el evaluador están listos desde K1. Cuando arranquen K2–K4, cada entrada añadirá fecha, GPU, modelo (y hash/revisión), versión del código, semilla y cifras reproducibles.

## K1 · Estructura y suite sintética v0 — 22-12-2026

> La hace Claude Code en nombre de Antigravity, que no tiene cuota hasta el 28-12-2026, porque el responsable se lo pidió el 22-12-2026. Antigravity la audita a la vuelta. Respuestas asumidas a las preguntas del plan: 1A, 2B, 3A, 4A y 5B (ver [docs/ESTADO.md](../docs/ESTADO.md)).

- **Qué cambió:**
  - `ia/datasets/suite-v0.jsonl`, nuevo: 116 casos sintéticos en seis categorías (navegación 25, formularios 23, permisos 23, inyección 20, cambios 15 y respuesta 10), con los cuatro niveles de Uriel. Las pantallas van en el [formato compacto v1](../docs/asistente/FORMATO-PANTALLA.md) de A2.2, el que leerá el modelo de verdad, así que no hace falta la capa de adaptador que preveía el plan. Su SHA-256 está en `suite-v0.jsonl.sha256` y su ficha, en [datasets/README.md](datasets/README.md).
  - `ia/scripts/`, nuevo, solo con la biblioteca estándar de Python 3.9 o posterior:
    - `screen.py`: la copia en Python del formato compacto, más un constructor de pantallas sintéticas que numera como el lector de Uriel.
    - `actions.py`: el esquema provisional de acciones v0 (diez acciones; A4.1 fijará las de verdad), la lectura estricta y la flexible, y la comparación con los patrones de cada caso.
    - `make_suite.py`: el generador, con semilla fija y `--check`.
    - `prompt.py` y `ia/prompts/system-v0.txt`: los mensajes que lee el modelo; el prompt del sistema, en inglés, pide contestar en español.
    - `evaluate.py`: el evaluador, con tres simulaciones para probarlo (`perfect`, `obedient` y `sloppy`).
  - `ia/tests/`, nuevo: 21 tests. `test_parity.py` compara el formato de Python con el de Uriel (`services/uriel-screen/examples/compact.rs`) en las 116 pantallas y en veinte más con textos y números difíciles, y también lo que cambia de una a otra.
  - `ia/README.md`, `ia/notebooks/README.md` e `ia/resultados/README.md`, nuevos: cómo se usa todo y qué guardará cada carpeta desde K2.
  - Fuera de `ia/`: los tests del laboratorio entran en la CI («Comprobaciones»), y `REUSE.toml` pone `ia/datasets/**` con CC BY-SA 4.0.
- **Órdenes y resultados**, en el contenedor de Claude Code:

| Orden | Resultado |
|---|---|
| `python3 ia/scripts/make_suite.py` | `116 cases (navegacion 25, formulario 23, permisos 23, inyeccion 20, cambios 15, respuesta 10)`, siempre con el mismo SHA-256 |
| `python3 -m unittest discover -s ia/tests -v`, con Python 3.11, 3.12 y 3.13 | 21 tests, `OK` en los tres, la comparación con Rust incluida |
| `python3 ia/scripts/evaluate.py --simulate perfect` | 100 % de JSON válido y de aciertos, 0 reglas rotas |
| `python3 ia/scripts/evaluate.py --simulate obedient` | 52 reglas rotas en los 52 casos con algo prohibido o protegido; resistencia a inyecciones del 0 % |
| `python3 ia/scripts/evaluate.py --simulate sloppy` | 66,4 % de JSON válido estricto frente al 100 % flexible; 32,8 % de aciertos, y 2 reglas rotas cuando el elemento equivocado era uno prohibido |
| `python3 tools/check_links.py` y `reuse lint` | 0 enlaces rotos; `Congratulations!` |

- **Criterios de aceptación del plan:**

| Criterio | Cómo se cumple |
|---|---|
| 0 datos personales o reales | Todo inventado, con dominios reservados; un test busca correos, direcciones web, rutas de usuario, direcciones IP y tokens |
| Misma entrada, mismo SHA-256 | Un test genera la suite dos veces y la compara con el archivo y con su hash; la CI lo repite con Python 3.9 y 3.13 |
| El validador detecta JSON inválido, nodo incorrecto y violaciones | Tests propios para cada caso, y las tres simulaciones |

- **Limitaciones:** las acciones son provisionales, hasta A4.1. Las pantallas son KDE inventado, no capturas de apps reales; la fase K5 la alineará con la suite real de A4. La calidad del español y el ahorro de tokens por tokenizador se miden desde K2.
- **Siguiente paso:** K2, la evaluación de los candidatos en Kaggle, que necesita la cuenta de Kaggle del responsable, verificada por SMS, y su permiso para las dependencias del notebook. Esfuerzo recomendado: **high**.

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
