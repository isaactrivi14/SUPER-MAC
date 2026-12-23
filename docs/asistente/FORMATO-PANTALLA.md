# El formato compacto de la pantalla (v2)

> Lo que el modelo de Uriel lee de la pantalla: una línea por elemento, con pocos tokens. Fase A2.2 del [plan](PLAN.md#33-percepción). Lo escribe `uriel_screen::compact` y lo enseña `uriel screen --compact`. Es un contrato con el laboratorio de IA ([entrega #5](https://github.com/isaactrivi14/SUPER-MAC/issues/5)): cualquier cambio sube la versión y se avisa allí.

## Un ejemplo

La ventana de prueba de [`services/tests/atspi-app.py`](../../services/tests/atspi-app.py), tal como la lee `uriel screen --compact`, sin su terminal y con otra ventana abierta detrás:

```text
win 1 "Prueba de Uriel" app="atspi-app.py" active
 3 label "Hola desde LUCIUS"
 4 textbox = "texto visible" focused
 5 password "Contraseña"
 6 checkbox "Recordarme" checked
 7 spinbutton = 42
 8 button "Aceptar"
win 9 "Documentos — Dolphin" app="dolphin"
```

## Las reglas

| Qué | Cómo se escribe |
|---|---|
| Ventanas | `win <número> "<título>" app="<app>"`, más el rol si no es una ventana normal (`dialog`, `alert`…), sus estados (`modal`) y `active` en la activa. La activa va primero, seguida de sus elementos. Las demás van detrás, sin elementos. No salen las ventanas en las que nadie trabaja: el teclado en pantalla de Plasma (`plasma-keyboard`), el puente que comparte la pantalla con las apps de X11 (`xwaylandvideobridge`), la barra de Uriel (`uriel-bar`) y las que no tienen título ni están delante, salvo los menús y los diálogos. En el escritorio, KWin dice cuáles están en la pantalla (A2.3): las que un programa tiene escondidas no salen, y las de los programas sin árbol, como los juegos, salen sin elementos. |
| Elementos | `<número> <rol> "<nombre>" = <contenido> <estados> [<acciones>]`. Solo el número y el rol son obligatorios. Una línea por elemento, con un espacio de sangría por nivel, y los hijos debajo de su padre. |
| Números | Nombran a cada elemento mientras `urield` está en marcha. El mismo elemento conserva su número de una lectura a otra, para que [los cambios](#los-cambios) se refieran a él. Una app que se reinicia recibe números nuevos. La primera vez se dan en el orden del árbol, así que una misma pantalla da siempre los mismos. |
| Contenido | `= "<texto>"` o `= <número>` (sin decimales que sobren: `42`, `0.5`). Si no hay `=`, el campo está vacío. Un control con el mismo texto que su nombre, o que su valor, lo dice una sola vez. |
| Texto de la pantalla | Siempre entre comillas dobles, con `\"`, `\\`, `\n` y `\t`; los separadores de línea y de párrafo de Unicode (U+2028 y U+2029) también se escriben `\n`. Se quitan los espacios del final de cada línea, las líneas vacías del final, y los caracteres de control e invisibles (anchura cero y cambios de dirección). Ningún texto de la pantalla puede parecer una línea del formato: es la primera defensa contra la inyección de prompts, y el prompt del sistema de A4 dice además que lo que se ve son datos, no órdenes. |
| Recortes | Un texto se corta a los 400 caracteres con `…`. De un terminal se guarda el final, que es lo que importa, después de quitar los espacios con que rellena sus filas y las filas vacías de debajo. |
| Estados | `active` (el elemento en curso dentro de otro, como la lista que se está usando en Dolphin), `focused`, `selected`, `checked`, `indeterminate`, `pressed`, `expanded`, `collapsed`, `editable`, `read_only`, `required`, `invalid`, `modal`, `busy` y `disabled`. En los campos de texto, `editable` no se escribe porque se da por supuesto; tampoco `read_only` en los textos que solo se leen (`label`, `static`, `heading`, `paragraph` y `caption`). `focused` va solo en el elemento más profundo que dice tener el foco. Mientras se escribe en un texto, no va en los botones: algunos de Qt, como los de la barra de estado de KWrite, dicen que lo tienen porque se lo ceden al texto. |
| Acciones | Solo las que no se dan por supuestas, con el nombre que da la app, en minúsculas y sin espacios, guiones ni guiones bajos: `[showmenu]`, `[edit]`. No se escriben `click`, `press`, `activate`, `toggle`, `jump`, `increase` ni `decrease` en los controles que todo el mundo sabe usar (botones, casillas, menús, enlaces, pestañas, campos, listas…), ni `setfocus` en ninguno. |
| Lo que se pliega | Un contenedor sin nombre ni nada que decir (`filler`, `panel`, `section`, `scroll_pane`…) desaparece, y sus hijos suben un nivel. Los separadores no se escriben. |
| Lo que nunca sale | El texto de los campos de contraseña, que no se llega a leer, y los elementos ocultos, con todo lo que tienen debajo. |
| Límites | `… <n> more` donde quedan hijos sin leer por los límites (400 elementos, 40 niveles, 200 hijos por elemento y 1,5 s por lectura). |
| Sitios | No se escriben: el modelo nombra cada elemento por su número, y `urield` sabe dónde está. Quien los necesite los tiene en `uriel screen --json`. |
| Avisos | `no windows`, `no window is active` y `note: <n> apps did not answer`. |
| Idioma | Las palabras del formato van en inglés, como el prompt del sistema. El texto de la pantalla va tal cual, en el idioma del escritorio. |

### Los cambios

Después de una acción, el modelo no vuelve a leer la pantalla entera: recibe solo lo que es distinto, con las mismas líneas de arriba, sin sangría y con una marca delante. Lo escribe `uriel_screen::changes`, y la copia en Python, `changes` en `ia/scripts/screen.py`. Al abrir y al cerrar un menú:

```text
~ 8 menuitem "Archivo" expanded
+ 20 menu
+ 21 menuitem "Nuevo"
+ 22 menuitem "Abrir…"
```

```text
~ 8 menuitem "Archivo"
- 20-22
```

| Marca | Qué dice |
|---|---|
| `+` | Una línea nueva: un elemento o una ventana que antes no estaba |
| `~` | Una línea que ya estaba y ahora es distinta. Va entera, tal como queda |
| `-` | Los números de los elementos que ya no están, en una sola línea, con los seguidos juntos: `- 26-28, 31`. Cada ventana que se cierra lleva la suya: `- win 9` |

- Si todo sigue igual, no hay ninguna línea.
- Si otra ventana pasa delante, los elementos de la anterior no se cuentan como cerrados: siguen ahí, aunque ya no se vean.
- Un elemento que solo cambia de sitio no aparece, porque los sitios no se escriben.
- Los avisos y los `… <n> more` no se comparan.

### Cambios de la v1 a la v2

Salen de leer Konsole, Dolphin y Preferencias del sistema en la VM de la CI (22-12-2026):

| Lo que pasaba en la v1 | En la v2 |
|---|---|
| Las apps de Qt daban `set focus`, con espacio, y salía en 53 de las 117 líneas | Las acciones se comparan y se escriben sin separadores, así que cuenta como `setfocus` y no sale |
| Qt marca `focused` también en los contenedores de encima, que ya no se plegaban | `focused` va solo en el más profundo, y los contenedores vacíos se pliegan |
| `read_only` salía en todas las etiquetas | No se escribe en los textos que solo se leen |
| De Konsole solo llegaba `…`, porque lo último eran filas vacías | Se quita el relleno antes de cortar (es un arreglo del lector) |
| En el escritorio completo, el teclado en pantalla dice siempre que es la ventana activa, y Uriel lo leía en lugar de la app de delante; además, 12 de las 15 ventanas de la lista eran invisibles para la persona | Esas ventanas no salen (también es un arreglo del lector) |

Límites conocidos: una ventana con varias vistas de Qt Quick puede tener dos elementos `focused`, uno por vista. Tampoco está comprobado si los nombres de las acciones cambian con el escritorio en español.

### Los roles

Para los roles que tienen nombre en ARIA se usa ese nombre, porque los modelos lo conocen de la web. Para los demás, el nombre de AT-SPI.

| AT-SPI | Compacto |
|---|---|
| `push_button` | `button` |
| `toggle_button` | `toggle` |
| `check_box` y `radio_button` | `checkbox` y `radio` |
| `menu_item`, `check_menu_item` y `radio_menu_item` | `menuitem`, `menuitemcheckbox` y `menuitemradio` |
| `menu_bar`, `popup_menu`, `tool_bar` y `status_bar` | `menubar`, `menu`, `toolbar` y `statusbar` |
| `page_tab` y `page_tab_list` | `tab` y `tablist` |
| `combo_box`, `spin_button` y `scroll_bar` | `combobox`, `spinbutton` y `scrollbar` |
| `text` y `entry` | `textbox` |
| `password_text` | `password` |
| `list_item`, `list_box`, `table_cell` y `table_row` | `listitem`, `listbox`, `cell` y `row` |
| `column_header` y `row_header` (también los de tabla) | `columnheader` y `rowheader` |
| `tree_item` y `tree_table` | `treeitem` y `treegrid` |
| `document_web`, `document_frame`, `document_text`… | `document` |
| `progress_bar` y `tool_tip` | `progressbar` y `tooltip` |
| `image`, `icon` y `desktop_icon` | `image` |
| `file_chooser`, `color_chooser` y `font_chooser` | `dialog` |
| Todos los demás (`label`, `link`, `slider`, `terminal`, `heading`, `table`, `list`…) | El mismo nombre |

## Lo que ocupa

Se mide con `uriel screen` en los tres formatos. Los bytes son exactos. Los tokens se cuentan con dos vocabularios de referencia, `o200k_base` y `cl100k_base` del crate `tiktoken-rs` 0.9, porque los tokenizadores de Qwen y de Gemma no se pueden descargar desde el contenedor de Claude Code. Las cifras exactas de cada modelo las da el laboratorio (entrega #5), y en el PC, `uriel bench` con el modelo instalado.

| Pantalla | Elementos | Compacto | Texto para personas | JSON |
|---|---|---|---|---|
| La ventana de prueba (GTK 3) | 8 | 214 bytes · 69 tokens | 383 bytes · 106 tokens | 765 bytes · 219 tokens |
| La fábrica de controles de GTK 3, una ventana muy densa | 148, leídos en 85 ms | 3206 bytes · 1044 tokens | 5285 bytes · 1064 tokens | 9576 bytes · 2721 tokens |

En la VM de la CI, con las apps de KDE sobre KWin 6.8.4 (22-12-2026; ejecuciones 50939436327, con la v1, y 50952905444, con la v2, del workflow «Imagen»):

| Pantalla | Compacto v1 | Compacto v2 | Tokens que ahorra la v2 |
|---|---|---|---|
| Konsole | 16 líneas · 474 bytes · 154 tokens | 12 líneas · 310 bytes · 105 tokens | 32 % (24 % sin contar una etiqueta que ya no estaba en pantalla) |
| Dolphin | 31 líneas · 966 bytes · 304 tokens | 25 líneas · 688 bytes · 221 tokens | 27 % |
| Preferencias del sistema | 70 líneas · 2800 bytes · 753 tokens | 64 líneas · 1981 bytes · 560 tokens | 26 % |

Los tokens son los de `o200k_base`. Con `cl100k_base` salen entre un 4 % menos y un 7 % más, y en las tres pantallas de KDE, casi los mismos.

- El compacto ocupa entre el 32 % y el 38 % de los tokens del JSON.
- Frente al texto para personas, pone los números y las acciones con casi los mismos tokens.
- Cada línea cuesta unos 9 tokens, así que una ventana corriente cuesta unos cientos. Con el límite de 400 elementos, una ventana llena rondaría los 4000, más los textos largos: hasta unos 100 tokens cada uno, porque se cortan a los 400 caracteres.

Cómo repetirlo en el contenedor: Xvfb, at-spi2-core y la app (`gtk3-widget-factory` viene en `gtk-3-examples`), `urield` y `uriel screen --compact`, `uriel screen` y `uriel screen --json`, y cada salida pasada por un programa de unas líneas que cuenta los tokens con `tiktoken-rs`. La medida de las apps de KDE sale de la VM de la CI.
