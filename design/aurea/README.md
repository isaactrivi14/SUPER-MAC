# Áurea v0: tokens de diseño

> Fase 0 · Génesis — entregable 5. Última revisión: 21-12-2026.

> **Novedad:** [Áurea v1 «Luz y cristal»](v1/README.md) es la propuesta de diseño de la Fase 1, con cristal en todo el sistema, iconos y Cielos en 3D y cuatro acentos. Hasta que se apruebe, estos tokens v0 siguen siendo la fuente de verdad.

Áurea es el lenguaje de diseño de LUCIUS. Sus decisiones visuales (colores, tipografía, radios, espaciado, sombras, desenfoque y movimiento) viven aquí como **tokens**: valores con nombre que leen todas las piezas del sistema. Si cambia un token, cambian el tema de Plasma, la decoración de las ventanas, el shell y las apps a la vez.

## Archivos

| Archivo | Contenido |
|---|---|
| [`tokens/core.tokens.json`](tokens/core.tokens.json) | Primitivos compartidos: paleta, tipografía, radios, espaciado, tamaños, materiales, movimiento y transiciones. |
| [`tokens/dia.tokens.json`](tokens/dia.tokens.json) | Tema **Día**: colores con función (fondo, texto, acento, estados…) y sombras. |
| [`tokens/noche.tokens.json`](tokens/noche.tokens.json) | Tema **Noche**: las mismas rutas que Día, con otros valores. |
| [`tokens/esencial.tokens.json`](tokens/esencial.tokens.json) | Perfil **Esencial**, que también aplica «Reducir transparencia»: cristal opaco, sin desenfoque y movimiento más simple. |
| [`contrast.json`](contrast.json) | Los 100 pares de colores cuyo contraste se comprueba. |
| [`CONTRASTE.md`](CONTRASTE.md) | Informe de contraste, generado por la herramienta. |
| [`preview.html`](preview.html) y [`preview/`](preview/) | Vista previa visual, generada a partir de los tokens, y sus capturas. |

## Vista previa

Estos escritorios de muestra se construyen solo con los tokens. Son maquetas: los cielos del fondo y los iconos son provisionales, y Cénit, Nimbo y Lux aún no son el software final.

![Áurea Día: Cénit, un menú de cristal, una ventana de Arca, una notificación de Uriel y Nimbo](preview/dia.png)

![Áurea Noche: la misma escena en oscuro, con Lux abierto sobre la ventana](preview/noche.png)

Para regenerar la página, ejecuta `python3 tools/preview_tokens.py` desde la raíz del repositorio y abre `design/aurea/preview.html` en un navegador. Las capturas de `preview/` son del 21-12-2026 y se tomaron con Chromium a partir de esa página.

## Cómo está organizado

- **Formato:** DTCG 2025.10, la primera versión estable del estándar del W3C Design Tokens Community Group. Los colores son objetos sRGB (`components`, `alpha` y `hex`), las medidas y duraciones llevan su unidad (`{"value": 12, "unit": "px"}`) y las referencias se escriben `{ruta.del.token}`.
- **Capas:** `palette.*` contiene los colores con su nombre de Áurea (Perla, Tinta suave, Celeste 600…). Los tokens con función (`color.text.primary`, `color.accent.fill`…) apuntan a la paleta. Las piezas del sistema usan solo los tokens con función.
- **Nombres:** en kebab-case. Los de la paleta van en español, porque son los nombres propios de Áurea; los de función, en inglés, como el código.
- **Combinación:** `core` + un tema (`dia` o `noche`) + un perfil opcional (`esencial`), en ese orden. Día y Noche definen exactamente las mismas rutas, así que cambiar de tema es cambiar de archivo.

## Cómo comprobarlo

Desde la raíz del repositorio, en tu PC o en el contenedor de Claude Code (solo hace falta Python 3.9 o posterior):

```bash
python3 tools/check_contrast.py
```

Si todo va bien, verás una línea por combinación de tema y perfil con «0 failed», después `Theme parity: ok`, y el comando termina con código 0. La herramienta:

- valida la estructura de cada token y resuelve todas las referencias; falla si una referencia apunta a un token que no existe, si hay ciclos o si los tipos no coinciden;
- comprueba que Día y Noche tienen las mismas rutas;
- calcula el contraste de cada par según WCAG 2.2 y compone los colores translúcidos sobre su fondo.

Para regenerar el informe: `python3 tools/check_contrast.py --markdown > design/aurea/CONTRASTE.md`.

## Resultados del 21-12-2026

| Tema · perfil | Tokens | Pares | Fallos | Margen más justo |
|---|---:|---:|---:|---|
| Día · Estándar | 239 | 100 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Día · Esencial | 239 | 100 | 0 | 4,52:1 (mín. 4,5): texto dorado sobre el fondo hundido |
| Noche · Estándar | 239 | 100 | 0 | 3,02:1 (mín. 3): texto secundario sobre cristal con el peor fondo |
| Noche · Esencial | 239 | 100 | 0 | 5,07:1 (mín. 4,5): texto del Estudio Código sobre la superficie elevada |

- **Validación independiente:** Terrazzo 2.11, un analizador del formato DTCG, lee las cuatro combinaciones con 0 errores y 0 avisos.
- **Pruebas de la herramienta:** `tools/test_check_contrast.py` rompe los tokens a propósito de siete maneras: una referencia inexistente, un `hex` que no coincide, un ciclo, una referencia de otro tipo, un par que apunta a un token que no existe, un contraste bajo y un token que falta en un solo tema. La herramienta detecta las siete, y además el test comprueba que los tokens publicados pasan. Se ejecuta con `python3 -m unittest discover -s tools -v`, y pasa con Python 3.9, 3.11 y 3.13.

## Reglas de uso

El contraste impone estas reglas; las piezas del sistema deben respetarlas:

1. **Oro aureola** (#C9A54C) es solo decorativo (2,2:1 sobre Perla): halos, logotipo y destellos. Para texto dorado se usa `color.text.gold`.
2. **Colores de prisma:** en Día son acentos decorativos. Para el texto y los iconos de un Estudio se usa `color.prism.<estudio>.text`, que es la misma tonalidad, más oscura.
3. **Aviso de marca** (#D99A00): en Día, solo como relleno con texto oscuro. Los iconos de aviso usan `color.state.warning.solid`.
4. **Cristal:** el texto principal se lee sobre cualquier fondo. El texto secundario sobre cristal normal es solo para información no esencial. Menús, notificaciones y diálogos usan cristal denso (`color.surface.glass-thick`), que cumple 4,5:1 con texto secundario sobre cualquier fondo.
5. **Texto desactivado:** WCAG no le exige contraste, así que nunca se usa para información.
6. **Controles:** todo control interactivo tiene un borde o un relleno de al menos 3:1 con su entorno, y un área mínima de 24 × 24 px.

## Decisiones de diseño

- **Celeste:** la paleta del prompt maestro se respeta tal cual, y los derivados cubren lo que la marca no alcanza. El texto blanco sobre Celeste #4C7DFF solo llega a 3,7:1, así que los botones usan Celeste 600 (#3A6BF0, 4,6:1) y los enlaces, Celeste 700 (#2F5FE0, 5,2:1 sobre Perla).
- **Variantes de prisma para texto:** mantienen la tonalidad OKLCH y bajan la luminosidad hasta superar 4,6:1 sobre Perla, Nube y Marfil.
- **Muelles:** cada uno se define por su periodo (`response`) y su amortiguamiento, como en las herramientas de diseño. La rigidez y la amortiguación se calculan con k = (2π / response)² y c = 4π · amortiguamiento / response. Se asientan en unos 248 ms (suave), 185 ms (ágil) y 346 ms (rebote), dentro de los tiempos de Áurea.
- **Tipografía:** Inter 4, variable, con eje óptico automático. El espaciado entre letras sigue las métricas dinámicas de Inter. Como esas métricas son de Inter 3, se revisarán a ojo en la Fase 1 con el eje óptico activo.
- **Esquinas continuas:** los radios se dibujan como superelipse, con un suavizado de 0,6. KWin y Qt dibujan arcos circulares, así que la superelipse llega con Éter en la Fase 2. Hasta entonces se usa el arco normal con el mismo radio.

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
| `color.state.*.text` | `ForegroundPositive`, `ForegroundNeutral` y `ForegroundNegative` |
| `color.surface.glass` y `material.glass.*` | Tema de Plasma (SVG de paneles) y efecto de desenfoque de KWin; la equivalencia entre px y la intensidad de KWin se calibra en la Fase 1 |
| `radius.window`, `shadow.window.*` y `color.window-control.*` | Decoración de ventanas Áurea |
| `typography.body`, `typography.caption` y `typography.code` | Tipos de letra de Plasma: General (Inter 10,5 pt), Pequeña (Inter 9 pt) y Ancho fijo (JetBrains Mono 10 pt) |
| `motion.*` | Velocidad de las animaciones de KWin ahora; motor Éter en la Fase 2 |

Las apps GTK 3 toman los colores del esquema `.colors` a través de Breeze GTK. Las apps GTK 4 con libadwaita solo admiten el color de acento y el modo oscuro, mediante el portal de apariencia.
