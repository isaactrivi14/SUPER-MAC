# ADR-004 · Uriel: proveedores y coste cero

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto (pregunta 1 del [plan del asistente](../asistente/PLAN.md#pregunta-1-coste-cero-o-claude))

## Contexto

La sección 11.2 del prompt maestro pedía un Uriel agnóstico de modelo, con Claude por defecto. La [especificación del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md), del 21-12-2026, pone dos condiciones por encima de todo:

- **Coste cero:** solo modelos gratuitos, locales o de planes gratuitos, y nunca un modelo o un endpoint de pago.
- **Calidad lo más cercana posible a Skydive**, aprovechando que el sistema es nuestro: el modelo recibe el árbol de la interfaz y gasta el mínimo de tokens.

La API de Claude se factura aparte de la suscripción Pro o Max (supuesto S11 de la [visión](../VISION.md)), así que «Claude por defecto» choca con la primera condición. Al aprobar el plan, además, pediste que Uriel vea y maneje la pantalla en tiempo real, lo más rápido posible, con un modelo local eficiente.

## Opciones

- **A.** Coste cero estricto: ruta sin IA, modelos locales y nube gratuita opcional, sin ninguna opción de pago.
- **B.** Coste cero por defecto, con Claude como proveedor de pago aparte, apagado y con presupuesto.
- **C.** Claude por defecto, como decía el prompt maestro.

## Criterios

| Criterio | Peso | Por qué |
|---|---|---|
| Cumple la especificación | Obligatorio | El coste cero «manda sobre todo lo demás» |
| Privacidad | Alto | Lo que Uriel ve de tu pantalla no debería salir de tu red |
| Latencia | Alto | El tiempo real pide respuestas rápidas, sin colas en servidores ajenos |
| Calidad | Alto | Lo más cerca posible de Skydive |
| Sencillez | Medio | Menos proveedores, menos código y menos superficie de ataque |

## Comparación

| | A | B | C |
|---|---|---|---|
| Cumple la especificación | Sí | No: existe una opción de pago | No |
| Privacidad | Alta: local por defecto | Alta mientras Claude esté apagado | Media: la pantalla va a la nube |
| Latencia | La de tu PC, sin depender de internet | Como A, salvo con Claude | La de la red y del servidor |
| Calidad | Depende de tu PC; la compensan el árbol de interfaz y las habilidades aprendidas | La mejor, con Claude | La mejor |
| Sencillez | Alta | Media | Media |

## Decisión

**A**, con estas reglas:

1. **Cascada:** sin IA (comandos frecuentes y habilidades aprendidas) → local (por defecto) → nube gratuita (opcional y apagada).
2. **Lista blanca:** solo se usan los modelos de la lista blanca de la configuración; cualquier otro se rechaza. En el código no existe ningún proveedor de pago ni ningún interruptor para activarlo.
3. **Local quiere decir local.** El servidor de modelos tiene que estar en tu PC o en tu red: direcciones de loopback, privadas (10.0.0.0/8, 172.16.0.0/12 y 192.168.0.0/16), de enlace local o IPv6 privadas (fc00::/7). Un nombre de host vale si todas sus direcciones lo son, y la conexión va a la dirección comprobada, sin pasar por ningún proxy.
4. **Sin los modelos «cloud» de Ollama.** Ollama reenvía a sus servidores los modelos cuya etiqueta es `cloud` o termina en `-cloud` (por ejemplo, `gpt-oss:120b-cloud`). Uriel rechaza cualquier modelo cuya etiqueta contenga `cloud`, aunque esté en la lista blanca.
5. **Sin TLS hasta A6.** En A1 solo hay HTTP hacia tu red. HTTPS llega con la nube gratuita, con rustls.
6. **Nube gratuita (A6):** Gemini, solo con la clave de un proyecto sin facturación y con modelos que tengan plan gratuito; OpenRouter, solo `openrouter/free` o los modelos que terminan en `:free`, con `data_collection: "deny"`. Hay contadores por minuto y por día, y cerca del límite vuelve al modelo local y lo dice. Nunca recibe las apps excluidas ni los campos seguros, y el indicador avisa mientras se usa.
7. **Proveedor simulado (mock)** para las pruebas sin red.
8. **Tiempo real:** el modelo se precarga al empezar, cada respuesta mide el primer token y los tokens por segundo, y `uriel bench` mide en tu PC los modelos instalados de la lista para elegir el más rápido.
9. **Claude sigue en LUCIUS como app:** Claude Code en el Estudio Código, con tu suscripción. Uriel puede abrirlo como cualquier otra app, pero no le manda tareas por su cuenta.
10. **Métricas:** cada respuesta anota el proveedor, el modelo, los tokens, la latencia y el coste (siempre 0), sin el texto de la conversación.

## Consecuencias

- Uriel es gratis y privado por defecto: lo que ve de tu pantalla no sale de tu red.
- La calidad depende de tu PC. La compensan el árbol de interfaz (el modelo no tiene que adivinar dónde está cada botón), la ruta sin IA, las habilidades aprendidas y la suite de evaluación de A4.
- Sin tarjeta gráfica, cada paso tarda segundos. Con la ruta sin IA y las habilidades aprendidas, muchas tareas no necesitan el modelo.
- El prompt maestro (secciones 2, 8, 11 y 16), la visión (línea 8 y supuesto S11) y la [arquitectura](../ARQUITECTURA.md) cambian para reflejarlo.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Los modelos locales no llegan a la calidad de Skydive | Árbol de interfaz, enrutado por dificultad, especialistas opcionales y la suite de evaluación para elegir |
| Tu PC no tiene una tarjeta gráfica suficiente | Modelos pequeños, el servidor en otro PC de tu red o la nube gratuita, si la activas |
| Ollama cambia cómo nombra sus modelos en la nube | Manda la lista blanca; la regla de `cloud` es una segunda barrera y se revisa con cada versión |
| Las condiciones de la nube gratuita cambian | Apagada por defecto; se releen antes de A6 y antes de publicar LUCIUS |

## Cuándo revisar esta decisión

- Si la suite de evaluación muestra que ningún modelo local alcanza una tasa de éxito aceptable en tu PC.
- Si desaparecen los planes gratuitos o cambian sus condiciones de datos.
- Si decides admitir proveedores de pago: haría falta un ADR nuevo que sustituya a este.

## Evidencias

- [Especificación del asistente](../../prompts/LUCIUS_PROMPT_ASISTENTE_IA.md), secciones 4 y 5 (21-12-2026).
- [Plan del asistente](../asistente/PLAN.md#37-proveedores-y-coste-cero), sección 3.7, con las fuentes sobre Gemini y OpenRouter (consultadas el 21-12-2026).
- Los modelos «cloud» de Ollama, según informes de desarrolladores, porque su documentación no se abre desde el entorno de Claude Code: [ollama/ollama#16314](https://github.com/ollama/ollama/issues/16314) y [pydantic/pydantic-ai#10032](https://github.com/pydantic/pydantic-ai/issues/10032) (21-12-2026).
