# ADR-003 · Licencias

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto (pregunta 3 de la Fase 0)

## Contexto

LUCIUS mezcla código propio, diseño (tokens, iconos, fondos y sonidos), documentación y componentes de terceros: Fedora, KDE y Universal Blue. Sus licencias deben:

- dejar que cualquiera use, estudie, modifique y redistribuya LUCIUS;
- mantener abiertas las versiones modificadas que se distribuyan;
- ser compatibles con KDE Plasma y KWin, la base del escritorio, que usan sobre todo GPL-2.0-or-later y LGPL-2.1-or-later;
- servir también para el arte y los textos.

## Opciones

| Para | Opciones reales |
|---|---|
| El código | GPL-3.0-or-later · GPL-2.0-or-later · una licencia permisiva (MIT o Apache-2.0) |
| El diseño y la documentación | CC BY-SA 4.0 · CC BY 4.0 · CC0 |

## Decisión

| Qué | Licencia | Texto |
|---|---|---|
| Código: herramientas, imagen, tests y CI | GPL-3.0-or-later | [LICENSE](../../LICENSE) y [LICENSES/GPL-3.0-or-later.txt](../../LICENSES/GPL-3.0-or-later.txt) |
| Diseño, documentación y prompts | CC BY-SA 4.0 | [LICENSES/CC-BY-SA-4.0.txt](../../LICENSES/CC-BY-SA-4.0.txt) |
| Componentes de terceros | La suya | Cada paquete de la imagen trae la suya. Las fuentes (Inter y JetBrains Mono, con licencia SIL OFL 1.1) y el controlador de NVIDIA se añadirán a `LICENSES/` cuando entren en la imagen. |

**Por qué:**

- **GPL-3.0-or-later** es copyleft: quien distribuya un LUCIUS modificado debe publicar sus cambios con la misma licencia. Se puede combinar con el código GPL-2.0-or-later y LGPL de KDE, y añade una cláusula de patentes. Una licencia permisiva permitiría derivados cerrados, lo contrario de lo que buscamos.
- **CC BY-SA 4.0** aplica la misma idea al arte y a los textos. Creative Commons la declaró compatible en un sentido con GPLv3 en 2015, así que el diseño puede entrar en archivos de tema generados con licencia GPL.

**Reglas:**

1. Cada archivo tiene su licencia y su copyright declarados en formato [REUSE](https://reuse.software), mediante [REUSE.toml](../../REUSE.toml). La CI lo comprueba con `reuse lint`.
2. Los archivos de código nuevos llevan una cabecera SPDX con el identificador `GPL-3.0-or-later`.
3. El copyright es de «los autores de LUCIUS»: cada persona conserva el de lo que aporta y no hay que firmar ningún acuerdo de cesión.
4. Las licencias cubren los derechos de autor, no la marca. El nombre «LUCIUS» y su logotipo se comprueban como marca antes del lanzamiento público (supuesto S9 de la [visión](../VISION.md)).

## Consecuencias

- No se puede incorporar código con licencia GPL-2.0-only, que es incompatible con GPLv3. Hay que revisarlo antes de reutilizar código de terceros.
- Los recursos de Apple y Microsoft (fuentes, iconos, fondos y sonidos) quedan excluidos siempre, como ya decía el prompt maestro.

## Cuándo revisar esta decisión

- Si una pieza importante que queramos reutilizar solo existe con una licencia incompatible.
- Antes del lanzamiento público (Fase 7), con la revisión legal de códecs y marcas.

## Evidencias

- `reuse lint` 6.3.0, el 21-12-2026: el repositorio cumple la especificación REUSE 3.3, con 28 de 28 archivos con licencia y copyright.
- El texto de la GPL-3.0 es el oficial de la FSF (SHA-256 `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986`). El de CC BY-SA 4.0 procede de la lista de licencias de SPDX (paquete npm `spdx-license-list` 6.12.0).
