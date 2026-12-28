# Contrato de optimización para futuras aplicaciones de LUCIUS

> **Autor:** Gemini (ingeniería de rendimiento, rama `gemini/perf`).
> **Destinatario:** Claude Code (implementación de las aplicaciones y del sistema).
> **Hardware piso de referencia:** Intel Celeron (2 núcleos / 2 hilos), **8 GB RAM**, **512 GB** de almacenamiento, iGPU integrada con memoria compartida y caché L2/L3 pequeña. Si una app vuela aquí, vuela en cualquier equipo superior.
> **Estado:** especificación vigente para apps nuevas (Arca, Ajustes, Monitor, Notas, Vista, Bienvenida, Edén, Guardián). Gemini **no** implementa estas aplicaciones.

## 1. Stack recomendado por tipo de aplicación

| Categoría | Stack recomendado | Qué evitar en apps del sistema | Por qué |
|---|---|---|---|
| **Daemons, IPC, indexadores, CLI** | **Rust nativo** (`panic = "abort"`, `lto = "thin"`, `codegen-units = 1`, `tokio` `current_thread` si es I/O-bound o sin runtime async) | Python, Node.js, Go con GC grande, daemons duplicados | Huella RSS mínima (2–15 MB), arranque en ms, cero pausas de GC |
| **Apps gráficas del sistema** | **Qt 6 / QML + núcleo Rust (`cxx-qt`) o C++**, usando las bibliotecas compartidas de Plasma y el estilo **Union/Áurea** ([ADR-007](adr/ADR-007-estilo-de-aplicaciones.md)) | Electron, Chromium embebido (CEF), múltiples WebViews permanentes | Comparten `libQt6*`, Mesa y fuentes en `page cache`; ahorran 150–400 MB frente a Electron **[Estimado]** |
| **Utilidades puntuales / visores** | Qt 6 Widgets o Rust + renderizado bajo demanda | Toolkits duplicados que arrastran runtimes propios de > 100 MB | Evita copias de texturas, tipografías y caches de GPU |

**Compatibilidad obligatoria:** compilar binarios universales con baseline **`x86-64` (`v1`)**. Nunca usar `-march=native` ni exigir `x86-64-v3` (AVX2) en la imagen base.

## 2. Arquitectura compartida de bajo consumo

1. **Proceso único y bajo demanda:** las utilidades (Lux, Vista rápida, selector de color, `uriel-bar`) usan **D-Bus / `systemd` socket activation**; mientras no se invocan ocupan **0 MB de RAM y 0 despertares**.
2. **IPC ligero:** usar **`D-Bus` (`zbus`) o sockets Unix** con eventos (`Watch`/`Signal`). Prohibido sondear (*polling*) servicios en bucles de temporizador.
3. **Componentes Áurea v1 cacheados:**
   - Reutilizar los tokens de [`design/aurea/tokens/`](../design/aurea/tokens/) y el estilo compartido.
   - Cachear geometrías complejas, sombras y bordes 9-slice (`QPixmap` / textura GPU) indexados por `(material, radio, devicePixelRatio)`.
   - Decodificar imágenes de fondo / miniaturas al tamaño físico exacto del widget (`sourceSize` en QML). Una imagen 4K en memoria ocupa **~33,1 MB RGBA8 [Estimado: `3840×2160×4`]**; a 1080p son **~8,3 MB** y a 768p **~4,2 MB**.
   - **Cero loops a 60 FPS en estático:** animaciones ligadas a `FrameAnimation` (vsync) y detenidas en cuanto el estado se asienta.

## 3. Presupuestos estrictos (piso: Celeron 2 núcleos + 8 GB + iGPU)

| Categoría | RAM reposo (PSS) | RAM activa (PSS) | VRAM compartida | Arranque en frío | Frametime p99 | Despertares CPU en segundo plano |
|---|---:|---:|---:|---:|---:|---:|
| **Daemon ligero** (ej. `urield` sin modelo) | ≤ 15 MB | ≤ 40 MB | 0 MB | ≤ 100 ms | — | **0 / 10 s** |
| **Utilidad / Bar** (ej. `uriel-bar`, Lux, Vista) | 0 MB (bajo demanda) o ≤ 35 MB | ≤ 80 MB | ≤ 16 MB | ≤ 250 ms | ≤ 16,6 ms (60 Hz) | **0 / 10 s** (oculta) |
| **App principal** (Arca, Ajustes, Notas, Monitor) | ≤ 60 MB (oculta) | ≤ 180 MB | ≤ 48 MB | ≤ 700 ms | ≤ 16,6 ms (60 Hz) | **≤ 1 / 10 s** |
| **Shell completo** (Cénit + Nimbo + KWin) | ≤ 350 MB total | ≤ 500 MB | ≤ 128 MB | ≤ 4 s tras login | ≤ 16,6 ms (0 drops) | mínimo posible |

*Regla de aceptación:* cualquier PR que supere un presupuesto en la VM o en el portátil físico debe justificar la excepción o corregirse antes de fusionar.

## 4. Protocolo App Nap + presión de memoria (PSI)

Toda app nativa debe implementar esta máquina de estados sin perder datos del usuario:

```mermaid
stateDiagram-v2
    [*] --> Active
    Active --> VisibleUnfocused: Pierde foco (sigue visible)
    VisibleUnfocused --> Active: Recupera foco
    VisibleUnfocused --> Occluded: Tapada o minimizada > 5 s
    Occluded --> Active: Vuelve a ser visible
    Active --> MemoryTrim: PSI some >= 10% (10s)
    VisibleUnfocused --> MemoryTrim: PSI some >= 10% (10s)
    Occluded --> MemoryCritical: PSI full >= 2%
    MemoryTrim --> Active: Presión baja
```

| Estado | Obligaciones de la aplicación | Política del sistema (`cgroups v2`) |
|---|---|---|
| **`Active`** | Renderizado normal sincronizado con vsync; acceso completo a GPU/CPU. | `CPUWeight=100` (o `300` para ventana activa si se valida en Celeron). |
| **`Visible-Unfocused`** | Desactivar animaciones puramente decorativas; reducir frecuencia de gráficos auxiliares. | `CPUWeight=50`, `TimerSlackNSec` relajado. |
| **`Occluded / Minimized` (App Nap)** | Tras **5 s** oculta: detener `FrameAnimation`/shaders, pausar polling de UI/sensores y agrupar timers (≥ 1 s o suspender). Excepción explícita con *inhibitor/assertion* (reproducción de audio PipeWire, descargas, render, grabación). | `CPUWeight=10`, `IOWeight=1`; candidato a `cgroup.freeze` si no tiene inhibidores activos. |
| **`PSI some ≥ 10 % (10 s)`** | Liberar cachés reconstruibles (miniaturas, imágenes decodificadas fuera de pantalla, buffers GPU no visibles). | Aviso cooperativo (`MADV_COLD` / señal D-Bus). |
| **`PSI full ≥ 2 %`** | Soltar todo estado reconstruible (vistas inactivas, historial en RAM) y volcar pendientes ligeros a disco de forma asíncrona. | Prevención antes de actuación de `systemd-oomd`. |

## 5. Reglas de E/S y persistencia

- **Cero polling en disco, red o D-Bus:** usar `inotify`, `epoll`/`io_uring` y señales D-Bus.
- **Escrituras agrupadas y atómicas:** prohibido escribir o hacer `fsync` en cada pulsación de tecla o fotograma. Agrupar cambios en ventanas temporales o al perder foco/salir.
- **Almacenamiento estructurado:** preferir **SQLite** con `PRAGMA journal_mode=WAL;`, `PRAGMA synchronous=NORMAL;` y `PRAGMA mmap_size=67108864;` (máx. 64 MB en equipos de 8 GB), o archivos binarios compactos mapeados con `mmap`.
- **Cachés acotadas y logs rotados:** toda caché en `~/.cache/lucius/<app>/` debe declarar un tope en MB y purgarse ante señales PSI.

## 6. Áurea v1 sin pérdida de calidad

- El cristal, los halos y las animaciones **no se recortan** por defecto en equipos modestos: se optimiza **cómo** se dibujan.
- Nunca recalcular `QPainterPath` complejos ni recorrer el árbol de widgets (`findChildren<>`) dentro de `paintEvent`.
- Mantener **un solo** desenfoque de escritorio calibrado por KWin (`BlurStrength` / `NoiseStrength`) y verificar contraste tras cada cambio visual con `python3 tools/check_contrast.py` y `python3 -m unittest discover -s tools -v`.
