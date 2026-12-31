# Guion de demo de 3 minutos · LUCIUS

> Borrador interno para el issue #20. Redacta Ruiz/Titi, verifica Cris,
> pule lo visual Tina e Isaac aprueba la historia.
> Regla de honestidad: ninguna escena simula una función no implementada.
> Lo que es diseño u objetivo se dice en voz alta como diseño u objetivo.

## Antes de empezar

- Ensayo completo cronometrado en VM o hardware, con grabación o registro.
- Cada escena tiene plan B listo sin depender de red ni de CI.
- En pantalla, la etiqueta visible «Maqueta Áurea v1 · propuesta» distingue «sistema real», «maqueta» y
  «objetivo» cuando aplique.
- Nada de recursos ni marcas de Apple/Microsoft.

## Guion

### 0:00–0:25 · Problema y promesa honesta

- **En pantalla:** título LUCIUS y una frase: «Luz, cristal y un asistente local, pensado para actuar solo con tu permiso».
- **Se dice:** «LUCIUS es un sistema operativo para creadores en alfa: luz, cristal y Uriel, un asistente local pensado para actuar solo con tu permiso y a coste cero. Esto es lo que ya funciona y lo que todavía es diseño».
- **Evidencia:** `README.md` y `docs/VISION.md`.
- **Plan B:** diapositiva estática con la misma frase.

### 0:25–0:55 · Arranque y escritorio Día

- **En pantalla:** arranque en VM hasta el escritorio; si el escritorio real
  aún no refleja Áurea v1, se muestra primero el real y después la maqueta
  con la etiqueta visible «Maqueta Áurea v1 · propuesta».
- **Se dice:** «La imagen se construye en CI y arranca en máquina virtual
  hasta el escritorio. Esta es la propuesta Áurea v1, pendiente de aprobación
  final; todavía no es el sistema tal cual».
- **Evidencia:** prueba de arranque en VM citada en `docs/ESTADO.md`;
  maqueta en `design/aurea/v1/`.
- **Plan B:** clip pregrabado del arranque y captura del escritorio a tamaño nativo con marco, o regenerada con `tools/aurea3d.py`; nada de estirar capturas de 916×572.

### 0:55–1:25 · Centro de Control y Lux (diseño/objetivo)

- **En pantalla:** maqueta o prototipo de Centro de Control y Lux,
  etiquetado «diseño».
- **Se dice:** «Así queremos que se sienta el control del sistema: un solo
  lugar, claro y luminoso. Hoy es diseño, no una función que puedas usar».
  Si sistema/diseño aportan evidencia enlazable, esta escena pasa a sistema
  real y se cambia la frase.
- **Evidencia:** maqueta en `design/aurea/v1/` y `design/aurea/preview.html` con tokens v0; componentes en Fase 2, no funciones utilizables.
- **Plan B:** `preview.html` en vivo como vista previa de tokens v0, etiquetado como eso y no como escritorio funcionando, con la comprobación de contraste en verde.

### 1:25–2:15 · Uriel con confirmación segura

- **En pantalla:** Uriel respondiendo con modelo local en terminal (A1). La
  percepción viva y la confirmación de Custodio se explican como objetivo en
  curso, salvo que haya evidencia integrada para mostrarla.
- **Se dice:** «Uriel ya responde en local, a coste cero. El siguiente paso,
  en curso, es que vea la pantalla y actúe solo con confirmación segura:
  indicador visible, Stop siempre a mano y Esc dos veces para parar».
- **Evidencia:** `docs/ESTADO.md` (A1 terminado; A2.1/A2.2/A2.3 hechos en rama `asistente-ia`, pendientes de integrar), ADR-004 y
  ADR-005.
- **Plan B:** grabación de `uriel ask`/`uriel status` y diagrama de Custodio.

### 2:15–2:45 · Actualización y rollback (objetivo con base real)

- **En pantalla:** esquema bootc: imagen atómica, actualización de una pieza
  y vuelta atrás. En vivo solo si hay ensayo probado.
- **Se dice:** «Por dentro, LUCIUS se actualiza como una imagen atómica con
  bootc, pensada para volver atrás si algo falla. Clave de firma creada; publicación y firma de la imagen pendientes de autorización de Isaac (#17), y no cierra M1 por sí solo».
- **Evidencia:** ADR-001 y ADR-002; clave creada según verificación de Cris el 2026-12-30, publicación/firma pendientes de autorización en el
  issue #17.
- **Plan B:** diagrama y registro de la construcción de imagen en CI.

### 2:45–3:00 · Lo que aún no promete y llamada

- **En pantalla:** lista corta de «todavía no» y cómo seguir el proyecto.
- **Se dice:** «Todavía no prometemos imagen firmada, hardware probado ni
  Áurea v1 aprobada. Estamos en M1; si te gusta construir con evidencia,
  súmate».
- **Evidencia:** issues #17, #18 y #19 abiertos.
- **Plan B:** la misma lista en diapositiva; no improvisar fechas.

## Lista de lo que la demo no promete todavía

- Imagen publicada en ghcr.io, firmada con cosign y verificada (#17).
- Áurea v1 aprobada y fijada como tokens fuente de verdad (#18).
- Prueba registrada en hardware modesto (#19).
- Centro de Control, Lux y rollback en vivo como funciones usables.
- Uriel viendo y actuando sobre la pantalla en tiempo real.
- Repositorio renombrado a `lucius` (hoy consta público como `SUPER-MAC`, con la visibilidad como decisión pendiente de Isaac).

## Criterio de aceptación (issue #20)

- [ ] Guion aprobado por Isaac.
- [ ] Ensayo completo dentro de 3 minutos con evidencia.
- [ ] Cada afirmación corresponde a algo verificable en el repo o la imagen,
      o se dice explícitamente como diseño/objetivo.
