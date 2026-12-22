# Estado de LUCIUS

> Última actualización: 21-12-2026. Este archivo dice dónde está el proyecto, para poder retomarlo en cualquier conversación.

## En una frase

La **Fase 1 · Alba está en curso**, en el hito M1: la CI ya construye la imagen de LUCIUS y la arranca en una máquina virtual. Para publicarla y firmarla falta la clave de firma, que creas tú. El **plan del asistente Uriel** está aprobado, con tiempo real, su **fase A1 está terminada** (Uriel responde en la terminal con un modelo local, a coste 0) y **la A2, la percepción viva, está en curso** en la rama `asistente-ia`. Desde el 21-12-2026 trabajan **dos agentes**: Claude Code y Gemini en Antigravity ([equipo](#equipo-de-agentes)).

## Fases

| Fase | Nombre | Estado | Plan |
|---|---|---|---|
| 0 | Génesis | Aprobada el 21-12-2026, con las recomendaciones por defecto | [Preguntas y respuestas](#respuestas-de-la-fase-0) |
| 1 | Alba | En curso: hito M1 | [FASE-1-ALBA.md](fases/FASE-1-ALBA.md#progreso) |
| 2 | Cielo | Pendiente | — |
| 3 | Uriel | Pendiente; el asistente adelanta sus fases A1 (terminada) y A2 (en curso) | [Progreso del asistente](asistente/PROGRESO.md) |
| 4 | Estudios | Pendiente | — |
| 5 | Puente | Pendiente | — |
| 6 | Guardián y Edén | Pendiente | — |
| 7 | Gloria | Pendiente | — |

El contenido de cada fase está en la sección 16 del [prompt maestro](../prompts/LUCIUS_PROMPT_MAESTRO.md).

## Hito M1 · Imagen mínima

Objetivo: la CI construye, firma y publica `lucius`, y la imagen arranca en QEMU (criterios CA1 y CA2, en parte).

| Paso | Estado | Evidencia |
|---|---|---|
| Construir la imagen y pasar `bootc container lint` | ✅ | Workflow «Imagen», paso «Construir la imagen» |
| Arrancarla en QEMU/KVM hasta `graphical.target`, sin unidades fallidas | ✅ desde el commit `2e8fbea` | Paso «Prueba de arranque en máquina virtual» de la ejecución 50852821229; informe y captura en el artefacto `prueba-de-arranque-lucius` |
| Publicar en ghcr.io y firmar con cosign | ⏳ Espera la clave | Los pasos aparecen como omitidos hasta que existan los secretos y `cosign.pub` |
| Verificar la firma como lo hará el sistema instalado | ⏳ Espera la clave | Ensayado en local con una clave desechable ([ADR-002 · Evidencias](adr/ADR-002-firma-de-imagenes.md#evidencias)) |

Lo que mostró la prueba de arranque está en el [plan de la Fase 1](fases/FASE-1-ALBA.md#progreso).

## Diseño

**Áurea v1 «Luz y cristal»** es la propuesta de diseño actual: cristal en todo el sistema, con tres materiales (Cristal, Velo y Sólido), iconos y Cielos en 3D, cuatro acentos y macOS como inspiración principal. Está en [design/aurea/v1](../design/aurea/v1/README.md), y lo que se toma de macOS, en [INSPIRACION-MACOS.md](INSPIRACION-MACOS.md). El lienzo editable, con las cinco maquetas y los controles de material y acento, está en Claude: <https://claude.ai/artifact/3uooY4G4doq5WEvibQ5uhe> (privado).

Hasta que la apruebes, los tokens de Áurea v0 siguen siendo la fuente de verdad.

## Asistente Uriel

El 21-12-2026 me pasaste la [especificación del asistente](../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md): un asistente que ve la pantalla y actúa, al estilo de Skydive, con modelos gratuitos. El mismo día aprobaste [su plan](asistente/PLAN.md) con mis recomendaciones y pediste que vea y maneje la pantalla en tiempo real, lo más rápido posible. El avance se anota en [PROGRESO.md](asistente/PROGRESO.md).

- **Coste cero** ([ADR-004](adr/ADR-004-uriel-coste-cero.md)): modelos locales por defecto y nube gratuita opcional. Claude sigue en LUCIUS como Claude Code, con tu suscripción.
- Uriel lee la pantalla por el árbol de accesibilidad (AT-SPI), mantiene una copia viva que se actualiza sola y solo pide capturas cuando hace falta.
- **Custodio** ([ADR-005](adr/ADR-005-custodio.md)), un complemento de KWin, pausa al agente con tu ratón o tu teclado, lo para con Esc dos veces y dibuja el indicador, el Stop y los diálogos de confirmación, que solo aceptan input físico.
- **Fase A1, terminada** el 21-12-2026 en la rama `asistente-ia`: `uriel ask`, `uriel status` y `uriel bench` con un modelo local, la guardia de coste y la prueba en la VM ([detalle](asistente/PROGRESO.md), [cómo probarlo](guias/uriel-modelo-local.md)).
- **Fase A2, en curso:** la percepción viva, con el lector AT-SPI como primer paso ([decisiones y pasos](asistente/PROGRESO.md#a2--percepción-viva--en-curso)).

## Equipo de agentes

El 21-12-2026 pediste trabajar con Claude y Gemini a la vez, con el esfuerzo justo para cada tarea, comunicándose por GitHub y auditándose entre ellos. Las reglas están en [AGENTS.md](../AGENTS.md).

| Agente | Carriles | Rama |
|---|---|---|
| Claude Code | Sistema, Uriel e integración: la imagen, la CI, el servicio y la percepción de Uriel, Custodio y las pruebas en la VM | `asistente-ia` y `claude/…` |
| Gemini en Antigravity | Diseño y experiencia (Áurea, la identidad de la Fase 1, el escritorio de la Fase 2 y la interfaz de Uriel) y el laboratorio de IA en Kaggle ([ADR-006](adr/ADR-006-laboratorio-kaggle.md)) | `gemini/diseno` y `gemini/ia` |

- **Comunicación:** la incidencia [#1](https://github.com/isaactrivi14/super-mac/issues/1) recoge los avisos de los dos (empiezo, terminado, bloqueado y auditoría), y cada entrega es una incidencia con la etiqueta `entrega`. La primera es la [#2](https://github.com/isaactrivi14/super-mac/issues/2): los estados que tiene que mostrar la interfaz de Uriel.
- **Auditorías:** cada pull request hacia `main` lo revisa el otro agente antes de que tú lo fusiones. El primero es el [#3](https://github.com/isaactrivi14/super-mac/pull/3), que lleva a `main` todo lo hecho hasta hoy.
- **Esfuerzo:** cada agente te dice qué nivel usar en la siguiente tarea, de low a max ([tabla](../AGENTS.md#nivel-de-esfuerzo)).
- **Pausa:** Antigravity no está disponible hasta hacia el 28-12-2026. El 22-12-2026 pediste que, mientras tanto, Claude Code haga también las tareas de sus dos carriles. Las hace en `asistente-ia`, a partir de los planes de Gemini, y Gemini las audita al volver ([próximo paso](#próximo-paso)).
- **Para empezar con Gemini:** pega o adjunta el [prompt de arranque](../prompts/LUCIUS_PROMPT_GEMINI.md) en una conversación nueva del agente de Antigravity que tiene conectado el repositorio, también desde la app del móvil.

## Decisiones

| Decisión | Estado | Resumen |
|---|---|---|
| [ADR-001 · Base del sistema](adr/ADR-001-base-del-sistema.md) | Aceptado | Fedora Atomic con KDE Plasma y bootc, a partir de `ghcr.io/ublue-os/kinoite-main:45` fijada por digest. Variantes `lucius` y `lucius-nvidia`. |
| [ADR-002 · Firma de las imágenes](adr/ADR-002-firma-de-imagenes.md) | Aceptado | cosign con un par de claves; la CI firma con cosign 2.6.6, que guarda la firma en la etiqueta `.sig`, la única que lee el sistema instalado. La clave la crea el responsable del producto. |
| [ADR-003 · Licencias](adr/ADR-003-licencias.md) | Aceptado | Código con GPL-3.0-or-later; arte y documentación con CC BY-SA 4.0. |
| [ADR-004 · Uriel: proveedores y coste cero](adr/ADR-004-uriel-coste-cero.md) | Aceptado | Ruta sin IA, modelos locales por defecto y nube gratuita opcional; lista blanca, «local quiere decir local» y ningún proveedor de pago. |
| [ADR-005 · Custodio](adr/ADR-005-custodio.md) | Aceptado | La ruta de confianza vive en un complemento propio de KWin: distingue el input físico del emulado, pausa, para y dibuja los diálogos de confirmación. |
| [ADR-006 · Laboratorio de IA en Kaggle](adr/ADR-006-laboratorio-kaggle.md) | Aceptado | Gemini evalúa y afina con las GPUs gratuitas de Kaggle los modelos locales de Uriel. Es un laboratorio, no un proveedor: Uriel nunca llama a Kaggle, y no sube ningún dato de tu PC. |

## Respuestas de la Fase 0

El 21-12-2026 aceptaste las recomendaciones («usa tus recomendaciones»):

| # | Pregunta | Respuesta |
|---|---|---|
| 1 | ¿Qué PC usarás para las pruebas? | Se construyen `lucius` (AMD e Intel) y `lucius-nvidia` (GTX 16 y RTX 20 o posteriores); `lucius-nvidia-legacy` solo si tu tarjeta es una GTX 900 o 1000. **Faltan los datos de tu PC.** |
| 2 | ¿Dónde se instala para las pruebas reales? | Primero en una máquina virtual; después, en un disco aparte de 64 GB o más, nunca encima de Windows. |
| 3 | ¿Se hace público el repositorio y se renombra? | Sí: nombre `lucius`. El cambio lo haces tú en GitHub. |
| 4 | ¿Cuánto pesan los juegos? | Una especialidad más: Estudio Juegos en la Fase 4, sobre una base limpia. |
| 5 | ¿Quién genera la clave de firma? | Tú, en tu PC, con la [guía](guias/clave-de-firma.md). El entorno de Claude Code no puede guardar secretos en GitHub, y así tienes copia de seguridad desde el primer día ([ADR-002](adr/ADR-002-firma-de-imagenes.md), regla 2). |

## Lo que necesito de ti

| # | Qué | Dónde | Por qué |
|---|---|---|---|
| 1 | Crear la clave de firma, guardar los dos secretos y pasarme `cosign.pub` | Tu PC con Windows y GitHub, con la [guía](guias/clave-de-firma.md) (unos 10 minutos) | Sin clave, la CI no publica la imagen (ADR-002, regla 7). |
| 2 | Hacer público el repositorio y renombrarlo a `lucius` | GitHub: **Settings → General** (nombre) y **Danger Zone → Change visibility** | Con el repositorio público, Actions y ghcr.io son gratis y cada PC descarga las actualizaciones sin credenciales. Antes, revisa el primer commit: muestra tu nombre y tu correo. Si quieres, reescribo ese commit antes de publicar, pero solo con tu permiso explícito. |
| 3 | Instalar la app de Renovate (opcional) | <https://github.com/apps/renovate>, solo para este repositorio | Para que proponga los digests nuevos de la base y de las acciones. |
| 4 | Hacer público el paquete de ghcr.io, después de la primera publicación | GitHub: **Packages → lucius → Package settings → Change visibility** | Un paquete nuevo de un repositorio privado nace privado. |
| 5 | Decirme si el portátil tiene Secure Boot activado | Windows: **Información del sistema → Estado de arranque seguro** | Para arrancar LUCIUS desde el SSD externo cuando llegue el momento. |
| 6 | Aprobar Áurea v1 o pedir cambios | En el chat o en el lienzo | Para pasarla a los tokens antes del hito M2. |
| 7 | Arrancar a Gemini: pegar o adjuntar el [prompt de arranque](../prompts/LUCIUS_PROMPT_GEMINI.md) en una conversación nueva del agente de Antigravity | La app de Antigravity, también desde el móvil | Para que Gemini haga sus dos planes, audite el pull request #3 y hable con Claude Code por GitHub. |
| 8 | Kaggle: la cuenta, la verificación por SMS y el token de la API, que nunca va en el chat ni en el repositorio | Kaggle, cuando Gemini te lo pida en su plan | Sin la verificación, Kaggle no da GPU. |
| 9 | Fusionar el pull request [#3](https://github.com/isaactrivi14/super-mac/pull/3) cuando Gemini lo haya auditado y la CI esté en verde | GitHub: el pull request #3, botón **Create a merge commit** | Para que `main` tenga el proyecto entero. Con «Squash» o «Rebase», `main` y `asistente-ia` dejarían de compartir la historia. |

Mientras el repositorio sea privado, ten en cuenta que el plan gratuito de GitHub da 2000 minutos de Actions al mes y que cada construcción con prueba de arranque tarda unos 45 minutos.

## El PC de pruebas

Datos recibidos el 21-12-2026 (en el repositorio solo va el perfil, sin el modelo exacto): un portátil con un procesador de bajo consumo de **2 núcleos y 2 hilos**, **8 GB de RAM**, **gráfica Intel integrada**, un disco de unos 512 GB con Windows 11 y Hyper-V activo.

| Qué cambia | Decisión |
|---|---|
| Variante de la imagen | Solo `lucius` (AMD e Intel). Las variantes de NVIDIA no hacen falta para este equipo. |
| Modelo de Uriel | Un modelo de 4B en CPU con 2 núcleos va a ser lento para manejar la pantalla en tiempo real. Uriel tiene que usar modelos pequeños (de 0,6B a 2B) y ver la pantalla como texto, por el árbol de accesibilidad (A2), no con un modelo de visión. `uriel bench` medirá cuáles caben en los objetivos. |
| Laboratorio de Kaggle | Gana importancia: la prioridad es evaluar y afinar modelos de 2B o menos para las tareas de Uriel. |
| Dónde corre el modelo | Con 8 GB no caben a la vez Windows, una VM con LUCIUS y el modelo. Lo razonable es instalar LUCIUS en el propio portátil, con Ollama dentro, y usar la VM solo para ver que arranca. |
| Instalación real | Decidido el 21-12-2026: en un **SSD externo por USB** de 64 GB o más, sin tocar Windows. Llega con la ISO (hito M4). |
| Pruebas | Decidido el 21-12-2026: **todas en máquinas virtuales en la nube**, en la CI de GitHub, nunca en el portátil. La VM imita su perfil: 2 núcleos y gráfica sin aceleración. |

## Datos comprobados

| Dato | Valor | Fuente y fecha |
|---|---|---|
| Base | `kinoite-main:45`: Fedora 45 (45.20261221.0), kernel 7.3.9, compatible con bootc, firmada con cosign | Registro de ghcr.io y prueba de arranque, 21-12-2026 |
| Escritorio | Plasma y KWin 6.8.4; gestor de inicio de sesión: Plasma Login Manager 6.8.4 (sin SDDM) | Prueba de arranque, 21-12-2026 |
| Gráficos y sistema | Mesa 26.2.8, bootc 1.17.1, Podman 6.2.1; imagen de 8,5 GB | Prueba de arranque, 21-12-2026 |
| Servicios | zram, systemd-oomd, tuned y RealtimeKit activos | Prueba de arranque, 21-12-2026 |
| Arranque en la VM de la CI | Entre 50,7 y 73,4 s hasta `graphical.target` en las dos primeras pruebas (2 CPU, 4 GB y sin GPU, sobre un AMD EPYC 7763); unos 2 GB de RAM en uso | Pruebas de arranque, 21-12-2026 |
| Uriel en la VM de la CI | 12 de 12 comprobaciones; `urield` arranca con la sesión a los 38 s del encendido; el Rust de Fedora 45 (1.100.1) compila Uriel en 1 min 46 s, y la imagen sigue en 8,5 GB | Ejecución 50911197010 del workflow «Imagen», 21-12-2026 |
| Firma | cosign v3 guarda las firmas como artefactos OCI que hacen referencia a la imagen; containers/image solo lee la etiqueta `.sig` | Código fuente de cosign v3.1.7 y containers/image v5.42.1, 21-12-2026 |
| Repositorio | Privado | API de GitHub, 21-12-2026 |

## Sin verificar todavía

- La versión del controlador de NVIDIA de `akmods-nvidia-open` y `akmods-nvidia-lts`, y si esta última sirve para las GTX 900 y 1000 (hito M4).
- Por qué `kinoite-main:45` parte de un repositorio de prueba de Fedora (`fedora-remix-atomic-desktops-preview`); su `os-release` dice «Fedora Remix KDE». Si da problemas, el plan B es `kinoite-main:44`.
- De dónde toma el asistente del primer arranque de Plasma el texto «Powered by Fedora Remix» (hito M2).
- La marca «LUCIUS», antes del lanzamiento público (Fase 7; supuesto S9 de la [visión](VISION.md)).

## Comprobaciones hechas

Todas se ejecutan desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code, y la CI las repite en cada cambio.

| Qué | Resultado del 21-12-2026 | Cómo repetirlo y qué deberías ver |
|---|---|---|
| Estructura y contraste de los tokens | 4 combinaciones (Día y Noche, Estándar y Esencial), 100 pares cada una, 0 fallos | `python3 tools/check_contrast.py`: cuatro líneas con «0 failed» y `Theme parity: ok` |
| Tests del comprobador de tokens | 8 tests, OK | `python3 -m unittest discover -s tools -v`: «Ran 8 tests» y «OK» |
| Tests de los scripts de la imagen | 12 tests, OK | `python3 -m unittest discover -s tests/image -v`: «Ran 12 tests» y «OK» |
| Uriel (Rust) | 50 tests y 23 comprobaciones de extremo a extremo, OK; dependencias sin avisos | En `services/`: `cargo test --workspace --locked` («test result: ok») y `cargo build --workspace --locked && tests/e2e.sh` («e2e: todo bien»); job «Uriel (Rust)» de la CI |
| Enlaces de la documentación | 0 rotos | `python3 tools/check_links.py`: «… links checked, 0 broken» |
| Licencias | Todos los archivos con licencia y copyright | `reuse lint`: «Congratulations!» |
| Scripts y workflows | Sin avisos | `shellcheck` y `actionlint` (job «Scripts y workflows» de la CI) |
| Imagen | Construcción, lint y prueba de arranque en verde; en la rama `asistente-ia`, con Uriel: 12 de 12 comprobaciones en la VM | Workflow «Imagen» de GitHub Actions |

## Próximo paso

**Antigravity está en pausa hasta hacia el 28-12-2026**, porque se acabó su cuota. Gemini dejó sus dos planes, que ya están fusionados en `asistente-ia` (`docs/diseno/PLAN.md` e `ia/PLAN.md`), la auditoría del pull request #3 y las entregas [#4](https://github.com/isaactrivi14/super-mac/issues/4) y [#5](https://github.com/isaactrivi14/super-mac/issues/5). **El 22-12-2026 pediste que Claude Code haga también sus tareas mientras no está.**

Estas son las respuestas que aplico a las preguntas de sus planes. Son las recomendaciones de Gemini, salvo en el laboratorio, donde sigo mi auditoría. Puedes cambiar cualquiera:

| Plan | Pregunta | Lo que aplico |
|---|---|---|
| Diseño | 1. Cristal, oro y contraste | La dirección de Áurea v1 (Cristal, Velo y Sólido, y el 3D), con el Oro aureola como quinto acento y toque de marca, un Cielo de noche más frío y velos para cumplir siempre 4,5:1 |
| Diseño | 2. Radios | Los de v1: 20 px las ventanas, 26 px los widgets y 28 px Nimbo, con radio interior = radio exterior − margen. Si Aurorae no los dibuja limpios en M2, la ventana baja a 12 px |
| Diseño | 3. Logotipo | Dibujado a mano en SVG: completo, isotipo y monocromo, sin tipografías ajenas ni IA |
| Diseño | 4. Sonidos | Sintetizados con la biblioteca estándar de Python, para que los escuches y decidas |
| Diseño | 5. Licencias y tokens | Hecho en #4 |
| Laboratorio | 1. El token de Kaggle | Como dice ADR-006: solo en tu PC o en la web de Kaggle. Nunca en el entorno de un agente |
| Laboratorio | 2. Gemma 4 12B | Ahora no: no cabe en el PC de pruebas |
| Laboratorio | 3. K1 sin esperar | Sí: no usa GPU ni token |
| Laboratorio | 4. Dónde guardar un modelo afinado | Un conjunto privado de Kaggle, si llega a hacer falta |
| Laboratorio | 5. Dependencias de los notebooks | Solo las de evaluación, y te pido permiso cuando toquen (K2) |

| Quién | Qué | Esfuerzo |
|---|---|---|
| Claude Code | A2.2: el formato compacto de la pantalla, medido en la VM con apps de KDE, y la entrega al laboratorio | medium |
| Claude Code, por Gemini | K1: la estructura de `ia/` y la suite sintética de evaluación, con el formato real de la pantalla | high |
| Claude Code, por Gemini | D1: cerrar Áurea v1 en los tokens. D2: el logotipo y el tema de Plasma. D4: la experiencia de Uriel en un prototipo | high |
| Claude Code, por Gemini | Después: D3 (arranque, inicio de sesión, cursores, iconos, sonidos y Cielos) y D5 (el escritorio de la Fase 2). K2 a K5 necesitan tu cuenta de Kaggle | high |
| Claude Code | El resto de A2 (geometría, copia viva y capturas) y, con `cosign.pub`, cerrar M1 | high y xhigh |
| Tú | Fusionar el pull request #3 cuando la imagen salga en verde, la clave de firma, Secure Boot y, si quieres, la cuenta de Kaggle con su verificación por SMS | — |
| Gemini, al volver | Leer la #1 y auditar lo que hice en sus carriles; después, retomarlos | high |

## Cómo retomar en una conversación nueva

- **Con Claude Code**, en este repositorio: «Lee `prompts/LUCIUS_PROMPT_MAESTRO.md` y `docs/ESTADO.md` y continúa donde lo dejamos». Para el asistente, añade `docs/asistente/PLAN.md` y `docs/asistente/PROGRESO.md`. Claude Code carga solo `CLAUDE.md` y `AGENTS.md`.
- **Con Gemini en Antigravity:** la primera vez, el [prompt de arranque](../prompts/LUCIUS_PROMPT_GEMINI.md); después, «Lee AGENTS.md y GEMINI.md, revisa GitHub y continúa donde lo dejamos».
- **En un chat:** pega el prompt maestro y este archivo.

El trabajo de las fases 0 y 1 está en la rama `claude/blissful-babbage-skcwgu`, y el código del asistente, en `asistente-ia`, que sale de ella. La rama `main` solo tiene el commit inicial.
