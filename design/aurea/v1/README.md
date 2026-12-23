# Áurea v1 «Luz y cristal»: propuesta

> Fase 1 · Alba. Estado: **en los tokens** desde el 22-12-2026 (fase D1), pendiente de tu aprobación. Última revisión: 22-12-2026.

Áurea v1 es la segunda versión del lenguaje visual de LUCIUS. Responde a tres peticiones del 21-12-2026: un diseño mucho más profesional y con 3D; macOS como inspiración principal, y cristal (glassmorfismo) en todo el sistema. La forma de trabajar viene de macOS, pero la identidad es propia: no usa ningún recurso de Apple (criterio CA9 de la [Fase 1](../../../docs/fases/FASE-1-ALBA.md)). Qué se toma de macOS y por qué está en [Lo mejor de macOS, en LUCIUS](../../../docs/INSPIRACION-MACOS.md).

Sus valores ya están en los [tokens de Áurea](../README.md), con las mejoras del plan de diseño: Oro como quinto acento, un cristal que se lee sobre cualquier fondo y el perfil de alto contraste Luz pura. Los tokens mandan donde difieren de esta página: por ejemplo, el Cristal es algo más opaco que en las maquetas (ver [Materiales](../README.md#materiales)). De esta carpeta, los dos cielos entran en la imagen como fondo «Alba y Noche», y los iconos, a través de su [tema](../../../theme/icons/README.md).

## Cómo se ve

Son maquetas de diseño a 1440 × 900, no el software final. Cénit, Nimbo y Lux llegan como componentes propios en la Fase 2.

![Escritorio de día: Cénit arriba, widgets de calendario, Uriel y música, una notificación de Uriel, la ventana de Arca con su barra lateral de cristal y Nimbo abajo](capturas/escritorio-dia.webp)

![Noche: Lux abierto sobre el Estudio Vídeo; Uriel propone exportar el montaje en 4K y debajo aparecen apps, archivos y ajustes](capturas/lux-noche.webp)

![Centro de control: Wi-Fi, Bluetooth, Enlace, Enfoque, pantalla y sonido, lo que suena, Modo juego, Grabar, Luz cálida, Uriel y el selector de Rendimiento, con avisos de Edén y Guardián](capturas/centro-de-control.webp)

![Inicio de sesión: la hora grande sobre el Cielo de noche y el acceso en una tarjeta de cristal oscuro](capturas/inicio-de-sesion.webp)

![Ficha del sistema: iconos, materiales, acentos con su contraste, las tres luces y la tipografía](capturas/sistema.webp)

## Qué cambia respecto a v0

| Aspecto | v0 | v1 |
|---|---|---|
| Cristal | Blanco al 72 % (86 % el denso), desenfoque de 32 y 40 px | Tres materiales con nombre: **Cristal**, **Velo** (por defecto) y **Sólido**, que se eligen en Ajustes |
| Acento | Celeste #4C7DFF, con Celeste 600 (#3A6BF0) para botones | Cuatro a elegir: Celeste #2459D6, Rosa #B8284A, Violeta #6B3FC9 y Grafito #4A5060 |
| Las tres luces | Oro rosa #D9958A, champán #E2C27E y celeste #8EB0FF | Rosa #F26D7D, champán #F2C66D y celeste #64B5F6: más saturadas, para que se vean sobre el cristal |
| Iconos | Provisionales, planos | Renderizados en 3D: porcelana sobre una baldosa, con la misma cámara y una sola luz arriba a la izquierda |
| Cielos | Degradados | Aureolas de cristal en 3D: `cielo-alba` y `cielo-noche` |
| Radios | Ventana 12 px; Dock 24 px | Ventana 20 px; widgets 26 px; avisos 22 px; Nimbo 28 px |
| Medidas | — | Cénit de 30 px de alto; Nimbo de 80 px con iconos de 60 px |
| Texto | Tinta de v0 | Día: tinta #16181F y secundario #545A69. Noche: #F4F2FA, #B9B4CC y acento #8FB1FF |
| Tipografía | Inter 4 con eje óptico | La misma. Escala de las maquetas: reloj 176 px (peso 640), Lux 22 px (500), título de ventana 15 px (700), interfaz 13 px (500) y sección 11 px (650) |

### Los tres materiales

Cada valor es la opacidad del blanco (Día) o del violeta oscuro (Noche) sobre el fondo desenfocado.

| Elemento | Cristal | Velo | Sólido |
|---|---|---|---|
| Cénit | 18 % · Noche 22 % | 30 % · Noche 36 % | Opaco |
| Nimbo | 16 % · Noche 28 % | 26 % · Noche 42 % | Opaco |
| Widgets, avisos y paneles | 34 % · Noche 50 % | 50 % · Noche 62 % | Opaco |
| Barra lateral de las ventanas | 40 % | 58 % | Opaco |
| Contenido de las ventanas | 76 % · Noche 84 % | 86 % · Noche 92 % | Opaco |
| Desenfoque y saturación | 26 px · 190 % | 34 px · 180 % | Ninguno |

Sólido es el perfil Esencial de v0 («Reducir transparencia»): más contraste y menos trabajo para la GPU.

## Contraste

Medido sobre el Velo de día compuesto sobre el Cielo de día:

| Acento | Hex | Texto blanco sobre el acento | El acento como texto sobre Velo |
|---|---|---:|---:|
| Celeste | #2459D6 | 6,0:1 | 4,8:1 |
| Rosa | #B8284A | 6,1:1 | 4,9:1 |
| Violeta | #6B3FC9 | 6,6:1 | 5,3:1 |
| Grafito | #4A5060 | 8,1:1 | 6,4:1 |

Los cuatro cumplen WCAG 2.2 AA (4,5:1) como texto y como fondo de un botón con texto blanco. El texto secundario #545A69 queda entre 5,5 y 6,7:1 según la superficie.

**Límite conocido.** Con cristal claro, el contraste depende de lo que haya detrás. Sobre una zona oscura del fondo (por ejemplo, #9A6FB8), el Velo de día baja el acento a unos 3,3:1 y el texto secundario a 3,7:1. De noche, sobre un brillo fuerte (#FFE8D8), el texto secundario de un panel Velo baja a 2,8:1. Apple respondió al mismo problema de Liquid Glass con la opción «Tintado» de macOS 26.1 y el control de transparencia de macOS 27. Por eso, al pasar v1 a los tokens:

1. `tools/check_contrast.py` comprobará cada material sobre el fondo más claro y el más oscuro posibles, como ya hace con v0.
2. Los paneles con texto aumentarán su opacidad cuando lo que tienen detrás sea muy claro o muy oscuro (opacidad adaptativa, en Éter, Fase 2).
3. Los menús, avisos y diálogos seguirán usando cristal denso, como en v0.

## Archivos

| Carpeta | Contenido |
|---|---|
| [`capturas/`](capturas/) | Las cinco maquetas, a 916 × 572 px (WebP). |
| [`iconos/`](iconos/) | Veintitrés iconos de 1024 × 1024 px con fondo transparente (WebP, calidad 96). Aplicaciones: Arca, Navegador, Uriel, los Estudios Foto, Vídeo, Música, Código y Juegos, Edén, Terminal, Ajustes, Descargas, Papelera, Calculadora, Notas, Captura y Monitor. Archivos y lugares: carpeta, documento, comprimido, disco, enlace e información. |
| [`cielos/`](cielos/) | `cielo-alba`, `cielo-dia`, `cielo-ocaso` y `cielo-noche`, a 3840 × 2160 px (WebP, calidad 96). El mediodía y el ocaso llevan un grano de un solo nivel, que no se ve y quita los escalones de los degradados. |

El tema de iconos del sistema sale de estos renders: ver [El tema Áurea en KDE](../../../docs/diseno/TEMA.md#iconos).

## Cómo se generan

Todo sale de [`tools/aurea3d.py`](../../../tools/aurea3d.py), que construye cada escena con código y la renderiza con Blender Cycles. No usa modelos, texturas ni imágenes de fuera, y no hay nada generado con IA de imágenes. Si en el futuro se usara una herramienta así (Higgsfield, por ejemplo), antes haría falta un ADR sobre la licencia de lo que produce.

Desde la raíz del repositorio, con el módulo `bpy` (Blender como módulo de Python: `pip install bpy==5.3.1`, con Python 3.13):

```bash
python3 tools/aurea3d.py icon-arca arca.png --width 1024 --height 1024 --samples 256
python3 tools/aurea3d.py cielo-alba cielo-alba.png --width 3840 --height 2160 --samples 192
```

En 4 núcleos, el Cielo de día tarda unos 10 minutos y el de noche, unos 20. El resultado es un PNG de 16 bits; los archivos de esta carpeta se convirtieron después a WebP.

## Qué falta para adoptarla

1. Tu aprobación.
2. Pasar los valores a los tokens (`core`, `dia`, `noche` y `esencial`), con el informe de contraste de las dos caras del cristal.
3. Generar el tema con el generador de la Fase 1 (E5) y aplicarlo en los hitos M2 y M3 (E6 a E9).

Licencia: CC BY-SA 4.0, como todo el diseño de LUCIUS ([ADR-003](../../../docs/adr/ADR-003-licencias.md)); el script, GPL-3.0-or-later.
