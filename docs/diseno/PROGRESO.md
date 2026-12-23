# Progreso de diseño y experiencia (Áurea)

> Se actualiza al terminar cada fase, para poder retomar en una conversación nueva. El plan está en [PLAN.md](PLAN.md) y la fuente de verdad de los tokens, en [Áurea](../../design/aurea/README.md).

## Estado

| Fase | Qué | Esfuerzo recomendado | Estado |
|---|---|---|---|
| D0 | Plan de diseño, inventario y crítica honesta de Áurea v1 | high | ✅ Propuesta lista el 21-12-2026 en `gemini/diseno`; espera tu aprobación |
| D1 | Cierre de Áurea v1 y migración a tokens (`design/aurea/tokens/`) | high | ✅ Hecha el 22-12-2026 por Claude Code en `asistente-ia`, durante la pausa de Antigravity; espera tu aprobación y la auditoría de Antigravity |
| D2 | Marca y piezas de escritorio de la Fase 1 (E4, E6 y E7) | high | ✅ Hecha el 22-12-2026 por Claude Code en `asistente-ia`. Espera tu aprobación y la auditoría de Antigravity |
| D3 | Arranque, login, cursores Pluma, iconos, sonidos y 4 Cielos (E8 y E9) | high | ✅ Todo dibujado, por Claude Code: hechos los iconos, [los cuatro Cielos en 4K](#d3--los-dos-cielos-que-faltaban--23-12-2026), [todo lo que se ve desde que se enciende hasta el escritorio](#d3--del-encendido-al-escritorio--22-12-2026) y [el cristal](#d3--cristal-en-casi-todo--23-12-2026). [Los cuatro sonidos](#d3--los-sonidos--23-12-2026) y [los cursores](#d3--los-cursores-pluma--23-12-2026) esperan tu visto bueno para entrar en la imagen |
| D4 | Experiencia de Uriel: todos los estados en Día, Noche y Sólido (entrega #2 · A5) | high | ✅ [Prototipo](#d4--uriel-de-cerca--23-12-2026) hecho el 23-12-2026 por Claude Code. Espera tu aprobación y la auditoría de Antigravity |
| D5 | Prototipos del escritorio de la Fase 2 · Cielo | high | ✅ [Prototipo y especificación](#d5--cielo-de-cerca--23-12-2026), hechos el 23-12-2026 por Claude Code. Espera tu aprobación y la auditoría de Antigravity |
| D6 | Revisión visual de las capturas de la VM e iteración (CA5) | medium | Pendiente |

## D0 · Plan de diseño, inventario y crítica de Áurea v1 — 21-12-2026

Se redacta el plan completo del carril de diseño y experiencia sin modificar todavía ningún token ni crear diseños nuevos, atendiendo al arranque del proyecto y a la entrega abierta [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2).

- **Qué cambió:**
  - `docs/diseno/PLAN.md`, nuevo: inventario exacto de Áurea v0 (fuente de verdad: 239 tokens resueltos por tema, 100 pares de contraste, 0 fallos) y Áurea v1 (propuesta: 5 maquetas, 13 iconos 3D, 2 Cielos); crítica honesta con macOS 26/27 como listón basada en la inspección directa de las capturas WebP, iconos y Cielos; huecos para Fase 1 (E4, E6–E9, CA5), Fase 2 y entrega #2 (Uriel A5); fases D1–D6; entregas entre carriles; dependencias propuestas con licencia; y cinco preguntas con recomendación.
  - `docs/diseno/PROGRESO.md`, nuevo (este archivo).
- **Cómo probarlo:** es solo documentación en `docs/diseno/` (licencia `CC-BY-SA-4.0` según `REUSE.toml`). No cambia tokens ni la imagen.
- **Pruebas:** `python3 tools/check_links.py` (enlaces internos) y comprobación de estructura antes de subir; `reuse lint` se verifica en local si está instalado o en la CI («Comprobaciones»).
- **Resultados:** inspección visual completada sobre las cinco capturas de `design/aurea/v1/capturas/` y sobre `uriel.webp`, `arca.webp`, `eden.webp`, `cielo-alba.webp` y `cielo-noche.webp`. Detectadas incoherencias concretas (p. ej., `Alt + Espacio` en el widget de Uriel frente a `Super + Espacio`/`Super + U`, aureola de `uriel.webp` pegada a la esfera, `cielo-noche.webp` demasiado cálido, logotipo aún provisional en `inicio-de-sesion.webp`, ruido en refracción de `cielo-alba.webp` y ausencia de indicadores de app abierta en Nimbo).
- **Limitaciones:** no se ha modificado ningún token ni se ha ejecutado `aurea3d.py` ni el prototipo de Uriel porque la tarea actual es solo planificar y esperar aprobación.
- **Siguiente paso:** tras tu aprobación y respuestas a las cinco preguntas de [PLAN.md](PLAN.md#7-preguntas-para-el-responsable-máximo-5), empezar **D1 · Cierre de Áurea v1 y tokens** con nivel de esfuerzo **high**.

## D1 · Cierre de Áurea v1 y tokens — 22-12-2026

La hizo Claude Code en la rama `asistente-ia`, por encargo del responsable durante la pausa de Antigravity. Antigravity la audita a su vuelta. Sigue el plan de D1 y las respuestas asumidas a las preguntas de [PLAN.md](PLAN.md#7-preguntas-para-el-responsable-máximo-5) (registradas en [docs/ESTADO.md](../ESTADO.md)).

- **Qué cambió:**
  - Los tokens (`design/aurea/tokens/`) pasan a v1: tintas de v1; tres materiales (Cristal, Velo por defecto y Sólido) más Cristal denso, con opacidades que mantienen el texto legible sobre negro o blanco puros; cinco acentos (Celeste, Rosa, Violeta, Grafito y Oro); luces de ventana de v1; radios concéntricos; la escala tipográfica completa; `opacity.disabled`, y la selección con el fondo suave del acento.
  - Perfil nuevo **Luz pura** (alto contraste), un archivo por tema, derivado con `tools/derive_luz_pura.py`.
  - `design/aurea/contrast.json`: de 100 a 172 pares (Velo, foco sobre cristal denso y 13 pares por acento).
  - `tools/check_contrast.py`: perfil Luz pura con mínimos de 7:1 y 4,5:1, y un perfil ya no puede añadir tokens. `tools/test_check_contrast.py`, dos pruebas más. `tools/check_dtcg.sh`, seis combinaciones.
  - `tools/preview_tokens.py`: materiales sobre el peor fondo, acentos, radios, la escala completa y Luz pura. `design/aurea/preview/`: diez capturas WebP en lugar de las dos PNG de v0.
  - Documentación: [design/aurea/README.md](../../design/aurea/README.md), ahora de v1, con materiales, acentos, estados, escala, radios y Luz pura; la [migración de v0 a v1](propuestas/D1-TOKENS-V1.md), y el estado de la [propuesta de v1](../../design/aurea/v1/README.md).
- **Órdenes y resultados** (en el contenedor de Claude Code):

| Orden | Resultado |
|---|---|
| `python3 tools/check_contrast.py` | Seis líneas con «0 failed» (Día y Noche · Estándar, Esencial y Luz pura; 337 tokens y 172 pares cada una) y `Theme parity: ok` |
| `python3 -m unittest discover -s tools -v` | 10 pruebas, OK |
| `tools/check_dtcg.sh` (Node.js 22, Terrazzo 2.11.0) | Las seis combinaciones, 0 errores |
| `python3 tools/check_contrast.py --markdown > design/aurea/CONTRASTE.md` y `python3 tools/preview_tokens.py` | Archivos generados, al día |
| `python3 tools/check_links.py` y `reuse lint` | 0 enlaces rotos; conforme |
| Revisión visual de `preview.html` con Chromium | Capturas a escala 2 en `design/aurea/preview/` |

- **Criterios de aceptación:** 0 fallos en todos los pares, incluidos los peores fondos del cristal ✅; paridad Día/Noche ✅; nombres de v0 intactos (0 renombrados o quitados, 98 nuevos) ✅; aprobación del responsable sobre los valores de v1 y las mejoras ⏳.
- **Hallazgo técnico:** el efecto de desenfoque de KWin 6.7 (código fuente de Ubuntu, `kwin_6.7.5`) tiene una sola intensidad, saturación y grano para todo el escritorio, y no existe ya el efecto aparte de contraste del fondo. Por eso el contraste sale del tinte de cada material, y el Cristal es algo más opaco que en las maquetas de v1. El Cristal ligero, con opacidad adaptativa, llega con Éter en la Fase 2.
- **Limitaciones:** lo «noche serena» del plan es del Cielo de Noche, que se vuelve a hacer en D3, no de los tokens. Los 20 px de las ventanas se prueban en la VM en M2, con el tema ya construido. Los componentes de formulario completos (interruptores, deslizadores, pestañas…) se dibujan en D5.
- **Siguiente paso:** tu aprobación de los valores de v1 y, mientras, D2 (logotipo y plan del tema de Plasma), con nivel **high**.

## D2 · Marca y tema del escritorio — 22-12-2026

La hizo Claude Code en la rama `asistente-ia`, por encargo del responsable durante la pausa de Antigravity, que la audita a su vuelta. El resultado es que **el escritorio real se parece a las maquetas**: los mismos iconos, los mismos botones, Cénit arriba y Nimbo abajo.

- **Qué cambió:**
  - **Marca** (`design/marca/`): el símbolo Eclipse y el nombre, dibujados por [`tools/lucius_logo.py`](../../tools/lucius_logo.py) con pura geometría, y el icono en 3D con el degradado del alba. El responsable eligió los dos.
  - **Kit y maquetas** (`design/aurea/kit/` y `design/aurea/maquetas/`): botones, campos, menús y cinco pantallas, en Día y en Noche, generados desde los tokens con [`tools/aurea_kit.py`](../../tools/aurea_kit.py).
  - **El tema de verdad** (`theme/`): colores, cristal de los paneles, decoración de ventanas, controles de las aplicaciones, iconos, pantalla de carga y fondo. Qué hace cada pieza y cómo se prueba está en [El tema Áurea en KDE](TEMA.md).
  - Los iconos 3D, a 1024 px y con diez nuevos, y los dos Cielos, en 4K.
  - El nombre del sistema: LUCIUS en `os-release` y en «Acerca de este sistema», con el icono.
  - [ADR-007](../adr/ADR-007-estilo-de-aplicaciones.md), propuesto: los controles de las aplicaciones los dibuja Union, el motor nuevo de KDE.
- **Cómo probarlo:** `python3 -m unittest discover -s tools -v` y `python3 -m unittest discover -s tests/image -v` en la raíz del repositorio. Para verlo, las capturas de la prueba de arranque en el workflow «Imagen».
- **Evidencia:** Imagen 51168335495, en verde, con 66 de 66 comprobaciones del escritorio en la VM. Las capturas del [README](../../README.md) son de una ejecución posterior, ya con el cristal.
- **Lo que no puede ser igual que la maqueta**, porque depende de programas de KDE: el gestor de archivos lleva la barra lateral lisa y las tres luces encima, no dentro del cristal; los botones de una barra de herramientas van sueltos, no agrupados, y las esquinas de abajo de las ventanas son rectas.
- **Decisiones para el responsable:**
  1. El contorno de los botones y los buscadores es suave (1,4:1) en el perfil Estándar, como en macOS; Luz pura lo refuerza. Recomiendo dejarlo.
  2. La fila elegida del gestor de archivos es azul maciza. Recomiendo dejarla: es lo que mejor se ve.
  3. El título de las ventanas va en 15 px con peso 700 y se ve algo cargado. Recomiendo 600.
  4. Aprobar [ADR-007](../adr/ADR-007-estilo-de-aplicaciones.md) (Union), con Breeze como salida si diera problemas.
- **Siguiente paso:** lo que queda de D3, con nivel **high**.

## D3 · Del encendido al escritorio — 22-12-2026

La primera parte de D3 (E8 del [plan de la Fase 1](../fases/FASE-1-ALBA.md)): desde que se pulsa el botón hasta el escritorio, todo es de LUCIUS. La hizo Claude Code en `asistente-ia`, y Antigravity la audita a su vuelta.

- **Qué cambió:**
  - **Pantalla de arranque y de apagado:** la luz del Eclipse sale de detrás del mundo mientras el sistema arranca, y se esconde al apagar. Son 24 imágenes dibujadas con la misma geometría que el logotipo.
  - **Inicio de sesión, bloqueo y asistente del primer arranque**, con el Cielo de Noche a cualquier hora.
  - **El asistente** saluda con «Te damos la bienvenida a LUCIUS» y deja elegir entre Día y Noche con dos tarjetas. Se aplica al momento, y la cuenta nueva se queda con lo elegido.
  - **Las miniaturas del tema** en Preferencias del sistema, y los iconos que faltaban allí: la cartera, los emojis y el corrector ortográfico.
  - Cómo está hecho cada cosa y sus límites: [El tema Áurea en KDE](TEMA.md#la-pantalla-de-arranque).
- **Evidencia:** en la misma ejecución, la pantalla de arranque se ve desde el segundo 17 hasta el 55, y la de apagado, hasta que la máquina se para ([arranque](../capturas/arranque.webp), [asistente](../capturas/primer-arranque.webp)). Las capturas enseñaron un fallo que las comprobaciones no veían: el inicio de sesión salía de día, porque los valores de Fedora se leen después de `/etc/plasmalogin.conf.d/`. Está corregido, y la prueba mide que el inicio de sesión y el bloqueo salgan de noche: así salen en Imagen 51213403517, donde una cuenta creada en el asistente entra con su contraseña y encuentra la noche que eligió.
- **Lo que no puede ser igual que la maqueta:** la pantalla de inicio de sesión de KDE lleva la disposición dentro del programa. Se cambian el fondo, los colores, los iconos y la tipografía, pero no el sitio de cada cosa.
- **Siguiente paso:** los cursores Pluma, los sonidos y los dos Cielos que faltan, con nivel **high**.

## D3 · Cristal en casi todo — 23-12-2026

El responsable pidió cristal para la barra de arriba y para casi todo lo que lo admita. Hasta ahora solo eran de cristal los paneles y lo que se abre desde ellos. La hace Claude Code en `asistente-ia`, y Antigravity la audita a su vuelta. Qué es de cristal y qué no: [El tema Áurea en KDE](TEMA.md#el-cristal).

- **Qué cambió:**
  - **Cristal es el material de fábrica**, en lugar de Velo: más transparente. Para que se siga leyendo, el texto secundario tiene una tinta propia, `color.text.on-glass`, y hay 191 pares de contraste comprobados.
  - **Cénit y Nimbo son de cristal siempre**, también con una ventana maximizada.
  - **Las barras de título**, que se funden con lo de detrás. Las luces, el título y el filo de luz se quedan encima.
  - **La terminal**, de cristal oscuro de día y de noche, con dieciséis colores que se leen sobre cualquier fondo.
  - **Los widgets del escritorio**, las ayudas y los avisos.
  - El desenfoque de KWin, con la fuerza del diseño (26 px).
  - El kit y las cinco maquetas, con el material nuevo.
- **Lo que sigue opaco, y por qué:** los archivos, los documentos y las páginas de ajustes. Sobre cristal se leen peor, y desenfocar una ventana entera gasta más tarjeta gráfica.
- **Cómo probarlo:** los tests de `tools/` comprueban el contraste sobre el peor fondo. La prueba de la VM mide el cristal en la pantalla: tiene que verse algo a través, y sin bordes nítidos (`tests/vm/qmp.py glass`). En el banco local, que no desenfoca, esa misma medida falla, como debe: de 14 a 59 donde el máximo es 6.
- **Segunda parte, el mismo día:** los menús, las listas desplegables y las ayudas de todas las aplicaciones, y las barras de herramientas y laterales del gestor de archivos y del editor de texto. KDE los dibuja opacos, así que los pide un [estilo propio](../../shell/cristal/README.md) que se pone delante del suyo y le deja todo lo demás.
- **Un fallo de KDE, esquivado:** en los sistemas de OSTree, el primer tema de cada sesión perdía el desenfoque en las cuatro esquinas del dock. Su próxima versión ya lo corrige; mientras tanto, el tema lo evita.
- **Evidencia:** Imagen 51271349955, en verde, con 111 de 111 comprobaciones del escritorio. El borde más nítido que se ve a través del cristal, de 255: 3 en el dock, 2 en los menús, las barras y la terminal, y 3 en la barra de título de noche. Antes del arreglo, el dock daba 41. Capturas: [de día](../capturas/escritorio-dia.webp), [de noche](../capturas/escritorio-noche.webp) y [un menú](../capturas/menu-de-cristal.webp).
- **Tercera parte, el mismo día:** el campo de la contraseña del [inicio de sesión y del bloqueo](../capturas/bloqueo.webp), que salía gris claro porque KDE toma el estilo de Día de la cuenta sobre un cielo que siempre es de noche. Los dos llevan ahora el estilo de Noche, sin tocar los programas de KDE. Evidencia: Imagen 51326608667, en verde, con 113 de 113 comprobaciones; el interior de los dos campos tiene un brillo de 102 y 103, de 255, y el límite es 150.
- **Sin mirar todavía en pantalla:** las listas desplegables, y las ventanas con barras de cristal al 150 %.
- **Siguiente paso:** D4, el prototipo de la experiencia de Uriel, con nivel **high**.

## D4 · Uriel, de cerca — 23-12-2026

La entrega [#2](https://github.com/isaactrivi14/super-mac/issues/2): cómo se ve y se comporta Uriel cuando contesta, mira, señala, actúa y pide permiso. Es un diseño que se prueba en el navegador, no el programa. La hizo Claude Code en `asistente-ia`, y Antigravity la audita a su vuelta. Todo está explicado en [la guía del prototipo](../../design/uriel/README.md).

- **Qué hay:** once momentos, en Día, en Noche y en Sólido, con movimiento o sin él. Se recorren desde la barra, como lo haría una persona, o saltando de uno a otro.
- **La idea:** de arriba habla el sistema; de abajo, Uriel. Lo que dibuja Custodio baja siempre del centro de arriba, con una línea de oro. Lo de Uriel sale de su barra, con el aura azul. En las maquetas anteriores, el indicador iba a la derecha de Cénit.
- **Lo que respeta de [ADR-005](../adr/ADR-005-custodio.md):** el Stop está siempre a mano; tu ratón o tu teclado paran a Uriel al instante; Esc dos veces lo termina, y las preguntas solo aceptan tu ratón y tu teclado. El aviso de cinco segundos también lo dibuja Custodio: si fuera una ventana normal, Uriel podría pulsar sus botones.
- **Cómo probarlo:** abre `design/uriel/index.html`. Los tests están en `tools/test_aurea_uriel.py`.
- **Evidencia:** 16 tests en verde. En un navegador, seis recorridos como los haría una persona, con ratón, con teclado y en un móvil con la pantalla táctil, sin errores.
- **Sin comprobar:** cuánto le cuesta a una tarjeta gráfica modesta el halo y el fondo de las preguntas, y si KWin permite dejar una pieza fuera de las capturas de pantalla. Son de A3.
- **Decisiones para el responsable:**
  1. **Tu constelación**, un dibujo que solo Custodio conoce y que enseña en sus preguntas, para que una página web no pueda imitarlas. Recomiendo que sí.
  2. **La luz, arriba y en el centro**, en lugar de a la derecha de Cénit. Recomiendo el centro: se ve sin buscarla.
- **Siguiente paso:** lo que queda de D3 (cursores Pluma, sonidos y dos Cielos) y D5, con nivel **high**.

## D3 · Los sonidos — 23-12-2026

Los cuatro sonidos de E9, dibujados con sumas de ondas en Python, sin muestras de nadie: una celesta, un arpa, un coro con la boca casi cerrada y aire. Los hace [`tools/aurea_sounds.py`](../../tools/aurea_sounds.py). **Todavía no están en la imagen: esperan a que los escuches.**

| Sonido | Cuándo | Cómo es | Dura | Pico |
|---|---|---|---:|---:|
| «Acorde de Luz» | Al entrar en el escritorio | Un coro grave se abre y cinco campanas suben por encima, como la luz de la pantalla de arranque | 1,91 s | −7 dB |
| Aviso | Llega una notificación | Dos campanas que suben una cuarta: piden que mires y no insisten | 0,92 s | −12 dB |
| Error | Algo ha fallado | Dos cuerdas apagadas que bajan medio tono: graves y cortas | 0,66 s | −10 dB |
| Papelera | Se vacía | Un soplo que cae y tres cuerdas que se sueltan | 0,81 s | −14 dB |

- **Una regla para los cuatro:** suben cuando algo llega, bajan cuando algo se va y se quedan graves cuando algo falla. Todos salen de las mismas notas, así que suenan a la misma casa.
- **El resto de los sonidos** los hereda de los de KDE, hasta que apruebes estos y haya más.
- **Cómo escucharlos:** `python3 tools/aurea_sounds.py CARPETA` deja un tema de sonidos de freedesktop en `CARPETA/lucius`.
- **Evidencia:** 5 tests (duración, volumen, sin chasquidos al empezar ni al acabar, los dos lados igual de fuertes, y que la misma partitura dé siempre el mismo archivo), con Python 3.9 y 3.13.
- **Limitación:** no los he oído. Los he comprobado con medidas y con su espectro, y si suenan bonitos lo decides tú.
- **Siguiente paso:** con tu visto bueno, meterlos en la imagen y comprobar en la VM que Plasma los usa.

## D3 · Los cursores Pluma — 23-12-2026

Los cursores de E9: blancos, con un contorno suave y un leve halo. Los dibuja [`tools/aurea_cursors.py`](../../tools/aurea_cursors.py), sin partir de los de nadie. **Todavía no están en la imagen: esperan tu visto bueno.**

![Los cursores, de día y de noche](../../design/aurea/kit/capturas/cursores.webp)

- **La idea:** la flecha es una pluma de dos caras, con la luz arriba a la izquierda como todo en Áurea. Lo que espera es el Eclipse, con su luz dando la vuelta al mundo en 1,2 segundos.
- **Qué hay:** 25 cursores que responden a 108 nombres: todos los de la web (CSS) y los antiguos de X11. Los poco usados, como el cuentagotas, los hereda de los de KDE.
- **Dos formatos desde una sola descripción:** SVG, que es lo que dibuja KWin a cualquier tamaño, y Xcursor, para las aplicaciones de X11.
- **Evidencia:**
  - 8 tests: los nombres, que apunten con la punta, que se vean sobre claro y sobre oscuro, que la vuelta de la luz no dé saltos y que los archivos estén bien hechos. Con Python 3.9 y 3.13.
  - Los dos formatos coinciden: comparados a tres tamaños, la diferencia media más alta es de 1,9 sobre 255.
  - KWin los dibuja en la sesión de prueba del contenedor, que lleva Plasma 6.7.5: la flecha, la barra de texto sobre un documento y las flechas de los bordes de una ventana.
- **Sin comprobar:** cómo se ven en la imagen, que lleva Plasma 6.8.4, en una pantalla de verdad y en las aplicaciones de X11.
- **Siguiente paso:** con tu visto bueno, meter los cursores y los sonidos en la imagen, en una sola construcción.

## D3 · Los dos Cielos que faltaban — 23-12-2026

- **Qué son:** el mediodía y el ocaso. La misma aureola de cristal del alba y de la noche, con la luz de su hora: al mediodía, celeste y alta; en el ocaso, del naranja al violeta, con el sol bajo a la derecha. Los halos pequeños cambian de sitio en cada uno, así que los cuatro son familia y ninguno repite el dibujo de otro.
- **Archivos:** `design/aurea/v1/cielos/cielo-dia.webp` (300 KB) y `cielo-ocaso.webp` (321 KB). Los dibuja `tools/aurea3d.py`, que ahora tiene los cuatro momentos en una sola tabla.
- **Dónde se ven:** en un segundo fondo, «Mediodía y Ocaso» (`theme/plasma/wallpapers/LuciusTarde/`), que enseña el mediodía con el tema de Día y el ocaso con el de Noche. Se elige en la lista de fondos. El de una cuenta nueva sigue siendo «Alba y Noche».
- **Órdenes ejecutadas**, en el contenedor de desarrollo: `python tools/aurea3d.py cielo-dia SALIDA.png --width 3840 --height 2160 --samples 192` (430 s) y lo mismo con `cielo-ocaso` (399 s). El render sale en PNG de 16 bits; antes de pasarlo a 8 se le suma un grano de un nivel, porque sin él los degradados hacen escalones.
- **Resultados:** mirados enteros y a tamaño real en cuatro trozos: sin ruido, sin bordes rotos y sin que un halo pequeño toque al grande. Los tests comprueban que los dos fondos se instalan con sus cuatro imágenes y que ninguna se repite.
- **Limitaciones:** la lista de fondos con los dos paquetes no se ha mirado todavía en la VM; la próxima construcción de la imagen los lleva. Un fondo que cambie solo con la hora es la opción Aurora de la Fase 2.
- **Siguiente paso:** D5, el escritorio de la Fase 2, con nivel **high**.

## D5 · Cielo, de cerca — 23-12-2026

El escritorio de la Fase 2 en un prototipo que se usa de verdad, en el navegador: Cénit, Nimbo, Lux, Mosaicos, el Centro de control, los avisos, Éter y la Bienvenida. **Es un diseño, no el sistema.** Lo hizo Claude Code en `asistente-ia`, y Antigravity lo audita a su vuelta. Todo está explicado en [la guía del prototipo](../../design/escritorio/README.md).

![Los diez momentos, de noche](../../design/escritorio/capturas/momentos-noche.webp)

- **Qué hay:** diez momentos, en Día, Noche y Aurora (el cielo cambia con la hora); en Cristal, Velo y Sólido; con movimiento, a cámara lenta o reducido; y con los botones y los atajos de quien viene de un Mac, de Windows o de ninguno.
- **Lo que pedía el plan:**
  - Los colores, los materiales y los muelles son los de los tokens. Un test compara los números.
  - «Reducir movimiento» y «Sólido» están dibujados y [especificados](../../design/escritorio/README.md#lo-que-se-quita-y-cuándo).
  - Ningún atajo significa dos cosas, ni en el sistema ni dentro de cada aplicación. Otro test lo vigila en los dos perfiles.
  - Cada ajuste vive en un solo sitio: el Centro de control, Lux y la Bienvenida cambian el mismo.
- **Se puede construir:** mirado pieza a pieza en el código de KWin y Plasma 6.8.4 ([tabla](../../design/escritorio/README.md#cómo-se-construye-en-lucius)). Lo que más cambia el plan de la Fase 2:
  - El dock de Plasma no hace crecer los iconos, así que Nimbo necesita uno propio sobre su lista de ventanas.
  - Las mitades rápidas de KWin no dejan separación entre ventanas; sus zonas, sí, y se pueden usar desde un guion.
  - KWin trae un muelle con los mismos números que nuestros tokens, pero solo para efectos en C++.
  - KDE ya usa seis de los atajos: hay que cambiarlos.
- **Órdenes ejecutadas**, en el contenedor de desarrollo: `python3 tools/aurea_escritorio.py --check`, `python3 -m unittest discover -s tools` (154 tests) y las demás comprobaciones de AGENTS.md, todas en verde.
- **Evidencia:** 25 tests nuevos, con Python 3.9 y 3.13. En un navegador automático, 132 comprobaciones de uso sin ninguna mal: con el ratón, con el teclado y a tamaño de móvil. En un solo archivo no pide nada a internet.
- **Sin comprobar:** cómo va en un teléfono o un ordenador de verdad, y nada de esto está en Plasma todavía.
- **Decisiones para el responsable**, sin prisa, porque son de la Fase 2:
  1. **Quién convierte `Super + C` en copiar** con el perfil de Mac. Recomiendo una pieza pequeña dentro de KWin, con excepciones para terminales y juegos.
  2. **`Super + U` es de Uriel en los dos perfiles.** Recomiendo dejarlo así, aunque algunos programas subrayen con esa tecla en un Mac.
- **Siguiente paso:** D6, comparar las maquetas con las capturas de la VM y corregir el tema, con nivel **medium**. Empieza con las capturas de la ejecución 51326608667; los arreglos se comprueban en una sola construcción de la imagen, que lleva también los cursores y los sonidos si ya te gustan.

## Cómo retomar

En Antigravity, en la rama `gemini/diseno`: «Lee AGENTS.md y GEMINI.md, revisa GitHub y continúa donde lo dejamos».
