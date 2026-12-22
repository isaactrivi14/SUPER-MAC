# Marca LUCIUS: «Eclipse»

> Fase 1 · Alba — entregable E4. Estado: **elegida por el responsable del producto** el 22-12-2026. Falta integrarla en la imagen.

![Lámina de la marca: el icono en 3D, el símbolo con el nombre, los tamaños y su uso en el sistema](capturas/lamina.webp)

El símbolo es un mundo y la primera luz que asoma detrás. *Lucius* viene del latín *lux*, «luz». Son dos formas sin letras, así que el icono se reconoce solo, a 16 px y en cualquier idioma. El nombre va aparte, en una letra limpia y sin adornos.

## Archivos

| Archivo | Qué es | Dónde se usa |
|---|---|---|
| [`icono.webp`](icono.webp) | El icono en 3D, de 1024 px, con el fondo transparente | Instalador, «Acerca de este sistema», tienda, web: de 128 px en adelante |
| [`icono.svg`](icono.svg) | El mismo icono, plano | De 32 a 64 px, y donde haga falta un vector |
| [`icono-16.svg`](icono-16.svg) | El icono con el símbolo más abierto y sin relieve | De 16 a 24 px |
| [`simbolo-dia.svg`](simbolo-dia.svg) y [`simbolo-noche.svg`](simbolo-noche.svg) | El símbolo con su luz dorada, para fondos claros y oscuros | Arranque, inicio de sesión, documentación |
| [`simbolo-tinta.svg`](simbolo-tinta.svg) y [`simbolo-claro.svg`](simbolo-claro.svg) | El símbolo en un solo color | Menú del sistema en Cénit, impresión, grabados. Se puede recolorear entero |
| [`simbolo-16.svg`](simbolo-16.svg) | El símbolo en un color, ajustado a 16 px: la separación mide un píxel | Barra superior y menús, a 24 px o menos |
| [`logotipo-dia.svg`](logotipo-dia.svg), [`-noche`](logotipo-noche.svg), [`-tinta`](logotipo-tinta.svg) y [`-claro`](logotipo-claro.svg) | El símbolo y el nombre | Documentación, web, pantalla de bienvenida |
| [`construccion.svg`](construccion.svg) | Las tres circunferencias con las que se dibuja | Documentación |
| [`index.html`](index.html) | La lámina de muestra | Revisión |

## Construcción

![Las tres circunferencias del símbolo y el eje de la luz, a 45°](capturas/construccion.webp)

Todo sale de cinco números, en `SIMBOLO` de [`tools/lucius_logo.py`](../../tools/lucius_logo.py). En proporción al ancho del símbolo:

| Medida | Proporción |
|---|---|
| Radio del mundo | 37,5 % |
| Separación entre el mundo y la luz | 8,1 % |
| Grosor máximo de la luz | 21,9 % |
| Radio de las puntas | 1,1 % |
| Dirección de la luz | 45°, arriba a la derecha |

- La luz es el hueco entre dos circunferencias: la interior, con el centro del mundo, y la exterior, algo mayor y desplazada hacia la luz.
- El dibujo pequeño (`PEQUENO`) tiene la luz más gruesa y más separación, para que no se cierre a 16 px.
- El icono en 3D usa los mismos números ([`tools/aurea3d.py`](../../tools/aurea3d.py)): si cambia el dibujo, cambia el 3D.
- **El nombre** usa los contornos de Inter Display SemiBold (The Inter Project Authors, licencia SIL OFL 1.1), con el espaciado más cerrado (−2 %) y el punto de la «i» redondo. Se guardan como trazados: no hace falta instalar ninguna tipografía.
- **El conjunto:** el símbolo mide 1,34 veces la altura de la «L» y se centra con ella; la separación hasta el nombre es de 0,42.

## Colores

| Parte | Colores | Origen |
|---|---|---|
| Mundo y nombre, de día | #16181F | `palette.dia.tinta` |
| Mundo y nombre, de noche | #F4F2FA | `palette.noche.tinta-clara` |
| Luz, de día | De #FFB91F a #EE7D00 | Propio de la marca |
| Luz, de noche | De #FFD35C a #FF8F0F | Propio de la marca |
| Fondo del icono, de arriba abajo | #1C2459, #343075, #5A469A, #9569AB, #DA8FA7 y #F8C7A6 | Propio de la marca |

La luz dorada es decorativa: nunca se usa para texto.

## Cómo se usa

- **Espacio libre:** alrededor, al menos el radio del mundo. Nada entra ahí.
- **Tamaño mínimo:** el símbolo, 16 px; el símbolo con el nombre, 72 px de ancho.
- **Sobre fotos o Cielos:** el icono con su fondo, o el símbolo de un color. El símbolo con la luz dorada, solo sobre fondos tranquilos.
- **En el texto:** el sistema se escribe LUCIUS; «Lucius», con minúsculas, es solo el logotipo.

No se gira, no se estira, no se cambia de color por partes, no se le añaden sombras ni contornos, y el nombre no se escribe con otra letra.

## Cómo se regenera y se comprueba

```sh
python3 tools/lucius_logo.py              # escribe los SVG de esta carpeta
python3 tools/lucius_logo.py --check      # termina con 1 si alguno no coincide
python3 tools/lucius_logo.py --metrics    # las medidas de la construcción
python3 -m unittest discover -s tools -v  # incluye tools/test_lucius_logo.py
```

El icono en 3D se genera con Blender 5.3 (el módulo `bpy`): `python tools/aurea3d.py logo icono.png --width 1024 --height 1024 --samples 256`, y se pasa a WebP sin pérdida. Las capturas de [`capturas/`](capturas/) son del 22-12-2026, con Chromium a escala 2.

## Pendiente

- Integrarla en la imagen: iconos de `hicolor`, `os-release`, pantalla de arranque, inicio de sesión y «Acerca de este sistema», con capturas de la VM.
- **La marca «LUCIUS» sin comprobar:** antes de publicar el sistema con este nombre hace falta una búsqueda formal (supuesto S9 de la [visión](../../docs/VISION.md)). El 22-12-2026 apareció en buscadores una solicitud de marca estadounidense con el mismo nombre para software de agentes de IA (número de serie 99740318). No se pudo abrir la ficha oficial, así que su estado está sin verificar.
