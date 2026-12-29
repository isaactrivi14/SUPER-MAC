# Registro de rendimiento — Lote 1 (`gemini/perf`)

> Rama dedicada **`gemini/perf`** creada desde `origin/asistente-ia` (`c59be32`). No toca `main`, `asistente-ia`, `docs/ESTADO.md`, `CHANGELOG.md` ni `docs/rendimiento/PLAN.md`. Fecha: 29-12-2026.

Este documento resume el **Lote 1 (bajo riesgo y máximo impacto)** ejecutado por Antigravity (Gemini) como Ingeniero Principal de Rendimiento para el piso mínimo **Intel Celeron (2 núcleos), 8 GB de RAM, 512 GB y GPU integrada compartida**, preservando al **100 % la fidelidad visual de Áurea v1 («Luz y cristal»)** y la compatibilidad universal `x86-64` (`v1`).

## Commits del lote

| Commit | Alcance | Resumen |
|---|---|---|
| `0f9051e` | Documentación y contrato | Añade [OPTIMIZACION-APPS.md](../OPTIMIZACION-APPS.md), [RAM-MACOS-LINUX.md](RAM-MACOS-LINUX.md) y [KIT-MEDICION.md](KIT-MEDICION.md). |
| `9f88287` | `shell/` (Áurea v1 sin pérdida) | Caché 9-slice en `QPixmap` para `Cristal::paintPopup()` con `PopupKey` explícito (`qHashMulti`) y respaldo directo en escalado fraccional no alineado; evita llamadas redundantes a `KWindowEffects::enableBlurBehind()` (guardando `lastWindow`, `lastGlass` y `lastRect`); bandera `dirty` en `WindowGlass`; retorno temprano tras `fwidth(d)` y eliminación de `pow(..., 2.0)` en `shell/uriel/shaders/aura.frag`. |
| `e741358` | `image/` (RAM, ZRAM, E/S y servicios) | `sysctl.d/60-lucius-perf.conf` (`swappiness=150`, `page-cluster=0`, `watermark_scale_factor=125`, `watermark_boost_factor=0`), `zram-generator.conf.d/60-lucius-zram.conf` (`lz4`), `tmpfiles.d/60-lucius-memory.conf` (`zswap=N`), `udev/rules.d/61-lucius-io.rules` (`mq-deadline` solo para SSD USB con `uas`), perfil `tuned` `lucius-rendimiento` basado en `balanced` (sin tocar `/etc/tuned/ppd.conf` para evitar colisión en `55-system-files.sh`) y `image/build/35-services.sh` (desactiva vía preset `ModemManager.service`, `raid-check.timer` y `mdmonitor.service` —reactivación normal con `systemctl enable --now`— y pospone `flatpak-system-update.timer`, `fwupd-refresh.timer` y `dnf-makecache.timer` fuera del arranque). |
| `c77b752` | `services/` (Rust / `urield`) | `panic = "abort"` en `[profile.release]`; `#[tokio::main(flavor = "current_thread")]` en `urield` y `uriel-cli`; barrido de peticiones en `urield` gobernado por `tokio::sync::Notify` (sin `interval(5s)` en reposo); caché de configuración por metadatos (`mtime`, tamaño e inodo) para evitar leer/parsear TOML cuando no cambia el archivo. Sin dependencias nuevas (`Cargo.lock` intacto). |

## Resultados medidos antes vs. después

Etiquetas de evidencia: **[Medido]** en este entorno VM x86_64; **[A validar en Celeron físico]** requiere hardware real; **[Pendiente en CI]** no compilado localmente por falta de cabeceras Qt6/`qsb`/`shellcheck`.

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

### Verificaciones ejecutadas en este lote (`[Medido]`)

- `cargo fmt --manifest-path services/Cargo.toml --all --check` → OK.
- `cargo clippy --manifest-path services/Cargo.toml --workspace --all-targets --locked -- -D warnings` → OK.
- `cargo test --manifest-path services/Cargo.toml --workspace --locked` → **93 pruebas en verde** (4 + 41 + 10 + 38), 0 fallos.
- `cd services && tests/e2e.sh` → **23 comprobaciones en verde** (`e2e: todo bien`).
- `bash -n image/build/35-services.sh` + ejecución contra `LUCIUS_ROOT` sintético → OK (preset, limpieza de `wants/` y *drop-ins* de *timers*).
- `python3 -m unittest discover -s tests/image -v` → **41/41 en verde**.
- Comprobaciones globales (`check_links.py`, `reuse lint`, `check_contrast.py`, `tests/vm`, `ia/tests`, `pruebas/tests`): ejecutadas antes de publicar la rama (ver aviso en [#1](https://github.com/isaactrivi14/SUPER-MAC/issues/1)).

### Lo que NO pudo validarse localmente

- **[Pendiente en CI]** Compilación C++/Qt6 y `ctest` de `shell/cristal/` (`Qt6Widgets` no instalado en este entorno).
- **[Pendiente en CI]** Validación con `qsb` de `shell/uriel/shaders/aura.frag` (`qsb` no instalado).
- **[Pendiente en CI]** `shellcheck` sobre `image/build/35-services.sh` (`shellcheck` no instalado).
- **[A validar en Celeron físico]** Arranque, consumo en reposo, *1% lows* de KWin, latencia DSQ (`scxtop`) y comparativa A/B `lz4` vs `lzo-rle` vs `zstd` siguiendo [KIT-MEDICION.md](KIT-MEDICION.md).
- **[A validar en VM de CI]** Comprobar que `image/system_files/` no colisiona con ningún archivo de la imagen base (`55-system-files.sh`) y que `zram-generator`, `tmpfiles.d`, `sysctl.d`, `udev` y `35-services.sh` se aplican correctamente en el arranque.

## Decisiones descartadas (cero *bloat*)

- **`kernel-cachyos`:** descartado para la imagen universal (`v3` por defecto, `v2` en `lts`/`server`, sin firma Secure Boot estándar y sin NVIDIA precompilado desde feb. 2026). Detalle en [RAM-MACOS-LINUX.md](RAM-MACOS-LINUX.md).
- **`oracle/bpftune`:** descartado por defecto (daemon BPF residente + fricción con *lockdown*).
- **`scx_layered` en 2 núcleos:** descartado para Celeron; `scx_cosmos`/`scx_lavd` quedan solo como experimento A/B opcional.
- **`/etc/tuned/ppd.conf`:** no se sobrescribe desde `image/system_files/` para evitar fallo de colisión en `55-system-files.sh`.

## Contrato de traspaso para Claude Code

1. **Integración de `gemini/perf`:** revisar el PR/entrega y ejecutar la CI completa (especialmente `shell-build` para `shell/cristal/` + `aura.frag` y la construcción de imagen/VM para `image/`).
2. **Construcción de futuras apps:** seguir los presupuestos de RAM/arranque, stack recomendado, protocolo *App Nap* + PSI y reglas de E/S/IPC definidos en [OPTIMIZACION-APPS.md](../OPTIMIZACION-APPS.md). No implementar `apps/` desde el carril de rendimiento.
3. **Siguiente lote propuesto (Lote 2, esfuerzo `high`):**
   - Evaluar *initramfs* reducido en `image/build/70-boot-screen.sh` (solo si la VM de CI confirma el ahorro de ~140 MB medido en [PLAN.md](PLAN.md)).
   - Cablear el perfil `tuned` `lucius-rendimiento` de forma segura (sin colisionar con la imagen base) tras comprobar `/etc/tuned/ppd.conf`.
   - Ejecutar [KIT-MEDICION.md](KIT-MEDICION.md) en la VM y, cuando haya hardware, en Celeron físico (A/B `lz4` vs `lzo-rle` vs `zstd`, `mimalloc` vs sistema en `urield` y necesidad real de PGO/BOLT).
   - Evaluar `sourceSize` y cacheo de texturas para los Cielos 4K en sesiones 1080p/768p.
