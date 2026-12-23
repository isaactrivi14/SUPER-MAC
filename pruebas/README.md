# Pruebas de rendimiento

> LUCIUS frente a Windows en el mismo portátil: diez pruebas, los mismos programas en los dos sistemas y un informe que dice dónde gana cada uno. Por qué son así está en [plan.md](plan.md), y lo que pidió el responsable, en [PROMPT_PRUEBAS_RENDIMIENTO.md](../PROMPT_PRUEBAS_RENDIMIENTO.md).

## Qué hay en cada sitio

| Dónde | Qué es |
|---|---|
| `EMPEZAR.cmd` | Lo único que abre la persona, en Windows. Con `-SoloSO` repite solo LUCIUS, y con `-Quitar` deja Windows como estaba |
| `correr.py` | Pasa las pruebas en el sistema donde se abre, y sigue donde estaba si se cortó |
| `comparar.py` | Junta los resultados de los dos y escribe el informe |
| `config.json` | Repeticiones, tamaños y tiempos límite, para la corrida completa y para el ensayo |
| `comun/` | Lo que comparten los dos sistemas: las pruebas, las cuentas, los resultados y el informe |
| `so/`, `windows/` | Lo que cada sistema hace a su manera |
| `programas/` | `medir` y `ver`, nuestros, y cómo se compilan con 7-Zip, fio y FFmpeg para los dos |
| `usb/` | Cómo se monta lo que va en el USB |
| `tests/` | Los tests: `python3 -m unittest discover -s pruebas/tests` |
| `resultados/` | Una carpeta por corrida. No se sube al repositorio, porque describe el equipo |

## Los programas

```sh
pruebas/programas/construir.sh pruebas/programas/listo
```

Compila los cinco para Linux y para Windows desde el mismo código, con el mismo Clang. Lo que necesita está al principio del archivo.

- **`medir`** mide el procesador, la memoria, el núcleo, los archivos pequeños, el reposo y el retraso de una tarea con todo ocupado.
- **`ver`** abre una ventana con Vulkan: la escena 3D, la ventana que se mueve, el texto que se desplaza y la «app» que se abre en el arranque y en la multitarea.
- **7-Zip** (LGPL; sin la parte de RAR, que no es libre), **fio** (GPL), **FFmpeg** y **x264** (GPL) salen del código que publica Ubuntu, comprobado con su SHA-256 en [fuentes.txt](programas/fuentes.txt).

## El recorrido

`EMPEZAR.cmd` elige LUCIUS solo para el próximo arranque, y cada sistema hace su parte y sigue donde estaba tras un reinicio. En qué va queda en `resultados/recorrido.json`; las reglas están en `comun/journey.py`, `windows/empezar.py` y `so/empezar.py`.

En Windows todo corre como usuario normal. Lo que necesita a un administrador (leer el tiempo de arranque, elegir el próximo arranque y pausar BitLocker) está en `windows/privilegios.ps1`: `windows/instalar.ps1` lo copia en «Archivos de programa», donde solo escribe un administrador, con una tarea para cada acción y ningún argumento. Al terminar se borra solo.

`tests/test_recorrido.py` pasa todo eso en un portátil inventado: la primera vez, un firmware que no muestra el USB, otro que lo prefiere, LUCIUS que no arranca o se cuelga, y la persona que dice que no.

## Los ensayos

Un commit con `[ensayo windows]` en su mensaje lanza `.github/workflows/pruebas.yml`: compila los programas (la primera vez; después los guarda), monta la carpeta del USB y pasa el recorrido entero, sin reiniciar, en un Windows de GitHub con un disco virtual que hace de USB. Cada minuto cuenta doble en Actions. Lo que mide ahí no dice nada de ningún equipo.

## Cómo se hace el informe

```sh
python3 pruebas/comparar.py pruebas/resultados/2027-01-05 --abrir
```

Deja `informe.html`, que se abre sin internet; `informe.md`, corto, para el celular, y `grafica.svg`. También apunta la corrida en `resultados/historial.csv`.

- Cada valor es la mediana de las repeticiones, sin contar el calentamiento.
- Si una prueba tiene varias medidas, su diferencia es la media geométrica de todas, y cuenta una vez en el total.
- Es empate si la diferencia no llega al 3 %, o a lo que varían las repeticiones, o al 10 % en lo que se mide una sola vez.
- Lo que no corre en un sistema va aparte, con su motivo.

La interpretación se escribe después de ver los números, en un `interpretacion.json` dentro de la carpeta de la corrida, y el informe la incluye:

```json
{"texto": ["Un párrafo."], "mejoras": [{"mejora": "Qué cambiar.", "medicion": "La medida que lo dice.", "comprobacion": "Cómo comprobarlo."}]}
```

## Qué está comprobado

A 23-12-2026, y nunca en el portátil:

| Qué | Dónde se ha visto |
|---|---|
| Los cinco programas compilan para los dos sistemas | En un contenedor con Ubuntu 24.04 |
| Los de Linux miden | En el contenedor; `ver`, en una sesión de KWin con Vulkan por programa |
| Los de Windows arrancan y miden | Solo en Wine: falta un Windows de verdad |
| El corredor, en Linux | Con el perfil de ensayo: reposo, procesador, memoria, núcleo, disco, archivos, vídeo |
| La comparación | Con los datos inventados del encargo: +20 %, +25 %, −20 % y empate |
