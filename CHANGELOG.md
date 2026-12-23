# Registro de cambios

Aquí se anotan los cambios importantes de LUCIUS, con un formato inspirado en [Keep a Changelog](https://keepachangelog.com/). Hasta que haya imágenes publicadas (Fase 1), los cambios se agrupan por fase; después, cada versión tendrá su número.

## [Sin publicar]

### Fase 1 · Alba — en curso desde el 21-12-2026

#### Añadido

- Imagen mínima de LUCIUS: `image/Containerfile` sobre `kinoite-main:45` fijada por digest, con scripts de construcción numerados (política de firmas, información de la imagen y ajustes de hardware) y sus tests (`image/build/`, `tests/image/`).
- CI de la imagen (`.github/workflows/build.yml`): construye, pasa `bootc container lint`, arranca la imagen en QEMU/KVM, guarda el informe y una captura y, cuando existe la clave, publica en ghcr.io, firma con cosign y verifica la firma como lo hará el sistema instalado.
- Comprobaciones en cada cambio (`.github/workflows/checks.yml`): tokens, tests, enlaces, archivos generados, formato DTCG con Terrazzo, ShellCheck, actionlint y licencias con REUSE.
- Renovate: propone cada lunes el digest nuevo de la imagen base y fija las acciones de GitHub por su digest.
- ADR-002 «Firma y verificación de las imágenes» y ADR-003 «Licencias», aceptados; `LICENSE`, `LICENSES/` y `REUSE.toml`.
- Guía para crear la clave de firma (`docs/guias/clave-de-firma.md`).
- «Lo mejor de macOS, en LUCIUS»: qué se toma de macOS en diseño, funciones y optimización, y cómo llega a LUCIUS (`docs/INSPIRACION-MACOS.md`).
- Propuesta de diseño Áurea v1 «Luz y cristal»: maquetas, trece iconos y dos Cielos en 3D (`design/aurea/v1/`), y el script que genera las escenas con Blender Cycles (`tools/aurea3d.py`).
- Especificación del asistente Uriel, que ve la pantalla y actúa con modelos gratuitos (`prompts/LUCIUS_PROMPT_ASISTENTE_IA.md`), y su plan: inventario, brechas, arquitectura con Custodio en KWin, modelos locales recomendados, fases A1 a A9 y preguntas (`docs/asistente/PLAN.md`, `docs/asistente/PROGRESO.md`).
- ADR-004 «Uriel: proveedores y coste cero» y ADR-005 «Custodio: la ruta de confianza en KWin», aceptados.
- Uriel, fase A1 (rama `asistente-ia`): `uriel-core`, el servicio `urield` en el bus de sesión y la orden `uriel` (`ask`, `status` y `bench`), con la guardia de coste, el proveedor simulado, la precarga del modelo y métricas locales sin texto. Entra en la imagen y la prueba de la VM lo comprueba con un servidor de modelos de prueba (`services/`, `image/build/40-uriel.sh`, `tests/vm/uriel-checks.sh`).
- `docs/capturas/`: LUCIUS de verdad, en la máquina virtual de la CI, y el README las enseña.
- Job «Uriel (Rust)» en las comprobaciones: rustfmt, clippy, tests, prueba de extremo a extremo en D-Bus, lectura de una ventana de prueba y cargo-deny.
- Guía para probar Uriel con un modelo local (`docs/guias/uriel-modelo-local.md`).
- Trabajo en equipo de dos agentes: reglas comunes (`AGENTS.md`), el carril de Claude Code (`CLAUDE.md`) y el de Gemini en Antigravity (`GEMINI.md`), la comunicación por GitHub (la incidencia de coordinación #1 y una incidencia por entrega), las auditorías cruzadas en cada pull request, los niveles de esfuerzo por tipo de tarea y el prompt de arranque de Gemini (`prompts/LUCIUS_PROMPT_GEMINI.md`).
- ADR-006 «Laboratorio de IA en Kaggle», aceptado: Gemini evalúa y afina con las GPUs gratuitas de Kaggle los modelos locales de Uriel, que nunca llama a Kaggle.
- Uriel, paso A2.1 (rama `asistente-ia`): la biblioteca `uriel-screen`, que lee el árbol de accesibilidad (AT-SPI) del escritorio con zbus, sin dependencias nuevas; el método `Screen` de `urield`, que enciende la accesibilidad de la sesión, y la orden `uriel screen`. Nunca lee los campos de contraseña ni guarda texto en el registro. Con su prueba en un escritorio virtual con GTK (`services/tests/atspi.sh`) y en la VM de la CI con KWin y una app de Qt.
- Uriel, paso A2.2: el formato compacto v2 de la pantalla (`docs/asistente/FORMATO-PANTALLA.md`), medido con tres aplicaciones de KDE en la VM: entre un 26 % y un 32 % menos de tokens que la v1.
- Uriel, paso A2.3: dónde está cada ventana y cada elemento de la pantalla. Un guion que `urield` carga en KWin le cuenta las ventanas, y con la barra abierta Uriel sigue leyendo la ventana en la que se estaba trabajando. La prueba de la VM hace clic con el ratón donde Uriel dice (`services/uriel-screen/src/kwin.rs`, `kwin.js`).
- Uriel contesta sobre lo que hay en la pantalla: `uriel ask "¿qué hay en mi pantalla?"` la lee antes de preguntar al modelo, y solo entonces. Se puede forzar, evitar o apagar (`services/uriel-core/src/question.rs`, `[assistant] screen` en `uriel.toml`).
- El formato de los cambios de la pantalla: qué líneas son nuevas, cuáles son distintas y qué números ya no están. Es la primera pieza de la copia viva (A2.4), y la suite del laboratorio ya lo usa.
- La barra de Uriel (`shell/uriel/`): una cápsula de cristal con un aura que responde a cuatro estados (escondida, en espera, escuchando y pensando), que se abre con Super + U y se maneja por D-Bus. Es la interfaz: contestar llega en A5.2, y la voz, en A8.
- La experiencia de Uriel en un prototipo que se prueba en el navegador: once momentos, desde que contesta hasta que pide permiso, y qué dibuja Uriel y qué dibuja Custodio (`design/uriel/`, `tools/aurea_uriel.py`). Es el diseño de las fases A3 y A5, no el programa.
- El escritorio de la Fase 2 en un prototipo que se usa en el navegador: menús arriba, dock que crece, búsqueda, ventanas que se colocan solas, Centro de control, avisos, los cinco gestos del movimiento y la bienvenida, con su especificación y sus atajos (`design/escritorio/`, `tools/aurea_escritorio.py`). Es el diseño, no el sistema.
- Los cursores Pluma, dibujados por código: 25 cursores en SVG y en Xcursor, con la flecha en forma de pluma y el Eclipse como espera (`tools/aurea_cursors.py`). No están en la imagen hasta que el responsable los apruebe.
- Dos Cielos nuevos en 4K, el mediodía y el ocaso, y el fondo «Mediodía y Ocaso», que cambia con el tema y se elige en la lista de fondos (`tools/aurea3d.py`).
- Los sonidos de LUCIUS, hechos por código y sin muestras: el «Acorde de Luz», el aviso, el error y la papelera (`tools/aurea_sounds.py`). No están en la imagen hasta que el responsable los escuche.
- Marca: el símbolo Eclipse y el nombre, dibujados por código, y el icono en 3D (`design/marca/`, `tools/lucius_logo.py`).
- Áurea en los tokens: los tres materiales, el Oro como quinto acento, los radios nuevos y el perfil de alto contraste Luz pura; seis combinaciones y 191 pares de contraste en cada una.
- Kit de interfaz y cinco maquetas en Día y en Noche, generados desde los tokens (`design/aurea/kit/`, `design/aurea/maquetas/`, `tools/aurea_kit.py`).
- El tema del escritorio (`theme/`, `docs/diseno/TEMA.md`): colores, cristal de los paneles, tema global con Cénit y Nimbo, decoración de ventanas con las tres luces, controles de las aplicaciones con Union, 24 iconos en 3D y 212 de línea, la barra de herramientas de Dolphin y la pantalla de carga con el Eclipse. Lo generan `tools/aurea_build.py`, `tools/aurea_aurorae.py` y `tools/aurea_icons.py`.
- El sistema se llama LUCIUS: `os-release` dice «LUCIUS 45 (Alba)», con Fedora como base, y «Acerca de este sistema» enseña el icono y sus datos (`image/build/22-os-release.sh`).
- Cénit dice en negrita qué aplicación se está usando y tiene su propio reloj, con la letra de los menús en cualquier monitor, y Nimbo separa la papelera con una línea (`theme/plasmoids/`).
- La imagen instala el tema, las tipografías Inter y JetBrains Mono, los fondos y la barra de Uriel (`image/build/50-aurea.sh`, `image/build/60-uriel-bar.sh`), y sale en español hasta que se elija otro idioma (`image/build/25-language.sh`).
- Pruebas de rendimiento de LUCIUS frente a Windows en el mismo portátil (`pruebas/`): diez pruebas, los mismos programas en los dos sistemas, el recorrido entre uno y otro con una sola orden, `EMPEZAR.cmd`, y el informe. LUCIUS arranca desde un USB, con los discos del equipo en solo lectura. Los dos lados están ensayados en GitHub Actions: LUCIUS arranca del USB con el arranque seguro, pasa las diez pruebas y devuelve el equipo a Windows, también si se cuelga. La imagen para el USB está hecha y espera en un borrador de versión, con [la lista de lo que hace falta](pruebas/PREPARACION.md). En un portátil no se ha hecho todavía.
- Plan de optimización de LUCIUS frente a Windows: qué se cambiaría en el arranque, los gráficos, el disco, la memoria y el núcleo, en qué orden y qué medida decide cada cambio (`docs/rendimiento/PLAN.md`). No hay nada aplicado.
- La pantalla de arranque de LUCIUS: la luz sale de detrás del mundo mientras el sistema arranca y se esconde al apagar. La dibuja `tools/aurea_boot.py` al construir la imagen, y va también al final del initramfs, sin volver a crearlo (`tools/initramfs_add.py`, `image/build/70-boot-screen.sh`).
- El inicio de sesión, el bloqueo y el asistente del primer arranque llevan nuestro cielo de Noche. El asistente saluda con el nombre de LUCIUS en once idiomas y deja elegir entre Día y Noche con dos capturas del escritorio real (`image/build/56-first-boot.sh`, `theme/setup/`, `tools/setup_texts.py`).
- Los temas Áurea Día y Áurea Noche tienen su miniatura en Preferencias del sistema (`theme/previews/`).
- La prueba de la VM hace lo que hará una persona con un PC nuevo: vigila la pantalla de arranque, recorre el asistente del primer arranque, crea su cuenta, entra con su contraseña y usa el escritorio con el teclado y el ratón, con una captura de cada paso (`tests/vm/first-boot.sh`, `tests/vm/desktop-tour.sh`, `tests/vm/desktop-checks.sh`, `tests/vm/boot_screen.py`, `tests/vm/qmp.py`).
- ADR-007 «Estilo de las aplicaciones», propuesto: Union, el motor nuevo de KDE, con Breeze como salida.
- Laboratorio de IA, fase K1 (`ia/`): 116 casos sintéticos con el formato real de la pantalla, el evaluador y sus tests.
- Planes de Enlace, para enviar archivos entre LUCIUS, iPhone, Mac y Android (`docs/enlace/`), y de LUCIUS en un PC en la nube (`docs/nube/`), pendientes de aprobación.

#### Cambiado

- **Cristal en casi todo:** Cénit y Nimbo, siempre; las barras de título; lo que se abre desde los paneles; los widgets del escritorio, y la terminal, que tiene sus propios colores. También los menús, las listas desplegables y las ayudas de las aplicaciones, y las barras del gestor de archivos y del editor, con un estilo propio que se pone delante del de KDE (`shell/cristal/`). Cristal es el material de fábrica, en lugar de Velo, y el texto secundario tiene una tinta propia para leerse encima (`docs/diseno/TEMA.md`, `theme/plasma/konsole/`).
- La prueba de la VM instala la imagen con su propio bootc, como en un PC, en lugar de fabricar un disco aparte: de 17 minutos a entre 6 y 8 (`tests/vm/make-disk.sh`). Con eso y lo de abajo, una construcción pasa de unos 72 minutos a unos 25.
- ADR-001 «Base del sistema», aceptado.
- Licencias: los recursos de diseño de `theme/`, la documentación de `ia/` y las reglas de los agentes pasan a CC BY-SA 4.0, como pide ADR-003; las plantillas, los scripts y los notebooks siguen con GPL (entrega #4).
- Plan: mientras Antigravity está en pausa, hasta hacia el 28-12-2026, sus carriles esperan y Claude Code adelanta el suyo y las entregas de Gemini.
- Plan de la Fase 1: en curso; Renovate sustituye a la construcción diaria; la clave de firma la crea el responsable del producto; el gestor de inicio de sesión es Plasma Login Manager.
- ADR-002: evidencias del formato de firma, de la firma sin claves y del ensayo completo con una clave desechable.
- Los cambios de documentación y las maquetas no lanzan la construcción de la imagen; los tokens, el tema, los fondos y las licencias, sí, porque entran en ella.
- Los iconos 3D pasan a 1024 px, con diez nuevos, y los dos Cielos, a 4K.
- El centro de bienvenida de KDE ya no se abre solo encima del primer escritorio. Sigue en el lanzador.
- El gestor de archivos ya no enseña el disco del sistema ni sus particiones de arranque; los discos que se conectan sí salen.
- La CI guarda cada capa de la imagen en un segundo; antes tardaba cinco minutos, porque Podman comparaba el sistema entero (`.github/scripts/prepare-runner.sh`).
- Las ramas `gemini/…` no construyen la imagen en cada push: solo cuando llegan a un pull request.
- Plan del asistente aprobado, con una sección nueva de tiempo real: copia viva de la pantalla en A2, bucle rápido en A4 y `uriel bench` en A1.
- Uriel funciona a coste cero: solo modelos locales y gratuitos, sin ninguna opción de pago (prompt maestro, visión y arquitectura). Claude sigue en LUCIUS como Claude Code, con la suscripción.

#### Corregido

- `mcelog.service` fallaba en la máquina virtual de la CI. Ahora solo arranca en procesadores Intel y fuera de una máquina virtual.
- Los iconos de la barra de Uriel desaparecían al abrirla por segunda vez.
- Uriel creía que el teclado en pantalla de KDE era la ventana en uso. Ahora no cuenta las ventanas de la maquinaria del escritorio, ni las vacías.
- `grub-boot-success.service` fallaba en cada sesión, dos minutos después de entrar. Se apaga, porque aquí nadie lee lo que apunta.
- La cuenta que creaba el asistente del primer arranque con el «Tema oscuro» se quedaba con el tema de Fedora.
- El campo de la contraseña del inicio de sesión y del bloqueo salía gris claro sobre el cielo de noche. Ahora es de cristal (`image/build/57-lock-screen.sh`).
- Los menús de Cénit se quedaban en blanco sobre blanco al pasar el cursor, en Día. Ahora llevan el azul de acento detrás.
- Cénit decía «Escritorio» si una ventana ya estaba abierta cuando nacía la barra. Ahora dice su nombre.
- El fondo de pantalla se veía nítido en las cuatro esquinas del dock, sin desenfocar, con el primer tema de cada sesión. Es un fallo de KDE en los sistemas de OSTree, que su próxima versión ya corrige; el tema lo esquiva.

### Fase 0 · Génesis — 21-12-2026

#### Añadido

- Prompt maestro y prompts por fase (`prompts/`).
- Visión en diez líneas y supuestos (`docs/VISION.md`).
- Arquitectura por capas, con diagramas Mermaid (`docs/ARQUITECTURA.md`).
- ADR-001 «Base del sistema», en estado propuesto: Fedora Atomic con KDE Plasma y bootc, a partir de `ghcr.io/ublue-os/kinoite-main:45` (`docs/adr/`).
- Tokens de diseño Áurea v0 en formato DTCG: núcleo, temas Día y Noche y perfil Esencial (`design/aurea/tokens/`).
- Comprobador de tokens y de contraste WCAG 2.2, con sus tests y su informe (`tools/check_contrast.py`, `tools/test_check_contrast.py`, `design/aurea/CONTRASTE.md`).
- Vista previa de Áurea generada desde los tokens, con capturas de Día y Noche (`tools/preview_tokens.py`, `design/aurea/preview.html`, `design/aurea/preview/`).
- Estructura del repositorio (`docs/ESTRUCTURA.md`) y plan de la Fase 1 · Alba con criterios de aceptación (`docs/fases/FASE-1-ALBA.md`).
- Estado del proyecto (`docs/ESTADO.md`), este registro de cambios y `.gitignore`.

#### Cambiado

- `README.md`: enlaces a los documentos de la Fase 0.
