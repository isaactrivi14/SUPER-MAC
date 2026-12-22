# Áurea v1: tokens de diseño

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
| [`contrast.json`](contrast.json) | Los 172 pares de colores cuyo contraste se comprueba. |
| [`CONTRASTE.md`](CONTRASTE.md) | Informe de contraste, generado por la herramienta. |
| [`preview.html`](preview.html) y [`preview/`](preview/) | Vista previa visual, generada a partir de los tokens, y sus capturas en WebP. |
| [`v1/`](v1/README.md) | La propuesta de v1: maquetas, iconos y Cielos en 3D. |

## Vista previa

Estos escritorios de muestra se construyen solo con los tokens. Son maquetas: los cielos del fondo y los iconos son provisionales, y Cénit, Nimbo y Lux aún no son el software final. Cénit y Nimbo usan Velo, el material por defecto.

![Áurea Día: Cénit, un menú de cristal, una ventana de Arca, una notificación de Uriel y Nimbo](preview/escritorio-dia.webp)

![Áurea Noche: la misma escena en oscuro, con Lux abierto sobre la ventana](preview/escritorio-noche.webp)

Más capturas en [`preview/`](preview/): los materiales sobre el peor fondo, los cinco acentos, los radios, la escala tipográfica y Luz pura en los dos temas. Para regenerar la página, ejecuta `python3 tools/preview_tokens.py` desde la raíz del repositorio y abre `design/aurea/preview.html` en un navegador. Las capturas son del 22-12-2026, con Chromium a escala 2.

## Cómo está organizado

- **Formato:** DTCG 2025.10, la primera versión estable del estándar del W3C Design Tokens Community Group. Los colores son objetos sRGB (`components`, `alpha` y `hex`), las medidas y duraciones llevan su unidad (`{"value": 12, "unit": "px"}`) y las referencias se escriben `{ruta.del.token}`.
- **Capas:** `palette.*` contiene los colores con su nombre de Áurea (Perla, Tinta suave, Celeste…). Los tokens con función (`color.text.primary`, `color.accent.fill`…) apuntan a la paleta. Las piezas del sistema usan solo los tokens con función.
- **Nombres:** en kebab-case. Los de la paleta van en español, porque son los nombres propios de Áurea; los de función, en inglés, como el código.
- **Combinación:** `core` + un tema (`dia` o `noche`) + un perfil opcional (`esencial`, o `luz-pura-dia` o `luz-pura-noche`, el del tema), en ese orden. Día y Noche definen exactamente las mismas rutas, así que cambiar de tema es cambiar de archivo. Un perfil solo cambia tokens que ya existen: la herramienta falla si añade alguno.

## Materiales

Se elige uno en Ajustes. Menús, notificaciones y diálogos usan Cristal denso con Cristal y con Velo, y Sólido con Sólido.

| Material | Token | Tinte de Día | Tinte de Noche | Desenfoque | Saturación | Para qué |
|---|---|---|---|---:|---:|---|
| Cristal | `material.glass` | Nube al 70 % | Bóveda al 72 % | 26 px | 190 % | El más transparente: deja ver el Cielo. El texto secundario solo para información no esencial |
| Velo, por defecto | `material.veil` | Nube al 84 % | Bóveda al 86 % | 32 px | 180 % | Todo el texto, a 4,5:1 sobre cualquier fondo |
| Cristal denso | `material.glass-thick` | Nube al 88 % | Bóveda al 90 % | 32 px | 180 % | Menús, notificaciones y diálogos |
| Sólido | `material.solid` | Nube | Bóveda | 0 | 100 % | Opaco; también lo usan Esencial y Luz pura |

- **El peor fondo:** las opacidades se eligieron para que el texto se lea aunque el desenfoque deje debajo negro puro (Día) o blanco puro (Noche). El efecto de desenfoque de KWin 6.7 no limita la luminosidad del fondo, así que el contraste tiene que salir del tinte.
- **Un desenfoque para todo el escritorio:** el efecto de KWin tiene una sola intensidad (de 1 a 15), una sola saturación y un solo grano, en `[Effect-blur]` de `kwinrc`. El generador del tema pone los del material elegido; la equivalencia entre píxeles e intensidad se calibra en la Fase 1. El grano de 0,02 equivale a `NoiseStrength` 5.
- **Un Cristal más ligero** que el de las maquetas de v1, con opacidad adaptativa según lo que haya debajo, llega con Éter en la Fase 2.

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
- **La selección** usa el fondo suave del acento con el texto principal (`color.selection.*`), no el relleno fuerte, para que respire sobre el cristal. El relleno fuerte queda para el botón principal y la fila elegida de Lux.

## Estados interactivos

| Estado | Cómo se dibuja | Tokens |
|---|---|---|
| Reposo | Relleno o borde de al menos 3:1 con su entorno | `color.border.control`, `color.accent.fill` |
| Encima | Capa encima del control, o el tono «encima» del acento | `color.surface.hover`, `color.accent.fill-hover` |
| Pulsado | Capa más densa, o el tono «pulsado» del acento | `color.surface.pressed`, `color.accent.fill-pressed` |
| Foco del teclado | Anillo de 2 px, separado 2 px del control, con un halo dorado decorativo | `color.focus.ring`, `border-width.focus`, `border-width.focus-offset`, `color.focus.halo` |
| Seleccionado | Fondo suave con el texto principal | `color.selection.background`, `color.selection.text` |
| Desactivado | El control entero al 40 %; el texto, en su color de desactivado | `opacity.disabled`, `color.text.disabled` |

WCAG no exige contraste a lo desactivado, así que nunca se usa para información.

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

- **Superficies opacas:** los tres materiales translúcidos pasan a Sólido, sin desenfoque.
- **Mínimos más altos:** 7:1 para texto (el nivel AAA de WCAG) y 4,5:1 para texto grande y componentes. La herramienta los aplica a los 172 pares.
- **Colores derivados:** 44 en Día y 13 en Noche. Conservan el tono y solo cambian de claridad, lo justo para pasar. Los calcula `tools/derive_luz_pura.py`, y se pueden retocar a mano: lo que manda es la comprobación.
- **Rellenos claros en Noche:** con texto blanco, 7:1 en el texto y 4,5:1 en el control no caben en un mismo color. Por eso los botones de Luz pura en Noche usan el tono claro del acento con texto oscuro.
- **Más visible:** separadores con el color de los bordes de control, y anillo de foco de 3 px.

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
| Día · Estándar | 337 | 172 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Día · Esencial | 337 | 172 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Día · Luz pura | 337 | 172 | 0 | 7,05:1 (mín. 7): texto del Estudio Código sobre el fondo hundido |
| Noche · Estándar | 337 | 172 | 0 | 3,34:1 (mín. 3): texto secundario sobre Cristal con el peor fondo |
| Noche · Esencial | 337 | 172 | 0 | 5,07:1 (mín. 4,5): texto del Estudio Código sobre la superficie elevada |
| Noche · Luz pura | 337 | 172 | 0 | 7,08:1 (mín. 7): texto sobre el botón Rosa pulsado |

- **Validación independiente:** Terrazzo 2.11, un analizador del formato DTCG, lee las seis combinaciones con 0 errores (`tools/check_dtcg.sh`).
- **Pruebas de la herramienta:** `tools/test_check_contrast.py` rompe los tokens a propósito de nueve maneras: una referencia inexistente, un `hex` que no coincide, un ciclo, una referencia de otro tipo, un par que apunta a un token que no existe, un contraste bajo, un token que falta en un solo tema, un color de Luz pura por debajo de 7:1 y un perfil que añade un token. La herramienta detecta las nueve, y además el test comprueba que los tokens publicados pasan. Se ejecuta con `python3 -m unittest discover -s tools -v`.

## Reglas de uso

El contraste impone estas reglas; las piezas del sistema deben respetarlas:

1. **Oro aureola** (#C9A54C) es solo decorativo (2,2:1 sobre Perla): halos, logotipo y destellos. Para texto dorado se usa `color.text.gold`, y para un botón dorado, el acento Oro.
2. **Colores de prisma:** en Día son acentos decorativos. Para el texto y los iconos de un Estudio se usa `color.prism.<estudio>.text`, que es la misma tonalidad, más oscura.
3. **Aviso de marca** (#D99A00): en Día, solo como relleno con texto oscuro. Los iconos de aviso usan `color.state.warning.solid`.
4. **Materiales:** sobre Velo, Cristal denso y Sólido, todo el texto cumple 4,5:1 sobre cualquier fondo. Sobre Cristal, el texto principal también; el secundario baja hasta 3:1 y solo se usa para información no esencial.
5. **Texto desactivado:** WCAG no le exige contraste, así que nunca se usa para información.
6. **Controles:** todo control interactivo tiene un borde o un relleno de al menos 3:1 con su entorno (4,5:1 en Luz pura), y un área mínima de 24 × 24 px.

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
| `typography.body`, `typography.caption` y `typography.code` | Tipos de letra de Plasma: General (Inter 10,5 pt), Pequeña (Inter 9 pt) y Ancho fijo (JetBrains Mono 10 pt) |
| `motion.*` | Velocidad de las animaciones de KWin ahora; motor Éter en la Fase 2 |
| Perfiles Esencial y Luz pura | Esquemas de color y temas aparte: «LUCIUS Día», «LUCIUS Día · Luz pura»… |

Las apps GTK 3 toman los colores del esquema `.colors` a través de Breeze GTK. Las apps GTK 4 con libadwaita solo admiten el color de acento y el modo oscuro, mediante el portal de apariencia.
