# El tema Áurea en KDE

> Cómo llega el diseño al escritorio real: qué archivos hay, quién los genera y cómo se prueban. Última revisión: 23-12-2026.

Los [tokens de Áurea](../../design/aurea/README.md) son la única fuente de verdad. Cinco generadores los convierten en los archivos que leen KDE y el arranque, y nada de lo generado se edita a mano.

| Qué se ve | Archivos | Generador |
|---|---|---|
| Colores, paneles, menús y avisos de Plasma, el tema global, la pantalla de carga y los botones de las aplicaciones | [`theme/plasma/`](../../theme/plasma/README.md) | [`tools/aurea_build.py`](../../tools/aurea_build.py) |
| Iconos | [`theme/icons/`](../../theme/icons/README.md) | [`tools/aurea_icons.py`](../../tools/aurea_icons.py) y [`tools/aurea_glyphs.py`](../../tools/aurea_glyphs.py) |
| Barra de título y las tres luces | [`theme/aurorae/`](../../theme/aurorae/README.md) | [`tools/aurea_aurorae.py`](../../tools/aurea_aurorae.py) |
| Símbolo de LUCIUS | [`design/marca/`](../../design/marca/README.md) | [`tools/lucius_logo.py`](../../tools/lucius_logo.py) |
| Pantalla de arranque y de apagado | No se suben: se dibujan al construir la imagen | [`tools/aurea_boot.py`](../../tools/aurea_boot.py) |
| La página «Día o Noche» del primer arranque y su cielo | [`theme/setup/`](../../theme/setup/) | Escrita a mano |
| Las miniaturas del tema | [`theme/previews/`](../../theme/previews/) | Capturas de la máquina virtual de la CI |
| Barra de herramientas del gestor de archivos | [`theme/apps/`](../../theme/apps/README.md) | Escrita a mano a partir de la de Dolphin |
| Nombre de la aplicación y reloj en Cénit, y línea de la papelera en Nimbo | [`theme/plasmoids/`](../../theme/plasmoids/README.md) | Escritos a mano, con los colores del tema |
| Fondos «Alba y Noche», el de una cuenta nueva, y «Mediodía y Ocaso», que se elige en la lista de fondos | [`design/aurea/v1/cielos/`](../../design/aurea/v1/README.md): cada fondo tiene dos imágenes, y Plasma enseña la del tema | [`tools/aurea3d.py`](../../tools/aurea3d.py) |

```sh
python3 tools/aurea_build.py && python3 tools/aurea_aurorae.py   # si cambian los tokens
python3 tools/aurea_icons.py --tiles                             # si cambian los renders (necesita Pillow)
python3 -m unittest discover -s tools                            # falla si algo subido está desfasado
```

## Colores

| Grupo de KDE | Token | Dónde se ve |
|---|---|---|
| `Window` | `background.base` | Fondo de las ventanas y las barras laterales |
| `View` | `background.raised`; la fila alterna, con `control.well` | Listas, documentos y campos de texto |
| `Header` | `background.raised` con la mitad de `background.base` | Barras de herramientas |
| `Button` | `control.surface-top` y `control.surface-bottom`, mezclados | Botones |
| `Selection` | `accent.fill` con `text.on-accent` | Fila elegida y texto marcado |
| `Tooltip` y `Complementary` | `background.raised` y los de Noche | Ayudas, y lo que va sobre el fondo de pantalla |

El texto secundario de una fila elegida va al 90 % de opacidad: al 82 % se quedaba en 4,05:1 de noche, y lo detectó un test.

## Botones y controles

Los dibuja **Union**, el motor de estilos nuevo de KDE, con una hoja de estilos: [`theme/plasma/union/aurea/`](../../theme/plasma/union/aurea/). Es la misma para las aplicaciones de Qt Quick, Kirigami y QtWidgets, y por qué se eligió está en [ADR-007](../adr/ADR-007-estilo-de-aplicaciones.md). Sigue las medidas del [kit de interfaz](../../design/aurea/kit/index.html): botones de 28 px con esquinas de 8, interruptores de 38 × 22 y filas de 30 px, o de 28 en las barras laterales.

Union no tiene degradados ni sombras interiores, y una regla no distingue el primer botón de un grupo del último. Por eso, en las barras de herramientas cada botón es su propia cápsula, cuando en las maquetas van agrupados.

## Paneles

- **Cénit** es un panel de Plasma de 30 px: el logotipo, el nombre de la aplicación en uso, su menú global, la bandeja y el reloj. **Nimbo** es otro de 76 px, flotante y centrado, con los iconos cada 66 px y una línea antes de la papelera. Los crea el tema global en la primera sesión.
- Son de cristal siempre, también con una ventana maximizada debajo. Los de KDE se vuelven opacos en cuanto una ventana los toca.
- Los márgenes van por cada borde de la pantalla. Sin ellos, Plasma toma el tamaño de la esquina y dibuja la papelera a 22 px.

## El cristal

| Qué | Material | Quién lo desenfoca |
|---|---|---|
| Cénit y Nimbo | Cristal fino | KWin |
| Lanzador, calendario, bandeja, avisos, volumen, cambio de ventana y ayudas de Plasma | Cristal | KWin |
| Widgets del escritorio | Cristal | El propio Plasma |
| Barras de título | Cristal | KWin, dentro de las piezas `mask-` de la decoración |
| La terminal | Cristal oscuro, de día y de noche | KWin, porque se lo pide Konsole |
| La barra de Uriel | Su propio cristal oscuro ([detalle](../../shell/uriel/README.md)) | KWin |
| Menús, listas desplegables y ayudas de las aplicaciones, y el menú del escritorio | Cristal ([detalle](../../shell/cristal/README.md)) | KWin, porque se lo pide nuestro estilo |
| Barras del gestor de archivos y del editor de texto | El mismo cristal que la barra de título | KWin, porque se lo pide nuestro estilo |

- **Las piezas.** Cada SVG lleva tinte, borde, brillo, reflejo y sombra. Plasma usa las de `translucent/` cuando KWin desenfoca lo que hay detrás; si no, las normales, casi opacas.
- **El desenfoque** es uno para todo el escritorio: `[Effect-blur]`, en [`/etc/xdg/kwinrc`](../../image/system_files/etc/xdg/kwinrc). Lo hace la tarjeta gráfica. KWin lo apaga si no hay, y en algunas muy antiguas.
- **El texto secundario** tiene su propia tinta sobre cristal, que llega a 4,5:1 aunque detrás haya negro (Día) o blanco (Noche).
- **Los colores de la terminal** salen de los tokens de Noche, aclarados solo lo justo para llegar a 4,5:1 aunque detrás haya un documento blanco. Es oscura siempre, porque así esperan el fondo los programas que se usan en ella. El perfil y los colores están en [`theme/plasma/konsole/`](../../theme/plasma/konsole/), y [`/etc/xdg/konsolerc`](../../image/system_files/etc/xdg/konsolerc) los elige.
- **Lo que sigue opaco:** los archivos, los documentos y las páginas de ajustes, para leer bien. Con los perfiles Esencial y Luz pura, todo.

## Iconos

Un solo tema, `aurea`, para Día y Noche: KDE tiñe los de línea con los colores del momento.

| Familia | Cómo es | Ejemplos |
|---|---|---|
| Aplicaciones y tipos de archivo | Los renders 3D, de 16 a 256 px | Arca, Terminal, vídeo, comprimido |
| Lugares y discos | De línea y en el color de acento hasta 31 px; en 3D desde 32 | Documentos, Papelera, disco externo |
| Acciones, estados y bandeja | De línea, en el color del texto | Buscar, copiar, Wi-Fi, volumen |
| Módulos de los Ajustes | Baldosa de color con el símbolo en blanco | Pantalla, Bluetooth, Energía |

Son 1060 dibujos y 2328 nombres más que apuntan a ellos. Lo que falte sale de Breeze.

## Del repositorio a la primera sesión

Cinco pasos lo instalan todo al construir la imagen. Si falta algo sin lo que el diseño no funciona, la construcción se para y dice qué es.

| Paso | Qué hace |
|---|---|
| [`50-aurea.sh`](../../image/build/50-aurea.sh) | Pone las tipografías, copia el tema y junta los iconos |
| [`55-system-files.sh`](../../image/build/55-system-files.sh) | Copia [`image/system_files/`](../../image/system_files/): los valores de fábrica, el cielo del inicio de sesión y del bloqueo, y lo que esconde los discos del sistema |
| [`56-first-boot.sh`](../../image/build/56-first-boot.sh) | Cambia el fondo, el saludo y una página del asistente del primer arranque |
| [`57-lock-screen.sh`](../../image/build/57-lock-screen.sh) | Da al bloqueo el tema de Noche, aunque el escritorio esté de Día |
| [`65-cristal.sh`](../../image/build/65-cristal.sh) | Pone nuestro estilo delante del de KDE y comprueba que los dos funcionan |
| [`70-boot-screen.sh`](../../image/build/70-boot-screen.sh) | Dibuja la pantalla de arranque y la mete en el initramfs |

| Momento | Qué se ve | De dónde sale |
|---|---|---|
| Al encender y al apagar | La luz sale de detrás del mundo mientras el sistema arranca, y se esconde al apagar | Plymouth, con el tema `lucius` ([detalle](#la-pantalla-de-arranque)) |
| Primer arranque | El asistente de KDE que crea la cuenta: en español, con nuestra noche detrás, el saludo de LUCIUS y dos tarjetas para elegir Día o Noche | `/etc/locale.conf`, con [`25-language.sh`](../../image/build/25-language.sh), y `56-first-boot.sh`. El idioma se cambia en su primera página |
| Inicio de sesión y bloqueo | El cielo de Noche, a cualquier hora, con el campo de la contraseña y su botón de cristal | El cielo, en `/usr/lib/plasmalogin/plasmalogin.conf.d/10-lucius.conf` y `/etc/xdg/kscreenlockerrc`; el tema de Noche, en `/usr/share/lucius/noche/plasmarc`, que solo leen esas dos pantallas |
| Al entrar | El símbolo de LUCIUS y una línea que avanza | `contents/splash/` del tema global |
| La primera sesión | Los paneles, los colores, el fondo y la decoración | `/etc/xdg/kdeglobals` elige el tema global, y Plasma aplica lo que dice su `contents/defaults` |
| De Día a Noche | **Preferencias del sistema → Ajustes rápidos**. «Automático» cambia con el sol, y viene apagado | KDE |
| En «Acerca de este sistema» | LUCIUS 45, el icono y «basado en Fedora Linux 45 y KDE Plasma» | `/usr/lib/os-release` y `/etc/xdg/kcm-about-distrorc`, con [`22-os-release.sh`](../../image/build/22-os-release.sh) |

Los valores de fábrica están en [`image/system_files/etc/xdg/`](../../image/system_files/etc/xdg/), y lo que cada persona cambie manda sobre ellos. El centro de bienvenida de KDE ya no se abre solo encima del primer escritorio, pero sigue en el lanzador. El gestor de archivos no enseña el disco del sistema ni sus particiones de arranque; los discos que conectes sí salen.

### La pantalla de arranque

- La dibuja Plymouth con el complemento que usa Fedora: 24 imágenes de 360 px que se funden una con otra según avanza el arranque. Son la misma geometría que el logotipo, con el fondo de Áurea Noche y sin dientes ni bandas de color.
- Plymouth arranca antes de que haya disco, así que el tema va también dentro del initramfs. No se vuelve a crear el de Fedora, que está probado: el tema se añade al final, donde el núcleo también lo encuentra ([`tools/initramfs_add.py`](../../tools/initramfs_add.py)).
- Tiene además la pantalla de la contraseña de un disco cifrado y las de actualización, con la tipografía Inter.
- El asistente del primer arranque trae un interruptor «Tema oscuro» que aplicaba el tema de Fedora, y la cuenta nueva se quedaba con él. Por eso su página es nuestra.

### Si tocas el tema

KDE tiene rarezas que cuestan horas. Estas ya están resueltas, y las comprueba un test o la máquina virtual:

| Qué | Por qué |
|---|---|
| Los botones de la ventana van en `contents/layouts/defaults`, no en `contents/defaults` | Plasma solo los lee de ahí |
| `BorderSizeAuto` y `unionStyle` van en `/etc/xdg` | El tema global no sabe ponerlos |
| En la hoja de Union, los márgenes llevan siempre cuatro valores | Con dos, lee primero el horizontal, al revés que CSS |
| Los colores de una ventana sin foco son un 1 % más oscuros | Si son idénticos, Qt no vuelve a pintar los controles al cambiar de ventana y quedan restos |
| El panel de lugares de Dolphin tiene su propia regla, sin nada delante | KDE pinta esas filas sin decir a qué ventana pertenecen |
| La configuración del inicio de sesión va en `/usr/lib/plasmalogin/plasmalogin.conf.d/`, no en `/etc/plasmalogin.conf.d/` | Los valores de Fedora se leen después de los de `/etc/plasmalogin.conf.d/`, y ganan |
| Los paquetes de Fedora se piden con su arquitectura: `rsms-inter-fonts.noarch` | Un nombre suelto también vale por un programa: «union» instaló EMBOSS, 481 MB de programas de biología |
| La máscara de Nimbo no tiene piezas de esquina: sus dos extremos son piezas enteras | KSvg, hasta la versión 6.33, no encuentra las esquinas de una máscara si los archivos tienen la fecha 0, como los deja OSTree. Con el primer tema de cada sesión, el dock salía sin desenfocar en las esquinas. KDE ya lo ha arreglado para la 6.34 |
| En la barra de Dolphin, la primera palabra «version» tiene que ser el atributo | KDE toma la primera que encuentra, aunque esté en un comentario, y descarta el archivo |

## Cómo se prueba

1. **Los tests de `tools/` y de `tests/image/`**, en segundos: lo subido coincide con los tokens, los colores tienen contraste y la imagen instala todo lo que el tema nombra.
2. **La máquina virtual de la CI**, que es la prueba que vale: arranca la imagen, entra con una cuenta nueva y recorre el escritorio con el teclado ([`tests/vm/desktop-tour.sh`](../../tests/vm/desktop-tour.sh)). Comprueba lo que usan KWin y Plasma de verdad y deja una captura de cada paso en el artefacto `prueba-de-arranque-lucius` y en el registro. No tiene tarjeta gráfica, y KWin apagaría el desenfoque: solo en esa máquina se enciende a la fuerza, para ver el cristal como en un PC.
3. **Un banco local**, para iterar rápido: el mismo recorrido con los mismos archivos, dentro de una pantalla virtual con Plasma 6.7.5 y Union 6.8.4.

## Limitaciones

- En una pantalla 4K, Plymouth amplía sus imágenes al doble: la luz del arranque se ve algo más suave que el resto.
- La copia del initramfs con el tema ocupa unos 240 MB en cada actualización de LUCIUS, hasta que la imagen se reparta en capas más finas.
- En inglés de Estados Unidos, el asistente del primer arranque saluda con el texto de KDE: es el idioma en el que está escrito y no tiene traducción que cambiar.
- KDE avisa de que Union está en desarrollo. Si algo falla, basta con poner `widgetStyle=Breeze` en `/etc/xdg/kdeglobals`: los colores y los iconos se mantienen.
- Las esquinas de abajo de las ventanas son rectas: Aurorae no puede recortarlas. Hace falta una decoración propia en C++.
- La barra lateral de las maquetas llega hasta arriba, con las tres luces dentro. La de Dolphin es de cristal, pero empieza debajo de las barras. Hace falta un gestor de archivos propio, previsto para una fase posterior.
