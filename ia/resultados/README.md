# Resultados

> Llegan con la fase K2 del [plan](../PLAN.md). Cada evaluación deja aquí su carpeta, fechada.

Cada carpeta, con el nombre `AAAA-MM-DD-modelo`, guarda:

| Archivo | Qué es |
|---|---|
| `respuestas.jsonl` | Las salidas crudas del modelo, una por caso, con `id` y `output` |
| `resumen.md` | La tabla de `evaluate.py`, con los casos que fallan |
| `resumen.json` | El mismo resumen y cada resultado, para recalcularlo en local |
| `entorno.md` | La fecha, la GPU, el modelo con su revisión y su SHA-256, la cuantización, el motor de inferencia con su versión, el SHA-256 de la suite, el prompt del sistema y la semilla |

Los pesos de los modelos no se guardan aquí: viven en Kaggle o en el registro de modelos. Las velocidades de las T4 solo sirven para comparar modelos entre sí; la que cuenta es la del PC, con `uriel bench`.
