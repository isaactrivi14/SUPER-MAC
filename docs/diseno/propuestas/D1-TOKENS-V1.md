# D1 · Migración de los tokens de Áurea v0 a v1

> Fase D1 del [plan de diseño](../PLAN.md). Escrita por Claude Code el 22-12-2026, durante la pausa de Antigravity, que la auditará a su vuelta. Espera la aprobación del responsable.

Este documento recoge el contrato de nombres entre los tokens y lo que los lee: el futuro generador del tema (E5), las comprobaciones y la vista previa. La regla de [AGENTS.md](../../../AGENTS.md#reglas-de-las-entregas) es que los valores pueden cambiar con las comprobaciones en verde, y que renombrar, quitar o reestructurar tokens necesita una entrega.

## Resumen

| Qué | Cuántos | Efecto en el contrato |
|---|---:|---|
| Tokens renombrados o quitados | 0 | Ninguno: todo lo que leía v0 sigue existiendo |
| Tokens nuevos | 98 por tema | Se añaden; nada de lo que existe cambia de forma |
| Valores cambiados | 48 en Día | Solo valores, con los 172 pares en verde |
| Archivos nuevos | 2 | `luz-pura-dia.tokens.json` y `luz-pura-noche.tokens.json`, el perfil de alto contraste |

## Tokens nuevos

| Grupo | Tokens | Para qué |
|---|---|---|
| `palette.acento.<acento>.*` | 8 por acento: `dia`, `dia-encima`, `dia-pulsado`, `dia-suave` y lo mismo para `noche` | Los cinco acentos de v1 (Celeste, Rosa, Violeta, Grafito y Oro) |
| `color.accent-option.<acento>.*` | 7 por acento: `base`, `fill`, `fill-hover`, `fill-pressed`, `subtle`, `text` y `on-fill` | Los cinco acentos en cada tema; `color.accent.*` es el elegido |
| `color.surface.veil` y `material.veil.*` | 1 y 5 | Velo, el material por defecto |
| `material.solid.*` | 5 | Sólido, el material opaco |
| `palette.ventana.maximizar.*` | `luz` y `aro` | La luz celeste de maximizar |
| `radius.card`, `radius.notification`, `radius.widget` y `radius.dock-item` | 4 | Radios concéntricos |
| `typography.clock`, `window-title`, `section`, `lux` y `control` | 5 | La escala tipográfica completa |
| `opacity.disabled` | 1 | Estado desactivado |

## Valores que cambian

| Qué | v0 | v1 |
|---|---|---|
| Texto principal y secundario de Día | #1B1A2B y #5A5970 | #16181F y #545A69 |
| Texto principal y secundario de Noche | #EEF0FA y #A7ADC8 | #F4F2FA y #B9B4CC |
| Acento por defecto (`color.accent.*`, enlaces y foco) | Celeste 600 (#3A6BF0) en Día y Celeste 300 (#8EB0FF) en Noche | El Celeste de v1: #2459D6 en Día y #8FB1FF en Noche |
| Selección | Alba (#ECE7FF) y Selección (#26315F) | El fondo suave del acento: #E3EBFC y #1C2A52, con el texto principal |
| Cristal (`color.surface.glass`) | Nube y Bóveda al 72 %, 32 px y saturación de 130 % | Día al 70 % y Noche al 72 %, 26 px y 190 % |
| Cristal denso (`color.surface.glass-thick`) | Al 86 %, 40 px y 130 % | Día al 88 % y Noche al 90 %, 32 px y 180 % |
| Luces de las ventanas | #D9958A, #E2C27E y Celeste 300 (#8EB0FF) | #F26D7D, #F2C66D y #64B5F6, con aros nuevos para 3:1 |
| `radius.window`, `radius.menu` y `radius.dock` | 12, 10 y 24 px | 20, 12 y 28 px |
| Capas, separadores, velo de diálogos y sombras de Día | Con la tinta de v0 | Con la tinta de v1, mismas opacidades |

## Perfiles

- **Esencial** añade Velo a las superficies que vuelve opacas.
- **Luz pura** es nuevo. Es un archivo por tema porque sus colores cambian en sentido contrario en Día y en Noche. Solo cambia tokens que ya existen, y la herramienta lo comprueba.

## Qué hay que tener en cuenta al construir

- **El generador E5** lee `color.accent.*` como hasta ahora. Para ofrecer los cinco acentos en Ajustes, lee `color.accent-option.*`. Para Esencial y Luz pura genera esquemas aparte.
- **KWin** tiene un solo desenfoque para todo el escritorio: el generador escribe en `[Effect-blur]` el del material elegido.
- **La comprobación** pasa de cuatro combinaciones a seis. [AGENTS.md](../../../AGENTS.md#comprobaciones) aún dice «cuatro»: el cambio de esa palabra espera el visto bueno del responsable.
