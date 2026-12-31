# ISO alfa instalable: cómo se genera y cómo se prueba

Primera alfa real de LUCIUS: una ISO instalable generada desde la imagen
bootc con `bootc-image-builder` (tipo `anaconda-iso`, instalador Anaconda).

> **Etiqueta honesta:** imagen **sin firmar** (la firma está aparcada, issue
> #17). Es un instalador de prueba, no la primera experiencia Áurea de tres
> preguntas (eso es especificación, PR #28) ni un sistema terminado.

## Seguridad del instalador

El kickstart por defecto de `anaconda-iso` es desatendido y **reformula el
primer disco que encuentra**. El nuestro (`image/iso/config.toml`) es
interactivo a propósito: sin `clearpart`, `autopart`, `zerombr`, `part`,
`user` ni `reboot`, así que Anaconda se detiene y una persona elige el disco
y crea la cuenta. `tests/image/test_iso_config.py` falla si algún comando
destructivo aparece. Arrancar la ISO nunca borra un disco por sí solo;
instalar sí escribe en el disco que la persona elija y confirme.

## Generar la ISO

Necesita root, podman y unos 30 GB libres. La imagen por defecto es la última
publicada desde `main`, sin firmar:

```bash
sudo image/iso/build-iso.sh
# o con otra imagen y carpeta de salida:
sudo image/iso/build-iso.sh ghcr.io/isaactrivi14/lucius:45-20261230-df382a6 output
```

Al terminar imprime ruta, tamaño y SHA-256 de la ISO
(`output/bootiso/install.iso`). Verifica ese hash después de copiarla a la
memoria USB (mínimo 16 GB, recomendado 32 GB; la imagen pesa unos 8,5 GB).

## Generarla en CI

La integración de GitHub no tiene permiso de workflows, así que este job
queda listo para pegar en `.github/workflows/build.yml` por quien tenga ese
permiso. Corre tras la prueba de arranque y sube la ISO como artefacto solo
si cabe; si no cabe, se genera fuera y se publica enlace + SHA-256.

```yaml
      - name: Generar la ISO alfa instalable
        run: |
          sudo image/iso/build-iso.sh "$LOCAL_IMAGE" "$RUNNER_TEMP/iso" \
            | tee -a "$GITHUB_STEP_SUMMARY"

      - name: Guardar la ISO alfa
        uses: actions/upload-artifact@v4
        with:
          name: iso-alfa-${{ matrix.variant }}
          path: ${{ runner.temp }}/iso/bootiso/*.iso
          if-no-files-found: error
          retention-days: 7
```

## Probarla

1. **En VM primero:** arranque UEFI (OVMF), con Secure Boot activado si se
   puede, disco virtual vacío de 40 GB. Instalar eligiendo ese disco, crear
   usuario y reiniciar sin la ISO.
2. **En hardware modesto después:** grabar la USB, arrancar y solo mirar el
   instalador; instalar únicamente en disco aparte o partición con copia
   verificada y confirmación del responsable. Nunca sobre el sistema actual
   por accidente.
3. **Evidencia por fila:** ninguna fila se cierra solo con VM.

| Métrica | Presupuesto | Cómo se mide |
|---|---|---|
| USB → instalador | ≤ 90 s en Celeron N4500, ≤ 45 s en VM | cronómetro |
| Arranque instalado → escritorio | ≤ 35 s en N4500 | `systemd-analyze`, vídeo |
| RAM en reposo | ≤ 1,8 GB de 8 GB | `free -m` tras 2 min |
| CPU en reposo | < 2 % de un núcleo | muestreo 60 s |
| Áurea | 60 fps objetivo, mínimo declarado si no llega | contador fps, peor fondo |
| Unidades fallidas | 0 | `systemctl --failed` |
| Vuelta atrás | rollback bootc arranca | prueba VM + registro |

Si un presupuesto no se cumple, se declara el número real y la causa; no se
degrada en silencio a un perfil pobre llamándolo completo.
