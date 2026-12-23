# Cielo, de cerca

El prototipo del escritorio propio de la Fase 2: la barra de arriba (Cénit), el dock (Nimbo), la búsqueda (Lux), las ventanas en su sitio (Mosaicos), el Centro de control, los avisos, el movimiento (Éter) y la Bienvenida. Es la fase D5 del [plan de diseño](../../docs/diseno/PLAN.md) y el plano para construirlo.

**Es un diseño, no el sistema.** Se abre en un navegador, sin internet, y todo lo que sale en su pantalla es inventado: las ventanas, los archivos, los avisos y las canciones. En LUCIUS, hoy, la barra de arriba, el dock y los avisos son los de Plasma con el tema Áurea ([así se ven](../../docs/capturas/escritorio-dia.webp)).

![Los diez momentos, de día](capturas/momentos-dia.webp)

## Cómo se prueba

Abre [`index.html`](index.html) y usa el escritorio: arrastra las ventanas, llévalas a un borde, pasa por el dock, abre los menús, busca algo. Debajo hay diez momentos para ir directo a cada pieza, y más abajo, los gestos de Éter uno por uno.

- **Con el teclado:** `L` abre Lux, `T` cambia de ventana, `O` enseña la vista general, `C` abre el Centro de control, `N` los avisos y `Esc` cierra lo que haya. Son letras de la página: el navegador no deja usar la tecla Windows.
- **Con la dirección:** `index.html#mosaicos,noche,velo` abre un momento concreto. Detrás del nombre se admiten `noche` o `aurora`, `velo` o `solido`, `calma` (movimiento reducido) o `lento` (a cámara lenta), `windows` (los botones a la derecha y sus atajos), una hora (`18.30`, con `aurora`) y `foto` (se queda quieto, para las capturas).
- **En el móvil, o para enviárselo a alguien:** `python3 tools/aurea_escritorio.py --single cielo.html` deja todo en un solo archivo.

## La idea

1. **Todo sale de donde está y vuelve a donde estaba.** Una ventana minimizada baja a su icono; un panel nace del botón que lo abre. Así se sabe dónde ha ido cada cosa.
2. **Nada te hace esperar.** Si cambias de idea a medias, el movimiento sigue desde donde está, con la velocidad que llevaba.
3. **Una sola cosa abierta a la vez.** Abrir un panel cierra el anterior, un clic fuera lo cierra, y `Esc` también.
4. **Tu mano manda.** Quien viene de un Mac y quien viene de Windows encuentran los botones y los atajos donde los buscan.
5. **Cada ajuste vive en un solo sitio.** El Centro de control, Lux y la Bienvenida cambian el mismo ajuste que la aplicación Ajustes, nunca una copia.

## Los momentos

| Momento | Qué enseña | Cómo se llega | Cómo se sale |
|---|---|---|---|
| **El escritorio** (`escritorio`) | Ventanas, widgets, Cénit y Nimbo | Al iniciar sesión | — |
| **Cénit, los menús** (`cenit`) | Los menús de la aplicación activa, siempre arriba | Un clic, o `Alt` | `Esc`, o un clic fuera |
| **Nimbo, el dock** (`nimbo`) | Los iconos que crecen, las ventanas de cada aplicación y la pila de Descargas | El puntero abajo | Al apartar el puntero |
| **Lux, buscar** (`lux`) | Aplicaciones, archivos, ajustes, cuentas, unidades y menús | `Super + Espacio` | `Intro` lo hace, `Tab` se lo pasa a Uriel y `Esc` cierra |
| **Mosaicos** (`mosaicos`) | Seis distribuciones y «Siempre encima» | Parar el puntero en la luz celeste, o arrastrar a un borde | Al elegir, o `Esc` |
| **Cambiar de ventana** (`cambiar`) | Todas las ventanas, con su imagen | `Super + Tab` o `Alt + Tab` | Al soltar la tecla |
| **Vista general** (`general`) | Las ventanas separadas y los escritorios | `Ctrl + ↑` o `Super + Tab` | Al elegir una ventana, o `Esc` |
| **Centro de control** (`control`) | Lo que se cambia a menudo | Un clic en el estado de Cénit | `Esc`, o un clic fuera |
| **Avisos** (`avisos`) | El calendario y lo que ha llegado | Un clic en la fecha | `Esc`, o un clic fuera |
| **Bienvenida** (`bienvenida`) | Los ocho pasos de un equipo nuevo | El primer arranque, o el menú de LUCIUS | «Empezar» |

## Pieza a pieza

Las medidas son para una pantalla de 1600 × 900. Los colores, los radios y las sombras salen de los [tokens](../aurea/README.md).

### Cénit

- Mide 30 px de alto. A la izquierda, el menú de LUCIUS, el nombre de la aplicación en negrita y sus menús. A la derecha, el estado, el halo de Uriel y la fecha.
- Con un menú abierto, pasar por otro lo abre. Con el teclado, las flechas los recorren y `Esc` los cierra.
- **Si una aplicación no comparte sus menús**, se quedan en su ventana y Cénit lo dice («Sus menús están en la ventana»). Lux los busca igual.

### Nimbo

- Los iconos miden 56 px, a 7 px uno de otro. Crecen hasta un 42 % a menos de 150 px del puntero, y los vecinos se apartan para hacer sitio.
- Un halo pequeño bajo el icono dice que la aplicación está abierta. Tras 0,55 s parado encima, enseña sus ventanas.
- **Se aparta cuando una ventana necesita su sitio** y vuelve al llevar el puntero al borde de abajo.
- Descargas se abre en abanico, con los nombres al lado.

### Lux

- Mide 720 px de ancho, al 14 % del borde de arriba. Vacío, enseña todas las aplicaciones; al escribir, siete resultados como mucho, por grupos: aplicaciones, ajustes, menús de lo que tienes abierto y archivos.
- **Los ajustes se cambian desde aquí:** «noche», «brillo 40» o «enfoque».
- **Calcula y convierte** según escribes (`12*8+3`, `15% de 80`, `5 km en millas`), e `Intro` copia el resultado. Lo que se escribe nunca se ejecuta como código.
- La última línea siempre es «Pregúntaselo a Uriel», y `Tab` le pasa lo escrito desde cualquier otra.

### Mosaicos y ventanas

- **Tres caminos al mismo sitio:** parar el puntero 0,38 s en la luz celeste y elegir una de las seis distribuciones; arrastrar la ventana a un borde; o el teclado.
- Los lados dan la mitad, las esquinas un cuarto y el borde de arriba la pantalla entera. **El sitio se ve antes de soltar.**
- Entre ventanas quedan 8 px. Al sacar una de su sitio recupera el tamaño que tenía, bajo el puntero.
- Después de colocar una, LUCIUS ofrece las demás para llenar cada hueco («¿Qué va aquí?»). Un clic fuera lo deja como está.
- Soltar una ventana con impulso la deja llegar un poco más lejos, como un objeto con peso.
- Se cambia de tamaño por cualquier lado o esquina: 5 px por dentro y 6 px por fuera del borde, y 20 px en las esquinas.

### Cambiar de ventana y vista general

- El conmutador ordena las ventanas por uso y enseña su imagen de verdad (210 × 132 px). Se puede elegir también con el ratón.
- La vista general separa las ventanas sin taparse, sin cambiarlas de escritorio ni de tamaño real. Arriba están los escritorios, con sus ventanas dentro.

### Centro de control

- Mide 380 px de ancho. Red, Bluetooth, Enlace y Enfoque; Juego, Grabar, Luz cálida y Duplicar; brillo y volumen; lo que suena; el aspecto, el material y el rendimiento.
- **Juego** enciende también Enfoque. **Ahorro** cambia Cristal por Velo, que gasta menos, y al salir de Ahorro lo devuelve.
- El rendimiento dice cuántas horas de batería quedan con cada opción.

### Avisos y widgets

- Un aviso cae arriba a la derecha y se va solo a los 6,5 s. Se aparta con el dedo o el ratón hacia la derecha; hacia la izquierda ofrece resistencia.
- El cajón mide 372 px. Junta los avisos de cada aplicación («2 más de Uriel») y un clic los despliega.
- **Con Enfoque** no aparece nada: el aviso se guarda y la fecha lleva un punto.
- Los widgets se arrastran a cualquier sitio y se alinean solos cada 18 px.

### Bienvenida

Ocho pasos: idioma, red, cuenta, de dónde vienes, qué vas a crear, Uriel, privacidad y aspecto. **Todos menos la cuenta tienen una respuesta puesta**: basta con escribir un nombre y una contraseña y pulsar «Seguir».

- La red se puede dejar para luego, y la cuenta vive en el equipo: no hay que registrarse en ningún sitio.
- «De un Mac», «De Windows» o «De ninguno» cambia los botones de las ventanas y los atajos en el momento, para verlo antes de aceptar.
- **Uriel empieza en tu equipo**, sin internet y sin coste. **La privacidad empieza apagada**, y cada interruptor dice para qué sirve. Un test vigila las dos cosas.

## Éter, el movimiento

| Gesto | Cuándo | Qué hace | Cómo se mueve | Con movimiento reducido |
|---|---|---|---|---|
| **Ascensión** | Se abre una ventana | Sube 8 px, crece desde el 96 % y la luz recorre su borde | Muelle suave; llega en 262 ms | Un fundido, en su sitio |
| **Rayo** | Se minimiza | Se estrecha hasta ser un haz que baja a su icono y lo enciende | 320 ms, acelerando; se le puede dar la vuelta a medias | Se funde y su icono se enciende |
| **Pluma** | Llega un aviso | Cae 16 px y se balancea 1,5° | Muelle con rebote; llega en 362 ms | Un fundido, en su sitio |
| **Halo** | Algo tiene el foco | Un aro de luz de 12 px rodea el control | 120 ms | Igual: no se mueve nada |
| **Respiración** | Uriel escucha | El halo crece hasta el 104 % y vuelve | Un ciclo cada 2,4 s | Solo cambia la luz |

Lo demás se mueve con tres muelles, que son los de los [tokens](../aurea/tokens/):

| Muelle | Rigidez | Amortiguación | Factor | Para qué |
|---|---|---|---|---|
| Suave | 322,27 | 32,31 | 0,9 | Ventanas y paneles que entran |
| Ágil | 631,65 | 43,23 | 0,86 | Lo que sigue al puntero y lo que se va |
| Con rebote | 273,4 | 23,15 | 0,7 | Los avisos y el salto de un icono |

- **«Llega»** quiere decir que está a menos del 2 % de su sitio.
- Un muelle empieza donde está la pieza y con la velocidad que lleva. Por eso se puede interrumpir sin saltos.
- En un equipo lento se ven menos imágenes, no un movimiento más lento: el tiempo es el mismo.

## Materiales y cristal que se adapta

| Material | Cuánto se ve detrás | Cuándo |
|---|---|---|
| **Cristal** | Mucho, desenfocado | De serie |
| **Velo** | Un poco | Con Ahorro, o por gusto |
| **Sólido** | Nada, y sin desenfoque | Por gusto, sin tarjeta gráfica o si el sistema pide menos transparencia |

**El cristal que se adapta** es la propuesta nueva: el tinte sube solo hasta que el texto se lee con un contraste de 4,5 a 1 sobre la peor parte de lo que tiene detrás. Al final de la página se puede arrastrar un trozo de cristal por el cielo y ver las dos cifras. Hoy el tinte es fijo y está calculado para el peor fondo posible, así que se lee siempre, pero es algo más opaco de lo necesario.

**Aurora** mezcla los cuatro Cielos según la hora y pasa de Día a Noche al ponerse el sol.

## Lo que se quita, y cuándo

| Situación | Qué cambia |
|---|---|
| Movimiento reducido, en la página o en el sistema | Nada viaja: las piezas aparecen en su sitio con un fundido. Los iconos de Nimbo no crecen y nada respira |
| Menos transparencia, en el sistema | Empieza en Sólido |
| Más contraste, en el sistema | Los cristales ganan un borde visible |
| Pantalla pequeña | Lux, el conmutador, los paneles y la Bienvenida se ajustan al ancho visible |

## Atajos

| Qué | Si vienes de un Mac | Si vienes de Windows, o de ninguno |
|---|---|---|
| Lux | `Super + Espacio` | `Super + Espacio` |
| Uriel | `Super + U` | `Super + U` |
| Cambiar de ventana | `Super + Tab` | `Alt + Tab` |
| Vista general | `Ctrl + ↑` | `Super + Tab` |
| Mosaicos | `Ctrl + Super + ←` | `Super + ←` |
| Centro de control | `Ctrl + Super + A` | `Super + A` |
| Avisos | `Ctrl + Super + N` | `Super + N` |
| Ajustes | `Super + ,` | `Super + I` |
| Minimizar | `Super + M` | `Super + ↓` |
| Cerrar la ventana | `Super + W` | `Ctrl + W` |
| Salir de la aplicación | `Super + Q` | `Alt + F4` |
| Copiar | `Super + C` | `Ctrl + C` |
| Bloquear la pantalla | `Ctrl + Super + Q` | `Super + L` |
| Forzar la salida | `Alt + Super + Esc` | `Ctrl + Alt + Esc` |

- **Ningún atajo significa dos cosas.** Un test compara los del sistema con los de cada aplicación, en los dos perfiles.
- «De ninguno» pone los botones a la izquierda y los atajos con `Ctrl`.
- **KDE ya usa algunos de estos sitios**, y al construirlo hay que cambiarlos: `Super + W` (vista general), `Super + Tab` (cambiar de ventana), `Ctrl + Super + flechas` (cambiar de escritorio), `Ctrl + Super + A` (la ventana que pide atención), `Super + V` (portapapeles) y `Super + L` (bloquear).

## Accesibilidad

- Todo se maneja con el teclado y el foco se ve. Al cerrar un panel, el foco vuelve a donde estaba.
- Lo que está oculto no se alcanza con `Tab`: las ventanas minimizadas, las de otro escritorio y el escritorio de detrás de la Bienvenida.
- Un aviso se anuncia sin quitar el foco. Los paneles tienen nombre para el lector de pantalla.
- Los interruptores y los iconos del dock también le dicen su estado: encendido, abierta.

## Cómo se construye en LUCIUS

Mirado en el código de KWin y Plasma 6.8.4, que es la versión de la imagen. **Nada de esta tabla está construido todavía.**

| Pieza | Lo que ya existe | Lo que hay que hacer |
|---|---|---|
| Cénit | El menú global de Plasma, que hasta tiene una búsqueda dentro de los menús, y los applets propios del nombre y del reloj | El menú de LUCIUS, el estado en una sola pieza y el aviso de «sus menús están en la ventana» |
| Nimbo | La lista de ventanas de Plasma (`libtaskmanager`), con sus imágenes en directo, y paneles que se apartan (`DodgeWindows`) | Un dock propio: el de Plasma no hace crecer los iconos. También el abanico |
| Lux | KRunner y sus buscadores: aplicaciones, archivos, cuentas y brillo | La interfaz, los menús de lo que está abierto y el paso a Uriel |
| Mosaicos | Las zonas de KWin admiten separación y se pueden dar a una ventana desde un guion (`Tile.padding`, `Window.tile`). Las mitades rápidas de KWin no dejan separación | El panel de la luz celeste, las seis distribuciones y «¿Qué va aquí?» |
| Cambiar de ventana | KWin admite conmutadores propios en QML | El diseño |
| Vista general | El efecto `overview` de KWin, con sus escritorios | El estilo y el atajo |
| Centro de control | Los módulos de Plasma para red, sonido, brillo, música y luz nocturna | Un applet que los junte |
| Avisos | El servicio de Plasma, que agrupa y sabe callarse hasta una hora | El diseño, el cajón y la caída |
| Éter | KWin trae un muelle con rigidez y factor de amortiguación, los mismos números que nuestros tokens (`SpringMotion`) | Ascensión y Rayo, como efectos en C++: los guiones de KWin solo admiten curvas con duración |
| Aurora | KDE cambia de tema claro a oscuro con la hora | Un fondo que mezcle los cuatro Cielos |
| Bienvenida | El asistente de Plasma, con páginas que se pueden añadir. La de «Día / Noche» ya es nuestra | Las páginas de dónde vienes, Estudios, Uriel y privacidad, y una aplicación para volver a verla |

### Por comprobar al construirlo

- **La luz celeste:** los botones los dibuja la decoración de la ventana. Hay que ver cómo sabe el selector que el puntero se ha parado encima.
- **Los iconos que crecen** salen del cristal del dock. Hay que medir qué cuesta en un equipo modesto; si no va fluido, se quedan quietos.
- **Los menús que una aplicación no comparte:** leerlos por accesibilidad, como hace Uriel, puede no funcionar con los que se crean al abrirse.
- **`Alt` a secas** para abrir los menús choca con los programas que usan esa tecla para otra cosa.
- **Los módulos privados de Plasma** que usaría el Centro de control pueden cambiar en cada versión: la prueba de la VM tiene que vigilarlos.

### Por decidir

1. **Quién convierte `Super + C` en copiar**, con el perfil de Mac, en todas las aplicaciones. Mi recomendación es una pieza pequeña dentro de KWin que traduzca las teclas para la aplicación activa, con sus excepciones para terminales y juegos. Configurar cada aplicación por separado dejaría fuera a los navegadores y a muchas otras.
2. **`Super + U` es de Uriel en los dos perfiles.** Con el de Mac, los programas que subrayan con esa tecla necesitan otra. Mi recomendación es dejarlo así.

## Qué está comprobado

- **Con un navegador automático** (Chromium), 132 comprobaciones de uso, sin ninguna mal: arrastrar, cambiar de tamaño, colocar, menús con el teclado, Lux, conmutador, avisos, Bienvenida, movimiento reducido y pantalla de móvil.
- **En un solo archivo**, abierto a tamaño de móvil, de tableta y de portátil: no pide nada a internet y no se sale de la pantalla.
- **Los tests del repositorio** vigilan que la página esté al día, que cada momento y cada gesto estén en esta guía, los atajos, los números del movimiento y la luz de los Cielos.

El banco del navegador automático no está en el repositorio, porque usa Playwright y el proyecto no lo tiene como dependencia. Falta verlo en teléfonos y ordenadores de verdad, y falta construirlo en Plasma.

## Archivos

| Archivo | Qué es |
|---|---|
| [`tools/aurea_escritorio.py`](../../tools/aurea_escritorio.py) | Genera `index.html` con las piezas del [kit](../aurea/kit/index.html), y tiene los textos, los menús y los atajos |
| `escritorio.css`, `escritorio.js` | El estilo y el comportamiento, escritos a mano y sin bibliotecas |
| `capturas/` | Los diez momentos [de día](capturas/momentos-dia.webp) y [de noche](capturas/momentos-noche.webp), y dos en grande: [Lux](capturas/lux-noche.webp) y [Mosaicos](capturas/mosaicos-dia.webp) |
| [`tools/test_aurea_escritorio.py`](../../tools/test_aurea_escritorio.py) | Los tests |

Después de cambiar un texto: `python3 tools/aurea_escritorio.py` y `python3 -m unittest discover -s tools`.
