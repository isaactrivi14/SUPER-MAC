# ADR-001 · Base del sistema

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto, que aceptó la recomendación técnica al aprobar la Fase 0

## Contexto

LUCIUS necesita una base que:

- soporte casi todo el hardware de PC actual, NVIDIA incluida, y también PCs antiguos;
- se actualice de una pieza y pueda volver atrás si algo falla (principio «siempre arrancable»);
- pueda mantenerla una sola persona con ayuda de IA;
- sirva para crear (video, foto, audio, 3D, IA y código) y para jugar;
- se pueda redistribuir legalmente.

La sección 4 del prompt maestro propone Fedora Atomic con KDE construida con bootc. Este ADR la compara con las alternativas reales y con datos de hoy.

## Opciones

| Opción | Qué sería en la práctica |
|---|---|
| **(a) Fedora Atomic + KDE con bootc** | Una imagen de contenedor que parte de `ghcr.io/ublue-os/kinoite-main` (Fedora Kinoite con códecs y extras de Universal Blue), se construye en GitHub Actions y se instala y actualiza con bootc. |
| **(b) Base Arch** | Paquetes de Arch (al estilo de SteamOS o CachyOS), con un sistema de imágenes y de vuelta atrás que tendríamos que montar nosotros. Referencia que vigilar: KDE Linux, la distribución propia de KDE basada en Arch y en imágenes, todavía joven en mi información más reciente. |
| **(c) Base Debian o Ubuntu** | Debian estable o Ubuntu LTS con KDE, más un sistema atómico casero (mkosi y systemd-sysupdate, o ABRoot como Vanilla OS). |
| **(d) Kernel propio** | (d1) un kernel escrito desde cero, o (d2) un kernel Linux modificado y mantenido por nosotros. |

**Descartadas sin puntuar:**

- **FreeBSD:** no tiene Steam ni Proton nativos, y su soporte de Wi-Fi y de GPUs recientes va por detrás.
- **Darwin (PureDarwin):** no tiene controladores de GPU modernos ni apps.
- **ReactOS:** sigue en alfa y su compatibilidad con Windows es parcial.
- **ChromiumOS y Android:** no admiten bien apps creativas de escritorio.

## Criterios

Escala de 1 (muy malo) a 5 (excelente). Los pesos reflejan lo que más condiciona que LUCIUS llegue a existir.

| Criterio | Peso | Por qué pesa así |
|---|---|---|
| Soporte de hardware | 1,5 | «Casi cualquier PC», NVIDIA incluida. |
| Rendimiento | 1 | Las diferencias entre distribuciones son pequeñas; lo que más se nota es nuestra configuración, que vale en cualquier base. |
| Mantenimiento por un equipo pequeño | 2 | Es el factor que más decide si el proyecto sobrevive. |
| Actualizaciones y vuelta atrás | 1,5 | Principio «siempre arrancable». |
| Ecosistema creativo | 1,5 | Es el propósito de LUCIUS. |
| Juegos | 1 | Importa, pero no es el foco principal. |
| Aspectos legales | 1 | Todas las opciones son viables con cuidado. |

## Comparación

| Criterio | (a) Fedora Atomic + KDE + bootc | (b) Arch | (c) Debian / Ubuntu | (d) Kernel propio |
|---|:-:|:-:|:-:|:-:|
| Soporte de hardware | 4 | 5 | 3 | 1 |
| Rendimiento | 4 | 5 | 3 | 2 |
| Mantenimiento por un equipo pequeño | 5 | 2 | 2 | 1 |
| Actualizaciones y vuelta atrás | 5 | 2 | 2 | 1 |
| Ecosistema creativo | 4 | 5 | 4 | 1 |
| Juegos | 4 | 5 | 3 | 1 |
| Aspectos legales | 4 | 4 | 4 | 4 |
| **Suma simple (máx. 35)** | **30** | 28 | 21 | 11 |
| **Suma ponderada (máx. 47,5)** | **41,5** | 36 | 27,5 | 13,5 |

### Justificación

**Soporte de hardware**

- **(a)** Fedora publica el kernel estable con pocas semanas de retraso: la imagen `kinoite-main:45` de hoy trae Linux 7.3.9. Mesa se actualiza dentro de cada versión de Fedora. Para NVIDIA, Universal Blue publica módulos firmados (`akmods-nvidia-open`) y una rama aparte (`akmods-nvidia-lts`) que puede servir para GPUs antiguas (hay que verificarlo, ver «Evidencias»).
- **(b)** Lo más nuevo, pocos días después de upstream. Las ramas antiguas de NVIDIA pasan a mantenerse en el AUR.
- **(c)** Debian estable va por detrás (Debian 13 salió con el kernel 6.12). Ubuntu lo compensa en parte con sus kernels HWE, pero para tener Mesa reciente hacen falta PPAs.
- **(d)** No tendría controladores: cada GPU, tarjeta Wi-Fi o interfaz de audio sería un proyecto de años.

**Rendimiento**

- **(a)** Paquetes compilados para cualquier x86-64. Los planificadores sched_ext están en los repositorios. Encima añadimos nuestros ajustes (zram, slices de systemd, bibliotecas x86-64-v3 mediante glibc-hwcaps) donde la medición lo justifique.
- **(b)** CachyOS demuestra que compilar para x86-64-v3 o v4 y ajustar el kernel da una ventaja medible, aunque modesta en la mayoría de cargas.
- **(c)** Parecido a (a), pero con paquetes más antiguos.
- **(d)** Optimizable en teoría, pero sin controladores no hay nada que medir.

**Mantenimiento por un equipo pequeño**

- **(a)** Toda la imagen es un Containerfile con unos pocos scripts, y se construye en GitHub Actions. Universal Blue mantiene los códecs, los módulos de NVIDIA y la plantilla; Fedora mantiene los paquetes. Bazzite, Aurora y Bluefin demuestran que este modelo funciona con equipos pequeños y miles de usuarios.
- **(b)** Al ser una distribución continua, habría que congelar copias de los repositorios, probar cada actualización y construir desde cero el sistema de imágenes y de vuelta atrás.
- **(c)** Es estable, pero el sistema atómico sería casero. KDE llega con retraso a Debian estable, y Ubuntu empuja Snap.
- **(d)** Inviable para una persona: Linux tiene miles de colaboradores y décadas de trabajo.

**Actualizaciones y vuelta atrás**

- **(a)** bootc y OSTree instalan una imagen completa y firmada que se aplica al reiniciar. La versión anterior queda en el menú de arranque y `bootc rollback` vuelve a ella. `bootc switch` cambia de variante o de canal (Estable, Beta).
- **(b)** pacman no es atómico. Las instantáneas de Btrfs ayudan, pero no garantizan un sistema coherente. SteamOS tiene su propio sistema A/B, que no está pensado para reutilizarse.
- **(c)** apt tampoco es atómico; habría que recurrir a las mismas soluciones caseras.
- **(d)** Habría que inventarlo.

**Ecosistema creativo**

- **(a)** Flathub cubre Blender, Krita, GIMP, darktable, Kdenlive, OBS, Ardour, Bitwig y Godot. DaVinci Resolve funciona en Distrobox con Rocky Linux, que es la plataforma Linux que soporta oficialmente. Fedora empaqueta ROCm, y NVIDIA publica CUDA para Fedora (o se usa en un contenedor).
- **(b)** Lo mismo, más el AUR, donde hay paquetes para casi todo (Resolve incluido). Es el catálogo más completo.
- **(c)** Algunos fabricantes (CUDA, ROCm, ciertos plugins de audio) soportan oficialmente Ubuntu antes que el resto.
- **(d)** No tendría apps.

**Juegos**

- **(a)** Steam, Proton, Gamescope y MangoHud. Bazzite, una de las distribuciones de juegos más usadas, se construye sobre esta misma base.
- **(b)** SteamOS es Arch, así que Valve prueba ahí primero.
- **(c)** Steam oficial funciona, pero con Mesa y kernels más antiguos.
- **(d)** Nada.

**Aspectos legales**

- **(a)** Fedora excluye los códecs con patentes. Los añadimos desde repositorios de terceros, como hace Universal Blue: el análisis legal es el mismo que en cualquier distribución con códecs y depende del país. Las marcas de Fedora no se pueden usar, así que LUCIUS lleva su propio `os-release` y sus logotipos y mantiene `ID_LIKE=fedora`. Los controladores de NVIDIA se redistribuyen igual que en Universal Blue, revisando su licencia.
- **(b)** Arch incluye los códecs; su nombre y su logotipo no se pueden usar.
- **(c)** Debian es limpio. La política de marcas de Canonical obliga a quitar toda referencia a Ubuntu en un sistema derivado.
- **(d)** Limpio, pero no habría nada que distribuir.

### Sensibilidad

- (b) solo superaría a (a) si existiera para Arch un sistema por imágenes maduro y reutilizable. Con un 4 en mantenimiento y otro 4 en actualizaciones, sumaría 32 frente a 30. Por eso KDE Linux figura entre las señales de revisión.
- Aunque el peso de los juegos se triplicara, (a) seguiría ganando: 49,5 frente a 46 en la suma ponderada.

## Decisión

**Se elige la opción (a):** LUCIUS se construye como imagen bootc a partir de `ghcr.io/ublue-os/kinoite-main`, con estas reglas:

1. **Base fijada.** Se fija la versión mayor de Fedora (hoy `:45`) y, en cada construcción, el digest exacto. Un trabajo automático (Renovate o una tarea programada) propone las actualizaciones de digest. Pasar a Fedora 46 es una decisión explícita: se toma después de probarla, cuando Universal Blue la publique como estable.
2. **Variantes de imagen.**
   - `lucius`: AMD, Intel y NVIDIA con los controladores libres (nouveau y NVK).
   - `lucius-nvidia`: módulos abiertos de NVIDIA para GTX 16, RTX 20 y posteriores, tomados de `ghcr.io/ublue-os/akmods-nvidia-open:main-45`.
   - `lucius-nvidia-legacy`: para GTX 900 y 1000, con `akmods-nvidia-lts`, solo si la Fase 1 confirma que esa imagen trae una rama compatible.
3. **NVIDIA se compone, no se hereda.** La imagen `kinoite-nvidia` parece sin mantener (su última versión es del 07-11-2026, con el kernel 7.2.15), así que no partimos de ella: añadimos los módulos de akmods sobre `kinoite-main`, como hacen Aurora y Bazzite.
4. **Ni Bazzite ni Aurora como base.** Son productos completos, con su marca, sus valores por defecto y sus scripts, y heredaríamos decisiones que LUCIUS quiere tomar por su cuenta (shell, tema, actualizaciones). Sí aprendemos de sus soluciones probadas, respetando sus licencias.
5. **Salida de emergencia.** Si Universal Blue dejara de publicar `kinoite-main`, el mismo Containerfile puede partir de la imagen oficial de Fedora Kinoite en quay.io; en ese caso añadiríamos nosotros los códecs y los módulos. Lo documentaremos en la Fase 1.

## Consecuencias

**Lo que ganamos**

- Actualizaciones atómicas firmadas con vuelta atrás, desde el primer día.
- Construcción reproducible en CI: cada versión de LUCIUS es un digest concreto.
- Secure Boot con módulos de NVIDIA firmados.
- Un tamaño de trabajo asumible para una persona.
- La misma tecnología que Bazzite, Aurora y Bluefin, con su comunidad y su documentación.

**Lo que cuesta**

- Cada versión de Fedora tiene unos 13 meses de soporte, así que hay que cambiar de versión al menos una vez al año.
- `/usr` es de solo lectura. Instalar software del sistema significa reconstruir la imagen. Para el usuario, las apps llegan por Flatpak, Distrobox o Homebrew, y los instaladores que escriben en `/usr` (como el `.run` de DaVinci Resolve) van dentro de Distrobox.
- Dependemos de Universal Blue, que es una comunidad y no una empresa.
- Con NVIDIA y Secure Boot, el usuario tiene que inscribir una clave MOK en el primer arranque (una pantalla azul de MokManager). El instalador puede guiarle.
- Las apps GTK4 con libadwaita solo admiten color de acento y modo oscuro, no un tema completo.
- SELinux está activo: más seguridad, y alguna fricción ocasional.

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Universal Blue cambia o abandona `kinoite-main`. | Baja | Alto | Fijar por digest; plan B con la imagen oficial de Fedora; seguir sus anuncios. |
| La base de Fedora 45 que usa Universal Blue viene hoy de un repositorio de prueba (`quay.io/fedora-remix-atomic-desktops-preview/kde`), mientras que la de Fedora 44 viene del habitual (`quay.io/fedora-ostree-desktops/kinoite`). | Media | Medio | Probar en VM antes de fijarla; `gts` (Fedora 44) como plan B; confirmar el motivo en la Fase 1. |
| No hay rama de NVIDIA compatible empaquetada para las GTX 900 y 1000. | Media | Medio | Verificar `akmods-nvidia-lts` en la Fase 1; si no sirve, nouveau o NVK, documentados como limitación. |
| Patentes de códecs según el país. | Baja en uso personal | Alto en un lanzamiento público | Revisión legal antes de la Fase 7; opción de descargar los códecs en el primer arranque. |
| Fedora cambia de gestor de inicio de sesión (SDDM o Plasma Login Manager). | Media | Bajo | Dar tema al que traiga la imagen; verificarlo en la Fase 1. |
| Con el repositorio privado, la CI y el registro de imágenes superan el plan gratuito de GitHub. | Alta | Alto | Hacer público el repositorio (pregunta 3 de la Fase 0). |

## Cuándo revisar esta decisión

- Si dos versiones seguidas de Fedora rompen algo crítico que en Arch funciona.
- Si KDE Linux u otro proyecto ofrece imágenes Arch mantenidas y pensadas para sistemas derivados.
- Si Universal Blue deja de publicar `kinoite-main` o los akmods de NVIDIA.
- Si las mediciones demuestran que KWin limita a Éter. Eso sería otro ADR, sobre el compositor.

## Evidencias

Consultado el 21-12-2026 desde el contenedor del repositorio, con la API anónima del registro ghcr.io (manifiestos y etiquetas).

| Imagen | Etiqueta | Versión | Kernel | Creada | Base declarada |
|---|---|---|---|---|---|
| `ghcr.io/ublue-os/kinoite-main` | `45` = `latest` | 45.20261221.0 | 7.3.9-300.fc45 | 21-12-2026 | `quay.io/fedora-remix-atomic-desktops-preview/kde` |
| `ghcr.io/ublue-os/kinoite-main` | `44` = `gts` | 44.20261204.0 | 7.3.6-200.fc44 | 04-12-2026 | `quay.io/fedora-ostree-desktops/kinoite` |
| `ghcr.io/ublue-os/kinoite-main` | `beta` | 45.20261108.0 | 7.2.15-300.fc45 | 08-11-2026 | `quay.io/fedora-ostree-desktops/kinoite` |
| `ghcr.io/ublue-os/kinoite-nvidia` | `45` | 45.20261107.0 | 7.2.15-300.fc45 | 07-11-2026 | `quay.io/fedora-ostree-desktops/kinoite` |
| `ghcr.io/ublue-os/akmods-nvidia-open` | `main-45` | — | — | 19-12-2026 | — |
| `ghcr.io/ublue-os/akmods-nvidia-lts` | `main-45` | — | — | 19-12-2026 | — |
| `ghcr.io/ublue-os/akmods-nvidia` (módulos cerrados) | solo `centos-10` y `coreos-stable-42` | — | — | — | — |

- Todas las imágenes de sistema declaran `containers.bootc=1`, es decir, son compatibles con bootc.
- El digest de `kinoite-main:45` tiene firma de cosign publicada (etiqueta `.sig`).
- La etiqueta `beta` sigue en una versión previa de Fedora 45, de modo que aún no hay Fedora 46 en beta.

**Sin verificar todavía.** Este entorno no permite descargar las capas de las imágenes, así que quedan pendientes:

- la versión de Plasma de Fedora 45;
- el gestor de inicio de sesión;
- la versión del controlador de NVIDIA en cada akmods.

Se comprueban en la Fase 1 dentro de la imagen construida, con `rpm -q plasma-workspace sddm` y `rpm -qa 'kmod-nvidia*'`.

**Cómo repetir la consulta** en cualquier Linux con skopeo y jq (en tu PC o en la máquina virtual):

```bash
skopeo inspect --raw docker://ghcr.io/ublue-os/kinoite-main:45 | jq .annotations
```

Deberías ver `org.opencontainers.image.version` y `ostree.linux` con la versión de Fedora y la del kernel.
