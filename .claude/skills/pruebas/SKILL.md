---
name: pruebas
description: Repite las 10 pruebas de rendimiento entre Windows y mi sistema operativo y actualiza el informe.
disable-model-invocation: true
argument-hint: "[so]"
---
Lee `pruebas/plan.md` y `pruebas/config.json`. Si `$ARGUMENTS` es `so`, reutiliza el último resultado de Windows siempre que no hayan cambiado su versión, el controlador de GPU ni `config.json`, y corre `EMPEZAR.cmd -SoloSO`. En otro caso corre `EMPEZAR.cmd`. Sigue las secciones 3, 6 y 7 de `PROMPT_PRUEBAS_RENDIMIENTO.md`. Al terminar, compara con la corrida anterior de `historial.csv` y dime qué mejoró, qué empeoró y qué sigue.
