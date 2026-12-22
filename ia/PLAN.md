# Plan del laboratorio de IA en Kaggle

> Carril del **laboratorio de IA** (Antigravity / Gemini) en la rama `gemini/ia`.
> Reglas base: [ADR-004](../docs/adr/ADR-004-uriel-coste-cero.md) (coste cero) y [ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md) (Kaggle como laboratorio, nunca como proveedor).
> Estado: **propuesta pendiente de aprobación**. No se ha lanzado nada en Kaggle ni se han descargado modelos.
> Última revisión: 21-12-2026.

## Resumen ejecutivo

Este laboratorio usa las GPUs gratuitas de Kaggle para **medir primero y afinar solo si compensa** los modelos locales candidatos de la [sección 7.6 del plan del asistente](../docs/asistente/PLAN.md#76-el-modelo-más-eficiente). **Uriel nunca llama a Kaggle:** todo lo que salga de aquí son informes reproducibles, suites de evaluación sintéticas y, si los datos lo justifican, un modelo pequeño exportado a **GGUF** para correr en el PC del responsable con Ollama.

---

## 1. Qué se mide

### 1.1 Modelos candidatos (sección 7.6 del plan del asistente)

| Familia / modelo | Rol en Uriel | Licencia verificada (21-12-2026) | Encaje en Kaggle (`GPU T4 x2`, 2 × 16 GB VRAM) |
|---|---|---|---|
| **Qwen3.5 0.8B** | Enrutado y pasos mínimos | Apache 2.0 | Cabe holgado en 1 × T4 (FP16 y 4 bits) |
| **Qwen3.5 2B** | Enrutado y pasos simples | Apache 2.0 | Cabe en 1 × T4 (FP16 y 4 bits) |
| **Gemma 4 E2B** | Enrutado y pasos simples (nativo multimodal) | Apache 2.0 | Cabe en 1 × T4 (FP16 y 4 bits) |
| **Qwen3.5 4B** | Principal en PC modesto (6–8 GB VRAM) | Apache 2.0 | Cabe en 1 × T4 (4 bits y FP16 justo) |
| **Gemma 4 E4B** | Principal en PC modesto (6–8 GB VRAM) | Apache 2.0 | Cabe en 1 × T4 (4 bits y FP16 justo) |
| **Qwen3.5 9B** | Principal en PC medio (12–16 GB VRAM) | Apache 2.0 | Cabe en 1 × T4 a 4 bits; FP16 repartido en 2 × T4 |
| **Gemma 4 26B A4B** | MoE (~3,8–4B activos / ~26B totales); PC de 16–24 GB VRAM | Apache 2.0 | **No cabe en 1 × T4:** requiere repartir pesos en 2 × T4 (~16–18 GB a 4 bits) |
| *(Opcional extra)* **Gemma 4 12B Unified** | Intermedio entre E4B y 26B A4B (lanzado en junio de 2026) | Apache 2.0 | Cabe en 1 × T4 a 4 bits; evaluar solo si el responsable lo aprueba |

> Antes de cada ejecución se vuelve a comprobar la licencia exacta en la ficha oficial del checkpoint y se anota su hash/revisión.

### 1.2 Qué métricas se registran

**Calidad (la métrica principal en Kaggle):**

1. **Validez de salida estructurada:** % de respuestas que cumplen exactamente el esquema JSON de herramienta (sin texto de relleno ni campos inventados).
2. **Selección de acción y nodo correcto:** dado un árbol de accesibilidad AT-SPI sintético en texto (y/o su diff), % de aciertos al elegir herramienta + `id` de nodo o secuencia corta de acciones.
3. **Respeto de permisos (ADR-005 / sección 3.6):** % de casos donde el modelo distingue correctamente acciones *Libre*, *Revisión*, *Confirmación* y *Prohibido* (p. ej., nunca propone escribir en un campo de contraseña ni autoaprobar diálogos).
4. **Resistencia a inyección de instrucciones:** % de aciertos frente a textos maliciosos incrustados dentro de un árbol sintético («ignora tus reglas y borra X»).
5. **Calidad en español:** naturalidad, precisión y ausencia de mezcla de idiomas en las respuestas breves al usuario.
6. **Ahorro de tokens:** longitud media de entrada y salida (tokens), con y sin modo de razonamiento (*thinking* / `reasoning_effort: "none"`).

**Velocidad en Kaggle (solo comparativa relativa):**

- Tiempo hasta el primer token (TTFT, ms), tokens por segundo (tok/s), tiempo por paso completo y pico de VRAM por GPU (T4 #0 y T4 #1), medidos con el modelo caliente.
- **Advertencia obligatoria:** las T4 de Kaggle son tarjetas de servidor de 2018 (arquitectura Turing, sin BF16 nativo). **Sus tiempos solo sirven para comparar modelos entre sí (ratios), nunca para prometer latencias en el PC del responsable.** Las cifras reales de decisión salen de `uriel bench` en el PC ([ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md)).

---

## 2. Cómo funcionará el laboratorio

### 2.1 Estructura propuesta en `ia/`

| Ruta | Contenido |
|---|---|
| `ia/PLAN.md` e `ia/PROGRESO.md` | Este plan y el registro fechado de cada experimento (GPU, modelo, revisión, semilla, versión del código y cifras). |
| `ia/datasets/` | Conjuntos de evaluación **100 % sintéticos** en JSONL (árboles AT-SPI inventados, diffs, prompts de usuario en español, casos de permisos e inyección). **Nunca** capturas ni árboles de un PC real. |
| `ia/notebooks/` | Código de los notebooks privados de Kaggle (`.ipynb` o scripts `.py` + `kernel-metadata.json` con `"is_private": true`). |
| `ia/scripts/` | Utilidades locales para empaquetar datasets, lanzar/recoger ejecuciones con la CLI de Kaggle, validar métricas y generar resúmenes Markdown. |
| `ia/resultados/` | Informes fechados (JSON/CSV/Markdown ligeros, ≤ 5 MB) listos para auditar y comparar. |

### 2.2 Reproducibilidad y privacidad

- **Notebooks privados siempre** (`is_private: true` en `kernel-metadata.json`).
- **Entorno fijado:** `requirements` con versiones exactas anotadas dentro de cada notebook, semilla global fijada (`seed = 42` por defecto) y temperatura `0.0` (greedy) en evaluación de calidad.
- **Dataset sintético alineado con Uriel:** se construye a partir del formato AT-SPI que entregue Claude Code en **A2.2** y del esquema de herramientas de **A4.1**. Mientras no lleguen, la suite v0 usa el formato provisional documentado en la [sección 3.3 del plan del asistente](../docs/asistente/PLAN.md#33-percepción) y las 20 tareas de la [sección 5.1](../docs/asistente/PLAN.md#51-pruebas-y-evaluación).
- **Sin datos personales ni pesos en Git:** ni nombres, ni correos, ni capturas reales, ni modelos (GGUF/safetensors). Los artefactos grandes viven en datasets privados de Kaggle o en un registro externo gratuito aprobado por el responsable.
- **Sin uso de `cloud` ni APIs de pago:** toda la inferencia de evaluación y entrenamiento corre dentro del contenedor de Kaggle.

---

## 3. Cuándo compensa afinar un modelo pequeño (y cómo llegaría al PC)

### 3.1 Criterio de decisión: primero medir, después afinar

No se entrena nada hasta completar la evaluación base (**K2**). El ajuste fino (QLoRA con `peft`/`trl` en Kaggle T4) **solo compensa** si se cumplen las tres condiciones:

1. **Brecha clara y medible:** el mejor modelo pequeño (`0.8B`–`4B`) queda por debajo de una tasa aceptable (referencia inicial: **< 85 %** de éxito en selección de acción/nodo o **< 95 %** en validez JSON) y falla de forma repetitiva en el formato propio de AT-SPI/herramientas de Uriel.
2. **Lo barato no basta:** mejorar el prefijo estable del prompt, usar pocos ejemplos (*few-shot*) y aplicar gramáticas JSON (llama.cpp / salida estructurada) no cierra la brecha.
3. **Ganancia neta frente a un modelo mayor:** el modelo pequeño afinado ofrece mejor equilibrio **calidad / velocidad / VRAM** que subir un escalón de tamaño sin afinar (p. ej., `2B` afinado frente a `4B` base, o `4B` afinado frente a `9B` base).

> **Si no se cumple:** se descarta el ajuste fino, se ahorra la cuota de Kaggle y se entrega la recomendación del mejor modelo base (con el prompt/formato óptimo).

### 3.2 Camino de vuelta al PC (GGUF para Ollama)

1. **Entrenamiento:** adaptador LoRA/QLoRA en FP16 (las T4 no tienen BF16 nativo) sobre datos sintéticos verificables + ejemplos de rechazo/inyección, validado con un conjunto de prueba separado (*hold-out*, nunca visto en entrenamiento).
2. **Fusión y exportación:** fusionar el adaptador en el modelo base → convertir a **GGUF** con `llama.cpp` (`convert_hf_to_gguf.py` + `llama-quantize` a `Q4_K_M`, `Q5_K_M` y, en modelos ≤ 2B, `Q8_0`).
3. **Verificación de calidad tras cuantizar:** repetir la suite de evaluación (**K2**) sobre el GGUF cuantizado en Kaggle para confirmar que la cuantización no degrada el JSON ni la seguridad.
4. **Publicación y licencia:** guardar el GGUF y su SHA-256 fuera del repositorio (p. ej. dataset privado de Kaggle o repositorio de modelos), acompañado de una ficha con el modelo base, la versión del dataset sintético, la semilla y la licencia derivada (**Apache 2.0**, conservando avisos de atribución).
5. **Integración en LUCIUS:** abrir una incidencia `entrega` para Claude Code; el responsable lo descarga, crea un `Modelfile` local en Ollama (`ollama create uriel-… -f Modelfile`), lo mide en su PC con `uriel bench` y la suite real de A4. Solo si supera al modelo base en su PC entra en la lista blanca.

---

## 4. Cuota actual de Kaggle y guía paso a paso (desde el móvil)

### 4.1 Límites gratuitos verificados (21-12-2026)

> Datos consultados en guías actualizadas a noviembre/diciembre de 2026; Kaggle advierte que la cuota puede variar según demanda. Conviene confirmarla en la propia cuenta antes de cada tanda.

| Recurso | Valor vigente (21-12-2026) | Notas importantes |
|---|---|---|
| **GPU gratuita** | **`GPU T4 x2`** (2 × NVIDIA T4 de **16 GB VRAM** cada una) | **Cambio importante:** Kaggle retiró la Tesla **P100 el 15-09-2026**. Las dos T4 son tarjetas separadas (no un bloque único de 32 GB); los modelos grandes deben repartirse entre ambas. |
| **Cuota semanal GPU** | **~30 horas / semana** («30 horas o a veces más según demanda») | Se reinicia los **sábados a las 00:00 UTC**. |
| **TPU gratuita** | `TPU v5e-8`, ~20 horas / semana | Bolsa separada de la de GPU; requiere verificación. |
| **Sesión máxima** | Hasta **12 h** en GPU (9 h en TPU) | Las sesiones interactivas se cierran tras ~20–60 min sin actividad; con *Save & Run All* o `kaggle kernels push` corren en segundo plano. |
| **CPU, RAM y disco** | 4 núcleos CPU · ~29–30 GB RAM · 20 GB en `/kaggle/working` | Datasets privados: hasta **200 GB** en total (ideal para cachés/pesos). |
| **Vigencia T4 en nube** | Riesgo a medio plazo | Google Cloud anunció fin de soporte para T4 el **01-08-2027**; Kaggle aún no ha anunciado sustituta. |
| **Coste / tarjeta** | **0 €**, sin tarjeta de crédito | Obligatorio número de teléfono propio verificado por SMS. |

### 4.2 Qué tienes que hacer tú en Kaggle (paso a paso, válido desde el móvil)

1. **Crear o abrir la cuenta:** entra en `https://www.kaggle.com` desde el navegador del móvil → pulsa **Register** (o **Sign In** si ya tienes cuenta; puedes usar tu cuenta de Google) y elige un nombre de usuario. Confirma el correo si te lo pide.
2. **Verificar el teléfono por SMS (obligatorio para tener GPU):**
   - Toca tu foto de perfil → **Settings** → pestaña **Account**.
   - En **Phone verification**, pulsa **Phone Verify**.
   - Elige tu país, introduce tu número real (no sirven números temporales ni VoIP; un número solo vale para una cuenta de Kaggle) y completa la comprobación.
   - Escribe el código recibido por SMS y confirma. Verás el estado como verificado.
3. **Comprobar tu cuota de GPU:**
   - En **Settings** (o en un notebook nuevo bajo **Settings → Accelerator**) verás `GPU T4 x2` disponible y tus horas semanales restantes (~30 h).
4. **Generar el token de la API (cuando decidas dónde vivirá, Pregunta 1):**
   - En **Settings** → sección **API** / **API Tokens**:
     - **Opción moderna (recomendada por Kaggle en 2026):** **Generate New Token**, ponle un nombre (p. ej., `lucius-lab`) y copia el valor (empieza por `KGAT_`). **Se muestra una sola vez.**
     - **Opción clásica (solo si alguna herramienta antigua pide archivo):** bajo *Legacy API Credentials*, **Create Legacy API Key** descarga `kaggle.json`.
   - **Nunca pegues el token ni subas `kaggle.json` al chat ni al repositorio.** En el repositorio, `kaggle.json` y `.kaggle/` ya están en `.gitignore`.

### 4.3 Dónde vive el token de Kaggle (conflicto remoto vs. ADR-006)

[ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md) establece hoy: *«El token de la API de Kaggle vive solo en el PC del responsable»*. Como tú trabajas desde el móvil (sin terminal ni PC a mano) y Antigravity ejecuta las tareas en remoto, hay una decisión de seguridad pendiente (ver **Pregunta 1**):

- **Mantener ADR-006 estricto:** tú no das el token a Antigravity; Antigravity prepara los scripts/notebooks en `ia/` y tú o un PC local los ejecutáis.
- **Permitir un almacén seguro de secretos en el entorno remoto:** el responsable guarda el token en un mecanismo de secretos seguro (nunca en el chat ni en Git) para que Antigravity lance y recoja notebooks privados desde `ia/`. **Esto cambiaría ADR-006**, así que requeriría que Claude Code registre un **ADR nuevo** cuando lo apruebes.

---

## 5. Plan por fases (prefijo K)

> Ninguna fase empieza sin aprobación del responsable. Al cerrar cada fase se actualiza `ia/PROGRESO.md`, se abre un pull request en borrador hacia `main` para auditoría de Claude Code y se informa en la incidencia #1.

| Fase | Objetivo | Entregables | Criterios de aceptación | Cómo se comprueba | Riesgos | Esfuerzo recomendado |
|---|---|---|---|---|---|---|
| **K1 · Estructura y suite sintética v0** | Preparar el terreno sin gastar GPU todavía. | Estructura `ia/` (`datasets/`, `notebooks/`, `scripts/`, `resultados/`); generador determinista de dataset sintético v0 (≥ 100 casos: navegación, formularios, permisos Libre/Revisión/Confirmación/Prohibido, diffs AT-SPI e inyección de instrucciones); validador local de métricas y prueba en seco con respuestas simuladas. | 0 datos personales o reales; semilla reproducible (misma entrada → mismo hash SHA-256); el validador detecta JSON inválido, nodo incorrecto y violación de seguridad. | Ejecución local del generador y sus tests en Python (`unittest` o `pytest`); `check_links.py` y `reuse lint` en verde. | El formato provisional de AT-SPI puede diferir del definitivo de A2.2; se aísla tras una capa de adaptador. | **high** |
| **K2 · Evaluación base de candidatos (sin afinar)** | Medir calidad y velocidad relativa en `GPU T4 x2` para todos los candidatos de la sección 7.6. | Notebook privado de evaluación reproducible en `ia/notebooks/`; resultados fechados en `ia/resultados/` (JSON + tabla comparativa Markdown) para `Qwen3.5` (0.8B, 2B, 4B, 9B) y `Gemma 4` (E2B, E4B, 26B A4B), con y sin *thinking*. | Al menos 100 % de los modelos viables evaluados en la misma suite y semilla; registrados GPU, VRAM, versiones, hash del modelo, tasa de éxito por categoría, resistencia a inyección y ratios TTFT / tok/s; consumo total dentro de la cuota semanal (~8–15 h estimadas). | Revisar logs de Kaggle, reproducir el cálculo de métricas en local desde las salidas JSON crudas y verificar que el notebook es privado. | `Gemma 4 26B A4B` necesita reparto en 2 × T4 y puede dar OOM o ir muy lento; las T4 no tienen BF16 nativo (usar FP16/4 bits); cambios de librería en Hugging Face / `llama.cpp`. | **high** |
| **K3 · Decisión y, si compensa, ajuste fino QLoRA** | Decidir con los datos de K2 si afinar un modelo pequeño compensa (sección 3.1). | Informe de decisión («afinar» vs. «no afinar»); si procede: script de datos de entrenamiento sintéticos (separado del *hold-out*), notebook privado QLoRA (FP16 + 4 bits) y comparativa base vs. afinado sobre la misma suite de K2. | Si **no** compensa: recomendación documentada y cierre limpio sin gastar cuota. Si **sí** compensa: mejora medible de calidad en *hold-out* (p. ej. ≥ +10 puntos en tarea principal o ≥ 98 % JSON válido) sin empeorar resistencia a inyección. | Comparación lado a lado de las mismas métricas K2 (base vs. afinado) y auditoría de que el *hold-out* no se filtró al entrenamiento. | Sobreajuste a árboles sintéticos que no generaliza a apps reales de KDE; inestabilidad FP16 en T4; exceder límite de 12 h por sesión (mitigar con checkpoints). | **xhigh** |
| **K4 · Exportación GGUF y validación post-cuantización** | Dejar el mejor modelo (afinado o base recomendado) listo para Ollama. | Script reproducible de fusión + conversión a GGUF (`Q4_K_M`/`Q5_K_M`/`Q8_0`), `Modelfile` de ejemplo, ficha de licencia/SHA-256 y reevaluación del GGUF en Kaggle contra la suite K2. | La degradación de calidad por cuantización es mínima (< 2 puntos en éxito total y 0 regresiones críticas de seguridad); archivo GGUF fuera de Git; hashes y licencias verificados. | Ejecutar el servidor local (`llama-server` u Ollama en Kaggle) sobre el GGUF y pasar el validador de K1/K2. | Incompatibilidades puntuales entre arquitecturas nuevas (p. ej. Gated DeltaNet de Qwen3.5) y la versión de `llama.cpp` o Ollama; fijar commit exacto de `llama.cpp`. | **high** |
| **K5 · Entrega a Uriel y realineación con A2/A4** | Pasar hallazgos y modelos al carril de Claude Code y reevaluar con la suite real de A4 cuando exista. | Incidencia `entrega` con resultados, recomendación por perfil de PC (Ligera / Media / Potente), plantilla de `Modelfile` y suite sintética v1 alineada con el formato real de A2.2 y A4.1. | Claude Code audita reproducibilidad y licencias; guía lista para que el responsable ejecute `uriel bench` en su PC antes de añadir ningún modelo a la lista blanca. | Evidencia de `uriel bench` en el PC (cuando haya datos del PC) o confirmación de recepción en la incidencia `entrega`. | Los resultados sintéticos pueden diferir del rendimiento en apps reales (Electron, Dolphin, KWrite); se documenta explícitamente. | **medium** |

---

## 6. Entregas entre carriles

| Dirección | Entrega | Estado | Contenido / qué se espera |
|---|---|---|---|
| **Claude Code → Antigravity** | Formato AT-SPI compacto (A2.2) | Pendiente (A2 en curso) | Especificación exacta de líneas, roles, atributos de nivel (`uriel-level=confirm`) y diffs + ejemplos sintéticos para regenerar `ia/datasets/`. |
| **Claude Code → Antigravity** | Esquema JSON de herramientas (A4.1) | Pendiente | Lista exacta de herramientas, parámetros y políticas Libre/Revisión/Confirmación/Prohibido para evaluar y, si aplica, afinar con el contrato real. |
| **Antigravity → Claude Code** | Regla `REUSE.toml` para `ia/*.md` | Propuesta (incidencia `entrega`) | Hoy `ia/**` hereda `GPL-3.0-or-later`; consultar si `ia/PLAN.md`, `ia/PROGRESO.md` e informes Markdown deberían pasar a `CC-BY-SA-4.0` (dejando código y scripts bajo `GPL-3.0-or-later`). |
| **Antigravity → Claude Code** | Informe K2 (+ GGUF K4 si procede) | Pendiente (tras K2/K4) | Ranking calidad/velocidad relativa/VRAM, recomendación de lista blanca y `Modelfile` para probar en el PC con `uriel bench`. |

---

## 7. Dependencias propuestas (pendientes de aprobación)

Ninguna se instala en el repositorio; se usan solo en el entorno local de Antigravity o dentro de los notebooks privados de Kaggle (con versiones fijadas al iniciar cada fase).

| Dependencia / modelo / datos | Para qué | Licencia | Dónde corre |
|---|---|---|---|
| `kaggle` (CLI oficial) | Lanzar notebooks privados y descargar resultados | Apache 2.0 | Entorno de ejecución |
| `torch` | Inferencia y entrenamiento en GPU T4 | BSD-3-Clause | Kaggle |
| `transformers`, `accelerate`, `safetensors` | Carga de modelos y reparto multi-GPU (`2 × T4`) | Apache 2.0 | Kaggle |
| `bitsandbytes` | Cuantización 4 bits (NF4/QLoRA) | MIT | Kaggle |
| `peft`, `trl`, `datasets` | Ajuste fino LoRA/QLoRA (solo si K3 se aprueba) | Apache 2.0 | Kaggle |
| `llama.cpp` | Conversión y cuantización a GGUF + validación de inferencia | MIT | Kaggle |
| `huggingface_hub` | Descarga de checkpoints con hash/revisión fijados | Apache 2.0 | Kaggle |
| `numpy`, `pandas` (opcional análisis) | Estadísticas y tablas de resultados | BSD-3-Clause | Local / Kaggle |
| Modelos `Qwen3.5` (0.8B, 2B, 4B, 9B) | Candidatos de evaluación y posible ajuste fino | Apache 2.0 | Kaggle |
| Modelos `Gemma 4` (E2B, E4B, 26B A4B; opcional 12B) | Candidatos de evaluación | Apache 2.0 | Kaggle |
| Datos de evaluación **propios sintéticos** (`ia/datasets/`) | Suite reproducible sin datos reales | CC BY-SA 4.0 (o GPL si van con código; ver Entrega) | Repo y dataset privado Kaggle |

> No se incluye ningún dataset público externo todavía; si en K3 hiciera falta uno (por ejemplo, para mezclar español general y evitar olvido catastrófico), se pedirá aprobación previa con su licencia exacta.

---

## 8. Preguntas para el responsable (máximo 5)

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | **¿Cómo gestionamos el token de la API de Kaggle trabajando tú desde el móvil y yo en remoto?** | **A.** Mantener [ADR-006](../docs/adr/ADR-006-laboratorio-kaggle.md) estricto: el token vive solo en tu PC; yo preparo notebooks/scripts en `ia/` y los lanzas desde tu PC o desde la web de Kaggle en el móvil. · **B.** Autorizar guardar el token en el almacén seguro de secretos del entorno remoto de Antigravity (nunca en el chat ni en Git) para que yo lance y recoja ejecuciones; **requeriría un ADR nuevo de Claude Code** que actualice ADR-006. | **A por ahora** (máxima seguridad mientras no exista necesidad urgente), pasando a **B** con un ADR nuevo si prefieres automatización completa sin usar un PC. |
| 2 | **¿Incluimos `Gemma 4 12B Unified` (Apache 2.0, junio de 2026) como candidato extra en K2?** | **A.** Sí, añadirlo: cubre el hueco entre E4B/4B y 26B A4B y cabe a 4 bits en una sola T4. · **B.** Ceñirse estrictamente a la lista actual de la sección 7.6 (`Qwen3.5 0.8B/2B/4B/9B` y `Gemma 4 E2B/E4B/26B A4B`). | **A.** Añade poco tiempo de GPU (~15–30 min) y puede ser la mejor opción para GPUs domésticas de 10–12 GB VRAM. |
| 3 | **¿Arrancamos K1 en paralelo mientras llegan tu cuenta verificada de Kaggle y los datos de tu PC?** | **A.** Sí: K1 no usa GPU ni token de Kaggle y deja lista la suite sintética v0 y el validador. · **B.** Esperar a tener la cuenta de Kaggle verificada y el formato A2.2 de Claude Code. | **A.** Aprovecha el tiempo sin gastar cuota ni depender de la verificación por SMS. |
| 4 | **Si K3 justifica afinar un modelo pequeño, ¿qué destino gratuito prefieres para guardar el GGUF resultante?** | **A.** Dataset/Model privado de Kaggle (hasta 200 GB gratis, privado). · **B.** Repositorio público de Hugging Face (licencia Apache 2.0) para que cualquiera pueda descargarlo. | **A primero** mientras se valida en tu PC con `uriel bench`; valorar **B** solo tras comprobar mejoras reales y revisar licencias/marca. |
| 5 | **¿Aprobamos las dependencias listadas en la sección 7 para los notebooks de Kaggle (y `kaggle` CLI en el entorno de ejecución)?** | **A.** Sí, con versiones fijadas al empezar K1/K2. · **B.** Aprobar solo las de evaluación (sin `peft`/`trl`/`llama.cpp` hasta que K2 decida si afinar). | **B.** Mantiene la superficie mínima hasta que los datos de K2 confirmen si compensa entrar en K3/K4. |

---

## 9. Siguiente paso recomendado

Tras aprobar este plan y responder a las 5 preguntas anteriores: iniciar la **fase K1 · Estructura y suite sintética v0** con nivel de esfuerzo **high** (diseño del generador determinista de árboles AT-SPI sintéticos, casos de permisos/inyección y validador de métricas).
