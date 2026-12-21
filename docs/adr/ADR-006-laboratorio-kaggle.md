# ADR-006 · Laboratorio de IA en Kaggle

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto, que pidió que Gemini, desde Antigravity, se encargue de Kaggle para preparar con GPUs en la nube la IA local que usará LUCIUS.

## Contexto

- Uriel usa modelos locales y gratuitos ([ADR-004](ADR-004-uriel-coste-cero.md)). Para elegirlos y mejorarlos hacen falta GPUs: hay que medir la calidad de cada candidato con las tareas de Uriel, preparar la suite de evaluación de la fase A4 y, si compensa, afinar un modelo pequeño para el formato de pantalla y de herramientas de Uriel ([plan del asistente](../asistente/PLAN.md#76-el-modelo-más-eficiente)).
- Ni el contenedor de Claude Code ni la CI tienen GPU, y todavía no hay datos del PC del responsable.
- Kaggle Notebooks ofrece GPUs gratis. Según guías de terceros consultadas el 21-12-2026, hoy son dos NVIDIA T4, con una cuota semanal que Kaggle no fija en su documentación (se citan unas 30 horas), sesiones de hasta 12 horas y la cuenta verificada por SMS para usar aceleradores. Kaggle tiene una CLI que lanza notebooks y recoge sus resultados desde un repositorio.

## Decisión

Un laboratorio de IA en Kaggle, en el carril de Antigravity ([AGENTS.md](../../AGENTS.md#quién-hace-qué)), con su código en `ia/` y estas reglas:

1. **Es un laboratorio, no un proveedor.** Uriel nunca llama a Kaggle. Lo que sale de allí (resultados, conjuntos de evaluación y modelos) se usa en el PC, con Ollama u otro servidor local. ADR-004 no cambia.
2. **Gratis o nada.** Solo la capa gratuita: si se acaba la cuota, se espera a que se renueve. Nada que pida una tarjeta de crédito.
3. **Sin datos del PC del responsable.** Nunca suben capturas, árboles de pantalla, conversaciones ni métricas de un PC real: solo datos sintéticos o públicos, con una licencia compatible.
4. **Privado y reproducible.** Los notebooks de Kaggle son privados. El código vive en el repositorio, con las versiones fijadas, las semillas y el modelo de partida anotados.
5. **Credenciales fuera del repositorio.** El token de la API de Kaggle vive solo en el PC del responsable, y `kaggle.json` está en `.gitignore`.
6. **Licencias.** Los modelos de partida y los datos se eligen con licencias que permitan afinarlos y redistribuirlos, y la licencia de cada modelo derivado se anota con él. Los pesos y los datos grandes viven en Kaggle o en un registro de modelos, no en el repositorio.
7. **Evidencia antes de cambiar Uriel.** Cada resultado se registra con la fecha, la GPU, el modelo y la versión del código. Las GPUs de Kaggle no son las del PC: su velocidad sirve para comparar modelos, no para prometer tiempos. Un modelo solo entra en la lista blanca de Uriel después de medirlo en el PC con `uriel bench` y con la suite de A4.

## Consecuencias

- **A favor:** se mide la calidad de los modelos sin esperar al PC; hay un camino hacia un modelo afinado para Uriel, y todo a coste 0.
- **En contra:** la cuota es limitada y puede cambiar; el desarrollo depende de un servicio de terceros, aunque el producto no; y afinar puede no compensar, así que el plan del laboratorio lo mide antes de invertir en ello.
- **Entregas**, como incidencias de GitHub con la etiqueta `entrega` ([AGENTS.md](../../AGENTS.md#comunicación-y-auditorías)): Claude Code pasa el formato de la pantalla (A2) y el esquema de las herramientas (A4); Antigravity devuelve los resultados y los modelos, y Claude Code cambia la lista blanca y la configuración de Uriel.

## Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Solo la GPU del PC del responsable | Todavía no está disponible, y una sola GPU limita cuántos modelos se pueden comparar |
| Google Colab gratuito | Es un plan B razonable si falla Kaggle, pero su capa gratuita no garantiza GPU |
| GPUs de pago en la nube | Incumple el coste cero |
