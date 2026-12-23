# Pruebas de rendimiento: Windows contra mi sistema operativo

Prompt para el Claude Code que está construyendo mi sistema operativo (SO).

**Cómo usarlo (esto es para la persona)**

1. Guarda este archivo en la raíz del repositorio de tu SO, con el nombre `PROMPT_PRUEBAS_RENDIMIENTO.md`.
2. Haz un commit de lo que tengas. Abre Claude Code ahí y escribe: `Lee PROMPT_PRUEBAS_RENDIMIENTO.md completo y hazlo todo.` Cuando pregunte si puede editar, acepta para toda la sesión, así no se detiene.
3. Claude prepara las pruebas y, antes de correrlas, te da una sola lista con lo que solo se puede hacer a mano: conectar el cargador y un USB que se va a borrar (de 64 GB o más; mejor un SSD externo), aceptar una ventana de administrador y tener a la vista tu clave de recuperación de BitLocker.
4. El portátil se reinicia solo en tu SO, corre las pruebas y vuelve a Windows. Inicia sesión y no lo uses hasta que se abra el informe. La primera vez hay antes un ensayo de dos minutos, así que iniciarás sesión dos veces.

La corrida toma unas dos horas por sistema.

Todo lo que sigue es para Claude.

---

## 1. Objetivo

Mide qué tan rápido es mi SO frente a Windows en el mismo portátil, con 10 pruebas automáticas. Una es Minecraft y las otras nueve están en la sección 4. Al final quiero saber en qué gana, en qué pierde y qué conviene mejorar primero.

Está terminado cuando:

- una sola orden corre todo, y lo único que hago entre el inicio y el informe es iniciar sesión en Windows;
- las 10 pruebas tienen resultado en los dos sistemas, o el motivo exacto por el que una no pudo correr en el SO;
- cada número del informe se puede rastrear hasta un archivo de datos;
- puedo repetir solo la parte del SO después de cada mejora, con la misma orden.

Trabaja en esfuerzo `medium` y con herramientas gratuitas. Lo único que pago es mi plan de Claude.

## 2. Diagnóstico

Tú conoces el SO: no lo explores de nuevo. Escribe `pruebas/plan.md`, de una página, con estas tres respuestas.

**¿Dónde corres tú?**

- En el portátil, sobre Windows o WSL: tú lanzas la corrida. El corredor es un programa nativo de Windows en cualquier caso, porque lo que se mide dentro de WSL no es Windows.
- En otro equipo o en la nube: entrégame una imagen para grabar en el USB y los pasos para hacerlo. Yo abro `EMPEZAR.cmd` en el portátil y tú recibes los resultados por el repositorio.

**¿Cómo corre el SO en este portátil?**

| Situación | Camino |
|---|---|
| Ya arranca en él, desde un USB o su propia partición | Corrida real (sección 6) |
| Arranca en otros equipos, pero no se ha probado en este | Primero un ensayo de dos minutos: arranca, escribe un archivo en el USB y vuelve a Windows |
| Solo corre en máquina virtual | QEMU con aceleración WHPX, marcado como `maquina_virtual`. Esos números no se comparan con Windows nativo: corre también un Linux mínimo (Alpine) en la misma máquina virtual y compara contra él |

**¿Qué puede correr hoy?** Marca cada prueba como `completo`, `parcial` o `no_corre`, con lo que le falta al SO.

## 3. Reglas para que la comparación sea justa

1. **Mismas condiciones.** Mismo portátil, cargador conectado, misma resolución, misma tasa de refresco y máximo rendimiento en los dos.
2. **Mismos archivos en el mismo disco.** Los programas y datos de las pruebas viven en el USB y los dos sistemas los leen de ahí.
3. **Mismo programa.** Mismo código, compilador, versión y opciones. Usa herramientas conocidas (7-Zip, fio, FFmpeg) si compilan en el SO. Si portar una cuesta más que escribir un programa pequeño equivalente, escríbelo y úsalo en los dos.
4. **El SO tal como se usa.** Compilado en modo release, con su escritorio, sin registro de depuración por puerto serie y sin apagar servicios para salir mejor.
5. **Windows tal como viene.** No desactives Defender, el firewall ni la integridad de memoria. Empieza cuando la CPU lleve dos minutos por debajo de 5 %.
6. **Reloj confiable.** Antes de medir en el SO, compara su reloj con el RTC durante 60 segundos. Si se desvía más de 0,1 %, arréglalo primero: con un reloj malo, todos los tiempos son falsos.
7. **Repeticiones.** Una de calentamiento y cinco válidas; tres en Minecraft. Arranque, reposo y prueba 10 se miden una vez por corrida: no agregues reinicios. Reporta mediana, mínimo y máximo. Si varían más de 5 %, repite hasta diez veces. Si sigue igual, márcala `inestable`.
8. **Pausa fija** de dos minutos entre pruebas, para que el equipo se enfríe igual en los dos.
9. **Datos que de verdad llegaron al disco.** Las pruebas de escritura incluyen el vaciado a disco y comprueban el contenido por hash después. Un sistema que solo guarda en memoria parecería rapidísimo.
10. **Sin trampas.** No agregues casos especiales al SO para las pruebas, no elijas la mejor corrida y no escribas un número que no hayas medido. Si el SO pierde, dilo.

Guarda en `condiciones.json`, para cada sistema: CPU, núcleos que usa, frecuencia real bajo carga, RAM, GPU usada de verdad y su controlador, resolución, versión o commit, opciones de compilación, protecciones activas y desde qué disco arrancó. Si el SO no aplica mitigaciones contra Meltdown y Spectre, anótalo: sus llamadas al sistema salen más rápidas por eso.

## 4. Las 10 pruebas

| # | Prueba | Cómo se mide | Resultado principal | Qué revela del SO |
|---|---|---|---|---|
| 1 | Minecraft | Sección 5 | FPS promedio y 1 % más bajo | GPU, memoria y planificador juntos |
| 2 | Arranque | Desde que el firmware entrega el control hasta que se puede abrir una app y la CPU baja de 20 %. No cuenta la espera de la contraseña | Segundos | Inicio y controladores |
| 3 | Reposo | A los cinco minutos de arrancar, sin nada abierto, promedio de 60 s | RAM usada, % de CPU y procesos | Peso del sistema |
| 4 | Procesador y memoria | 7-Zip (`b`) con un hilo y con todos; ancho de banda tipo STREAM; latencia siguiendo punteros | MIPS, GB/s y ns | Frecuencia, núcleos y páginas de memoria |
| 5 | Disco | Archivo de 4 GB en el USB, sin caché: secuencial de 1 MB y aleatorio de 4 KB, con cola 1 y 32 | MB/s, operaciones por segundo y p99 | Controlador USB y cola de E/S |
| 6 | Archivos pequeños | 20.000 archivos de 4 KB: crear, listar, leer, renombrar y borrar, en el sistema de archivos propio de cada SO | Archivos por segundo | Sistema de archivos y caché |
| 7 | Núcleo | Llamada mínima al sistema, cambio de contexto, crear hilo y proceso, fallo de página, tubería y TCP local | Microsegundos | Núcleo y planificador |
| 8 | Gráficos y ventanas | Escena 3D propia en Vulkan; luego una ventana en movimiento y texto con desplazamiento, a la tasa de la pantalla | FPS y % de cuadros a tiempo | Controlador de GPU y compositor |
| 9 | Video | FFmpeg: decodificar un clip 4K en H.264 y codificarlo a 1080p con `libx264 -preset medium` | Cuadros por segundo | Hilos, SIMD y E/S sostenida |
| 10 | Multitarea y resistencia | 15 minutos con todos los núcleos ocupados, mientras una sonda despierta cada 1 ms y se abre una app cada 30 s | Retraso p99 y rendimiento del minuto 15 frente al 1 | Fluidez bajo carga, calor y fugas de memoria |

Detalles que cambian el resultado:

- **Arranque en Windows.** Usa el evento 100 de `Microsoft-Windows-Diagnostics-Performance/Operational` si quedó registrado. Si no, la hora de arranque del sistema y una marca al quedar listo el escritorio. Anota que Windows arranca del disco interno y el SO del USB.
- **RAM usada.** Total menos lo que una app nueva podría pedir ya, con la misma definición en los dos.
- **AVX.** Compila los programas propios con `x86-64-v2`, para que corran igual en los dos. 7-Zip y FFmpeg eligen sus instrucciones solos: anota cuáles usaron. Si el SO todavía no soporta AVX, saldrán más lentos y ese es un resultado válido.
- **Sonda de la prueba 10.** En Windows usa un temporizador de alta resolución. Con el normal medirías el temporizador, no el planificador.
- **Clip de la prueba 9.** Genéralo una vez con `testsrc2` de FFmpeg y cópialo al USB. No hay que descargar nada.

Si una prueba no puede correr en el SO, no la cambies por otra parecida sin decirlo: déjala en `no_corre`, con el motivo y lo que falta construir.

## 5. Minecraft

Usa Java Edition 26.4.1, la misma en los dos sistemas. Desde la 26.4 dibuja con Vulkan por defecto y deja OpenGL como respaldo. Doy por hecho que uso mi copia comprada: si pide iniciar sesión, lo hago yo.

**Que arranque solo.** Crea un proyecto con la plantilla de Fabric para 26.4.1 (Java 25, Loader 0.20.1, Loom 1.20, Fabric API 0.170) y lánzalo con la tarea `ClientProductionRunTask` de Loom. Con `--quickPlaySingleplayer "pruebas"` entra directo al mundo, sin menús. Si Gradle no corre en el SO, deja listo desde Windows el comando `java` que ejecuta esa tarea, con todos sus archivos en el USB.

**Que se mida solo.** Escribe un mod pequeño que espere a que carguen los chunks, mueva la cámara, mida y cierre el juego.

- Guarda `System.nanoTime()` en cada cuadro, por ejemplo en `LevelRenderEvents.END_MAIN`, en un arreglo ya reservado. Escribe el archivo al terminar, nunca durante la medición.
- FPS promedio es cuadros entre tiempo total. El 1 % más bajo es el FPS promedio del 1 % de cuadros más lentos.
- La posición de la cámara depende del tiempo transcurrido, no de los cuadros. Así todas las corridas recorren lo mismo.
- No midas dentro de `fabric-client-gametest`: pausa el juego, limita a un tick por cuadro y baja la distancia de visión a 5.

**Qué se mide**

| Escena | Duración | Resultado |
|---|---|---|
| Carga: de abrir el juego a poder moverse | La que tome | Segundos |
| Vuelo sobre un mundo ya generado | 120 s | FPS promedio, 1 % y 0,1 % más bajos, tirones de más de 50 ms y RAM |
| Generación de terreno nuevo con semilla fija | 120 s | Chunks por segundo |
| Simulación: `/tick sprint 1200` | La que tome | Milisegundos por tick |

**Igual en los dos.** Ventana de 1920×1080, o la resolución de la pantalla si es menor; distancia de visión 12 y simulación 8; sin límite de FPS ni sincronización vertical; gráficos detallados; sin Sodium ni shaders; `-Xms4G -Xmx4G`; el mismo `options.txt` y el mismo mundo, restaurado antes de cada repetición. Si el portátil tiene dos GPU, fuerza la dedicada en los dos. Anota la GPU y la API que el juego usó de verdad: si no coinciden, el resultado no es comparable.

**Si el SO aún no puede con todo,** baja un nivel y dilo en el informe:

| Nivel | Qué tiene el SO | Qué corre |
|---|---|---|
| A | Java 25, ventanas y GPU | Las cuatro escenas |
| B | Java 25 y ventanas, sin GPU | Las cuatro con Vulkan por CPU (lavapipe). Los FPS no se comparan con los de Windows con GPU |
| C | Java 25, sin ventanas | El servidor oficial: generación y simulación, en los dos sistemas |
| D | Sin Java | [ClassiCube](https://github.com/ClassiCube/ClassiCube) (C, BSD-3) con su dibujado por software, en los dos. Es un sustituto temporal, no es Minecraft |

En el nivel C, la licencia del servidor la acepto yo: inclúyela en la lista de preparación. En el D, descarga los recursos una vez en Windows y cópialos al USB.

## 6. Automatización

```text
pruebas/
  EMPEZAR.cmd           una orden para todo; con -SoloSO repite solo el SO
  plan.md               diagnóstico
  config.json           tamaños, repeticiones y tiempos límite
  windows/              corredor de Windows
  so/                   corredor y modo de pruebas del SO
  programas/            código propio, el mismo para los dos
  minecraft/            mod, mundo y opciones
  comparar.py           une los datos y crea el informe
  resultados/<fecha>/   datos, condiciones, registros e informe
```

**El recorrido**

1. `EMPEZAR.cmd` revisa cargador, espacio, USB, BitLocker y actualizaciones pendientes, y guarda la configuración que va a cambiar.
2. Elige el SO para el próximo arranque, una sola vez, y reinicia.
3. El SO entra en modo de pruebas, mide su propio arranque, corre las pruebas de la más ligera a la más pesada, guarda cada resultado en el USB en cuanto lo tiene y reinicia.
4. El equipo vuelve a Windows. Yo inicio sesión.
5. Una tarea programada espera cinco minutos y corre las mismas pruebas en Windows.
6. `comparar.py` crea el informe y lo abre. El corredor restaura la configuración y borra la tarea.
7. Si estás instalado en el portátil, el corredor te abre con `claude "Lee pruebas/resultados/<fecha> y escribe la interpretación del informe"`.

El SO va primero para que Windows se mida recién arrancado y yo inicie sesión una sola vez. En máquina virtual no hay reinicios: el corredor abre QEMU, espera el resultado y sigue con Windows.

**Cambiar de sistema.** Desde PowerShell con permisos de administrador:

```powershell
bcdedit /enum firmware                                      # busca la entrada del USB
bcdedit /set "{fwbootmgr}" bootsequence "{GUID-DEL-USB}"    # solo para el próximo arranque
shutdown /r /t 0
```

No cambies `displayorder` ni el orden permanente de arranque. Si el firmware no muestra el USB, pídeme elegirlo en el menú de arranque durante ese reinicio.

**Que nada se quede colgado**

- Cada prueba tiene un tiempo límite. Si el SO pasa diez minutos sin avanzar, un vigilante lo reinicia, con el temporizador de hardware si el equipo lo tiene. Si aun así la pantalla queda congelada, basta con que yo mantenga el botón de encendido diez segundos: al prender vuelve Windows y el corredor sigue. Ponlo en la lista de preparación.
- `estado.json` guarda lo que ya se hizo. Después de un corte se retoma ahí, sin repetir.
- Si Windows vuelve y faltan resultados del SO, márcalos `colgado`, con el último registro, y sigue con Windows.
- Resultados en FAT32 o exFAT, para que los dos sistemas los lean.
- Antes de la corrida real, ensaya todo con una repetición corta: en Windows y, para el SO, en QEMU.
- La primera vez, el recorrido empieza con un ensayo de arranque: el SO inicia en el portátil, escribe un archivo en el USB y vuelve. Si sale bien, el corredor sigue solo con la corrida completa. Si no, se detiene y te abre con el registro.

**Permisos de administrador.** Todo corre como usuario normal, salvo un script pequeño que lee los tiempos de arranque, elige el próximo arranque y suspende BitLocker. Regístralo como tarea programada con privilegios, guárdalo donde solo un administrador pueda escribir y elimínalo al terminar. Así acepto una sola ventana.

**Nada más abierto.** El corredor no depende de ti. Lánzalo, cierra tu turno y no consultes el avance: gastarías plan y alterarías las mediciones.

## 7. Cuida mi portátil

- **El SO no toca Windows ni mis archivos.** Arranca del USB y solo escribe en el disco cuyo identificador coincida con el de ese USB, nunca por número de disco. Si ya está instalado en una partición propia, puede escribir también en esa y en ninguna otra. Si no puedes garantizarlo, no hagas la corrida en el portátil: usa la máquina virtual y dímelo.
- **El USB se borra al prepararlo.** Antes de escribirle, confirma conmigo cuál es por nombre, tamaño e identificador. Con un pendrive lento, las pruebas 5 y 6 miden el pendrive: avísame.
- **BitLocker.** Revisa `Get-BitLockerVolume`. Si está activo, confirma conmigo que tengo la clave de recuperación (aka.ms/myrecoverykey) antes del primer reinicio. Suspéndelo solo durante los reinicios de la corrida con `Suspend-BitLocker -MountPoint "C:" -RebootCount N` y comprueba al final que volvió a quedar activo.
- **Secure Boot.** Si está activo y el SO no está firmado, no arrancará. Apagarlo es decisión mía y lo hago yo en la BIOS. Explícame antes que Windows puede pedir la clave de BitLocker, y recuérdame activarlo de nuevo al terminar.
- **Temperatura.** Si el SO puede leerla, detén la prueba a los 95 °C. Si no puede, limita cada prueba pesada a tres minutos en los dos sistemas.
- **Todo vuelve a como estaba:** plan de energía, suspensión, preferencia de GPU y tareas programadas, también si la corrida falla a la mitad.
- No instales controladores, no actualices firmware, no hagas overclock y no abras mis archivos personales.

## 8. Resultados e informe

Una línea JSON por medición, en `resultados/<fecha>/<sistema>.jsonl`:

```json
{"sistema": "so", "prueba": 1, "metrica": "fps_promedio", "valor": 87.4, "unidad": "fps", "mejor": "mayor", "repeticion": 2, "calentamiento": false, "nivel": "completo", "comparable": true, "motivo": ""}
```

**Cómo se compara**

- Mediana de las repeticiones válidas.
- Si más es mejor, la mejora es SO ÷ Windows − 1. Si menos es mejor, es Windows ÷ SO − 1.
- Empate si la diferencia es menor de 3 % o menor que la variación entre repeticiones. En las que se miden una sola vez, si es menor de 10 %.
- Resultado global: media geométrica de los cocientes de las pruebas comparables. Di cuántas entraron.

Comprueba `comparar.py` con datos inventados antes de usarlo: 100 y 120 FPS dan +20 %; 10 y 8 segundos, +25 %; 10 y 12,5 segundos, −20 %; 100 y 102 FPS, empate.

**El informe.** Un `informe.html` que se abra sin internet y un `informe.md` corto para leer en el celular:

1. Tres frases: en qué gana el SO, en qué pierde y qué tan confiable es la comparación.
2. Tabla de las 10 pruebas: Windows, SO, diferencia, nivel y variación. Las no comparables van aparte, con su motivo.
3. Una gráfica de barras con la diferencia por prueba.
4. Condiciones de cada sistema y todo lo que no fue igual.
5. Las cinco mejoras con más efecto para el SO, cada una con la medición que la sostiene y cómo comprobarla. No las hagas todavía.

Antes de culpar a muchas partes, revisa las causas que explican varias pruebas a la vez: CPU que no sube de frecuencia, núcleos sin usar, reloj mal calibrado, memoria de video sin *write-combining*, controladores que esperan activamente en lugar de usar interrupciones, o disco USB sin UASP.

Lleva `resultados/historial.csv` con cada corrida, para ver cómo avanza el SO.

## 9. Forma de trabajo

1. Escribe el diagnóstico.
2. Construye el corredor de Windows con las pruebas 2 a 7, 9 y 10, y ensáyalo.
3. Lleva los mismos programas al SO y ensáyalos en QEMU.
4. Agrega las pruebas 8 y 1.
5. Escribe los scripts del cambio de sistema, sin ejecutarlos, y la skill `/pruebas` que está al final.
6. Dame **una sola lista** con todo lo que necesitas de mí: cosas que conectar, ventanas que aceptar, claves que tener a la mano y riesgos. Espera mi "listo".
7. Prepara el USB y lanza el recorrido completo. Desde aquí no me preguntes nada más, salvo que algo ponga en riesgo mis datos.
8. Con los resultados, escribe la interpretación y detente.

Hasta el paso 6 no te detengas a anunciar avances ni a pedir permiso para lo que ya está aquí. Errores y pruebas que fallan son trabajo normal: diagnostica, corrige y sigue. Haz commit en cada paso. Antes de decir que algo funciona, señala la salida que lo demuestra; si no lo probaste, dilo.

La skill va en `.claude/skills/pruebas/SKILL.md`. Con ella repito todo (`/pruebas`) o solo el SO (`/pruebas so`):

```markdown
---
name: pruebas
description: Repite las 10 pruebas de rendimiento entre Windows y mi sistema operativo y actualiza el informe.
disable-model-invocation: true
argument-hint: "[so]"
---
Lee `pruebas/plan.md` y `pruebas/config.json`. Si `$ARGUMENTS` es `so`, reutiliza el último resultado de Windows siempre que no hayan cambiado su versión, el controlador de GPU ni `config.json`, y corre `EMPEZAR.cmd -SoloSO`. En otro caso corre `EMPEZAR.cmd`. Sigue las secciones 3, 6 y 7 de `PROMPT_PRUEBAS_RENDIMIENTO.md`. Al terminar, compara con la corrida anterior de `historial.csv` y dime qué mejoró, qué empeoró y qué sigue.
```
