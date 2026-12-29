# Registro de rendimiento — Lote 1 (`gemini/perf`)

> Rama dedicada **`gemini/perf`** creada desde `origin/asistente-ia` (`c59be32`). No toca `main`, `asistente-ia`, `docs/ESTADO.md`, `CHANGELOG.md` ni `docs/rendimiento/PLAN.md`. Fecha: 29-12-2026.

Este documento resume el **Lote 1 (bajo riesgo y máximo impacto)** ejecutado por Antigravity (Gemini) como Ingeniero Principal de Rendimiento para el piso mínimo **Intel Celeron (2 núcleos), 8 GB de RAM, 512 GB y GPU integrada compartida**, preservando al **100 % la fidelidad visual de Áurea v1 («Luz y cristal»)** y la compatibilidad universal `x86-64` (`v1`).

## Commits del lote

| Commit | Alcance | Resumen |
|---|---|---|
| `0f9051e` | Documentación y contrato | Añade [OPTIMIZACION-APPS.md](../OPTIMIZACION-APPS.md), [RAM-MACOS-LINUX.md](RAM-MACOS-LINUX.md) y [KIT-MEDICION.md](KIT-MEDICION.md). |
| `9f88287` | `shell/` (Áurea v1 sin pérdida) | Caché 9-slice en `QPixmap` para `Cristal::paintPopup()` con `PopupKey` explícito (`qHashMulti`) y respaldo directo en escalado fraccional no alineado; evita llamadas redundantes a `KWindowEffects::enableBlurBehind()` (guardando `lastWindow`, `lastGlass` y `lastRect`); bandera `dirty` en `WindowGlass`; retorno temprano tras `fwidth(d)` y eliminación de `pow(..., 2.0)` en `shell/uriel/shaders/aura.frag`. |
| `e741358` | `image/` (RAM, ZRAM, E/S y servicios) | `sysctl.d/60-lucius-perf.conf` (`swappiness=150`, `page-cluster=0`, `watermark_scale_factor=125`, `watermark_boost_factor=0`), `zram-generator.conf.d/60-lucius-zram.conf` (`lz4`), `tmpfiles.d/60-lucius-memory.conf` (`zswap=N`), `udev/rules.d/61-lucius-io.rules` (`mq-deadline` solo para SSD USB con `uas`), perfil `tuned` `lucius-rendimiento` basado en `balanced` (sin tocar `/etc/tuned/ppd.conf` para evitar colisión en `55-system-files.sh`) y `image/build/35-services.sh` (desactiva vía preset `ModemManager.service`, `raid-check.timer` y `mdmonitor.service` —reactivación normal con `systemctl enable --now`— y pospone `flatpak-system-update.timer`, `fwupd-refresh.timer` y `dnf-makecache.timer` fuera del arranque). |
| `c77b752` | `services/` (Rust / `urield`) | `panic = "abort"` en `[profile.release]`; `#[tokio::main(flavor = "current_thread")]` en `urield` y `uriel-cli`; barrido de peticiones en `urield` gobernado por `tokio::sync::Notify` (sin `interval(5s)` en reposo); caché de configuración por metadatos (`mtime`, tamaño e inodo) para evitar leer/parsear TOML cuando no cambia el archivo. |
| `cb5ffc7` | `image/` | Bloque `REUSE-IgnoreStart/End` alrededor del heredoc SPDX generado en `35-services.sh`. |
| `55035ea` | Documentación | Versión inicial de este registro de rendimiento. |
| `955a8b0` | `services/Cargo.lock` | Actualiza `zbus` y `zbus_macros` de `6.8.0` a `6.9.0` para corregir `RUSTSEC-2026-0724` (detectado por `cargo-deny` en la ejecución CI `52422632127`). Sin dependencias nuevas. |
| `61-lucius-io.rules` | `image/` | Amplía `mq-deadline` a **todos** los SSD `sd[a-z]` no rotacionales (SATA interno + USB), manteniendo `BFQ` en HDD y `none` en NVMe, y conservando soporte de `IOSchedulingClass=idle`. |

## Resultados medidos antes vs. después

Etiquetas de evidencia: **[Medido]** en este entorno VM x86_64 o en CI; **[A validar en Celeron físico]** requiere hardware real; **[Pendiente en CI]** no compilado en `Comprobaciones` (solo se ejecuta en el flujo `Imagen`).

### Binarios `release` de Rust (`[Medido]`)

| Métrica | Antes (`c59be32`) | Después (`c77b752`) | Diferencia |
|---|---:|---:|---:|
| `uriel` (`release`) | `4 701 232` B (4,5 MiB) | `3 964 704` B (3,8 MiB) | **−736 528 B (−15,7 %)** |
| `urield` (`release`) | `5 102 296` B (4,9 MiB) | `4 279 680` B (4,1 MiB) | **−822 616 B (−16,1 %)** |
| Suma ambos binarios | `9 803 528` B (9,35 MiB) | `8 244 384` B (7,86 MiB) | **−1 559 144 B (−15,9 %)** |
| Tiempo compilación `release` | `1m 33s` (incluyó descarga de crates) | `1m 09s` (caché caliente) | Informativo, no comparable 1:1 |

### Comportamiento en reposo de `urield` (`[Medido]` bajo `dbus-run-session`)

| Métrica | Valor observado (`c77b752`) | Nota |
|---|---|---|
| `VmRSS` | `4 148 kB` (~4,05 MiB) | Estable tras 1 s y tras 6 s adicionales |
| `Threads` | `1` | Sin hilos trabajadores extra de Tokio |
| `voluntary_ctxt_switches` | `12` (t=1 s) → `25` (t=7 s) | Atribuible a los reintentos acotados de `reach_kwin` (`KWIN_TRIES`, ~44 s) sin KWin; tras agotarse, el *sweeper* queda aparcado en `Notify` |
| `nonvoluntary_ctxt_switches` | `0` | Sin expulsiones por el planificador |

### Huella decodificada de fondos Cielos (`[Medido]` en archivos del repo)

| Archivo | Dimensiones | Tamaño en disco | RAM/VRAM RGBA decodificada |
|---|---|---:|---:|
| `design/aurea/v1/cielos/cielo-alba.webp` | `3840×2160` | `262 544` B | **31,6 MiB** |
| `design/aurea/v1/cielos/cielo-dia.webp` | `3840×2160` | `299 694` B | **31,6 MiB** |
| `design/aurea/v1/cielos/cielo-noche.webp` | `3840×2160` | `478 452` B | **31,6 MiB** |
| `design/aurea/v1/cielos/cielo-ocaso.webp` | `3840×2160` | `321 224` B | **31,6 MiB** |
| `theme/login/noche.webp` | `3840×2160` | `318 176` B | **31,6 MiB** |
| `theme/setup/sky/5120x2880.jxl` | `5120×2880` | `340 KB` (~333 KiB) | **~56,3 MiB** (ya limitado con `sourceSize: Qt.size(640, 360)` en `main.qml`) |

### Verificaciones ejecutadas (`[Medido]`)

- **CI `Comprobaciones` (`52422632127` sobre `55035ea`):** en verde `Tokens y documentación (Python 3.9 y 3.13)`, `Scripts y workflows` (incluye `shellcheck` sobre `35-services.sh`), `Formato DTCG (Terrazzo)`, `Licencias (REUSE)` y todos los pasos de `Uriel (Rust)` salvo `cargo-deny` (`RUSTSEC-2026-0724` en `zbus 6.8.0`, corregido en `955a8b0`).
- **Local tras `955a8b0`:** `cargo clippy -- -D warnings`, `cargo test` (**93/93**), `services/tests/e2e.sh` (**23/23**).
- **Local del lote:** `tests/image` (**41/41**), `tests/vm` (**8/8**), `ia/tests` (**21/21**), `pruebas/tests` (**80/80**), `check_links.py` (**591/0**), `reuse lint` (**755/755**), `check_contrast.py` (**6 combinaciones, `0 failed`, `Theme parity: ok`**).

### Lo que NO pudo validarse todavía

- **[Pendiente en CI (`Imagen`)]** Compilación C++/Qt6 y `ctest` de `shell/cristal/` (`Qt6Widgets` no instalado en este entorno) y validación `qsb` de `shell/uriel/shaders/aura.frag` (en `Comprobaciones` no corre `shell-build`).
- **[A validar en Celeron físico]** Arranque, consumo en reposo, *1% lows* de KWin, latencia DSQ (`scxtop`) y comparativa A/B `lz4` vs `lzo-rle` vs `zstd` siguiendo [KIT-MEDICION.md](KIT-MEDICION.md).
- **[A validar en VM de CI]** Comprobar que `image/system_files/` no colisiona con ningún archivo de la imagen base (`55-system-files.sh`) y que `zram-generator`, `tmpfiles.d`, `sysctl.d`, `udev` y `35-services.sh` se aplican correctamente en el arranque.
- **Aviso sobre fallo previo en `asistente-ia` (`51445781357`):** el flujo `Imagen` sobre `c59be32` (anterior a `gemini/perf`) ya reportó `DESKTOP-CHECK bar-session fail` (`0 frames per second`) y `click-opens-Imágenes fail`. No es una regresión de `gemini/perf`.

## Decisiones descartadas (cero *bloat*)

- **`kernel-cachyos`:** descartado para la imagen universal (`v3` por defecto, `v2` en `lts`/`server`, sin firma Secure Boot estándar y sin NVIDIA precompilado desde feb. 2026). Detalle en [RAM-MACOS-LINUX.md](RAM-MACOS-LINUX.md).
- **`oracle/bpftune`:** descartado por defecto (daemon BPF residente + fricción con *lockdown*).
- **`scx_layered` en 2 núcleos:** descartado para Celeron; `scx_cosmos`/`scx_lavd` quedan solo como experimento A/B opcional.
- **`/etc/tuned/ppd.conf`:** no se sobrescribe desde `image/system_files/` para evitar fallo de colisión en `55-system-files.sh`.

## Contrato de traspaso para Claude Code

1. **Integración de `gemini/perf`:** revisar el PR/entrega y ejecutar la CI completa (especialmente `shell-build` para `shell/cristal/` + `aura.frag` y la construcción de imagen/VM para `image/`).
2. **Construcción de futuras apps:** seguir los presupuestos de RAM/arranque, stack recomendado, protocolo *App Nap* + PSI y reglas de E/S/IPC definidos en [OPTIMIZACION-APPS.md](../OPTIMIZACION-APPS.md). No implementar `apps/` desde el carril de rendimiento.
3. **Siguiente lote propuesto (Lote 2 pendiente de VM/imagen base, esfuerzo `high`):**
   - Evaluar *initramfs* reducido en `image/build/70-boot-screen.sh` (`250,1 → 108,3 MB` omitiendo `nouveau nova_core nova_drm amdgpu radeon`, manteniendo Intel/FIDO2/`simpledrm`) y actualizar `tests/image/test_build_scripts.py` cuando el responsable apruebe R2.
   - Inspeccionar en la imagen base las unidades `fedora-atomic-desktop-mandb-update.service` (21–38,8 s en cada arranque VM) y `fedora-atomic-desktop-appstream-cache-refresh.service` (9,0 s) para posponerlas fuera de la ruta crítica del arranque.
   - Cablear el perfil `tuned` `lucius-rendimiento` de forma segura (sin colisionar con la imagen base) tras comprobar `/etc/tuned/ppd.conf`.
   - En `50-aurea.sh` (tiempo de construcción, sin engordar git): generar variantes `1920x1080.webp` junto a `3840x2160.webp` para los Cielos (de **31,6 MiB → 7,9 MiB** RGBA decodificado en pantallas 1080p/768p, sin pérdida visual).
   - Ejecutar [KIT-MEDICION.md](KIT-MEDICION.md) en la VM y en Celeron físico (A/B `lz4` vs `lzo-rle` vs `zstd`, `mimalloc` vs sistema en `urield` y necesidad real de PGO/BOLT).
