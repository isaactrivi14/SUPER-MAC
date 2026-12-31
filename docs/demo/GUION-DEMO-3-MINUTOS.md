# Guion de demo de 3 minutos · LUCIUS

> Borrador interno para el issue #20. Redacta Ruiz/Titi, verifica Cris,
> pule lo visual Tina e Isaac aprueba la historia.
> Regla de honestidad: ninguna escena simula una función no implementada.
> Lo que es diseño u objetivo se dice en voz alta como diseño u objetivo.

## Antes de empezar

- Ensayo completo cronometrado en VM o hardware, con grabación o registro.
- Cada escena tiene plan B listo sin depender de red ni de CI.
- En pantalla, una etiqueta discreta distingue «sistema real», «maqueta» y
  «objetivo» cuando aplique.
- Nada de recursos ni marcas de Apple/Microsoft.

## Guion

### 0:00–0:25 · Problema y promesa honesta

- **En pantalla:** título LUCIUS y una frase: «Luz, cristal y un asistente
  que actúa, con tu permiso».
- **Se dice:** «LUCIUS es un sistema para creadores en estado alfa: la
  fluidez y el cuidado de un Mac, la libertad de un PC y Uriel, un asistente
  local a coste cero. Esto es lo que ya funciona y lo que todavía es diseño».
- **Evidencia:** `README.md` y `docs/VISION.md`.
- **Plan B:** diapositiva estática con la misma frase.

### 0:25–0:55 · Arranque y escritorio Día

- **En pantalla:** arranque en VM hasta el escritorio; si el escritorio real
  aún no refleja Áurea v1, se muestra primero el real y después la maqueta
  etiquetada como maqueta.
- **Se dice:** «La imagen se construye en CI y arranca en máquina virtual
  hasta el escritorio. Áurea v1 está aprobada con condiciones y el contrato
  de paso a tokens ya está en main; v0 sigue siendo la fuente de verdad en
  tokens hasta completar ese paso, así que los tokens v1 todavía no están
  aplicados».
- **Evidencia:** prueba de arranque en VM citada en `docs/ESTADO.md`;
  maqueta en `design/aurea/v1/`; aprobación y condiciones en el issue #18,
  contrato en el PR #25.
- **Plan B:** clip pregrabado del arranque y captura del escritorio.

### 0:55–1:25 · Centro de Control y Lux (diseño/objetivo)

- **En pantalla:** maqueta o prototipo de Centro de Control y Lux,
  etiquetado «diseño».
- **Se dice:** «Así queremos que se sienta el control del sistema: un solo
  lugar, claro y luminoso. Hoy es diseño, no una función que puedas usar».
  Si sistema/diseño aportan evidencia enlazable, esta escena pasa a sistema
  real y se cambia la frase.
- **Evidencia:** pendiente de sistema/diseño; sin evidencia no se presenta
  como hecho.
- **Plan B:** tokens Áurea Día/Noche y la comprobación de contraste en verde.

### 1:25–2:15 · Uriel con confirmación segura

- **En pantalla:** Uriel respondiendo con modelo local en terminal (A1). La
  percepción viva y la confirmación de Custodio se explican como objetivo en
  curso, salvo que haya evidencia integrada para mostrarla.
- **Se dice:** «Uriel ya responde en local, a coste cero. El siguiente paso,
  en curso, es que vea la pantalla y actúe solo con confirmación segura:
  indicador visible, Stop siempre a mano y Esc dos veces para parar».
- **Evidencia:** `docs/ESTADO.md` (A1 terminado, A2 en curso), ADR-004 y
  ADR-005.
- **Plan B:** grabación de `uriel ask`/`uriel status` y diagrama de Custodio.

### 2:15–2:45 · Actualización y rollback (objetivo con base real)

- **En pantalla:** esquema bootc: imagen atómica, actualización de una pieza
  y vuelta atrás. En vivo solo si hay ensayo probado.
- **Se dice:** «Por dentro, LUCIUS se actualiza como una imagen atómica con
  bootc, pensada para volver atrás si algo falla. La ISO alfa del PR #34
  declara Uriel dentro, pero Custodio, los pilotos, el tema Áurea y el
  instalador de primera experiencia fuera; todavía no se ha generado ni
  arrancado en VM y la firma sigue aparcada».
- **Evidencia:** ADR-001, ADR-002 y PR #34; ISO aún no generada ni
  arrancada en VM, firma aparcada según el issue #17.
- **Plan B:** diagrama y registro de la construcción de imagen en CI.

### 2:45–3:00 · Lo que aún no promete y llamada

- **En pantalla:** lista corta de «todavía no» y cómo seguir el proyecto.
- **Se dice:** «Todavía no prometemos imagen firmada y publicada, prueba en
  hardware modesto ni los tokens v1 de Áurea ya aplicados. Estamos cerrando
  M1 en abierto con el equipo; si te gusta construir sistemas con evidencia, este es el momento
  de sumarte».
- **Evidencia:** issues #17, #18 y #19 abiertos.
- **Plan B:** la misma lista en diapositiva; no improvisar fechas.

## Lista de lo que la demo no promete todavía

- ISO alfa generada, arrancada en VM o publicada, e imagen firmada con cosign y verificada; la firma sigue aparcada (#17, PR #34).
- Capturas Áurea reales obtenidas de la ISO alfa tal como está declarada en el PR #34; el tema Áurea queda fuera y requiere integración posterior.
- Comunicación y Diseño terminada o paridad Blood/Rust demostrada; por ahora es maqueta/prototipo en curso y la comparación canónica de paridad aún no se ha ejecutado.
- Tokens v1 de Áurea ya aplicados como fuente de verdad; v0 sigue siéndolo hasta completar el paso (#18, PR #25).
- Prueba registrada en hardware modesto (#19).
- Centro de Control, Lux y rollback en vivo como funciones usables.
- Uriel viendo y actuando sobre la pantalla en tiempo real.
- Repositorio público o renombrado a `lucius`.

## Criterio de aceptación (issue #20)

- [ ] Guion aprobado por Isaac.
- [ ] Ensayo completo dentro de 3 minutos con evidencia.
- [ ] Cada afirmación corresponde a algo verificable en el repo o la imagen,
      o se dice explícitamente como diseño/objetivo.
