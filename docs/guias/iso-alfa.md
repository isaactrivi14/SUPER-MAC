# ISO alfa instalable: cómo se genera y cómo se prueba

Primera alfa real de LUCIUS: una ISO instalable generada desde la imagen
bootc con `bootc-image-builder` (tipo `anaconda-iso`, instalador Anaconda).

> **Etiqueta honesta:** imagen **sin firmar** (la firma está aparcada, issue
> #17). Es un instalador de prueba, no la primera experiencia Áurea de tres
> preguntas (eso es especificación, ver
> [PRIMERA-EXPERIENCIA.md](../PRIMERA-EXPERIENCIA.md)) ni un sistema
> terminado. La ISO todavía no se ha generado ni arrancado: hasta que el
> job de CI de abajo exista o se genere en una máquina con podman/root, no
> hay artefacto descargable y ninguna fila de presupuesto está cumplida.

## Qué lleva dentro y qué no

Declarado en `image/iso/content.json`, que `build-iso.sh` incrusta tal cual
en el manifiesto de la ISO:

| Contenido | ¿Dentro? | Evidencia / motivo |
|---|---|---|
| Fedora Atomic Kinoite 45 con KDE Plasma | Sí | `image/Containerfile`, base fijada por digest |
| Uriel (`urield` + comando `uriel`) | Sí | `image/build/40-uriel.sh`; 12/12 comprobaciones en la VM de CI |
| Custodio | **No** | Solo diseño (ADR-005); no existe servicio Custodio en `main`. La confirmación del instalador es la persona eligiendo disco en Anaconda, no Custodio |
| Piloto Empresa y Finanzas | **No** | No fusionado en `main`; no forma parte de la imagen |
| Piloto Comunicación y Diseño | **No** | No fusionado en `main`; no forma parte de la imagen |
| Tema de escritorio Áurea | **No** | Tokens y especificación en `design/aurea/`; la imagen lleva el Plasma de serie |
| Instalador de primera experiencia | **No** | Especificación; esta ISO usa Anaconda de serie, interactivo |

## Seguridad del instalador

El kickstart por defecto de `anaconda-iso` es desatendido y **reformula el
primer disco que encuentra**. El nuestro (`image/iso/config.toml`) es
interactivo a propósito: sin comandos de particionado, usuario ni reinicio,
así que Anaconda se detiene y una persona elige el disco y crea la cuenta.
Arrancar la ISO nunca borra un disco por sí solo; instalar sí escribe en el
disco que la persona elija y confirme.

La puerta es una **lista blanca**, no una lista negra:
`image/iso/check-kickstart.py` exige exactamente las líneas aprobadas, cada
una una sola vez, y rechaza cualquier sección `%pre`/`%post`/`%pre-install`/
`%onerror` (ejecutan shell arbitrario antes de que nadie confirme nada),
`%include` y cualquier comando desconocido. `build-iso.sh` la ejecuta antes
de descargar nada y `tests/image/test_iso_config.py` la repite en CI con
casos negativos, incluido un `%pre` con `wipefs`.

Tampoco hay disco de arranque preseleccionado en el kickstart: Anaconda
instala el cargador para el disco que la persona elija.

## Entradas de arranque (boot entries) esperadas

Declaradas en `content.json` y comprobadas por `verify-iso.py` contra el
listado real de archivos de la ISO, fallando si falta alguna:

- **En la ISO (UEFI):** `EFI/BOOT/BOOTX64.EFI`, `EFI/fedora/shimx64.efi` y
  `EFI/fedora/grubx64.efi`. Secure Boot usa el shim de Fedora firmado para
  la CA UEFI de Microsoft.
- **En el sistema instalado:** la entrada del firmware encadena al shim
  (`EFI/fedora/shimx64.efi`) y la entrada de despliegue OSTree
  (`boot/loader/entries/ostree-*.conf`) arranca el sistema. Tras la primera
  actualización aparece una segunda entrada de despliegue: es la vuelta
  atrás (`bootc rollback`).

## Generar la ISO

Necesita root, podman, python3 y unos 30 GB libres. La imagen por defecto es
la última publicada desde `main`, sin firmar; la referencia se queda como
etiqueta a propósito (el sistema instalado la registra como origen de
actualizaciones) y el digest al que resolvió queda en el manifiesto. El
builder va **fijado por digest**, nunca por etiqueta; un override por
`BOOTC_IMAGE_BUILDER` solo se acepta en forma `@sha256:...`.

```bash
sudo image/iso/build-iso.sh
# o con otra imagen y carpeta de salida:
sudo image/iso/build-iso.sh ghcr.io/isaactrivi14/lucius:45-20261230-df382a6 output
```

Al terminar deja en `output/bootiso/` la ISO y dos sidecars:

- `install.iso.manifest.json`: manifiesto JSON con digest de la imagen
  origen y del builder, hash de `config.toml`, contenido declarado,
  presupuestos, entradas de arranque, tamaño y SHA-256 de la ISO y la
  etiqueta de sin firmar.
- `install.iso.sha256`: la línea clásica de `sha256sum`.

Si la ISO supera el presupuesto de tamaño (8,5 GiB, ver abajo), los sidecars
se escriben igual como evidencia y el script sale con error: una ISO fuera
de presupuesto no se entrega. Verifica cualquier ISO recibida con:

```bash
python3 image/iso/verify-iso.py output/bootiso/install.iso
```

Recalcula hash y tamaño, los contrasta con el manifiesto y el presupuesto,
comprueba la etiqueta de sin firmar y el contenido declarado, y revisa las
entradas de arranque UEFI en el listado de la ISO (xorriso o isoinfo; sin
ninguna de las dos herramientas falla, salvo `--manifest-only` explícito).

## Generarla en CI

La integración de GitHub no tiene permiso de workflows, así que este job
queda listo para pegar en `.github/workflows/build.yml` por quien tenga ese
permiso. Corre tras la prueba de arranque, genera la ISO desde la imagen
local de CI (su digest local queda registrado como tal en el manifiesto),
la verifica y sube ISO + sidecars como artefacto solo si cabe; si no cabe,
se genera fuera y se publica enlace + SHA-256 + manifiesto.

```yaml
      - name: Generar la ISO alfa instalable
        run: |
          sudo image/iso/build-iso.sh "$LOCAL_IMAGE" "$RUNNER_TEMP/iso" \
            | tee -a "$GITHUB_STEP_SUMMARY"

      - name: Verificar la ISO alfa contra su manifiesto
        run: |
          sudo apt-get update && sudo apt-get install -y xorriso
          python3 image/iso/verify-iso.py "$RUNNER_TEMP"/iso/bootiso/*.iso

      - name: Guardar la ISO alfa
        uses: actions/upload-artifact@v4
        with:
          name: iso-alfa-${{ matrix.variant }}
          path: ${{ runner.temp }}/iso/bootiso/*
          if-no-files-found: error
          retention-days: 7
```

## Probarla sin USB: Hyper-V

Ruta inmediata cuando no hay memoria USB: la ISO se adjunta como DVD virtual
y se instala solo sobre un disco virtual. No toca el disco de Windows, ni su
BCD, ni BitLocker. El arranque dual nativo desde VHDX es un paso posterior y
separado, solo con copia de seguridad verificada.

1. En Hyper-V, crear una máquina virtual de **Generación 2** con **4 GiB de
   RAM**, **2 procesadores virtuales** y un **VHDX dinámico de 40 GiB**.
2. En Seguridad, dejar Secure Boot activado con la plantilla
   **«Microsoft UEFI Certificate Authority»** (la de Linux; la plantilla de Windows
   rechaza el shim de Fedora).
3. Adjuntar la ISO como unidad de DVD y ponerla primera en el orden de
   arranque. Crear un punto de control antes de instalar.
4. Arrancar, instalar eligiendo **solo el disco virtual** y crear la cuenta.
5. Apagar, quitar la ISO del orden de arranque y arrancar de nuevo: debe
   entrar el sistema instalado (entrada shim → despliegue OSTree). Si algo
   sale mal, se restaura el punto de control o se borra la VM; Windows no se
   ha tocado.

Hyper-V prueba que la ISO arranca e instala; no es hardware real y no cierra
ninguna fila de presupuesto.

## Probarla en VM y en hardware

1. **En VM primero:** arranque UEFI (OVMF o Hyper-V como arriba), con Secure
   Boot activado si se puede, disco virtual vacío de 40 GiB. Instalar
   eligiendo ese disco, crear usuario y reiniciar sin la ISO.
2. **En hardware modesto después:** grabar la USB (mínimo 16 GB, recomendado
   32 GB), arrancar y solo mirar el instalador; instalar únicamente en disco
   aparte o partición con copia verificada y confirmación del responsable.
   Nunca sobre el sistema actual por accidente.
3. **Evidencia por fila:** ninguna fila se cierra solo con VM.

## Presupuestos

Única fuente: `image/iso/budgets.json`. `build-iso.sh` lo incrusta tal cual
en el manifiesto y los tests fallan si esta tabla se desvía de él. Son
objetivos a medir, no resultados: hoy ninguna fila está demostrada en
hardware real.

| Métrica | Presupuesto | Cómo se mide |
|---|---|---|
| Tamaño de la ISO | ≤ 8,5 GiB (9126805504 bytes) | puerta en `build-iso.sh` y `verify-iso.py` |
| Medio → instalador usable | ≤ 60 s en Celeron N4500 (PE-01) | cronómetro, 3 arranques en frío |
| VM → instalador | ≤ 45 s | cronómetro; no cierra la fila de hardware |
| Arranque instalado → escritorio | ≤ 35 s en N4500 | `systemd-analyze`, vídeo |
| RAM en reposo | ≤ 1843 MiB (1,8 GiB de 8 GiB) tras 2 min | `free -m`; aún sin demostrar: la VM de CI midió ~2 GB |
| CPU en reposo | < 2 % de un núcleo | muestreo 60 s |
| Áurea | 60 fps objetivo a 1920×1080, o degradación declarada y medida (PE-14) | contador fps, peor fondo |
| Unidades fallidas | 0 | `systemctl --failed` |
| Vuelta atrás | rollback bootc arranca | prueba VM + registro |

Si un presupuesto no se cumple, se declara el número real y la causa; no se
degrada en silencio a un perfil pobre llamándolo completo.
