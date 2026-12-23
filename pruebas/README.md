# Pruebas de rendimiento

> LUCIUS frente a Windows en el mismo portátil: diez pruebas, los mismos programas en los dos sistemas y un informe que dice dónde gana cada uno. Para hacerlas hace falta esta [lista](PREPARACION.md). Por qué son así está en [plan.md](plan.md), y lo que pidió el responsable, en [PROMPT_PRUEBAS_RENDIMIENTO.md](../PROMPT_PRUEBAS_RENDIMIENTO.md).

## Qué hay en cada sitio

| Dónde | Qué es |
|---|---|
| `PREPARACION.md` | Lo que hace falta de la persona, y los pasos |
| `EMPEZAR.cmd` | Lo único que abre la persona, en Windows. Con `-SoloSO` repite solo LUCIUS, y con `-Quitar` deja Windows como estaba |
| `correr.py` | Pasa las pruebas en el sistema donde se abre, y sigue donde estaba si se cortó |
| `comparar.py` | Junta los resultados de los dos y escribe el informe |
| `config.json` | Repeticiones, tamaños y tiempos límite, para la corrida completa y para el ensayo |
| `comun/` | Lo que comparten los dos sistemas: las pruebas, las cuentas, los resultados y el informe |
| `so/`, `windows/` | Lo que cada sistema hace a su manera |
| `programas/` | `medir` y `ver`, nuestros, y cómo se compilan con 7-Zip, fio y FFmpeg para los dos |
| `minecraft/` | El mod que mide, el mundo, y cómo se descarga el juego |
| `usb/` | El disco para el USB: cómo se hace, se corta en partes y se graba desde Windows |
| `tests/` | Los tests, `python3 -m unittest discover -s pruebas/tests`, y los ensayos de abajo |
| `resultados/` | Una carpeta por corrida. No se sube al repositorio, porque describe el equipo |

## Los programas

```sh
pruebas/programas/construir.sh pruebas/programas/listo
```

Compila los cinco para Linux y para Windows desde el mismo código, con el mismo Clang. Lo que necesita está al principio del archivo.

- **`medir`** mide el procesador, la memoria, el núcleo, los archivos pequeños, el reposo y el retraso de una tarea con todo ocupado.
- **`ver`** abre una ventana con Vulkan: la escena 3D, la ventana que se mueve, el texto que se desplaza y la «app» que se abre en el arranque y en la multitarea.
- **7-Zip** (LGPL; sin la parte de RAR, que no es libre), **fio** (GPL), **FFmpeg** y **x264** (GPL) salen del código que publica Ubuntu, comprobado con su SHA-256 en [fuentes.txt](programas/fuentes.txt).

## Minecraft

El mod (`minecraft/mod/`, con Fabric) vuela en círculo sobre un mundo hecho una vez con él mismo, después sobre terreno nuevo, y al final hace que el mundo dé sus pasos seguidos, sin esperar (`/tick sprint`): dos veces, y solo cuenta la segunda, con criaturas alrededor como cuando alguien juega. Mueve la cámara según el tiempo y no según los cuadros, así que los dos sistemas hacen el mismo vuelo. Apunta el instante de cada cuadro en la memoria y solo escribe al terminar.

**El juego no está en este repositorio ni en el USB**, porque es de Mojang y no se puede repartir: `minecraft/preparar.py` lo descarga de sus servidores en el portátil de quien lo ha comprado, con sus SHA-1.

## El USB

| Parte | Qué tiene | Quién la usa |
|---|---|---|
| 1 a 4 | LUCIUS, instalado como en cualquier equipo, con una capa que lo pone en modo de pruebas (`so/Containerfile`) | LUCIUS |
| 5 · PRUEBAS, exFAT | Los programas, el corredor y los resultados | Los dos |
| 6 · LUCIUS-NTFS | Nada: sitio para los archivos pequeños | Windows |

`usb/hacer.sh` hace ese disco, `usb/partir.py` lo corta en partes de menos de 2 GB sin los huecos, y `usb/PREPARAR-USB.cmd` las graba desde Windows. Solo ofrece discos USB que no sean de Windows, enseña el nombre, el tamaño y el identificador, espera a que la persona escriba `BORRAR`, y comprueba lo descargado antes de borrar y lo escrito antes de terminar.

El modo de pruebas vive solo en ese USB: una cuenta que entra sola, un vigilante que reinicia si algo se cuelga, y todos los demás discos en solo lectura desde que el núcleo los ve. LUCIUS lo comprueba antes de empezar, y si puede escribir en otro disco, no corre.

## El recorrido

`EMPEZAR.cmd` elige LUCIUS solo para el próximo arranque, y cada sistema hace su parte y sigue donde estaba tras un reinicio. En qué va queda en `resultados/recorrido.json`; las reglas están en `comun/journey.py`, `windows/empezar.py` y `so/empezar.py`.

En Windows todo corre como usuario normal. Lo que necesita a un administrador (leer el tiempo de arranque, elegir el próximo arranque y pausar BitLocker) está en `windows/privilegios.ps1`: `windows/instalar.ps1` lo copia en «Archivos de programa», donde solo escribe un administrador, con una tarea para cada acción y ningún argumento. Al terminar se borra solo.

`tests/test_recorrido.py` pasa todo eso en un portátil inventado: la primera vez, un firmware que no muestra el USB, otro que lo prefiere, LUCIUS que no arranca o se cuelga, y la persona que dice que no.

## Los ensayos

Un commit que cambia algo de esta carpeta y lleva una de estas etiquetas en su mensaje lanza `.github/workflows/pruebas.yml`. Los programas, el mod y la imagen de LUCIUS se compilan la primera vez y se guardan. Lo que se mide ahí no dice nada de ningún equipo.

| Etiqueta | Qué ensaya |
|---|---|
| `[ensayo windows]` | Un Windows de GitHub: graba un disco virtual con `PREPARAR-USB`, y pasa el recorrido entero sin reiniciar. Sus minutos cuentan doble |
| `[ensayo lucius]` | El disco del USB en un portátil inventado (`tests/portatil.py`), con su firmware, su arranque seguro y un «Windows» en el disco de dentro: el primer arranque, las diez pruebas en corto, un cuelgue, un núcleo que se rompe y un firmware que prefiere el USB. El disco de dentro tiene que quedar igual, byte a byte |
| `[ensayo minecraft]` | El vuelo entero en Linux, con el juego de verdad dibujado por el procesador |
| `[ficha]` | Qué lleva la base de LUCIUS que influya en su velocidad |
| `[entrega usb]` | No es un ensayo: hace el disco para una persona, sin el juego, lo arranca una vez y deja las partes en un borrador de versión, que solo ve quien puede escribir en el repositorio |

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

A 23-12-2026, en GitHub Actions y **nunca en el portátil**. Ningún equipo de ahí tiene tarjeta gráfica, y los números de un ensayo no dicen nada de otro.

| Qué | Cómo se ha visto | Run |
|---|---|---|
| **LUCIUS desde el USB**, en un portátil inventado con arranque seguro | Arranca, escribe en el USB, pasa **las diez pruebas** y pide volver a Windows. Ni un administrador puede escribir en el disco de dentro, que queda igual, byte a byte, y el orden de los arranques no cambia | 51326608661 |
| **Lo que puede ir mal en LUCIUS** | Si las pruebas se cuelgan o el núcleo se rompe, el equipo reinicia solo y vuelve Windows; con un firmware que prefiere el USB, LUCIUS pide Windows por su nombre | 51326608661 |
| **La imagen que se entrega**, sin el juego | Arranca una vez con el arranque seguro, escribe en el USB y pide reiniciar en 71 s, sin tocar el disco de dentro. Son 4,8 GB que descargar en tres partes y 9,5 que grabar, en un borrador de versión del repositorio | 51381068869 |
| **`PREPARAR-USB`**, en un Windows de verdad | Graba y comprueba un disco virtual dos veces, y la segunda conserva los resultados y el juego | 51374991867 |
| **El recorrido de Windows**, sin reiniciar | Una sola ventana de permiso; las tareas, que otro usuario no puede ni abrir ni cambiar; nueve pruebas con resultado; el informe; y al final, todo como estaba | 51374991867 |
| **Minecraft en Windows** | El juego de Mojang se descarga y empieza con el mod, y ahí se queda: ese equipo no lo puede dibujar | 51374991867 |
| **Minecraft en Linux** | El vuelo entero, dibujado por el procesador; dentro de LUCIUS, también | 51332938388 y 51326608661 |
| La comparación | Con los datos inventados del encargo: +20 %, +25 %, −20 % y empate | Los tests |

**Solo lo puede decir el portátil:** que Windows pueda elegir el USB para el próximo arranque, la pausa de BitLocker, el tiempo de arranque que apunta Windows, la tarjeta gráfica, la temperatura, y grabar un USB de verdad. Para eso el recorrido empieza con un ensayo de dos minutos.
