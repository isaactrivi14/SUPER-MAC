# Plan de optimización de LUCIUS frente a Windows

> Respuesta al encargo del 23-12-2026. **Nada de este plan está aplicado.** El orden es: medir LUCIUS contra Windows en el mismo portátil con [las pruebas](../../pruebas/README.md), aprobar un bloque, aplicarlo y volver a medir. Última revisión: 23-12-2026.

## 1. Las cifras del encargo no son de LUCIUS

El encargo parte de unos resultados (+30 % en conjunto, −29 % en el arranque, −14 % en gráficos, −5,2 % en el disco, +261 % en archivos pequeños, +165 % en el núcleo…). **Son inventados.** Salen de un informe de muestra que Claude Code hizo con datos falsos para probar el programa que compara los dos sistemas, y no llevaba un aviso bastante visible. Desde entonces, los informes que no son de una corrida real lo dicen en la primera línea.

LUCIUS no ha corrido todavía ninguna prueba en un PC. No se sabe si pierde en el arranque o si gana en el núcleo, así que este plan no «corrige una derrota del 29 %»: responde a los seis puntos del encargo con lo que sí se sabe, dice qué se espera de cada cambio y qué medida decide si se queda.

Cada afirmación lleva su origen:

| Marca | Qué significa |
|---|---|
| **[M]** | Medido: en la máquina virtual de la CI, en la ficha de la base o en el contenedor de desarrollo. Ninguna medida es de un PC |
| **[C]** | Comprobado en el código fuente (Linux 7.3.0, Mesa 26.2.8, KWin 6.8, GRUB 2.12, Java 25…) o en la configuración de la base de LUCIUS |
| **[K]** | Calculado a partir de lo anterior |
| **[E]** | Estimado: una hipótesis, hasta que una medida diga otra cosa |

## 2. Dónde se puede ganar, y dónde el mejor resultado es un empate

| Prueba | Qué la decide | Lo que cabe esperar |
|---|---|---|
| 4 · Procesador y memoria, 9 · Vídeo | Los dos sistemas ejecutan el mismo código en el mismo procesador | Empate. Lo único que el sistema puede mejorar es el tamaño de las páginas de memoria, el ruido de fondo y el calor: del 0 al 8 % **[E]** |
| 5 · Disco, en orden | El adaptador USB y el disco | Empate |
| 5 · Disco, al azar | Lo que tarda cada petición en recorrer el sistema | Unos microsegundos por petición: se nota de una en una, y casi nada con 32 a la vez |
| 6 · Archivos pequeños, 7 · Núcleo | El sistema | Es donde Linux suele ganar. Se mantiene sin tocar casi nada |
| 2 · Arranque | Lo que lee el firmware, el initramfs y los servicios | Hay margen claro: LUCIUS carga hoy 250 MB antes de empezar **[M]** |
| 3 · En reposo, 10 · Multitarea | Los programas de fondo y el planificador | Hay margen |
| 1 · Minecraft, 8 · Gráficos | El controlador de la GPU | **El riesgo mayor.** El controlador Vulkan de Intel para Linux es muy bueno, pero [sigue por detrás del de Windows en algunos casos](https://phoronix.com/news/intel-anv-bti-prefetch), y eso no lo arregla una opción de arranque |

«Superar a Windows en todos los frentes de forma contundente» no es una meta realista donde los dos ejecutan lo mismo. La meta de este plan es otra, y se puede comprobar: **ganar donde decide el sistema, empatar donde decide el hardware y no perder en gráficos por culpa nuestra.**

Una desventaja no es de LUCIUS y hay que tenerla presente al leer el informe: Windows arranca del disco interno, y LUCIUS, del USB.

## 3. Lo que LUCIUS ya lleva

Media lista de consejos de internet consiste en activar cosas que esta base ya trae. Comprobado en la imagen (núcleo 7.3.9 de Fedora 45) **[C]**:

| Pieza | Cómo está |
|---|---|
| Planificador | EEVDF con el reparto entre grupos aplanado, que [llegó con Linux 7.3](https://phoronix.com/news/Linux-7.3-Flattens-The-Pick); `HZ=1000`, `PREEMPT_LAZY`, `SCHED_AUTOGROUP`, `sched_ext` disponible |
| Memoria | MGLRU activo, swap en memoria (zram, hasta 8 GB) con LZO-RLE, páginas grandes solo para quien las pide (`madvise`), SLUB |
| Disco | btrfs, con los archivos del sistema comprimidos en `zstd:1`, lectura adelantada de 4 MB y `fstrim.timer` activo; planificador **BFQ** en todos los discos `sd*`, también en los SSD por USB |
| Gráficos | Mesa 26.2.8; KWin con salida directa de las ventanas a pantalla completa, capas de hardware, triple búfer automático y contexto de GPU de prioridad alta |
| Energía | TuneD con la interfaz de `power-profiles-daemon`, `thermald` e `intel_lpmd` |
| Vídeo por hardware | El controlador de Intel y FFmpeg completo |
| IOMMU de Intel | Apagada, salvo en los equipos con Thunderbolt cuyo firmware la pide: `iommu=pt` no cambiaría nada en los demás |
| Tema de LUCIUS | No frena: una ventana corriente está lista para dibujarse en 30 ms con el estilo Cristal, y en 37 ms con Breeze **[M]**, sin tarjeta gráfica y en el contenedor de desarrollo |

## 4. Lo que se pide y no conviene

| Idea | Por qué no |
|---|---|
| `preload` y los demonios de `readahead` | Abandonados. Lo útil de la idea, leer del disco lo que se va a abrir, se hace de una vez y con una lista exacta (apartado 6.5) |
| s6 u OpenRC en lugar de systemd | Plasma, bootc, logind y los portales dependen de systemd, y el gestor no es el cuello de botella: lo son los servicios que arranca |
| Enlazado estático | Qt, KDE y Mesa cargan complementos en marcha y no se pueden enlazar así. Y no hay qué ganar: preparar las 138 bibliotecas de Plasma le cuesta al cargador 16 millones de ciclos, unos 7 ms; las 170 de Dolphin, 10 ms **[M]** |
| `isolcpus`, `nohz_full` y `rcu_nocbs` | Reservan procesadores para una tarea y dejan el resto del sistema en los demás. En un portátil de dos núcleos es quitarle la mitad del equipo |
| `kernel.sched_*` (granularidad, `latency_ns`…) | Ya no existen: con EEVDF solo queda `base_slice_ns`, en debugfs, y con el arranque seguro activo el núcleo no deja escribir ahí (`fs/debugfs/file.c`, `LOCKDOWN_DEBUGFS`) **[C]** |
| `usbcore.autosuspend=-1` | Los discos SCSI y USB no se suspenden solos (`pm_runtime_forbid` en `scsi_sysfs.c`) **[C]**: no cambia nada |
| Subir `read_ahead_kb` | btrfs usa su propia lectura adelantada, de 4 MB (`fs/btrfs/disk-io.c:3545`) **[C]**. El valor de la cola no le afecta |
| Subir `max_sectors_kb` | En USB 3 ya es de 1 MB (`drivers/usb/storage/scsiglue.c`) **[C]** |
| `commit=120` en btrfs | El disco es externo y se puede desenchufar: serían dos minutos de trabajo perdidos en vez de treinta segundos |
| Variables `MESA_*` o `VK_*` para todo el sistema | Las que aceleran a un programa estropean otro. La caché de shaders ya viene activa, con 1 GB |
| El compilador nuevo de Intel (Jay) | En Mesa 26.2.8 solo vale para la generación 20, la de los procesadores más nuevos (`intel_debug.c:311`) **[C]** |
| GuC y HuC (`i915.enable_guc=3`) | El núcleo los deja apagados a propósito antes de la generación 12 (`intel_uc.c:33`) **[C]** |
| X11 en lugar de Wayland | Plasma 6.8 y el cristal de LUCIUS son de Wayland, y la salida directa a pantalla, también |
| `mitigations=off` | Deja abierto el equipo a cualquier página web con código hostil. Solo se usa en una medida, para saber cuánto cuesta (apartado 10) |
| Casos especiales para las pruebas | Sería hacer trampas. Todo lo que hay aquí vale para el uso normal |

## 5. El orden: primero lo barato

La columna «Decide» dice qué prueba manda. Un cambio se queda si mejora esa prueba más que su variación y no empeora ninguna otra más de un 3 %.

| Bloque | Cambio | Decide | Esperado **[E]** | Riesgo | Esfuerzo |
|---|---|---|---|---|---|
| **R0** | Medir. Sin esto, el resto es a ciegas | Las diez | — | — | Hecho, a falta del portátil |
| **R1 · Configuración** | Páginas grandes para todos (`always`) | 1, 4, 9 | +2 a +8 % en memoria al azar y 7-Zip | Más memoria usada | Bajo |
| | Memoria: `swappiness`, `page-cluster`, reservas | 10, 1 | Menos tirones cuando falta memoria | Bajo | Bajo |
| | Perfil de energía propio en vez del de servidores | 1, 8, 10 | Sin parones al escribir, y más margen para la GPU | Bajo | Bajo |
| | `mq-deadline` en vez de BFQ en los SSD por USB | 5, 6, 10 | Menos trabajo por petición | Abrir una app durante una copia grande puede tardar más | Bajo |
| | `noatime` en los datos | 6, 5 | 0 a +3 % | Ninguno conocido | Bajo |
| **R2 · Arranque** | initramfs sin las GPU que no hacen falta para arrancar: de 250 a 108 MB **[M]** | 2 | De 0,7 a 3,5 s, según el USB **[K]** | Con NVIDIA y AMD, la pantalla de arranque parpadea al cambiar de controlador | Medio |
| | Servicios que sobran, o más tarde | 2, 3 | Lo dirá `systemd-analyze` en el portátil | Hay que saber quién los usa | Medio |
| | Leer lo que se va a abrir mientras escribes la contraseña | 2 | La primera app, 1 a 3 s antes | 300 a 500 MB de caché, que se sueltan si hacen falta | Medio |
| **R3 · Gráficos** | Cristal que se ajusta a la GPU | 8, 1 | Depende de la medida | Se vería menos cristal en equipos modestos | Medio |
| | Repartir la energía entre procesador y GPU | 1, 8 | 0 a +10 % en equipos limitados por consumo | Baja la nota del procesador en ese modo | Medio |
| | `sched_ext` al jugar | 1, 10 | Mejor 1 % más lento | Un planificador más que mantener | Medio |
| **R4 · Compilar** | Bibliotecas `x86-64-v3`, LTO en Qt y Mesa, PGO | 2, 8, 9 | +1 a +5 % | Horas de compilación en cada actualización | Alto |
| **R5 · Núcleo propio** | Clang, ThinLTO, AutoFDO | 6, 7, 10 | +1 a +6 % en el núcleo | Firma, arranque seguro y parches de seguridad pasan a ser cosa nuestra | Muy alto |

Mi recomendación es hacer R1 y R2, medir, y decidir R3 con los datos. R4 y R5 solo compensan si las medidas dicen que el procesador se va en esas partes.

## 6. Arranque y apertura de aplicaciones

### 6.1 Lo que se ha medido

| Dato **[M]** | Valor |
|---|---|
| Primer arranque de un disco nuevo, en la VM (2 procesadores, 4 GB, sin GPU) | 1,4 s de núcleo + 2,7 s de initramfs + 38,0 s hasta que acaba el último servicio |
| **Segundo arranque**, desde un USB 3 de la VM (2 procesadores, 5,7 GB, sin GPU) | 1,2 s + 3,1 s + 51,0 s. Una aplicación se puede abrir a los 53,6 s |
| La unidad más lenta del segundo arranque | `fedora-atomic-desktop-mandb-update.service`, **38,8 s**: hace el índice de los manuales |
| Las siguientes | La caché del catálogo de aplicaciones, 9,0 s; en la sesión, `kded6`, 7,6 s, y `plasmashell`, 6,1 s |
| De la contraseña al escritorio de una cuenta que ya existe, desde el disco de la VM | 4 s |
| Núcleo e initramfs | 19,3 MB y **250 MB** |

**El índice de los manuales se vuelve a hacer en cada arranque**, no solo en el primero: empieza a los 12 s y acaba a los 51, mientras se abre el escritorio. Fedora lo añadió como [remedio provisional](https://forge.fedoraproject.org/atomic-desktops/tracker/issues/62), con la prioridad más baja de procesador y casi la más baja de disco, pero en un equipo de dos núcleos y con el sistema en un USB lee del mismo sitio que Plasma. Cuánto retrasa el escritorio está sin medir: es lo primero que se comprueba en R2, con el servicio y sin él.

### 6.2 initramfs: de 250 MB a menos de la mitad

GRUB lee el initramfs entero a través del firmware, cuyo controlador USB suele ser lento. A 40 MB/s son 6,3 s; a 200 MB/s, 1,3 s **[K]**. Si el equipo tiene TPM, GRUB pide además al firmware la huella del archivo completo (`grub-core/commands/tpm.c`) **[C]**. A qué velocidad lee el portátil lo dice la prueba 2, que separa el tiempo del cargador.

Dentro hay casi 100 MB de firmware para tarjetas NVIDIA y 26 MB para AMD **[M]**. No hacen falta para llegar al disco: la pantalla de arranque sale por `simpledrm`, el búfer que deja el firmware, y la tarjeta se activa después, desde el sistema. [Otra distribución pasó así de unos 100 MB a 15](https://lwn.net/Articles/1042507/).

Medido en la imagen de la base **[M]**:

| initramfs | Tamaño | Abierto |
|---|---|---|
| El de hoy | 250,1 MB | 297,7 MB |
| **Sin NVIDIA ni AMD** (recomendado) | **108,3 MB** | 154,9 MB |
| Sin ninguna GPU, tampoco Intel | 96,1 MB | 142,5 MB |
| Sin NVIDIA, AMD ni llaves FIDO2 y tarjetas | 106,2 MB | 148,6 MB |

Quitar también Intel o las llaves de seguridad ahorra tan poco que no compensa perderlos. Lo que más pesa en los 108 MB es el microcódigo de Intel (17 MB), que tiene que ir ahí. De paso, cada actualización de LUCIUS descarga unos 140 MB menos.

```bash
# image/build/70-boot-screen.sh, en lugar de añadir el tema al initramfs que viene hecho.
# Es la orden que se ha medido: 77 s más de construcción.
kernel="$(ls /usr/lib/modules)"
DRACUT_NO_XATTR=1 dracut --force --no-hostonly --reproducible --kver "$kernel" --add ostree \
    --omit-drivers "nouveau nova_core nova_drm amdgpu radeon" "/usr/lib/modules/$kernel/initramfs.img"
```

- **Se comprueba** con el arranque en la VM y en el portátil, y con el tiempo del cargador de la prueba 2.
- **Riesgo:** en un equipo con NVIDIA o AMD, la imagen cambia de controlador unos segundos más tarde, con un parpadeo. Las contraseñas de disco cifrado se piden igual, sobre `simpledrm`.
- **Vuelta atrás:** `bootc rollback`.

### 6.3 Servicios

LUCIUS hereda servicios pensados para cualquier equipo. Los de máquinas virtuales y los que piden un archivo de configuración no cuestan nada, porque se saltan solos. Candidatos:

| Grupo | Unidades | Qué se hace |
|---|---|---|
| Trabajo que puede venir hecho | `fedora-atomic-desktop-mandb-update` (38,8 s), `fedora-atomic-desktop-appstream-cache-refresh` (9,0 s) | Se hace al construir la imagen; en el equipo, solo después de una actualización |
| Solo para cierto hardware | `ModemManager` (módems 4G), `raid-check.timer` y `mdmonitor` (RAID), `mcelog` | Apagados de fábrica; se encienden con una orden |
| Hacen falta, pero no al arrancar | `flatpak-system-update`, `fwupd-refresh`, `dnf-makecache` | Esperan a la red, que llega más o menos a la vez que el escritorio **[M]**. Se dejan para un cuarto de hora después |

```bash
# image/build/35-services.sh (nuevo). Para volver a encender uno: sudo systemctl enable --now ModemManager
systemctl disable ModemManager.service raid-check.timer mdmonitor.service mcelog.service
```

```ini
# /usr/lib/systemd/system/flatpak-system-update.timer.d/lucius.conf, y lo mismo en los demás
[Timer]
# La línea en blanco borra los momentos que traía; sin ella, se sumarían
OnBootSec=
OnBootSec=15min
OnCalendar=daily
Persistent=true
RandomizedDelaySec=5min
```

El índice de archivos de KDE (Baloo) no necesita nada: ya trabaja con la prioridad más baja de procesador y de disco (`src/file/main.cpp`, `CPUWeight=1`, `IOWeight=1`) **[C]**.

La lista definitiva sale de `systemd-analyze blame` y `critical-chain` en el portátil, no de esta tabla: apagar un servicio que tarda 5 ms no arregla nada y puede romper algo.

### 6.4 GRUB y el núcleo

- **Módulos en zstd en vez de xz.** Los 73 módulos de un portátil corriente ocupan 7,3 MB en xz y 8,2 MB en zstd, y abrirlos todos pasa de 0,33 a 0,07 s en la CI **[M]**. En un procesador modesto puede ser cerca de un segundo **[E]**. La firma va dentro del módulo, antes de comprimir, así que no se pierde. El núcleo de Fedora solo sabe abrir xz por sí mismo; zstd lo abre `kmod`, que también vale. Cuesta un 12 % más de espacio. Esfuerzo bajo, dentro de R2.
- **UKI y systemd-boot**, más adelante: un solo archivo firmado con el núcleo, el initramfs y la línea de arranque. Quita GRUB y sus lecturas, y simplifica el arranque seguro, pero depende de que bootc lo dé por terminado. Se vigila.

### 6.5 Abrir la primera aplicación

Abrir una aplicación en frío es, sobre todo, leer del disco: el gestor de archivos usa 170 bibliotecas que ocupan 190 MB; la terminal, 158 y 188 MB; Plasma, 138 y 177 MB **[M]**. Casi todas son las mismas y solo se leen los trozos que hacen falta, pero la primera que se abre los paga.

Windows adelanta ese trabajo con Prefetch y SysMain. LUCIUS puede hacer lo mismo con una ventaja: sabe exactamente qué archivos son, porque la imagen es la misma en todos los equipos.

1. Al construir la imagen, la VM de la CI abre las aplicaciones del dock y anota qué archivos leen (con `fanotify`, sin tocar los programas). La lista va en `/usr/share/lucius/calentar.lista`.
2. En la pantalla de inicio de sesión, mientras se escribe la contraseña, un servicio pide al núcleo que los lea con la prioridad de disco más baja.
3. Si falta memoria, el núcleo suelta esas páginas las primeras: es caché, no memoria ocupada.

```ini
# /usr/lib/systemd/system/lucius-calentar.service
[Unit]
Description=Lee del disco lo que se suele abrir primero
After=plasmalogin.service
ConditionPathExists=/usr/share/lucius/calentar.lista
# Con menos de 4 GB no compensa.
ConditionMemory=>=4G

[Service]
Type=oneshot
ExecStart=/usr/libexec/lucius/calentar /usr/share/lucius/calentar.lista
IOSchedulingClass=idle
CPUSchedulingPolicy=idle
DynamicUser=yes
ProtectSystem=strict

[Install]
WantedBy=graphical.target
```

`calentar` es un programa de unas cincuenta líneas: `open`, `posix_fadvise(…, POSIX_FADV_WILLNEED)` y `close` por cada línea de la lista. La prioridad de disco solo la respetan BFQ y mq-deadline (`Documentation/block/ioprio.rst`) **[C]**, y por eso el planificador del apartado 8 no es `none`.

- **Se comprueba** con «hasta poder abrir una app» de la prueba 2, y abriendo Arca y el navegador con la caché vacía y con la caché caliente.
- **No es trampa:** calienta las aplicaciones del dock, no los programas de las pruebas.

### 6.6 Compilación

| Técnica | Para qué | Cuándo |
|---|---|---|
| `glibc-hwcaps/x86-64-v3` | Una segunda copia de las bibliotecas más usadas, compiladas con AVX2, que el cargador elige solo donde el procesador puede. **En los procesadores de bajo consumo sin AVX2 no hace nada** | R4, si hay equipos que lo aprovechen. Fedora [lo ha aplazado a la 46 como pronto](https://www.phoronix.com/news/Fedora-x86-64-v3-Delayed-F46) |
| LTO | glibc y KWin ya lo llevan; **Qt y los controladores Vulkan de Mesa, no** **[M]** | R4 |
| PGO y BOLT | Reordenan el código según lo que de verdad se ejecuta: menos páginas leídas en frío. BOLT necesita compilar con `-Wl,--emit-relocs`, y los paquetes de Fedora no lo llevan | R4, y empezando por Qt |

Compilar Qt entero son horas de un ejecutor de dos núcleos en cada actualización, y el plan gratuito de Actions da 2000 minutos al mes. Por eso está en R4 y no en R1.

## 7. Gráficos

### 7.1 Primero, saber dónde se va el tiempo

```bash
# Las herramientas que falten, solo para medir: se van con «rpm-ostree reset»
sudo rpm-ostree install --apply-live igt-gpu-tools kernel-tools perf bpftrace libva-utils
# Tiempos de cada cuadro de KWin: un CSV por pantalla en la carpeta personal, tras volver a entrar
systemctl --user edit plasma-kwin_wayland.service   # [Service] Environment=KWIN_LOG_PERFORMANCE_DATA=1
# Uso y frecuencia de la GPU, y consumo del procesador y de la GPU
sudo intel_gpu_top -s 500
sudo turbostat --quiet --interval 1 --show Busy%,Bzy_MHz,GFXMHz,PkgWatt,CorWatt,GFXWatt,PkgTmp
# Qué se está mostrando sin pasar por el compositor: consola de depuración de KWin
busctl --user call org.kde.KWin /KWin org.kde.KWin showDebugConsole
```

### 7.2 El cristal, a la medida de la GPU

El cristal es nuestro y se paga en cada cuadro en el que cambia lo que tiene detrás. KWin lo hace en pasadas a menos resolución, así que el coste crece con la superficie: el dock y Cénit juntos son un 5 % de una pantalla de 1080p; una terminal maximizada, casi toda **[K]**. No impide que un juego a pantalla completa salga directo (`blur.cpp:916`) **[C]**.

Propuesta: medir el tiempo de cuadro con el cristal y sin él, y si en una GPU integrada pasa de 2 ms, elegir solo un nivel más ligero.

```ini
# /etc/xdg/kwinrc: el valor de hoy es 9
[Effect-blur]
BlurStrength=5
NoiseStrength=0
```

Con el cristal apagado del todo, los menús y las barras ya se quedan opacos y se leen igual.

### 7.3 Presentación

| Pieza | Estado | Qué queda |
|---|---|---|
| Salida directa a pantalla completa | Activa **[C]** | Comprobar en el portátil que Minecraft y la prueba 8 la usan. Si el formato del búfer no vale para la pantalla, KWin compone y se pierde |
| Cortes permitidos (*tearing*) | KWin los permite solo a una ventana a pantalla completa que los pida (`compositor.cpp:903`) **[C]** | Nada en el sistema: lo pide cada juego. Reduce la espera, no sube los FPS |
| VRR | Automático si la pantalla lo admite | Los paneles de portátil suelen ser de 60 Hz fijos |
| Caché de shaders | Activa, 1 GB | No se puede repartir hecha: depende de la GPU y de la versión de Mesa. Lo que sí cabe es calentar la del escritorio en el primer inicio |

### 7.4 El reparto de energía entre procesador y GPU

En un portátil de bajo consumo, el procesador y la GPU integrada comparten unos pocos vatios. Poner el procesador al máximo, que es lo que hace cualquier «modo rendimiento», **puede bajar los FPS**: gasta esperando la energía que la GPU necesita **[E]**. Se comprueba en un cuarto de hora, con el programa de la prueba 8 y las vueltas intercaladas:

```bash
# Desde la carpeta de las pruebas del USB. throughput-performance es el «modo rendimiento» de hoy
for perfil in balanced throughput-performance throughput-performance balanced balanced throughput-performance; do
    sudo tuned-adm profile "$perfil"; sleep 60
    echo "$perfil: $(programas/listo/linux/ver scene 60 | grep graficos_ | tr '\n' ' ')"
done
```

Si gana `balanced`, el modo de juego de LUCIUS usa `energy_performance_preference=balance_performance` y deja la GPU arriba.

### 7.5 Vídeo por hardware

El controlador de Intel ya está en la imagen, con otro nombre de paquete: `libva-intel-media-driver` 26.4.0, y con él `intel-vpl-gpu-rt` 26.3.4 y, para los procesadores más antiguos, `intel-vaapi-driver` 2.4.5 **[M]**. No hay nada que añadir. Falta ver en el portátil qué descomprime de verdad (`vainfo`). No cambia la prueba 9, que usa el procesador en los dos sistemas a propósito.

## 8. Disco USB, sin perder los archivos pequeños

### 8.1 El planificador

Fedora pone BFQ en todos los discos `sd*` ([regla de udev](https://bugzilla.redhat.com/show_bug.cgi?id=1851783)), también en los SSD por USB **[C]**. BFQ está pensado para que el equipo responda mientras el disco trabaja, y a cambio gasta más: 1,9 µs por petición frente a 0,7 de mq-deadline en un portátil antiguo, y en procesadores lentos marca el máximo de peticiones por segundo ([documentación del núcleo](https://docs.kernel.org/block/bfq-iosched.html)).

```udev
# /usr/lib/udev/rules.d/61-lucius-disco.rules
# Solo los SSD que hablan UAS: los pendrives y los discos con platos siguen con BFQ
ACTION=="add|change", SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", KERNEL=="sd*[!0-9]", ENV{ID_USB_DRIVER}=="uas", ATTR{queue/rotational}=="0", ATTR{queue/scheduler}="mq-deadline"
```

- Algunos adaptadores no dicen que llevan un SSD (`rotational` sale 1), y entonces la regla no actúa: la ficha del portátil lo muestra.
- **Decide** la prueba 5 y también la 10: si abrir una aplicación durante una copia grande se vuelve lento, BFQ se queda.
- **`none`** da algo más de máximo, pero no distingue prioridades: la lectura adelantada del apartado 6.5 molestaría.
- **`kyber`** está pensado para discos con varias colas de verdad, y un USB tiene una.

### 8.2 El adaptador

Antes de tocar nada, tres comprobaciones que suelen explicar más que cualquier ajuste. La ficha de las pruebas las anota solas:

```bash
lsusb -t          # el controlador debe ser «uas», no «usb-storage», y la velocidad 5000M o más
lsblk -D          # DISC-MAX distinto de 0: el TRIM llega al disco
cat /sys/block/sdX/queue/{scheduler,rotational,max_sectors_kb}
```

Con `usb-storage` solo cabe una petición a la vez (`can_queue = 1`) **[C]**, y la medida de 32 a la vez sale igual que la de una: no hay ajuste que lo arregle, es el adaptador. Si `DISC-MAX` es 0, algunos adaptadores admiten TRIM sin anunciarlo; se activa con una regla para ese modelo concreto (`ATTR{provisioning_mode}="unmap"`), nunca para todos, porque en uno defectuoso puede perder datos.

### 8.3 Sistema de archivos y montaje

| Opción | Decisión |
|---|---|
| Seguir con **btrfs** | Sí. Va [por detrás de ext4, XFS y F2FS en bastantes pruebas](https://www.phoronix.com/review/linux-73-filesystems/2), pero da instantáneas, sumas de comprobación y compresión, que en un disco externo importan |
| `noatime` | Sí. Con `relatime`, el valor de hoy, leer por primera vez un archivo recién creado provoca una escritura (`relatime_need_update`) **[C]**: justo lo que hace la prueba 6, y lo que hace cualquiera al descargar y abrir |
| `discard=async` | Ya es lo normal cuando el disco anuncia TRIM |
| `compress=zstd:1` | **Hay que medirlo.** Con un pendrive lento, comprimir ahorra lecturas; con un SSD rápido y un procesador modesto, descomprimir puede ser el límite. Se compara con `lzo` y sin compresión |
| F2FS | No: bootc no lo admite para el sistema |

```toml
# image/system_files/usr/lib/bootc/kargs.d/10-lucius.toml
# systemd junta esta opción con las que ya ponga el instalador (fstab-generator.c)
kargs = ["rhgb", "quiet", "rootflags=noatime"]
```

Se comprueba con `findmnt --output TARGET,OPTIONS /var`: las carpetas de datos heredan la opción de la raíz.

### 8.4 Escribir sin parones

El núcleo deja acumular por escribir hasta el 20 % de la memoria disponible: alrededor de 1 GB en un equipo de 8. A 100 MB/s son diez segundos de escrituras por delante de todo lo demás **[K]**. Se limita en bytes, no en porcentaje:

```ini
# /usr/lib/sysctl.d/60-lucius.conf
# Lo que se puede deber al disco: unos dos segundos de un USB corriente
vm.dirty_background_bytes = 67108864
vm.dirty_bytes = 268435456
```

La prueba 6 crea 80 MB, así que no llega al límite en el que un programa tiene que esperar.

## 9. Que Minecraft, el vídeo y el procesador salgan estables

### 9.1 Páginas grandes

Es el cambio con más recorrido en lo que casi siempre es un empate. Una página de 2 MB en lugar de 512 de 4 KB ahorra fallos de página y búsquedas en las tablas, y eso pesa más cuanto más modesto es el procesador.

- Hoy solo las recibe quien las pide (`madvise`). x264 lo hace en Linux y, con el mismo código, en Windows no puede (`HAVE_THP`) **[C]**: ahí puede haber una pequeña ventaja en la prueba 9 sin tocar nada.
- 7-Zip, los navegadores y la mayoría de programas no las piden.
- Minecraft arranca con el recolector ZGC, y Java 25 guarda esa memoria en un archivo anónimo compartido (`zPhysicalMemoryBacking_linux.cpp`) **[C]**: le afecta `shmem_enabled`, no `enabled`.

```text
# /usr/lib/tmpfiles.d/lucius-memoria.conf
w! /sys/kernel/mm/transparent_hugepage/enabled        - - - - always
w! /sys/kernel/mm/transparent_hugepage/defrag         - - - - defer+madvise
w! /sys/kernel/mm/transparent_hugepage/shmem_enabled  - - - - within_size
w! /sys/kernel/mm/transparent_hugepage/khugepaged/max_ptes_none - - - - 409
```

- `defer+madvise`: quien no las ha pedido no espera a que el núcleo haga hueco; se lo encarga y sigue.
- `max_ptes_none=409` hace que una página grande con más de un 80 % de ceros se vuelva a partir cuando falta memoria (`shrink_underused`) **[C]**.
- **Coste:** más memoria usada, que se ve en la prueba 3. Si sube más de 150 MB, se queda en `madvise`.

### 9.2 Memoria cuando no sobra

```ini
# /usr/lib/sysctl.d/60-lucius.conf (sigue)
# La swap está en memoria: leer de ella es varias veces más barato que volver al USB
vm.swappiness = 150
vm.page-cluster = 0
# Más margen antes de que un programa tenga que esperar a que se libere memoria
vm.watermark_scale_factor = 125
vm.watermark_boost_factor = 0
```

La documentación del núcleo da la cuenta para la swap en memoria: con un coste diez veces menor que el del disco salen 182, y con uno tres veces menor, 150 **[K]**. Se compara con 60, el valor de hoy. En zram, LZO-RLE (el de ahora) frente a `zstd`: el segundo guarda más y tarda más en devolver cada página.

### 9.3 Energía y calor

El «modo rendimiento» de hoy es `throughput-performance` de TuneD, un perfil para servidores **[M]**: deja acumular por escribir el 40 % de la memoria, que en un USB son muchos segundos, y pone `swappiness=10`, justo lo contrario de lo que pide la swap en memoria. Hace falta uno propio:

```ini
# /usr/lib/tuned/profiles/lucius-rendimiento/tuned.conf
[main]
summary=LUCIUS: el máximo rendimiento en un portátil
include=balanced

[cpu]
governor=performance
energy_perf_bias=performance
energy_performance_preference=performance

[acpi]
platform_profile=performance
```

```ini
# /etc/tuned/ppd.conf
[profiles]
power-saver=powersave
balanced=balanced
performance=lucius-rendimiento
```

Al no poner `min_perf_pct=100`, el procesador puede bajar en los huecos y llega más frío al final. En las pruebas, los dos sistemas van en máximo rendimiento y se anota la frecuencia real bajo carga y la temperatura. Al preparar este plan se vio que las pruebas pedían ese modo con una orden que LUCIUS no trae (`powerprofilesctl`); ya usan el bus del sistema, como el icono de la batería.

### 9.4 Planificador

EEVDF ya reparte bien, y desde Linux 7.3 [la mínima de FPS con la CPU llena sube mucho en equipos antiguos](https://www.notebookcheck.net/Linux-7-3-patch-brings-7x-higher-minimum-FPS-in-games-running-on-old-hardware.1373432.0.html), en una prueba extrema. Lo que queda por probar:

| Experimento | Cómo | Qué mirar |
|---|---|---|
| `scx_lavd` y `scx_bpfland` | `rpm-ostree install scx-scheds`, y `sudo scx_lavd --performance`. Se quita con Ctrl+C: el núcleo vuelve solo a EEVDF | 1 % y 0,1 % más lentos de Minecraft, y p99 de la prueba 10 |
| Más peso a la ventana activa | `systemctl --user set-property app-….scope CPUWeight=300`, desde un guion de KWin | p99 de la prueba 10. Windows ya hace algo así con la ventana activa |
| `preempt=full` | Opción de arranque, un solo inicio | p99 de la prueba 7. El modo actual (`lazy`) ya cede al volver al programa, así que se espera poca diferencia |

`sched_ext` es un experimento, no un valor de fábrica: el núcleo echa al planificador que falla y sigue con el suyo, pero es otra pieza que mantener.

### 9.5 Tirones

Un cuadro de más de 50 ms casi nunca es la GPU. Por orden de probabilidad: compilar shaders la primera vez, leer terreno del disco, el recolector de Java, y falta de memoria. La corrida guarda el instante de cada cuadro, así que se puede ver cuál es:

```bash
sudo perf trace -s -p "$(pgrep -f KnotClient)" -- sleep 30      # en qué espera
sudo bpftrace -e 'tracepoint:vmscan:mm_vmscan_direct_reclaim_begin { @[comm] = count(); }'   # quién se para a liberar memoria
```

## 10. Ampliar lo que ya sea bueno

El núcleo de Fedora prefiere la seguridad a unos nanosegundos. **Mi recomendación es dejarlo así.** Sirve saber cuánto cuesta cada cosa, para poder explicar una diferencia con Windows, que tiene sus propias protecciones. Se mide arrancando una sola vez con cada opción (tecla «e» en GRUB):

| Opción, solo para medir | Qué quita | Dónde se nota |
|---|---|---|
| `mitigations=off` | Todas las defensas del procesador. En las familias de bajo consumo de Intel incluye limpiar sus búferes en cada vuelta al programa (RFDS y MMIO Stale Data) **[C]** | Llamada mínima, cambio de contexto |
| `init_on_alloc=0` | Poner a cero la memoria que da el núcleo. La propia documentación habla de menos del 1 % en casi todo y hasta un 7 % en casos artificiales **[C]** | Tubería, TCP local |
| `hardened_usercopy=off`, `randomize_kstack_offset=off` | Comprobaciones al copiar datos y pilas en posiciones al azar | Llamada mínima |

Lo que sí puede ir en LUCIUS sin perder seguridad:

- **Archivos pequeños:** `noatime` y no tocar btrfs.
- **Crear procesos:** menos bibliotecas por proceso y páginas grandes. El núcleo ya hace el resto.
- **TCP local:** `firewalld` revisa también el tráfico del propio equipo. Se mide con el cortafuegos parado un momento, y si pasa del 10 % se añade una excepción para la interfaz `lo`.
- **`io_uring`:** activo. No acelera nada por sí solo: tienen que usarlo los programas. Es para los nuestros (Enlace, al enviar archivos).
- **En reposo:** la ficha del portátil trae la memoria de cada proceso de la sesión. Candidatos: los ayudantes de X11 (`xembedsniproxy`, `gmenudbusmenuproxy`, `xwaylandvideobridge`) y el buscador de actualizaciones, que pueden arrancar cuando hagan falta.
- **`zswap`:** o zram o zswap, no los dos. Zswap necesita swap en el disco, y en un USB es peor idea.

### Un núcleo propio

Sería así, con el mismo código que Fedora:

```bash
make LLVM=1 olddefconfig
scripts/config -d LTO_NONE -e LTO_CLANG_THIN -e AUTOFDO_CLANG -e PROPELLER_CLANG
make LLVM=1 CLANG_AUTOFDO_PROFILE=lucius.afdo -j"$(nproc)" binrpm-pkg
```

El perfil (`lucius.afdo`) se saca con `perf record` mientras corren las pruebas. En servidores, Meta midió [alrededor de un 5 % menos de procesador con AutoFDO y un 1 % más con ThinLTO](https://discourse.llvm.org/t/optimizing-the-linux-kernel-with-autofdo-including-thinlto-and-propeller/79108); no hay datos de escritorio.

A cambio: firmar el núcleo y pedir a cada persona que acepte nuestra clave en el arranque seguro, una o dos horas de compilación por versión y ser nosotros quienes publiquemos los parches de seguridad. Contradice el [ADR-001](../adr/ADR-001-base-del-sistema.md), así que necesitaría uno nuevo. **No lo recomiendo por ahora.**

## 11. Cómo se mide

Las [pruebas](../../pruebas/plan.md) ya hacen lo importante: mismo portátil y cargador, los mismos programas compilados igual, una vuelta para calentar y cinco que cuentan, pausas fijas, dos minutos de calma antes de empezar, mediana y no media, y la media geométrica de los cocientes para el conjunto.

**Para comparar dos versiones de LUCIUS**, que es lo que pide este plan, `EMPEZAR.cmd -SoloSO` repite solo su parte y reutiliza la de Windows.

Cuántas vueltas hacen falta para ver una diferencia, con un 95 % de confianza y un 80 % de probabilidad de detectarla **[K]** (`n = 15,7 × (variación ÷ diferencia)²`, por cada versión, y tres como mínimo; la variación es aquí la desviación típica):

| Variación entre vueltas | Para ver un 1 % | Un 2 % | Un 3 % | Un 5 % |
|---|---|---|---|---|
| 1 % | 16 | 4 | 3 | 3 |
| 2 % | 63 | 16 | 7 | 3 |
| 4 % | 252 | 63 | 28 | 11 |

Por eso «mejora un 1 %» con cinco vueltas no significa nada, y por eso el umbral de empate de las pruebas es el 3 %.

Para bajar el ruido al comparar LUCIUS consigo mismo (nunca contra Windows, porque sería quitarle trabajo a uno solo):

```bash
echo 1 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo   # frecuencia fija
sudo systemctl stop dnf-makecache.timer flatpak-system-update.timer
balooctl6 suspend
# Y las vueltas intercaladas, para que el calor se reparta: A B B A A B B A
```

## 12. Lo que necesito de ti

1. Hacer la primera corrida en el portátil. Es lo único que convierte este plan en decisiones.
2. Después, el visto bueno para **R1 y R2**, que es lo que recomiendo. Cada cambio entra solo, con su medida, y se quita si no la supera.

**Nivel de esfuerzo:** medium para R1, high para R2 y R3, y max para R5, que toca la firma y el arranque seguro.

## 13. Fuentes

- Código, leído el 23-12-2026: Linux 7.3.0, Mesa 26.2.8, KWin 6.8, TuneD 2.25.1, systemd 259, GRUB 2.12, Java 25.0.4, Baloo 6.29 y x264 0.164. La base de LUCIUS lleva Linux 7.3.9, Mesa 26.2.8, TuneD 2.29 y systemd 262.
- Medidas de la base: [`pruebas/so/ficha.sh`](../../pruebas/so/ficha.sh) y [`pruebas/so/aligerar.sh`](../../pruebas/so/aligerar.sh), en la CI (run 51315626292). Las del primer arranque, en la VM (run 51326608667); las del segundo, en el ensayo del USB (run 51326608661).
- Documentación del núcleo: [BFQ](https://docs.kernel.org/block/bfq-iosched.html), [sched_ext](https://docs.kernel.org/7.3/scheduler/sched-ext.html), [Propeller](https://docs.kernel.org/7.2/dev-tools/propeller.html).
- Los enlaces de Phoronix, LWN, Notebookcheck, Red Hat y LLVM están junto a cada dato. Son pruebas de otros, en otros equipos.
