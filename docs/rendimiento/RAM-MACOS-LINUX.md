# Gestión de RAM «estilo Apple» replicada en Linux (LUCIUS)

> **Autor:** Gemini (rama `gemini/perf`). Última revisión: 28-12-2026.
> Complementa a [`docs/rendimiento/PLAN.md`](PLAN.md) sin duplicar ni apilar daemons.

## 1. Equivalencias técnicas reales

| Mecanismo macOS | Equivalente Linux en LUCIUS | Qué SÍ se iguala | Límite físico / qué NO se iguala |
|---|---|---|---|
| **Compressed Memory** | **ZRAM (`lz4`)** + `vm.swappiness=150` + `vm.page-cluster=0` + **`zswap=0`** + **MGLRU** | Compresión rápida de páginas frías en RAM sin tocar disco/USB y desalojo preciso de páginas inactivas (MGLRU ya integrado en Linux 7.3). | En 2 núcleos Celeron, **`zstd`** gasta más CPU y añade latencia de *stall* que **`lz4`** **[Estimado; a validar A/B]**. `zswap` queda apagado porque no hay swap en disco/USB y duplicaría la compresión. |
| **Unified Memory / Zero-copy** | **Intel iGPU + DMA-BUF en Wayland + explicit sync** + `sourceSize` exacto en QML/cachés | Elimina copias redundantes CPU↔CPU entre cliente, KWin y *direct scanout*. | No iguala el ancho de banda HBM/LPDDR5 multi-canal de Apple Silicon: en Celeron (DDR4 a menudo *single-channel*) el cuello real es el ancho de banda compartido. |
| **App Nap** | **`cgroups v2`** (`CPUWeight`, `IOWeight`, `MemoryHigh`, **`cgroup.freeze`**) + `TimerSlackNSec` guiado por foco de KWin | Suspensión casi total de apps minimizadas/ocultas sin interferir con el escritorio. | Requiere lista de inhibidores (audio PipeWire, descargas, D-Bus activo, SSH, renders, `urield`) para no cortar trabajo real. |
| **Purgeable Memory / Jetsam** | **PSI (`/proc/pressure/memory`)** + **un único daemon OOM: `systemd-oomd`** (ya activo en LUCIUS) + señales cooperativas (`MADV_FREE`/`MADV_COLD`) | Evita *thrashing* antes del congelamiento y cierra primero el cgroup menos prioritario. | Linux no descarta páginas anónimas arbitrariamente sin cooperación de la app. **`earlyoom` y `nohang-desktop` se descartan** para evitar daemons que compiten entre sí. |
| **Lazy loading & deduplicación** | **`systemd` socket/D-Bus activation** + poda de servicios Kinoite + **`composefs`/`erofs`** (a verificar en `kinoite-main:45`) + `noatime`/`lazytime` | Cero RAM de servicios ociosos y compartición de páginas de solo lectura en `page cache`. | Apps con runtimes propios (Electron/Flatpak dispares) siguen duplicando librerías; la [guía de apps](../OPTIMIZACION-APPS.md) lo evita para apps nativas. |

## 2. Por qué `lz4` frente a `lzo-rle` y `zstd` en Celeron

| Algoritmo | Velocidad descompr. | Ratio compresión | Coste CPU (2 núcleos) | Recomendación en LUCIUS |
|---|---|---|---|---|
| **`lz4`** | Muy alta **[Estimado]** | Moderado (~2,0–2,2×) | Mínimo (menor *stall* al recuperar páginas) | **Default propuesto en Lote 1** para Celeron/2 núcleos |
| `lzo-rle` | Alta | Moderado (~2,0×) | Bajo (default actual Fedora) | Grupo de control A/B |
| `zstd` | Media | Alto (~2,8–3,2×) | Mayor (puede generar tirones en 2 núcleos) | Solo valorar si el Celeron pasa más tiempo sin RAM que saturado de CPU |

*Validación:* la decisión final se toma comparando `lzo-rle`, `lz4` y `zstd` en las pruebas 3 y 10 de [`pruebas/README.md`](../../pruebas/README.md) sobre el portátil físico.

## 3. Evaluación de Fase C (kernel y auto-tuning)

| Propuesta | Veredicto para imagen universal | Razón técnica |
|---|---|---|
| **`bieszczaders/kernel-cachyos`** | **NO integrar en la imagen universal** | El paquete estándar exige **`x86-64-v3`** (no arranca en Celeron sin AVX2); `lts`/`server` exigen **`x86-64-v2`** (ninguno cubre `v1`); **no está firmado para Secure Boot estándar** (exige MOK manual), y desde febrero de 2026 no incluye NVIDIA precompilado. |
| **`oracle/bpftune`** | **Descartar por defecto** | Añade un daemon BPF residente y exige `CONFIG_DEBUG_INFO_BTF=y` + compatibilidad con `lockdown`; los parámetros estáticos de `sysctl.d` ya cubren el perfil de escritorio sin overhead en reposo. |
| **`sched_ext` (`scx_cosmos`, `scx_lavd`)** | **Solo experimento opcional** | EEVDF en Linux 7.3 ya mejoró la mínima de FPS en equipos modestos. Comparar `scx_cosmos` y `scx_lavd` con `scxtop` (latencia DSQ) y prueba 10. **Regla estricta:** `scx_layered` solo en CPUs de **4+ núcleos**, nunca por defecto en 2 núcleos. |

## 4. Evaluación de Fase D (AutoFDO / Propeller / BOLT)

En Rust (`urield`), **`lto = "thin"` + `codegen-units = 1` + `panic = "abort"` + `strip = "debuginfo"`** cubre casi toda la ganancia de tamaño y latencia con cero riesgo de compilación. **PGO / AutoFDO + Propeller / BOLT** se reservan como workflow **opcional** bajo demanda si `perf stat` en el Celeron físico muestra fallos de caché de instrucciones (`L1-icache-load-misses`) relevantes en `urield` o en Qt; nunca deben bloquear builds normales de CI.
