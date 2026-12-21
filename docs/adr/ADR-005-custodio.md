# ADR-005 · Custodio: la ruta de confianza en KWin

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto (pregunta 4 del [plan del asistente](../asistente/PLAN.md#pregunta-4-custodio-dentro-de-kwin))

## Contexto

La sección 3 de la [especificación del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md) exige una ruta de confianza:

- El input del agente va marcado como sintético y nunca puede aprobar un diálogo del sistema.
- Cualquier input físico pausa al agente al instante.
- El Stop y la pausa viven fuera del agente, para que funcionen aunque su servicio se cuelgue.
- Los diálogos de confirmación los dibuja el compositor y solo aceptan input de dispositivos físicos.

En LUCIUS el compositor es KWin, solo con Wayland ([ADR-001](ADR-001-base-del-sistema.md)). Solo KWin sabe de dónde llega cada evento: el ratón y el teclado físicos entran por libinput, y el input emulado, por EIS (libei). Ni las apps ni el modelo pueden saberlo ni falsearlo.

## Opciones

- **A.** Un complemento propio de KWin, compilado contra la versión exacta de KWin de la imagen.
- **B.** Parchear KWin y construir nuestro propio paquete.
- **C.** Nada dentro de KWin: el portal RemoteDesktop y diálogos normales.

## Criterios

| Criterio | Peso |
|---|---|
| Cumple la ruta de confianza | Obligatorio |
| Funciona aunque `urield` se cuelgue | Alto |
| Mantenimiento con cada versión de KWin | Alto |
| Cambios fuera de nuestro código | Medio |

## Comparación

| | A | B | C |
|---|---|---|---|
| Ruta de confianza | Sí | Sí | No: una app o el agente podrían imitar o aprobar un diálogo |
| Independiente de `urield` | Sí | Sí | No |
| Mantenimiento | Medio: la API interna de KWin cambia entre versiones | Alto: un fork de KWin | Bajo |
| Cambios fuera de nuestro código | Ninguno | Un paquete de KWin propio | Ninguno |

## Decisión

**A**, con estas reglas:

1. Custodio vive en `eter/custodio`, en C++, y se compila contra las cabeceras del KWin de la imagen. La CI lo recompila y lo prueba con cada actualización de la base que propone Renovate.
2. **Físico** es lo que llega por libinput desde un dispositivo real. **Emulado** es lo que llega por EIS. Los dispositivos virtuales, como los creados con uinput, nunca cuentan como físicos para confirmar.
3. Cualquier input físico durante una sesión pausa al agente y descarta el input emulado en cola. Lo paran Esc dos veces en menos de un segundo, el botón Stop o el atajo de sesión.
4. El indicador, el Stop y los diálogos de confianza los dibuja KWin. Las ventanas protegidas (polkit, KWallet, la pantalla de bloqueo, los diálogos de confianza y los ajustes de Uriel) no reciben input emulado.
5. `urield` y Custodio hablan por una interfaz D-Bus pequeña. Custodio no necesita a `urield` para pausar ni para parar.
6. Lo que sirva a todo KDE, como marcar el input emulado o dar la geometría de las ventanas a la accesibilidad, se propone a KDE.

## Consecuencias

- La ruta de confianza no depende de las apps ni del modelo, y el Stop funciona aunque `urield` se cuelgue.
- Hay código C++ que mantener contra una API interna que cambia: cada versión nueva de KWin puede pedir ajustes.
- El escritorio remoto y el ratón remoto de KDE Connect también son input emulado, así que no pueden aprobar las confirmaciones de Uriel.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Una versión nueva de KWin rompe Custodio | Base fijada por digest, la CI lo recompila y lo prueba, y Renovate avisa de cada versión |
| Un dispositivo uinput con permisos de usuario parece físico | Custodio no acepta dispositivos virtuales para confirmar |
| Un error en Custodio afecta a KWin | Un complemento pequeño y revisado, con pruebas en una sesión virtual de KWin |

## Cuándo revisar esta decisión

- Si KDE incorpora algo equivalente, como marcar el input emulado o diálogos de confianza propios.
- Si mantener el complemento cuesta más de lo previsto en A3.

## Evidencias

- [Especificación del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md), sección 3.
- [Plan del asistente](../asistente/PLAN.md#35-control-y-ruta-de-confianza-custodio), sección 3.5.
- [kwin-mcp](https://pypi.org/project/kwin-mcp/), leído el 21-12-2026: input por el EIS de KWin y sesiones virtuales de KWin para las pruebas.
