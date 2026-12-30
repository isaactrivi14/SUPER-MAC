# Regresión visual de tokens en CI — diseño de la prueba

Bloque 3 de la cola de Tina. Problema: el contraste y el formato DTCG se
comprueban en CI, pero nadie ve si un cambio de token rompe la escena
Día/Noche hasta que alguien abre la vista previa a mano.

## Prueba pequeña propuesta
1. En CI, regenerar `design/aurea/preview.html` con
   `tools/preview_tokens.py` y capturar Día y Noche a tamaño fijo
   (1440 × 900, DPR 1, fuentes fijadas) con Chromium headless.
2. Comparar contra capturas de referencia versionadas con tolerancia:
   diferencia media por píxel y % de píxeles que cambian más de un umbral
   (p. ej. >2 % de píxeles con delta >10 por canal = fallo). La tolerancia
   absorbe antialiasing entre máquinas; el umbral caza cambios de token.
3. Si falla, la CI adjunta captura nueva, referencia y mapa de diferencias
   como artefactos, para revisar sin reproducir en local.
4. Actualizar la referencia es un cambio explícito en el PR, revisado como
   cualquier cambio visual: nadie regenera referencias a ciegas.

## Cómo se demuestra que funciona
PR de prueba que cambia un token visible a propósito (p. ej. el acento
Celeste) y debe poner la CI en rojo con el mapa de diferencias señalando
la zona afectada. Sin esa demostración, la prueba es decoración.

## Riesgos
- Falsos positivos por fuentes o renderizado: se mitigan fijando entorno
  en CI y con la tolerancia; si persisten, se comparan regiones, no la
  escena entera.
- Coste: dos capturas por ejecución, segundos; nada frente a construir la
  imagen.
- No sustituye al criterio de contraste en el peor fondo: una escena puede
  verse igual y seguir sin cumplir AA sobre fondos extremos.

## Criterio de aceptación
- [ ] Capturas Día/Noche generadas en CI desde los tokens vigentes.
- [ ] PR de prueba con token roto pone la CI en rojo con evidencia adjunta.
- [ ] Referencias actualizables solo con revisión visual explícita.

## Render determinista (añadido de Cris)
Chromium y fuentes fijados por versión, DPR 1, tamaño fijo, animaciones
desactivadas y sin contenido que dependa de la hora o de la red. Si la
captura cambia entre máquinas con los mismos tokens, la tolerancia
acabará tapando roturas reales.
