# Registros de decisiones de arquitectura (ADR)

Un ADR guarda una decisión importante: el problema, las opciones, la elegida y por qué. Sirve para no rediscutir lo ya decidido y para saber cuándo conviene revisarlo.

## Índice

| Nº | Título | Estado | Fecha |
|---|---|---|---|
| [ADR-001](ADR-001-base-del-sistema.md) | Base del sistema | Aceptado | 21-12-2026 |
| [ADR-002](ADR-002-firma-de-imagenes.md) | Firma y verificación de las imágenes | Aceptado | 21-12-2026 |
| [ADR-003](ADR-003-licencias.md) | Licencias | Aceptado | 21-12-2026 |
| [ADR-004](ADR-004-uriel-coste-cero.md) | Uriel: proveedores y coste cero | Aceptado | 21-12-2026 |
| [ADR-005](ADR-005-custodio.md) | Custodio: la ruta de confianza en KWin | Aceptado | 21-12-2026 |
| [ADR-006](ADR-006-laboratorio-kaggle.md) | Laboratorio de IA en Kaggle | Aceptado | 21-12-2026 |
| [ADR-007](ADR-007-estilo-de-aplicaciones.md) | Estilo de las aplicaciones | Propuesto | 22-12-2026 |

**Estados posibles:** Propuesto → Aceptado o Rechazado. Más adelante, un ADR aceptado puede pasar a «Sustituido por ADR-NNN» u «Obsoleto». Un ADR aceptado no se reescribe: si la decisión cambia, se crea uno nuevo que lo sustituye.

## Plantilla

Copia este bloque en `docs/adr/ADR-NNN-titulo-corto.md`:

```markdown
# ADR-NNN · Título

- **Estado:** Propuesto
- **Fecha:** DD-MM-AAAA
- **Decide:** quién aprueba

## Contexto
Qué problema hay y qué restricciones lo rodean.

## Opciones
Las alternativas reales, cada una en una línea.

## Criterios
Qué se valora y cuánto pesa cada criterio.

## Comparación
Una tabla con las opciones y los criterios, y la justificación de cada puntuación.

## Decisión
Qué se elige y con qué reglas concretas.

## Consecuencias
Lo que se gana y lo que cuesta.

## Riesgos y mitigaciones
Qué puede salir mal y qué haremos si ocurre.

## Cuándo revisar esta decisión
Las señales que obligarían a reabrirla.

## Evidencias
Comandos, mediciones y fuentes, con su fecha.
```
