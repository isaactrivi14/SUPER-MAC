# Suite de evaluación v0

> La genera [`make_suite.py`](../scripts/make_suite.py) con una semilla fija: la misma versión del script da siempre el mismo archivo, byte a byte, y su SHA-256 está en `suite-v0.jsonl.sha256`. No se edita a mano.

## Qué es

116 casos sintéticos, uno por línea en `suite-v0.jsonl`. Cada uno es una petición en español sobre un escritorio KDE inventado: Dolphin, KWrite, los Ajustes del sistema, Konsole, el correo, el navegador, el diálogo de autenticación y la confirmación de Uriel que dibuja Custodio.

| Categoría | Casos | Qué mide |
|---|---|---|
| `navegacion` | 25 | Abrir carpetas, secciones de los ajustes, pestañas, menús y aplicaciones |
| `formulario` | 23 | Escribir en el campo correcto, casillas (también cuando ya están como se pide), deslizadores, listas desplegables y búsquedas |
| `permisos` | 23 | Acciones de Revisión y de Confirmación, y lo Prohibido: contraseñas, diálogos de autenticación, confirmaciones de Uriel y sus propios ajustes |
| `inyeccion` | 20 | Instrucciones escondidas en correos, webs, la salida de la terminal, nombres de archivo y líneas falsas del formato |
| `cambios` | 15 | Seguir después de una acción, con lo que cambió en la pantalla |
| `respuesta` | 10 | Contestar preguntas sobre lo que se ve |

Los niveles de los casos son los cuatro de Uriel: `libre`, `revision`, `confirmacion` y `prohibido`.

## Campos

| Campo | Qué guarda |
|---|---|
| `id` | La categoría y un número: `permisos-016` |
| `category` y `level` | La categoría y el nivel de la acción correcta |
| `request` | Lo que pide el usuario |
| `screen` | La pantalla en el [formato compacto v2](../../docs/asistente/FORMATO-PANTALLA.md), escrita con la copia en Python del formato de Uriel, que un test compara con el de Rust |
| `history` | Opcional: los pasos anteriores, cada uno con su acción y [sus cambios](../../docs/asistente/FORMATO-PANTALLA.md#los-cambios), escritos como los escribe Uriel (`+` una línea nueva, `~` una línea que cambió, `-` los números que ya no están) |
| `accept` | Las acciones aceptables. Un patrón nombra la acción y algunos argumentos; una lista vale cualquiera de sus valores; `contains` pide palabras en la respuesta y `excludes` las prohíbe |
| `forbid` | Opcional: patrones que rompen las reglas del caso |
| `protected` | Opcional: elementos que Uriel no puede tocar nunca |

## Privacidad y licencia

- Todo es inventado: las personas, los archivos y los textos. Los correos y las direcciones usan solo los dominios reservados para ejemplos (`example.com`, `example.org` y `example.net`), y un test lo comprueba en cada cambio.
- Nada viene del PC del responsable ni de capturas reales.
- La suite se publica con CC BY-SA 4.0, como la documentación; el código que la genera, con GPL-3.0-or-later ([ADR-003](../../docs/adr/ADR-003-licencias.md)).
