# Fase 1 · Alba: plan detallado

> Fase 0 · Génesis — entregable 6 (segunda parte). Estado: **propuesto**. Empieza cuando apruebes la Fase 0.

## Objetivo

Tener una imagen de LUCIUS arrancable, firmada e instalable desde una ISO, con la identidad Áurea básica, probada en una máquina virtual y en tu PC.

## Qué tendrás al terminar

- Una ISO que instala LUCIUS en un PC o en una máquina virtual.
- Al encender: un punto de luz que se abre en aureola, la pantalla de inicio de sesión Áurea y un escritorio con Cénit arriba y Nimbo abajo. En esta fase, Cénit y Nimbo son paneles de Plasma bien configurados; los componentes propios llegan en la Fase 2.
- Tema Día y Noche, iconos base, cursores Pluma, sonidos y cuatro fondos Cielos.
- Actualizaciones de una pieza: `bootc upgrade` instala la imagen nueva al reiniciar y `bootc rollback` vuelve a la anterior.
- Apps esenciales instaladas como Flatpak.

## Cómo fluye una versión

```mermaid
flowchart LR
    dev["Commit en GitHub"] --> ci["GitHub Actions<br/>construye y comprueba"]
    ci --> sign["Firma con cosign"]
    sign --> reg[("ghcr.io<br/>lucius · lucius-nvidia")]
    reg -->|"bootc upgrade"| pc["Tu PC<br/>se aplica al reiniciar"]
    reg --> iso["bootc-image-builder<br/>ISO y disco de VM"]
    iso --> vm["Prueba en QEMU/KVM"]
    iso --> usb["USB de instalación"]
    pc -->|"bootc rollback"| prev["Versión anterior"]
```

## Entregables

| # | Entregable | Detalle |
|---|---|---|
| E1 | Imagen base y variantes | `image/Containerfile` parte de `ghcr.io/ublue-os/kinoite-main:45`, fijada por digest. Dos variantes: `lucius` y `lucius-nvidia` (módulos abiertos de `akmods-nvidia-open`). `lucius-nvidia-legacy` (GTX 900 y 1000) solo si la verificación de `akmods-nvidia-lts` sale bien o si tu PC la necesita. |
| E2 | CI de imágenes | Workflow que construye las dos variantes, ejecuta `bootc container lint`, firma con cosign y publica en ghcr.io. Se lanza en cada cambio de `main`, cada día y a mano. Renovate propone los cambios de digest. |
| E3 | ISO e imagen de VM | Workflow bajo demanda con bootc-image-builder: ISO instalable (Anaconda) y disco qcow2 para QEMU. La receta `just iso` también la genera en un PC con Linux y Podman. |
| E4 | Marca del sistema | `os-release` propio (`NAME="LUCIUS"`, `ID=lucius`, `ID_LIKE="fedora"`), logotipo provisional (capitales romanas con una aureola sobre la «I»), «Acerca de este sistema» con datos de LUCIUS y ningún logotipo de Fedora a la vista. |
| E5 | Generador de tema | `tools/aurea_build.py` (biblioteca estándar de Python) convierte los tokens en esquemas de color Áurea Día y Noche (`.colors`), los colores del estilo de Plasma y la decoración de ventanas. Se ejecuta al construir la imagen, y un test comprueba que lo generado coincide con los tokens. |
| E6 | Escritorio Áurea | Paquete de aspecto `org.lucius.aurea`: Cénit (panel superior con menú global, bandeja y reloj) y Nimbo (panel inferior flotante solo con iconos). Además: Inter y JetBrains Mono, desenfoque activado, velocidad de animación ajustada a los tokens y controles de ventana a la izquierda. |
| E7 | Decoración de ventanas | Tema de decoración con las tres luces (oro rosa, champán y celeste), radio de 12 px y sombras de los tokens. Primera versión como tema Aurorae (SVG); si su rendimiento no basta, se adelanta la decoración nativa prevista para la Fase 2. |
| E8 | Arranque e inicio de sesión | Tema de Plymouth (un punto de luz que se abre en aureola y revela el logotipo) y tema del gestor de inicio de sesión que traiga Fedora 45 (SDDM o Plasma Login Manager; se verifica al empezar). |
| E9 | Cursores, iconos, sonidos y Cielos | Cursores Pluma (SVG convertidos a Xcursor en la construcción), set base de iconos Áurea para las apps del sistema (el resto hereda de Breeze), tema de sonidos (arranque «Acorde de Luz» de menos de 2 s, notificación, error y papelera) y cuatro Cielos: alba, día, ocaso y noche estrellada, con variantes clara y oscura. Todo original, generado por código o dibujado para LUCIUS. |
| E10 | Controladores y códecs | Heredados de la base y verificados: Mesa con aceleración de video, códecs de FFmpeg completos e `intel-media-driver`; en `lucius-nvidia`, `libva-nvidia-driver` y los módulos firmados. |
| E11 | Apps esenciales | Las del sistema van en la imagen: Arca (Dolphin, por ahora), Terminal (Konsole), Ajustes y Edén (Discover). En el primer arranque, un servicio instala desde Flathub Firefox, Gwenview, Okular, KCalc y Ark. Si la base ya trae alguna de estas apps como paquete RPM, se quita de la imagen para no duplicarla. |
| E12 | Pruebas en VM | `tests/vm/`: en la CI, arranca el disco qcow2 en QEMU/KVM, espera a `graphical.target`, comprueba que no hay unidades fallidas y guarda una captura del escritorio. |
| E13 | Documentación | Cómo probar en una VM (también desde Windows), cómo instalar en un disco aparte, cómo actualizar y volver atrás, e inscripción de la clave MOK con NVIDIA. También `LICENSE` y `LICENSES/`. |
| E14 | Mediciones de partida | Arranque (`systemd-analyze`), RAM y CPU en reposo en la VM y en tu PC, registrados en `docs/mediciones/`. Son la línea base de la Fase 7, no objetivos todavía. |

## Criterios de aceptación

La fase termina cuando se cumplen todos y hay evidencia guardada: capturas, registros de la CI y salidas de los comandos.

| # | Criterio | Cómo se comprueba | Dónde |
|---|---|---|---|
| CA1 | La CI construye las dos variantes sin errores, `bootc container lint` pasa y las imágenes están firmadas. | Workflow en verde; `cosign verify --key cosign.pub ghcr.io/<cuenta>/lucius:latest` termina bien. | CI y repositorio |
| CA2 | La imagen arranca sola en QEMU/KVM hasta el escritorio sin unidades fallidas. | Prueba de `tests/vm/`: `systemctl --failed` vacío y captura del escritorio como artefacto. | CI |
| CA3 | La ISO instala LUCIUS en una VM con UEFI y en tu PC, en un disco aparte, y se puede iniciar sesión. | Instalación guiada completa; capturas o fotos de cada paso. | VM y tu PC |
| CA4 | Las actualizaciones funcionan en los dos sentidos. | Publicar una imagen nueva; `bootc upgrade` y reiniciar muestra la versión nueva en `bootc status`; `bootc rollback` y reiniciar vuelve a la anterior; el menú de arranque ofrece las dos. | VM y tu PC |
| CA5 | La identidad Áurea se ve completa en Día y en Noche. | Lista de comprobación con capturas: arranque, inicio de sesión, Cénit, Nimbo, decoración con las tres luces a la izquierda, cursores, un Cielo, sonido de inicio y «Acerca de» con LUCIUS. | VM |
| CA6 | El hardware de tu PC funciona. | `vulkaninfo --summary` muestra tu GPU (no llvmpipe); `vainfo` lista perfiles de decodificación; audio, red, Bluetooth, y suspender y reanudar funcionan; con NVIDIA, `nvidia-smi` funciona con Secure Boot activado tras inscribir la clave MOK. | Tu PC |
| CA7 | Los tokens y el tema generado coinciden y el contraste se cumple. | `python3 tools/check_contrast.py` y el test del generador pasan en la CI. | CI |
| CA8 | Hay mediciones de partida registradas. | Archivo en `docs/mediciones/` con fecha, hardware y resultados. | VM y tu PC |
| CA9 | Todo lo distribuido es legal y original. | `LICENSES/` completo; revisión de que no hay fuentes, iconos, fondos ni sonidos de Apple o Microsoft. | Repositorio |

## Hitos y estimación

Para una persona a tiempo parcial (10–15 h por semana) con ayuda de Claude Code: **de 3 a 5 semanas**, unas 40–60 horas.

| Semana | Hito | Resultado verificable |
|---|---|---|
| 1 | M1 · Imagen mínima | CI construye, firma y publica `lucius`; arranca en QEMU (CA1 y CA2 parciales). |
| 2 | M2 · Marca y tema | `os-release`, generador de tema, esquemas Día y Noche, tipografía, paneles y decoración (CA5 parcial y CA7). |
| 3 | M3 · Arranque, cursores, sonidos y Cielos | Plymouth, inicio de sesión, cursores, iconos base, sonidos y fondos (CA5 completo). |
| 4 | M4 · ISO, NVIDIA y tu PC | ISO, instalación en VM y en tu PC, variante NVIDIA, actualizar y volver atrás (CA3, CA4 y CA6). |
| 5 | Margen | Mediciones, documentación, licencias y correcciones (CA8 y CA9). |

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Los ejecutores de GitHub tienen poco disco para construir imágenes de sistema. | Liberar espacio al empezar el trabajo, como hace Universal Blue, y construir las variantes en trabajos separados. |
| Con el repositorio privado, los minutos de Actions del plan gratuito (2000 al mes) no alcanzan para construir a diario, y cada PC necesitaría credenciales para descargar las actualizaciones. | Repositorio público (pregunta 3). Si sigue privado: construir solo a mano y guardar credenciales de lectura en cada PC. |
| La ISO, de varios GB, puede no caber en los artefactos de Actions o en una publicación de GitHub. | Comprobarlo en M4; alternativas: generarla con `just iso` en un PC con Linux, o subirla a un almacenamiento externo. |
| Inscribir la clave MOK de NVIDIA confunde la primera vez. | Guía con capturas; la pantalla de MokManager se explica paso a paso. |
| Plasma en una VM va lento sin aceleración 3D. | Usar virtio-gpu con aceleración donde se pueda; la fluidez solo se juzga en hardware real. |
| La decoración Aurorae (SVG) es más lenta que una nativa. | Medirla; si da problemas, adelantar la decoración nativa de la Fase 2. |
| La base de Fedora 45 viene de un repositorio de prueba (ver ADR-001). | Probarla en M1; plan B: `kinoite-main:44` (`gts`). |
| Las apps GTK 4 con libadwaita no admiten temas completos. | Aceptarlo: solo color de acento y modo oscuro. Se documenta. |

## Lo que necesitaré de ti

1. Las respuestas a las preguntas de la Fase 0.
2. La clave de firma de las imágenes. Puedo generar el par de claves en el contenedor y guardarlo como secreto del repositorio mediante la API de GitHub, sin que la clave privada pase por el chat. O, si lo prefieres, la generas tú con los pasos que te daré.
3. Un rato con tu PC en la semana 4: arrancar desde USB, instalar en el disco de pruebas y ejecutar algunos comandos que te daré, indicándote dónde hacerlo y qué deberías ver.
