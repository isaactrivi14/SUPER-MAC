# Notebooks de Kaggle

> Llegan con la fase K2 del [plan](../PLAN.md). Hasta entonces, esta carpeta solo guarda las reglas.

- Los notebooks son **privados** en Kaggle y se guardan aquí sin salidas.
- Leen la suite desde el dataset privado de Kaggle, que es una copia de [`datasets/`](../datasets/README.md) con el mismo SHA-256, y construyen los mensajes con `ia/scripts/prompt.py`, como los tests.
- Escriben las respuestas en un JSONL con `id` y `output`, y las puntúa `ia/scripts/evaluate.py`, igual en Kaggle que en local.
- El token de Kaggle vive en los secretos de Kaggle, nunca en el repositorio ni en el chat ([ADR-006](../../docs/adr/ADR-006-laboratorio-kaggle.md)).
- Cada dependencia nueva (las bibliotecas de inferencia o de evaluación) se pide antes al responsable, con su licencia.
