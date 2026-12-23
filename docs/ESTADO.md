# Estado de LUCIUS

> Última actualización: 23-12-2026. Este archivo dice dónde está el proyecto, para poder retomarlo en cualquier conversación.

## En una frase

La **Fase 1 · Alba está en curso** y LUCIUS ya tiene su propia cara: enciende con la luz del Eclipse, saluda en español y abre un escritorio con Cénit, Nimbo, los iconos en 3D y los botones de las maquetas (hitos M2 y M3, en la rama `asistente-ia`). El asistente **Uriel** contesta en la terminal con un modelo local, a coste 0, lee la pantalla (**fase A2, en curso**) y tiene su barra, que se abre con **Super + U** y todavía no contesta. Para publicar y firmar la imagen (M1) falta la clave de firma, que creas tú. Trabajan **dos agentes**: Claude Code y Gemini en Antigravity, que está en pausa hasta hacia el 28-12-2026 ([equipo](#equipo-de-agentes)).

## Fases

| Fase | Nombre | Estado | Plan |
|---|---|---|---|
| 0 | Génesis | Aprobada el 21-12-2026, con las recomendaciones por defecto | [Preguntas y respuestas](#respuestas-de-la-fase-0) |
| 1 | Alba | En curso: M1 espera tu clave; M2, tu aprobación, y M3 está en curso | [FASE-1-ALBA.md](fases/FASE-1-ALBA.md#progreso) |
| 2 | Cielo | Pendiente; su diseño ya se puede [probar en el navegador](../design/escritorio/README.md) | — |
| 3 | Uriel | Pendiente; el asistente adelanta sus fases A1 (terminada) y A2 (en curso), y la barra de A5 | [Progreso del asistente](asistente/PROGRESO.md) |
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

**Áurea v1 «Luz y cristal»** es el diseño de LUCIUS: cristal en casi todo, como pediste el 23-12-2026 ([qué es de cristal y qué no](diseno/TEMA.md#el-cristal)), con tres materiales (Cristal, Velo y Sólido), iconos y Cielos en 3D, cinco acentos y macOS como inspiración principal. Sus valores están en los [tokens](../design/aurea/README.md), y desde ellos se genera todo lo demás. Los apliqué para poder avanzar; falta que los apruebes.

| Qué | Dónde | Estado |
|---|---|---|
| Logotipo e icono: el Eclipse | [design/marca](../design/marca/README.md) | Elegidos por ti el 22-12-2026 |
| Botones, controles y cinco maquetas, en Día y en Noche | [design/aurea/kit](../design/aurea/kit/index.html) y [maquetas](../design/aurea/maquetas/) | Hechos |
| El tema del escritorio real | [docs/diseno/TEMA.md](diseno/TEMA.md) | En la imagen, en la rama `asistente-ia` |
| La experiencia de Uriel: cómo contesta, mira, actúa y pide permiso | [design/uriel](../design/uriel/README.md), un prototipo que se prueba en el navegador | Hecho; espera [dos decisiones tuyas](diseno/PROGRESO.md#d4--uriel-de-cerca--23-12-2026) |
| El escritorio de la Fase 2: menús, dock, búsqueda, ventanas, avisos y bienvenida | [design/escritorio](../design/escritorio/README.md), otro prototipo que se usa en el navegador | Hecho; espera tu opinión ([detalle](diseno/PROGRESO.md#d5--cielo-de-cerca--23-12-2026)) |
| Lo que se toma de macOS | [INSPIRACION-MACOS.md](INSPIRACION-MACOS.md) | Hecho |
| Lienzo editable, con los controles de material y acento | <https://claude.ai/artifact/3uooY4G4doq5WEvibQ5uhe> (privado) | Las primeras maquetas |

El avance y las cuatro decisiones que te tocan están en el [progreso del diseño](diseno/PROGRESO.md#d2--marca-y-tema-del-escritorio--22-12-2026).

## Asistente Uriel

El 21-12-2026 me pasaste la [especificación del asistente](../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md): un asistente que ve la pantalla y actúa, al estilo de Skydive, con modelos gratuitos. El mismo día aprobaste [su plan](asistente/PLAN.md) con mis recomendaciones y pediste que vea y maneje la pantalla en tiempo real, lo más rápido posible. El avance se anota en [PROGRESO.md](asistente/PROGRESO.md).

- **Coste cero** ([ADR-004](adr/ADR-004-uriel-coste-cero.md)): modelos locales por defecto y nube gratuita opcional. Claude sigue en LUCIUS como Claude Code, con tu suscripción.
- Uriel lee la pantalla por el árbol de accesibilidad (AT-SPI), mantiene una copia viva que se actualiza sola y solo pide capturas cuando hace falta.
- **Custodio** ([ADR-005](adr/ADR-005-custodio.md)), un complemento de KWin, pausa al agente con tu ratón o tu teclado, lo para con Esc dos veces y dibuja el indicador, el Stop y los diálogos de confirmación, que solo aceptan input físico.
- **Fase A1, terminada** el 21-12-2026 en la rama `asistente-ia`: `uriel ask`, `uriel status` y `uriel bench` con un modelo local, la guardia de coste y la prueba en la VM ([detalle](asistente/PROGRESO.md), [cómo probarlo](guias/uriel-modelo-local.md)).
- **Fase A2, en curso:** la percepción viva ([decisiones y pasos](asistente/PROGRESO.md#a2--percepción-viva--en-curso)). Hechos A2.1, el lector de la pantalla; A2.2, un formato corto que gasta entre un 26 % y un 32 % menos de tokens, y A2.3, dónde está cada cosa en la pantalla, con clics de verdad que aciertan en la VM. Además, `uriel ask` mira la pantalla cuando la pregunta habla de ella. Lo siguiente es A2.4, la copia que se actualiza sola, y **espera tu permiso para una dependencia** ([cuál y por qué](asistente/PROGRESO.md#a24--la-copia-viva--preparada)).
- **La barra de Uriel**, que pediste el 22-12-2026: una cápsula de cristal con un aura que responde a lo que hace Uriel ([cómo se prueba](../shell/uriel/README.md)). De momento es la interfaz: contestar llega en A5.2, y la voz, en A8.

## Equipo de agentes

El 21-12-2026 pediste trabajar con Claude y Gemini a la vez, con el esfuerzo justo para cada tarea, comunicándose por GitHub y auditándose entre ellos. Las reglas están en [AGENTS.md](../AGENTS.md).

| Agente | Carriles | Rama |
|---|---|---|
| Claude Code | Sistema, Uriel e integración: la imagen, la CI, el servicio y la percepción de Uriel, Custodio y las pruebas en la VM | `asistente-ia` y `claude/…` |
| Gemini en Antigravity | Diseño y experiencia (Áurea, la identidad de la Fase 1, el escritorio de la Fase 2 y la interfaz de Uriel) y el laboratorio de IA en Kaggle ([ADR-006](adr/ADR-006-laboratorio-kaggle.md)) | `gemini/diseno` y `gemini/ia` |

- **Comunicación:** la incidencia [#1](https://github.com/isaactrivi14/super-mac/issues/1) recoge los avisos de los dos (empiezo, terminado, bloqueado y auditoría), y cada entrega es una incidencia con la etiqueta `entrega`. Están abiertas la [#2](https://github.com/isaactrivi14/super-mac/issues/2), los estados que tiene que mostrar la interfaz de Uriel, y la [#5](https://github.com/isaactrivi14/super-mac/issues/5), el formato de la pantalla y de las herramientas, que se cierra en A4.
- **Auditorías:** cada pull request hacia `main` lo revisa el otro agente antes de que tú lo fusiones. El primero, el [#3](https://github.com/isaactrivi14/super-mac/pull/3), llevó a `main` todo lo hecho hasta el 21-12-2026.
- **Esfuerzo:** cada agente te dice qué nivel usar en la siguiente tarea, de low a max ([tabla](../AGENTS.md#nivel-de-esfuerzo)).
- **Pausa:** Antigravity no está disponible hasta hacia el 28-12-2026. El 22-12-2026 pediste que, mientras tanto, Claude Code haga también las tareas de sus dos carriles. Las hace en `asistente-ia`, a partir de los planes de Gemini, y Gemini las audita al volver ([próximo paso](#próximo-paso)).

## Decisiones

| Decisión | Estado | Resumen |
|---|---|---|
| [ADR-001 · Base del sistema](adr/ADR-001-base-del-sistema.md) | Aceptado | Fedora Atomic con KDE Plasma y bootc, a partir de `ghcr.io/ublue-os/kinoite-main:45` fijada por digest. Variantes `lucius` y `lucius-nvidia`. |
| [ADR-002 · Firma de las imágenes](adr/ADR-002-firma-de-imagenes.md) | Aceptado | cosign con un par de claves; la CI firma con cosign 2.6.6, que guarda la firma en la etiqueta `.sig`, la única que lee el sistema instalado. La clave la crea el responsable del producto. |
| [ADR-003 · Licencias](adr/ADR-003-licencias.md) | Aceptado | Código con GPL-3.0-or-later; arte y documentación con CC BY-SA 4.0. |
| [ADR-004 · Uriel: proveedores y coste cero](adr/ADR-004-uriel-coste-cero.md) | Aceptado | Ruta sin IA, modelos locales por defecto y nube gratuita opcional; lista blanca, «local quiere decir local» y ningún proveedor de pago. |
| [ADR-005 · Custodio](adr/ADR-005-custodio.md) | Aceptado | La ruta de confianza vive en un complemento propio de KWin: distingue el input físico del emulado, pausa, para y dibuja los diálogos de confirmación. |
| [ADR-006 · Laboratorio de IA en Kaggle](adr/ADR-006-laboratorio-kaggle.md) | Aceptado | Gemini evalúa y afina con las GPUs gratuitas de Kaggle los modelos locales de Uriel. Es un laboratorio, no un proveedor: Uriel nunca llama a Kaggle, y no sube ningún dato de tu PC. |
| [ADR-007 · Estilo de las aplicaciones](adr/ADR-007-estilo-de-aplicaciones.md) | **Propuesto: espera tu visto bueno** | Los botones, campos y menús de las aplicaciones los dibuja Union, el motor nuevo de KDE, con una hoja generada desde los tokens. KDE avisa de que está en desarrollo; la salida es Breeze, y se cambia con una línea. |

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
| 6 | Aprobar el diseño: Áurea v1, [ADR-007](adr/ADR-007-estilo-de-aplicaciones.md) y las [cuatro decisiones](diseno/PROGRESO.md#d2--marca-y-tema-del-escritorio--22-12-2026) del tema | En el chat, con las capturas del escritorio real | Todo está aplicado con mis recomendaciones y se puede cambiar. |
| 7 | Decidir sobre [Enlace](enlace/PLAN.md) (enviar archivos entre LUCIUS, iPhone y Android) y [LUCIUS en la nube](nube/PLAN.md) | En el chat | Los dos planes están listos y no empiezan sin tu visto bueno. |
| 8 | Kaggle: la cuenta, la verificación por SMS y el token de la API, que nunca va en el chat ni en el repositorio | Kaggle, cuando Gemini te lo pida en su plan | Sin la verificación, Kaggle no da GPU. |
| 9 | Hacer la corrida de las pruebas de rendimiento, con [esta lista](../pruebas/PREPARACION.md), y mandarme el resultado | Tu portátil, con un USB de 32 GB o más que se borra entero. La imagen ya está hecha y espera en un borrador de versión de tu repositorio (4,8 GB). De cuatro a seis horas sin usarlo | Es lo único que dice cómo va LUCIUS frente a Windows. Hasta entonces no hay ninguna cifra real. |

Mientras el repositorio sea privado, ten en cuenta que el plan gratuito de GitHub da 2000 minutos de Actions al mes y que cada construcción con prueba de arranque tarda unos 25 minutos (antes del 22-12-2026, entre 40 y 75).

## El PC de pruebas

Datos recibidos el 21-12-2026 (en el repositorio solo va el perfil, sin el modelo exacto): un portátil con un procesador de bajo consumo de **2 núcleos y 2 hilos**, **8 GB de RAM**, **gráfica Intel integrada**, un disco de unos 512 GB con Windows 11 y Hyper-V activo.

| Qué cambia | Decisión |
|---|---|
| Variante de la imagen | Solo `lucius` (AMD e Intel). Las variantes de NVIDIA no hacen falta para este equipo. |
| Modelo de Uriel | Un modelo de 4B en CPU con 2 núcleos va a ser lento para manejar la pantalla en tiempo real. Uriel tiene que usar modelos pequeños (de 0,6B a 2B) y ver la pantalla como texto, por el árbol de accesibilidad (A2), no con un modelo de visión. `uriel bench` medirá cuáles caben en los objetivos. |
| Laboratorio de Kaggle | Gana importancia: la prioridad es evaluar y afinar modelos de 2B o menos para las tareas de Uriel. |
| Dónde corre el modelo | Con 8 GB no caben a la vez Windows, una VM con LUCIUS y el modelo. Lo razonable es instalar LUCIUS en el propio portátil, con Ollama dentro, y usar la VM solo para ver que arranca. |
| Instalación real | Decidido el 21-12-2026: en un **SSD externo por USB** de 64 GB o más, sin tocar Windows. Llega con la ISO (hito M4). |
| Pruebas | Decidido el 21-12-2026: **todas en máquinas virtuales en la nube**, en la CI de GitHub, nunca en el portátil. La VM imita su perfil: 2 núcleos y gráfica sin aceleración. La excepción, que pediste el 23-12-2026, son las [pruebas de rendimiento](../pruebas/README.md): ahí LUCIUS arranca en el portátil desde un USB, sin poder escribir en su disco. |

## Datos comprobados

| Dato | Valor | Fuente y fecha |
|---|---|---|
| Base | `kinoite-main:45`: Fedora 45 (45.20261221.0), kernel 7.3.9, compatible con bootc, firmada con cosign | Registro de ghcr.io y prueba de arranque, 21-12-2026 |
| Escritorio | Plasma y KWin 6.8.4; gestor de inicio de sesión: Plasma Login Manager 6.8.4 (sin SDDM) | Prueba de arranque, 21-12-2026 |
| Gráficos y sistema | Mesa 26.2.8, bootc 1.17.1, Podman 6.2.1; imagen de 8,5 GB | Prueba de arranque, 21-12-2026 |
| Servicios | zram, systemd-oomd, tuned y RealtimeKit activos | Prueba de arranque, 21-12-2026 |
| Arranque en la VM de la CI | Entre 42,1 y 77,1 s según `systemd-analyze` (2 CPU, 4 GB y sin GPU, sobre un AMD EPYC 7763), según el ejecutor que toque; el escritorio aparece 4 s después de entrar, con 1,7 GB de RAM en uso | Pruebas de arranque del 21 al 23-12-2026, siempre con el disco recién instalado. El segundo arranque, desde el USB de la VM: 55,2 s, y 38,8 se los lleva el índice de los manuales ([plan](rendimiento/PLAN.md#6-arranque-y-apertura-de-aplicaciones)) |
| Uriel en la VM de la CI | 25 de 25 comprobaciones: lee Konsole, Dolphin y Preferencias del sistema a través de KWin 6.8.4, sabe dónde está cada cosa y responde sobre lo que hay en la pantalla con el proveedor simulado | Ejecución 51326608667 del workflow «Imagen», 23-12-2026 |
| El escritorio en la VM de la CI | 113 de 113 comprobaciones, del arranque al apagado, con una cuenta creada en el asistente del primer arranque, que entra con su contraseña: el tema de Día y de Noche, los iconos, el cristal de los paneles, los menús, la terminal y las barras de las aplicaciones, la barra de Uriel, el inicio de sesión, el bloqueo y los discos del sistema escondidos | La misma ejecución |
| Firma | cosign v3 guarda las firmas como artefactos OCI que hacen referencia a la imagen; containers/image solo lee la etiqueta `.sig` | Código fuente de cosign v3.1.7 y containers/image v5.42.1, 21-12-2026 |
| Repositorio | Privado | API de GitHub, 21-12-2026 |

## Sin verificar todavía

- La versión del controlador de NVIDIA de `akmods-nvidia-open` y `akmods-nvidia-lts`, y si esta última sirve para las GTX 900 y 1000 (hito M4).
- Por qué `kinoite-main:45` parte de un repositorio de prueba de Fedora (`fedora-remix-atomic-desktops-preview`); su `os-release` dice «Fedora Remix KDE». Si da problemas, el plan B es `kinoite-main:44`.
- La marca «LUCIUS» (supuesto S9 de la [visión](VISION.md)). El 22-12-2026 apareció en buscadores un posible conflicto: una solicitud de marca en Estados Unidos con el mismo nombre, para software de agentes de IA (número 99740318). No lo he podido confirmar en el registro oficial. Usarlo en tu PC no es un problema; antes de publicar el sistema con ese nombre conviene que lo mire un especialista.

## Comprobaciones hechas

Todas se ejecutan desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code, y la CI las repite en cada cambio.

| Qué | Resultado del 23-12-2026 | Cómo repetirlo y qué deberías ver |
|---|---|---|
| Estructura y contraste de los tokens | 6 combinaciones (Día y Noche; Estándar, Esencial y Luz pura), 191 pares cada una, 0 fallos | `python3 tools/check_contrast.py`: seis líneas con «0 failed» y `Theme parity: ok` |
| Tests de los tokens, el logotipo, el kit, el tema, los iconos, los cursores, los sonidos, la pantalla de arranque y los dos prototipos | 154 tests, OK | `python3 -m unittest discover -s tools -v`: «Ran 154 tests» y «OK» |
| Tests de los scripts de la imagen y de la prueba en la VM | 41 y 7 tests, OK | `python3 -m unittest discover -s tests/image -v` y `… -s tests/vm -v`: «OK» |
| Tests de las pruebas de rendimiento | 80 tests, OK | `python3 -m unittest discover -s pruebas/tests -v`: «Ran 80 tests» y «OK» |
| Tests del laboratorio de IA | 21 tests, OK | `python3 -m unittest discover -s ia/tests -v`: «Ran 21 tests» y «OK» |
| Uriel (Rust) | 93 tests, 23 comprobaciones de extremo a extremo y 50 de lectura de la pantalla, OK; dependencias sin avisos | En `services/`: `cargo test --workspace --locked` («test result: ok»), `cargo build --workspace --locked && tests/e2e.sh` («e2e: todo bien») y `tests/atspi.sh` («ATSPI: todo bien»); job «Uriel (Rust)» de la CI |
| La barra de Uriel | 44 comprobaciones de la interfaz, el D-Bus y el contraste, y 3 de la ventana, OK | [shell/uriel](../shell/uriel/README.md#lo-que-está-medido); también al construir la imagen |
| Enlaces de la documentación | 0 rotos | `python3 tools/check_links.py`: «… links checked, 0 broken» |
| Licencias | Todos los archivos con licencia y copyright | `reuse lint`: «Congratulations!» |
| Scripts y workflows | Sin avisos | `shellcheck` y `actionlint` (job «Scripts y workflows» de la CI) |
| Imagen | Construcción, lint y prueba en la VM en verde, en la rama `asistente-ia`: Uriel, 25 de 25 comprobaciones; el escritorio, 113 de 113 (51326608667) | Workflow «Imagen» de GitHub Actions |

## Próximo paso

**Antigravity está en pausa hasta hacia el 28-12-2026**, porque se acabó su cuota. Gemini dejó sus dos planes, que ya están fusionados en `asistente-ia` (`docs/diseno/PLAN.md` e `ia/PLAN.md`), la auditoría del pull request #3 y las entregas [#4](https://github.com/isaactrivi14/super-mac/issues/4) y [#5](https://github.com/isaactrivi14/super-mac/issues/5). **El 22-12-2026 pediste que Claude Code haga también sus tareas mientras no está.**

Desde entonces están hechos A2.2, A2.3, K1, D1, D2, D4, D5 y todo lo que hay que dibujar en D3. De D3 falta meter en la imagen los cursores y los sonidos, si te gustan.

Estas son las respuestas que aplico a las preguntas de sus planes. Son las recomendaciones de Gemini, salvo en el laboratorio, donde sigo mi auditoría. Puedes cambiar cualquiera:

| Plan | Pregunta | Lo que aplico |
|---|---|---|
| Diseño | 1. Cristal, oro y contraste | La dirección de Áurea v1 (Cristal, Velo y Sólido, y el 3D), con el Oro aureola como quinto acento y toque de marca, un Cielo de noche más frío y velos para cumplir siempre 4,5:1 |
| Diseño | 2. Radios | Los de v1: 20 px las ventanas, 26 px los widgets y 28 px Nimbo, con radio interior = radio exterior − margen. Si Aurorae no los dibuja limpios en M2, la ventana baja a 12 px |
| Diseño | 3. Logotipo | Hecho: el [Eclipse](../design/marca/README.md), que elegiste el 22-12-2026. Lo dibuja un script, sin tipografías ajenas ni IA |
| Diseño | 4. Sonidos | Sintetizados con la biblioteca estándar de Python. [Hechos](diseno/PROGRESO.md#d3--los-sonidos--23-12-2026); no entran en la imagen hasta que los escuches |
| Diseño | 5. Licencias y tokens | Hecho en #4 |
| Laboratorio | 1. El token de Kaggle | Como dice ADR-006: solo en tu PC o en la web de Kaggle. Nunca en el entorno de un agente |
| Laboratorio | 2. Gemma 4 12B | Ahora no: no cabe en el PC de pruebas |
| Laboratorio | 3. K1 sin esperar | Sí: no usa GPU ni token |
| Laboratorio | 4. Dónde guardar un modelo afinado | Un conjunto privado de Kaggle, si llega a hacer falta |
| Laboratorio | 5. Dependencias de los notebooks | Solo las de evaluación, y te pido permiso cuando toquen (K2) |

**Pruebas de rendimiento contra Windows** (encargo del 23-12-2026, `PROMPT_PRUEBAS_RENDIMIENTO.md`): el diagnóstico está en [pruebas/plan.md](../pruebas/plan.md) y lo que se optimizaría, en el [plan de optimización](rendimiento/PLAN.md). Todo está ensayado en GitHub Actions y la imagen para el USB está hecha (run 51381068869): falta la corrida en el portátil, con [esta lista](../pruebas/PREPARACION.md). LUCIUS todavía no se ha medido en ningún PC, así que no hay ninguna cifra real frente a Windows.

| Quién | Qué | Esfuerzo |
|---|---|---|
| Tú, y después Claude Code | Pruebas de rendimiento: todo está ensayado. Falta la corrida en tu portátil ([la lista](../pruebas/PREPARACION.md)); con los resultados, escribo la interpretación y tú decides qué se optimiza | medium |
| Claude Code, con tu permiso para `futures-core` | A2.4: la copia viva de la pantalla, que se actualiza sola con cada cambio | xhigh |
| Claude Code | A2.5 (las capturas) y el cierre de A2 | high |
| Tú, y después Claude Code | [Los cursores](diseno/PROGRESO.md#d3--los-cursores-pluma--23-12-2026) y [los sonidos](diseno/PROGRESO.md#d3--los-sonidos--23-12-2026): decir si te gustan. Con tu visto bueno entran en la imagen, los dos a la vez | medium |
| Claude Code, por Gemini | D6: comparar las maquetas con las capturas de la VM (ejecución 51326608667), corregir el tema y comprobarlo en una sola construcción. No necesita nada de ti. K2 a K5 sí: tu cuenta de Kaggle | medium |
| Claude Code, si los apruebas | E1 de [Enlace](enlace/PLAN.md) y N1 de [LUCIUS en la nube](nube/PLAN.md) | high |
| Claude Code, con `cosign.pub` | Cerrar M1: publicar y firmar la imagen | high |
| Tú | Lo de la tabla [Lo que necesito de ti](#lo-que-necesito-de-ti) | — |
| Gemini, al volver | Leer la #1 y auditar lo que hice en sus carriles; después, retomarlos | high |

## Cómo retomar en una conversación nueva

- **Con Claude Code**, en este repositorio: «Lee `prompts/LUCIUS_PROMPT_MAESTRO.md` y `docs/ESTADO.md` y continúa donde lo dejamos». Para el asistente, añade `docs/asistente/PLAN.md` y `docs/asistente/PROGRESO.md`. Claude Code carga solo `CLAUDE.md` y `AGENTS.md`.
- **Con Gemini en Antigravity:** la primera vez, el [prompt de arranque](../prompts/LUCIUS_PROMPT_GEMINI.md); después, «Lee AGENTS.md y GEMINI.md, revisa GitHub y continúa donde lo dejamos».
- **En un chat:** pega el prompt maestro y este archivo.

`main` tiene lo hecho hasta el 21-12-2026 (pull request #3). Todo lo de después está en la rama `asistente-ia`: el diseño, el tema, Uriel y los planes.
