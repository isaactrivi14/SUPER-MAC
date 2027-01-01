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

### 2. Diseño y experiencia · Tina

- Capturas Áurea v1 Día utilizables y cuáles se etiquetan como maqueta; no dar por obtenibles capturas reales de la ISO alfa del PR #34 tal como está declarada, porque el tema Áurea queda fuera y requiere integración posterior, no solo arranque en Hyper-V.
- Prototipo enlazable de Centro de Control y Lux, o confirmación de que se
  muestran solo como maqueta de diseño.
- Tokens Día/Noche con contraste en verde como plan B.
- Maqueta/prototipo de Comunicación y Diseño etiquetado como tal; no afirmar paridad Blood/Rust hasta ejecutar la comparación canónica con la misma especificación y los fixtures compartidos acordados con Gigi.
- Bloquea: escena de escritorio Día y escena Centro de Control/Lux.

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
- Confirmar si el paso de tokens v0 a v1 ya se completó antes de decir que los tokens v1 están aplicados (#18, PR #25).
- Confirmar el alcance final de la ISO alfa del PR #34 y si se publica una prerelease sin firmar; la firma sigue aparcada (#17).
- Confirmar cualquier fusión a `main`, renombre o publicación.

## Ensayo

1. Pase completo cronometrado, sin parar, grabado o registrado.
2. Pase de fallos: se fuerza el plan B de cada escena y se mide si el guion
   sigue dentro de 3 minutos.
3. Revisión de honestidad: cada afirmación se contrasta con la tabla de
   veracidad; lo que no tenga evidencia se dice como diseño u objetivo.
4. Cierre: lista de evidencias enlazadas y de lo que la demo no promete.
