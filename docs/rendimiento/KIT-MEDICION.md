# Kit reproducible de telemetría y línea base (Fase A)

> **Autor:** Gemini (rama `gemini/perf`). Complementa a [`pruebas/plan.md`](../../pruebas/plan.md) para comparar **antes vs. después** cada cambio de rendimiento del SO, Áurea y `urield`.

## 1. Qué medir en cada iteración (mismo equipo, cargador conectado, vueltas intercaladas A B B A)

| Dimensión | Orden exacta (en LUCIUS / portátil físico) | Métrica clave |
|---|---|---|
| **Arranque** | `systemd-analyze time` · `systemd-analyze critical-chain` · `systemd-analyze blame \| head -n 20` | Kernel, initramfs, userspace, servicio más lento |
| **RAM y ZRAM** | `free -m` · `zramctl` · `cat /proc/pressure/memory` · `cat /sys/module/zswap/parameters/enabled` | PSS en reposo, ratio ZRAM, `some`/`full` PSI, `zswap=N` |
| **CPU e idle** | `vmstat 1 10` · `grep -E 'ctxt\|intr' /proc/stat` · `sudo turbostat --interval 1 --show Busy%,Bzy_MHz,GFXMHz,PkgWatt,PkgTmp` | % CPU idle, cambios de contexto, consumo W |
| **`urield` (Rust)** | `ps -eo pid,rss,comm \| grep urield` · `systemctl --user status urield` · `ls -lh /usr/libexec/urield /usr/bin/uriel` | RSS en reposo, tamaño binario, **despertares/10 s en reposo** |
| **Compositor y Áurea** | `KWIN_LOG_PERFORMANCE_DATA=1` en `plasma-kwin_wayland.service` + `sudo intel_gpu_top -s 500` | *Frametime* mediana / p99 / *1% lows*, uso iGPU |
| **Planificador (`sched_ext`)** | `sudo scxtop` (cuando se evalúe `scx_cosmos` / `scx_lavd` vs EEVDF) | Latencia DSQ (p50/p99), migraciones entre núcleos |
| **E/S en disco** | `lsusb -t` · `cat /sys/block/sdX/queue/scheduler` · `mount \| grep -E 'composefs\|erofs\|noatime'` | Planificador (`mq-deadline` vs `bfq`), opciones de montaje |
| **Reclaim / tirones** | `sudo bpftrace -e 'tracepoint:vmscan:mm_vmscan_direct_reclaim_begin { @[comm] = count(); }'` | Eventos de *direct reclaim* bajo carga (8 GB) |

## 2. Plantilla de registro (etiquetar siempre el origen)

Toda cifra publicada debe marcarse como:
- **`[Medido en entorno CI/dev]`** — válido para tamaños de binario, tests, paridad de contraste y despertares en reposo.
- **`[Estimado]`** — cálculo teórico pendiente de hardware.
- **`[A validar en Celeron físico]`** — obligatorio antes de declarar una mejora real de FPS, latencia, ZRAM o arranque.

## 3. Regla de decisión

Un cambio de `gemini/perf` se mantiene solo si:
1. Mejora su métrica objetivo por encima de la variación entre vueltas (> 3 % con 5+ vueltas o reducción objetiva de despertares/tamaño/RAM).
2. No empeora ninguna otra métrica ni introduce overhead residente injustificado.
3. Mantiene **100 %** de calidad visual en Áurea v1 (`python3 tools/check_contrast.py` y `python3 -m unittest discover -s tools -v` en verde).
