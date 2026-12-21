# Estado de LUCIUS

> Última actualización: 21-12-2026. Este archivo dice dónde está el proyecto, para poder retomarlo en cualquier conversación.

## En una frase

La **Fase 0 · Génesis está entregada y espera tu aprobación**. La Fase 1 · Alba está planificada y no ha empezado.

## Fases

| Fase | Nombre | Estado | Plan |
|---|---|---|---|
| 0 | Génesis | Entregada; pendiente de aprobación | Este archivo |
| 1 | Alba | Planificada; empieza cuando apruebes la Fase 0 | [FASE-1-ALBA.md](fases/FASE-1-ALBA.md) |
| 2 | Cielo | Pendiente | — |
| 3 | Uriel | Pendiente | — |
| 4 | Estudios | Pendiente | — |
| 5 | Puente | Pendiente | — |
| 6 | Guardián y Edén | Pendiente | — |
| 7 | Gloria | Pendiente | — |

El contenido de cada fase está en la sección 16 del [prompt maestro](../prompts/LUCIUS_PROMPT_MAESTRO.md).

## Entregables de la Fase 0

| # | Entregable (sección 18 del prompt maestro) | Dónde está |
|---|---|---|
| 1 | Visión en diez líneas y supuestos | [VISION.md](VISION.md) |
| 2 | Preguntas críticas, cada una con su recomendación | [Preguntas abiertas](#preguntas-abiertas), en este archivo |
| 3 | Arquitectura por capas en Mermaid | [ARQUITECTURA.md](ARQUITECTURA.md) |
| 4 | ADR-001 «Base del sistema» | [ADR-001](adr/ADR-001-base-del-sistema.md) |
| 5 | Sistema de diseño Áurea v0 (tokens Día y Noche) | [design/aurea/](../design/aurea/README.md) |
| 6 | Estructura del repositorio y plan de la Fase 1 | [ESTRUCTURA.md](ESTRUCTURA.md) y [FASE-1-ALBA.md](fases/FASE-1-ALBA.md) |

## Decisiones

| Decisión | Estado | Resumen |
|---|---|---|
| [ADR-001 · Base del sistema](adr/ADR-001-base-del-sistema.md) | Propuesto | Fedora Atomic con KDE Plasma y bootc, a partir de `ghcr.io/ublue-os/kinoite-main:45` fijada por digest. Variantes `lucius` y `lucius-nvidia`. Puntuación ponderada: 41,5 sobre 47,5, frente a 36 de Arch, 27,5 de Debian/Ubuntu y 13,5 de un kernel propio. |

## Datos comprobados

Consultados el 21-12-2026 desde el contenedor de Claude Code. Las fuentes y el comando para repetir la consulta están en [ADR-001 · Evidencias](adr/ADR-001-base-del-sistema.md#evidencias).

- `kinoite-main:45` es Fedora 45 (versión 45.20261221.0) con el kernel 7.3.9 y es compatible con bootc. Su firma de cosign está publicada.
- `kinoite-main:44` (etiqueta `gts`) es Fedora 44 con el kernel 7.3.6. Es el plan B.
- `akmods-nvidia-open` y `akmods-nvidia-lts` tienen módulos para Fedora 45 del 19-12-2026.
- `kinoite-nvidia:45` no se actualiza desde el 07-11-2026. Por eso los módulos de NVIDIA se añaden aparte en lugar de heredarlos.
- El repositorio es privado (API de GitHub).

## Comprobaciones hechas

Todas se ejecutan desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code.

| Qué | Resultado del 21-12-2026 | Cómo repetirlo y qué deberías ver |
|---|---|---|
| Estructura y contraste de los tokens | 4 combinaciones (Día y Noche, Estándar y Esencial), 100 pares cada una, 0 fallos. Día y Noche tienen las mismas rutas. | `python3 tools/check_contrast.py`: cuatro líneas con «0 failed», `Theme parity: ok` y código de salida 0. |
| Pruebas del comprobador | 8 tests: los tokens publicados pasan y las siete roturas provocadas se detectan. Pasan con Python 3.9, 3.11 y 3.13. | `python3 -m unittest discover -s tools -v`: «Ran 8 tests» y «OK». |
| Formato DTCG con un analizador independiente | Terrazzo 2.11: las cuatro combinaciones, 0 errores y 0 avisos. | Requiere Node.js; se automatiza en la CI de la Fase 1 (`checks.yml`). |
| Diagramas Mermaid | Los tres diagramas (arquitectura, Uriel y publicación de versiones) se dibujan sin errores con Mermaid 11.17. | Ábrelos en GitHub: se ven como diagramas, no como texto. |
| Vista previa de Áurea | La página se genera igual byte a byte en cada ejecución y abre sin errores en Chromium. | `python3 tools/preview_tokens.py` y abre `design/aurea/preview.html`. |

## Sin verificar todavía

Este entorno no puede descargar las capas de las imágenes, así que estos datos se comprueban al principio de la Fase 1, dentro de la imagen construida:

- la versión de Plasma de Fedora 45 y el gestor de inicio de sesión que trae (SDDM o Plasma Login Manager);
- la versión del controlador de NVIDIA de `akmods-nvidia-open` y `akmods-nvidia-lts`, y si esta última sirve para las GTX 900 y 1000;
- por qué `kinoite-main:45` parte de un repositorio de prueba de Fedora (`fedora-remix-atomic-desktops-preview`) y no del oficial; si da problemas, se usa el plan B.

Antes del lanzamiento público (Fase 7) queda además comprobar la marca «LUCIUS» (supuesto S9 de la [visión](VISION.md)).

## Preguntas abiertas

Las preguntas críticas de la Fase 0. Si respondes «usa tus recomendaciones», se aplica la opción por defecto de cada una.

| # | Pregunta | Recomendación por defecto |
|---|---|---|
| 1 | ¿Qué PC usarás para las pruebas? Procesador, tarjeta gráfica (modelo exacto), RAM, discos, portátil o sobremesa, y si tiene Secure Boot activado. | Construir `lucius` (AMD e Intel) y `lucius-nvidia` (GTX 16 y RTX 20 o posteriores). `lucius-nvidia-legacy` solo si la tarjeta es una GTX 900 o 1000. |
| 2 | ¿Dónde se instala para las pruebas reales? | Primero en una máquina virtual. Después, en un disco aparte de 64 GB o más (un SSD interno libre o uno externo por USB), nunca encima de Windows. |
| 3 | ¿Se hace público el repositorio y se renombra? | Sí, antes de la primera construcción: nombre `lucius` y licencias GPL-3.0-or-later (código) y CC BY-SA 4.0 (arte y documentación). Si es público, GitHub Actions y ghcr.io son gratis y cada PC descarga las actualizaciones sin credenciales; además, «Mac» es una marca de Apple. Antes de publicarlo, revisar los datos de autor del historial. |
| 4 | ¿Cuánto pesan los juegos? | Una especialidad más: base limpia y Estudio Juegos (Steam, Proton, Gamescope y MangoHud) en la Fase 4. Si los juegos fueran lo primero, convendría partir de Bazzite, lo que cambiaría el ADR-001. |
| 5 | ¿Quién genera la clave que firma las imágenes? | La genero yo en el contenedor y va directa a los secretos del repositorio, sin pasar por el chat; en el repositorio solo queda `cosign.pub`. Para la Fase 7 se crea una clave definitiva con copia de seguridad que guardas tú. |

## Próximo paso

1. Tú: apruebas la Fase 0 y respondes las preguntas (o aceptas las recomendaciones).
2. Se acepta o se cambia el ADR-001 según tus respuestas.
3. Empieza la Fase 1 por el hito M1: una imagen mínima que la CI construye, firma y publica, y que arranca en QEMU.

## Cómo retomar en una conversación nueva

- **Con Claude Code**, en este repositorio: «Lee `prompts/LUCIUS_PROMPT_MAESTRO.md` y `docs/ESTADO.md` y continúa donde lo dejamos».
- **En un chat:** pega el prompt maestro y este archivo.

El trabajo de la Fase 0 está en la rama `claude/blissful-babbage-skcwgu`. La rama `main` solo tiene el commit inicial.
