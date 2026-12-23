# Áurea v1: tokens, kit de interfaz y maquetas

> Fase 1 · Alba, fase D1 del carril de diseño. Última revisión: 22-12-2026.

> **Estado:** los valores de [Áurea v1 «Luz y cristal»](v1/README.md) ya están en estos tokens, con las mejoras del plan de diseño: Oro como quinto acento, cristal legible sobre cualquier fondo, radios concéntricos, estados, escala tipográfica completa y el perfil de alto contraste Luz pura. Los escribió Claude Code durante la pausa de Antigravity, que los auditará a su vuelta. **Esperan tu aprobación** (criterio de D1 en el [plan de diseño](../../docs/diseno/PLAN.md#4-plan-por-fases-prefijo-d)). El cambio de nombres respecto a v0 está en la [propuesta de migración](../../docs/diseno/propuestas/D1-TOKENS-V1.md).

Áurea es el lenguaje de diseño de LUCIUS. Sus decisiones visuales (colores, tipografía, radios, espaciado, sombras, materiales y movimiento) viven aquí como **tokens**: valores con nombre que leen todas las piezas del sistema. Si cambia un token, cambian el tema de Plasma, la decoración de las ventanas, el shell y las apps a la vez.

## Archivos

| Archivo | Contenido |
|---|---|
| [`tokens/core.tokens.json`](tokens/core.tokens.json) | Primitivos compartidos: paleta y acentos, tipografía, radios, espaciado, tamaños, materiales, opacidades, movimiento y transiciones. |
| [`tokens/dia.tokens.json`](tokens/dia.tokens.json) | Tema **Día**: colores con función (fondo, texto, acento, estados…) y sombras. |
| [`tokens/noche.tokens.json`](tokens/noche.tokens.json) | Tema **Noche**: las mismas rutas que Día, con otros valores. |
| [`tokens/esencial.tokens.json`](tokens/esencial.tokens.json) | Perfil **Esencial**, para PCs modestos, que también aplica «Reducir transparencia»: superficies opacas, sin desenfoque y movimiento más simple. |
| [`tokens/luz-pura-dia.tokens.json`](tokens/luz-pura-dia.tokens.json) y [`tokens/luz-pura-noche.tokens.json`](tokens/luz-pura-noche.tokens.json) | Perfil **Luz pura**, de alto contraste, uno por tema: superficies opacas, texto a 7:1 y componentes a 4,5:1. |
| [`contrast.json`](contrast.json) | Los 191 pares de colores cuyo contraste se comprueba. |
| [`CONTRASTE.md`](CONTRASTE.md) | Informe de contraste, generado por la herramienta. |
| [`kit/`](kit/) | El kit de interfaz: la página con todos los componentes, su hoja de estilos (`aurea.css`) y las capturas. |
| [`maquetas/`](maquetas/) | Cinco escenas del escritorio, en Día y en Noche, y seis capturas en 4K. |
| [`preview.html`](preview.html) y [`preview/`](preview/) | La hoja de tokens: materiales, acentos, sombras, radios, tipografía y colores, con sus capturas. |
| [`v1/`](v1/README.md) | La propuesta de v1: maquetas, iconos y Cielos en 3D. |

## Maquetas

Cinco escenas de 1920 × 1080 hechas con los componentes del kit, los iconos y los Cielos de [v1](v1/README.md) y el [logotipo de LUCIUS](../marca/logotipo-dia.svg). Usan Cristal, el material más ligero, para quedar cerca de la propuesta de v1. Son maquetas de diseño: Cénit, Nimbo, Lux y las ventanas todavía no son el software.

![Áurea Día: Arca con la barra lateral de cristal, los widgets, un aviso de Uriel y Nimbo](maquetas/capturas/escritorio-dia.webp)

![Áurea Noche: la misma escena en oscuro](maquetas/capturas/escritorio-noche.webp)

| Escena | Qué enseña | Páginas | Captura en 4K |
|---|---|---|---|
| Escritorio | Arca, los widgets y un aviso de Uriel | [Día](maquetas/escritorio-dia.html) y [Noche](maquetas/escritorio-noche.html) | [Día](maquetas/capturas/escritorio-dia.webp) y [Noche](maquetas/capturas/escritorio-noche.webp) |
| Centro de control | El panel abierto, dos avisos y Arca sin el foco | [Día](maquetas/centro-de-control-dia.html) y [Noche](maquetas/centro-de-control-noche.html) | [Día](maquetas/capturas/centro-de-control-dia.webp) |
| Lux | La búsqueda sobre Estudio Vídeo, con una acción que propone Uriel | [Día](maquetas/lux-dia.html) y [Noche](maquetas/lux-noche.html) | [Noche](maquetas/capturas/lux-noche.webp) |
| Uriel | El panel mientras ordena archivos: los pasos, su puntero, el marco de la ventana y «Detener» siempre a mano | [Día](maquetas/uriel-dia.html) y [Noche](maquetas/uriel-noche.html) | [Día](maquetas/capturas/uriel-dia.webp) |
| Inicio de sesión | El reloj, el usuario y el logotipo | [Día](maquetas/inicio-de-sesion-dia.html) y [Noche](maquetas/inicio-de-sesion-noche.html) | [Noche](maquetas/capturas/inicio-de-sesion-noche.webp) |

## Kit de interfaz

[`kit/index.html`](kit/index.html) reúne los componentes con Día y Noche lado a lado. Los colores, las sombras, los radios y los materiales salen de los tokens, salvo unos pocos ajustes propios de una pieza: el velo del inicio de sesión, el widget de Uriel y los radios de las partes más pequeñas. Las maquetas usan la misma hoja de estilos, así que un cambio en un token llega a todas las páginas.

| Sección | Qué contiene |
|---|---|
| [Botones](kit/capturas/botones.webp) | Secundario, principal, destructivo y sin borde, en sus cinco estados; tamaños y botones con icono |
| [Controles](kit/capturas/controles.webp) | Segmentado, interruptor, casilla, opción, deslizador, paso a paso, lista, búsqueda, campo, progreso, etiquetas y pestañas |
| [Ventana](kit/capturas/ventana.webp) | Barra lateral flotante, barra de herramientas en cápsulas y tabla |
| [Las tres luces](kit/capturas/luces.webp) | Los botones de la ventana en reposo, con el cursor encima, pulsados y sin foco |
| [Menús, avisos y ayudas](kit/capturas/menus.webp) | Menú, avisos apilados y ayuda con su atajo |
| [Centro de control y widgets](kit/capturas/centro-de-control.webp) | Los módulos del panel y tres widgets |
| [Cénit y Nimbo](kit/capturas/cenit-y-nimbo.webp) | La barra en reposo y mientras Uriel actúa; Nimbo en reposo y con el icono que crece bajo el cursor |
| [Materiales](kit/capturas/materiales.webp) | Cristal fino, Cristal, Velo y Sólido sobre el mismo Cielo |
| [Cursores](kit/capturas/cursores.webp) | «Pluma»: los 25 cursores, de día y de noche. No salen del kit, sino de [`tools/aurea_cursors.py`](../../tools/aurea_cursors.py) |
| [Con Sólido](kit/capturas/solido.webp) y [Con Luz pura](kit/capturas/luz-pura.webp) | Los mismos componentes sin transparencia y en alto contraste |

### Cómo regenerarlo

Desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code (solo hace falta Python 3.9 o posterior):

```bash
python3 tools/aurea_kit.py            # escribe el kit y las maquetas
python3 tools/aurea_kit.py --check    # falla si algún archivo no está al día
python3 tools/preview_tokens.py       # escribe la hoja de tokens
```

Si todo va bien, el segundo comando dice `12 files up to date`. Para repetir una captura en 4K, con Chromium y las tipografías Inter, Inter Display y JetBrains Mono instaladas:

```bash
chromium --headless --hide-scrollbars --window-size=1920,1080 --force-device-scale-factor=2 --screenshot=escritorio-dia.png design/aurea/maquetas/escritorio-dia.html
```

- **Las capturas** son del 22-12-2026, con Chromium a escala 2. Se hicieron con los renders en alta resolución de los iconos (1024 px) y de los Cielos (3840 × 2160). Los de `v1/` miden 512 px y 1440 × 900, así que con ellos el fondo sale algo menos nítido.
- **Para cambiar los iconos o los Cielos**, edita `ICONS_DIR` y `SKIES_DIR` al principio de [`tools/aurea_kit.py`](../../tools/aurea_kit.py). El símbolo de Cénit sale de [`tools/lucius_logo.py`](../../tools/lucius_logo.py), y el logotipo, de `design/marca/`.
- **Las pruebas**, en `tools/test_aurea_kit.py`, fallan si una página no está al día, usa un token que no existe, enlaza a un archivo que falta o a la red, o nombra una tipografía que no es libre.

## Cómo está organizado

- **Formato:** DTCG 2025.10, la primera versión estable del estándar del W3C Design Tokens Community Group. Los colores son objetos sRGB (`components`, `alpha` y `hex`), las medidas y duraciones llevan su unidad (`{"value": 12, "unit": "px"}`) y las referencias se escriben `{ruta.del.token}`.
- **Capas:** `palette.*` contiene los colores con su nombre de Áurea (Perla, Tinta suave, Celeste…). Los tokens con función (`color.text.primary`, `color.accent.fill`…) apuntan a la paleta. Las piezas del sistema usan solo los tokens con función.
- **Nombres:** en kebab-case. Los de la paleta van en español, porque son los nombres propios de Áurea; los de función, en inglés, como el código.
- **Combinación:** `core` + un tema (`dia` o `noche`) + un perfil opcional (`esencial`, o `luz-pura-dia` o `luz-pura-noche`, el del tema), en ese orden. Día y Noche definen exactamente las mismas rutas, así que cambiar de tema es cambiar de archivo. Un perfil solo cambia tokens que ya existen: la herramienta falla si añade alguno.

## Materiales

En Ajustes se elige Cristal, Velo o Sólido, y todo lo que flota usa el elegido: los menús, los avisos, las barras de título y las laterales, los módulos y Lux. Desde el 23-12-2026, el de fábrica es **Cristal**, por petición del responsable del producto; antes era Velo. Otros dos lo acompañan: Cristal fino, para lo que flota directamente sobre el Cielo, y Cristal denso, para lo que lleva mucho texto. Con Sólido, todo es opaco.

| Material | Token | Tinte de Día | Tinte de Noche | Desenfoque | Saturación | Para qué |
|---|---|---|---|---:|---:|---|
| Cristal fino | `material.glass-thin` | Nube al 52 % | Bóveda al 65 % | 26 px | 190 % | Cénit, Nimbo, los widgets y la base de los paneles. Solo lleva texto principal |
| Cristal, por defecto | `material.glass` | Nube al 70 % | Bóveda al 72 % | 26 px | 190 % | Menús, avisos, barras de título y laterales. Deja ver el Cielo. El texto secundario usa su propia tinta, `color.text.on-glass` |
| Velo | `material.veil` | Nube al 84 % | Bóveda al 86 % | 32 px | 180 % | Todo el texto, a 4,5:1 sobre cualquier fondo |
| Cristal denso | `material.glass-thick` | Nube al 88 % | Bóveda al 90 % | 32 px | 180 % | Lo que lleva mucho texto |
| Sólido | `material.solid` | Nube | Bóveda | 0 | 100 % | Opaco; también lo usan Esencial y Luz pura |

- **El peor fondo:** las opacidades se eligieron para que el texto se lea aunque el desenfoque deje debajo negro puro (Día) o blanco puro (Noche). El efecto de desenfoque de KWin 6.7 no limita la luminosidad del fondo, así que el contraste tiene que salir del tinte.
- **Un desenfoque para todo el escritorio:** el efecto de KWin tiene una sola intensidad (de 1 a 15), una sola saturación y un solo grano, en `[Effect-blur]` de `kwinrc`. Son los del material de fábrica: 26 px equivalen a `BlurStrength` 9, y el grano de 0,02, a `NoiseStrength` 5. La cuenta está en `kwin_blur`, en [`tools/aurea_build.py`](../../tools/aurea_build.py).
- **Cristal fino** devuelve a Cénit, Nimbo y los widgets la ligereza de las maquetas de v1. Con el peor fondo, su texto principal queda en 4,78:1 en Día y 4,76:1 en Noche; por eso no lleva texto secundario. Una opacidad que se adapte a lo que haya debajo llega con Éter, en la Fase 2.

## Acentos

Cinco acentos, que se eligen en Ajustes; Celeste es el de por defecto. `color.accent.*` es siempre el elegido, y `color.accent-option.<acento>.*` guarda los cinco en cada tema, con `base`, `fill`, `fill-hover`, `fill-pressed`, `subtle`, `text` y `on-fill`.

| Acento | Día: relleno · encima · pulsado · suave | Noche: relleno · encima · pulsado · suave |
|---|---|---|
| Celeste | #2459D6 · #1F4CBA · #1A409E · #E3EBFC | #3265DC · #3B6BDE · #295EDB · #1C2A52 |
| Rosa | #B8284A · #A01F40 · #861935 · #FBE4E8 | #C92C51 · #D3365B · #B8284A · #3A1C28 |
| Violeta | #6B3FC9 · #5C33B0 · #4D2996 · #ECE6FA | #7D57D0 · #845FD2 · #7147CB · #2A2050 |
| Grafito | #4A5060 · #3D4250 · #313540 · #E9EAEE | #656D83 · #697288 · #5C6377 · #262A35 |
| Oro | #8C6500 · #7A5C14 · #674D0F · #F6ECD2 | #E6C46A · #F0D488 · #D9B456 · #33290F |

- **El texto sobre el acento es blanco (Nube) en los dos temas**, como en las maquetas de v1; solo Oro en Noche lleva texto oscuro (Medianoche). Los rellenos de Noche son los de Día, un paso más claros, para llegar a 3:1 sobre Bóveda.
- **Iconos, enlaces y foco en Noche** usan el tono claro del acento (`color.accent.base` y `text`): #8FB1FF, #FF8FA3, #B9A2FF, #C5CAD6 y #E6C46A. Todos los pares pasan 4,5:1, también como enlace sobre Velo y Cristal denso.
- **Oro** recupera la firma dorada del [prompt maestro](../../prompts/LUCIUS_PROMPT_MAESTRO.md). En Día es un oro oscuro, porque el dorado claro (#C9A54C) no llega a 3:1 sobre Perla; el Oro aureola sigue siendo solo decorativo.
- **La selección** depende del sitio, como en v1: en la ventana activa, la fila elegida lleva el relleno del acento con texto blanco; en una ventana sin el foco, el fondo suave (`color.selection.*`); y en una barra lateral, un tono neutro (`color.surface.pressed`) con el icono en el acento.

## Estados interactivos

| Estado | Cómo se dibuja | Tokens |
|---|---|---|
| Reposo | Relleno o borde de al menos 3:1 en casillas, interruptores y campos; en los botones, una cara clara con un contorno suave (ver la [regla 6](#reglas-de-uso)) | `color.border.control`, `color.accent.fill`, `color.control.surface-*` |
| Encima | Capa encima del control, o el tono «encima» del acento | `color.surface.hover`, `color.accent.fill-hover` |
| Pulsado | Capa más densa, o el tono «pulsado» del acento | `color.surface.pressed`, `color.accent.fill-pressed` |
| Foco del teclado | Anillo de 2 px, separado 2 px del control, con un halo dorado decorativo | `color.focus.ring`, `border-width.focus`, `border-width.focus-offset`, `color.focus.halo` |
| Seleccionado | Relleno del acento en la ventana activa, fondo suave sin el foco y tono neutro en la barra lateral | `color.accent.fill`, `color.selection.*`, `color.surface.pressed` |
| Desactivado | El control entero al 40 %; el texto, en su color de desactivado | `opacity.disabled`, `color.text.disabled` |

WCAG no exige contraste a lo desactivado, así que nunca se usa para información.

## Profundidad y controles

La forma la dan bordes de 0,5 px y brillos muy suaves; las sombras son claras y en capas, y en Día las grandes llevan un tinte violeta. El brillo de un botón se apaga en 9 px, antes de llegar al texto, para no quitarle contraste.

| Tokens | Qué dibujan |
|---|---|
| `color.border.edge` y `border-width.edge` | El contorno de ventanas, cristal y controles: un píxel físico a escala 2 |
| `color.border.glass-highlight`, `glass-rim` y `glass-reflection` | La luz del cristal: arriba, alrededor y en el borde de abajo |
| `color.control.surface-top` y `surface-bottom` | La cara de los botones, las listas y el paso a paso: un degradado casi plano |
| `color.control.highlight`, `sheen-top` y `sheen-bottom` | La luz del borde superior de los controles y el brillo del botón principal |
| `color.control.well`, `track` y `thumb` | El pozo de los grupos y los segmentos, la pista de deslizadores e interruptores y el segmento elegido |
| `color.control.knob` y `on-knob` | El tirador, y los iconos sobre el relleno claro de los deslizadores del Centro de control |
| `shadow.button`, `button-primary`, `knob`, `toolbar-group`, `sidebar`, `panel` e `icon` | Una sombra por pieza, de una a tres capas |

## Escala tipográfica

Inter para la interfaz y JetBrains Mono para el código. El espaciado entre letras sigue las métricas dinámicas de Inter.

| Token | Tamaño | Peso | Interlineado | Uso |
|---|---:|---:|---:|---|
| `typography.clock` | 176 px | 640 | 1 | Reloj de la pantalla de bloqueo y del inicio de sesión |
| `typography.display` | 40 px | 700 | 1,2 | Bienvenida y titulares |
| `typography.title1` | 30 px | 700 | 1,2 | Título de página |
| `typography.title2` | 24 px | 600 | 1,25 | Título de sección grande |
| `typography.lux` | 22 px | 500 | 1,273 | Campo de búsqueda de Lux |
| `typography.title3` | 20 px | 600 | 1,3 | Título de tarjeta o de panel |
| `typography.subhead` | 16 px | 500 | 1,375 | Subtítulos |
| `typography.window-title` | 15 px | 700 | 1,333 | Título de ventana |
| `typography.body-strong` | 14 px | 600 | 1,429 | Texto destacado |
| `typography.body` | 14 px | 400 | 1,429 | Texto de la interfaz |
| `typography.control` | 13 px | 500 | 1,385 | Botones, controles y Cénit |
| `typography.footnote` | 13 px | 400 | 1,385 | Notas y metadatos |
| `typography.caption` | 12 px | 400 | 1,333 | Pies y etiquetas pequeñas |
| `typography.section` | 11 px | 650 | 1,273 | Encabezados de sección de barras laterales y menús |
| `typography.code` | 13 px | 400 | 1,538 | Código (JetBrains Mono) |

## Radios concéntricos

El radio de dentro es el de fuera menos el margen que los separa: `R dentro = max(0, R fuera − margen)`.

| Token | Radio | Dónde | Relación |
|---|---:|---|---|
| `radius.window` | 20 px | Ventanas | — |
| `radius.card` | 12 px | Tarjetas y paneles dentro de una ventana | ventana − 8 px |
| `radius.control` | 8 px | Botones, campos y elementos de menú | tarjeta − 4 px |
| `radius.menu` | 12 px | Menús y listas desplegables | control + 4 px |
| `radius.sheet` | 16 px | Hojas y diálogos | — |
| `radius.notification` | 22 px | Notificaciones y avisos | — |
| `radius.widget` | 26 px | Widgets y Centro de control | — |
| `radius.dock` | 28 px | Nimbo | — |
| `radius.dock-item` | 18 px | Realce de un icono de Nimbo | Nimbo − 10 px |
| `radius.xs` y `radius.full` | 4 px y píldora | Insignias y píldoras | — |

Los 20 px de las ventanas se prueban en la VM con la decoración Aurorae en el hito M2. Si no se dibujan limpios (sombras, esquinas de menús), bajan a 12 px hasta Éter. Las esquinas continuas (superelipse) también llegan con Éter, en la Fase 2.

## Luz pura

Luz pura es el perfil de alto contraste («Aumentar contraste»). Aplica también «Reducir transparencia», pero no simplifica el movimiento: eso es de Esencial y de «Reducir movimiento».

- **Superficies opacas:** los cuatro materiales translúcidos pasan a Sólido, sin desenfoque.
- **Mínimos más altos:** 7:1 para texto (el nivel AAA de WCAG) y 4,5:1 para texto grande y componentes. La herramienta los aplica a los 191 pares.
- **Colores derivados:** 44 en Día y 13 en Noche. Conservan el tono y solo cambian de claridad, lo justo para pasar. Los calcula `tools/derive_luz_pura.py`, y se pueden retocar a mano: lo que manda es la comprobación.
- **Rellenos claros en Noche:** con texto blanco, 7:1 en el texto y 4,5:1 en el control no caben en un mismo color. Por eso los botones de Luz pura en Noche usan el tono claro del acento con texto oscuro.
- **Más visible:** contorno de 1 px a 4,5:1 en todos los controles, relleno del acento en el segmento y la pestaña elegidos, separadores más marcados y anillo de foco de 3 px.

## Cómo comprobarlo

Desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code (solo hace falta Python 3.9 o posterior):

```bash
python3 tools/check_contrast.py
```

Si todo va bien, verás una línea por combinación de tema y perfil (seis) con «0 failed», después `Theme parity: ok`, y el comando termina con código 0. La herramienta:

- valida la estructura de cada token y resuelve todas las referencias; falla si una referencia apunta a un token que no existe, si hay ciclos, si los tipos no coinciden o si un perfil añade tokens;
- comprueba que Día y Noche tienen las mismas rutas;
- calcula el contraste de cada par según WCAG 2.2, compone los colores translúcidos sobre su fondo y aplica los mínimos de Luz pura.

Para regenerar el informe: `python3 tools/check_contrast.py --markdown > design/aurea/CONTRASTE.md`. Para volver a derivar Luz pura tras cambiar colores o pares: `python3 tools/derive_luz_pura.py --write`.

## Resultados del 22-12-2026

| Tema · perfil | Tokens | Pares | Fallos | Margen más justo |
|---|---:|---:|---:|---|
| Día · Estándar | 379 | 191 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Día · Esencial | 379 | 191 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Día · Luz pura | 379 | 191 | 0 | 7,05:1 (mín. 7): texto del Estudio Código sobre el fondo hundido |
| Noche · Estándar | 379 | 191 | 0 | 4,62:1 (mín. 4,5): texto sobre el botón Violeta, con el cursor encima |
| Noche · Esencial | 379 | 191 | 0 | 4,62:1 (mín. 4,5): texto sobre el botón Violeta, con el cursor encima |
| Noche · Luz pura | 379 | 191 | 0 | 7,08:1 (mín. 7): texto sobre el botón Rosa pulsado |

- **Validación independiente:** Terrazzo 2.11, un analizador del formato DTCG, lee las seis combinaciones con 0 errores (`tools/check_dtcg.sh`).
- **Pruebas de la herramienta:** `tools/test_check_contrast.py` rompe los tokens a propósito de nueve maneras: una referencia inexistente, un `hex` que no coincide, un ciclo, una referencia de otro tipo, un par que apunta a un token que no existe, un contraste bajo, un token que falta en un solo tema, un color de Luz pura por debajo de 7:1 y un perfil que añade un token. La herramienta detecta las nueve, y además el test comprueba que los tokens publicados pasan. Se ejecuta con `python3 -m unittest discover -s tools -v`.

## Reglas de uso

El contraste impone estas reglas; las piezas del sistema deben respetarlas:

1. **Oro aureola** (#C9A54C) es solo decorativo (2,2:1 sobre Perla): halos, logotipo y destellos. Para texto dorado se usa `color.text.gold`, y para un botón dorado, el acento Oro.
2. **Colores de prisma:** en Día son acentos decorativos. Para el texto y los iconos de un Estudio se usa `color.prism.<estudio>.text`, que es la misma tonalidad, más oscura.
3. **Aviso de marca** (#D99A00): en Día, solo como relleno con texto oscuro. Los iconos de aviso usan `color.state.warning.solid`.
4. **Materiales:** sobre Velo, Cristal denso y Sólido, todo el texto cumple 4,5:1 sobre cualquier fondo. Sobre Cristal, el texto principal también, y el secundario con su tinta de cristal (`color.text.on-glass`); con la normal bajaría hasta 3:1. Los enlaces solo llegan a 4,5:1 sobre el fondo del tema. Cristal fino lleva solo texto principal.
5. **Texto desactivado:** WCAG no le exige contraste, así que nunca se usa para información.
6. **Controles:** las casillas, las opciones, los interruptores, los campos de texto y la parte rellena de deslizadores y progreso llegan a 3:1 con su entorno. Los botones, las listas, la búsqueda, los segmentos, las pestañas y los deslizadores del Centro de control se reconocen por su texto o su icono, así que en el perfil estándar llevan un contorno más suave, y lo elegido se marca además con el peso del texto. En Luz pura, todos tienen un contorno o un relleno de al menos 4,5:1, y lo elegido, el relleno del acento; los botones sin borde se distinguen por su texto, a 7:1. El área mínima es de 24 × 24 px. Este matiz es nuevo: antes se pedían 3:1 a todos los controles también en el perfil estándar.

## Decisiones de diseño

- **Tintas de v1:** el texto principal es #16181F en Día y #F4F2FA en Noche, y el secundario, #545A69 y #B9B4CC: más neutros que los de v0, como en la propuesta de v1.
- **Celeste:** el Celeste de marca (#4C7DFF) del prompt maestro sigue en `palette.celeste`. El acento de la interfaz usa el Celeste de v1 (#2459D6), que lleva el texto blanco a 6:1.
- **Luces de las ventanas:** rosa (#F26D7D) para cerrar, champán (#F2C66D) para minimizar y celeste (#64B5F6) para maximizar, con un aro más oscuro para llegar a 3:1 sobre las superficies claras.
- **Variantes de prisma para texto:** mantienen la tonalidad OKLCH y bajan la luminosidad hasta superar 4,6:1 sobre Perla, Nube y Marfil.
- **Muelles:** cada uno se define por su periodo (`response`) y su amortiguamiento, como en las herramientas de diseño. La rigidez y la amortiguación se calculan con k = (2π / response)² y c = 4π · amortiguamiento / response. Se asientan en unos 248 ms (suave), 185 ms (ágil) y 346 ms (rebote), dentro de los tiempos de Áurea.
- **Tipografía:** Inter 4, variable, con eje óptico automático. Los pesos 640 y 650 de v1 los da el eje de peso de la fuente variable. Las métricas de espaciado son de Inter 3, así que se revisarán a ojo en la Fase 1 con el eje óptico activo.

## Cómo se aplicarán en la Fase 1

Un generador (Fase 1) convertirá los tokens en los formatos que entiende KDE:

| Token | Destino en Plasma y KWin |
|---|---|
| `color.background.base` | Esquema de color `.colors`: `[Colors:Window] BackgroundNormal` |
| `color.background.raised` | `[Colors:View]` y `[Colors:Button]` `BackgroundNormal` |
| `color.text.primary` y `color.text.secondary` | `ForegroundNormal` y `ForegroundInactive` |
| `color.text.link` | `ForegroundLink` |
| `color.accent.fill` y `color.text.on-accent` | `[Colors:Selection]` `BackgroundNormal` y `ForegroundNormal` |
| `color.focus.ring` y `color.accent.base` | `DecorationFocus` y `DecorationHover` |
| `color.accent-option.*` | El color de acento que se elige en Ajustes; Plasma lo aplica a todo el esquema |
| `color.state.*.text` | `ForegroundPositive`, `ForegroundNeutral` y `ForegroundNegative` |
| `color.surface.*` y `material.*` | Tema de Plasma (SVG de paneles) y `[Effect-blur]` de KWin: `BlurStrength`, `Saturation` y `NoiseStrength` del material elegido |
| `radius.window`, `shadow.window.*` y `color.window-control.*` | Decoración de ventanas Áurea (Aurorae) |
| `color.control.*`, `color.border.*` y las demás `shadow.*` | SVG del tema de Plasma, para los paneles y los controles del escritorio. Los controles de las apps los dibuja el estilo de Qt, así que llegan con las apps Áurea |
| `typography.body`, `typography.caption` y `typography.code` | Tipos de letra de Plasma: General (Inter 10,5 pt), Pequeña (Inter 9 pt) y Ancho fijo (JetBrains Mono 10 pt) |
| `motion.*` | Velocidad de las animaciones de KWin ahora; motor Éter en la Fase 2 |
| Perfiles Esencial y Luz pura | Esquemas de color y temas aparte: «LUCIUS Día», «LUCIUS Día · Luz pura»… |

Las apps GTK 3 toman los colores del esquema `.colors` a través de Breeze GTK. Las apps GTK 4 con libadwaita solo admiten el color de acento y el modo oscuro, mediante el portal de apariencia.
