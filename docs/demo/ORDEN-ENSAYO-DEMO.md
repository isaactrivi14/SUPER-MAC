# Orden del día del ensayo de la demo · LUCIUS

> Borrador interno para el issue #20. Dueños de #19 y #20 provisionales:
> la reasignación queda como propuesta hasta que las personas la escriban.
> El trabajo de esta noche no se detiene por eso, pero no se presenta como
> cerrado.

## Dependencias, en orden

### 1. Sistema e integración · Cris

- Enlace al log de cargo-deny con `zbus 6.8.0` / RUSTSEC-2026-0724 y
  RUSTSEC-2026-0740, o confirmación de que la evidencia citable siguen
  siendo los check runs de PR #7 y #8.
- PR de corrección a `zbus = "6.10"` cuando exista; sin CI verde no se
  fusiona nada.
- Enlace a la ejecución concreta de CI que arranca la imagen en VM.
- Clip o registro reproducible de `uriel ask` y `uriel status` en A1.
- Bloquea: escena de arranque, escena de Uriel y cualquier afirmación de
  CI en verde.

### 2. Diseño y experiencia · Tina · resuelto

- Capturas Áurea v1 Día como maqueta 1440×900 con etiqueta visible
  «Maqueta Áurea v1 · propuesta»; capturas de 916×572 a tamaño nativo con
  marco o regeneradas con `tools/aurea3d.py`.
- Centro de Control y Lux solo maqueta, componentes de Fase 2;
  `preview.html` en vivo como vista previa de tokens v0.
- Plan B de tokens Día/Noche en verde: 100 pares de contraste, 0 fallos.
- Ya no bloquea. El bloqueo restante es la evidencia de sistema de Cris y
  la verificación del ensayo por David.

### 3. Documentación y demo · Ruiz/Titi (dueño provisional del #20)

- Tabla de veracidad cerrada con las respuestas de sistema y diseño.
- Guion de 3 minutos cerrado, con plan B por escena y lista de «todavía no».
- Propuesta de texto para ESTADO/README lista para que la integre Cris.
- Bloquea: ensayo cronometrado y pulido de la historia.

### 4. Calidad, pruebas y hardware · David, si su carril entra

- Verificación del ensayo en VM: tiempos, fallos y evidencia registrada.
- Prueba en hardware modesto del #19 (dueño provisional), incluido el
  rollback como prueba registrada, nunca como promesa en vivo sin evidencia.
- Bloquea: criterio de aceptación «ensayo completo dentro de 3 minutos con
  evidencia».

### 5. Isaac, solo al final

- Aprobar la historia y el guion (#20).
- Decisión Áurea v1 y tokens fuente de verdad (#18).
- Clave de firma para publicar y firmar la imagen (#17).
- Confirmar cualquier fusión a `main`, renombre o publicación.

## Ensayo

1. Pase completo cronometrado, sin parar, grabado o registrado.
2. Pase de fallos: se fuerza el plan B de cada escena y se mide si el guion
   sigue dentro de 3 minutos.
3. Revisión de honestidad: cada afirmación se contrasta con la tabla de
   veracidad; lo que no tenga evidencia se dice como diseño u objetivo.
4. Cierre: lista de evidencias enlazadas y de lo que la demo no promete.
