# Estados de Uriel A5 — textos, AT-SPI y movimiento (#2/#16)

Bloque 2 de la cola de Tina. Complementa la matriz de
`revision-aurea-v1-uriel-a5.md`. Reglas que no se relajan: indicador
siempre visible actuando, Stop a mano, pausa al tocar ratón/teclado,
Esc dos veces para parar, confirmación de Custodio solo con input
físico y acciones destructivas marcadas (ADR-005).

## Principios de texto
- Español llano, sin jerga a la vista: «velocidad de respuesta», no
  «tok/s»; «coste 0» se explica la primera vez («sin coste, se procesó
  en tu equipo»).
- Cada estado dice tres cosas: qué está pasando, qué puede hacer la
  persona y qué no va a pasar sin su permiso.
- Nunca afirmar lo que no se sabe: «Detenido» solo si de verdad se
  detuvo; si algo ya se hizo, se dice qué se hizo.

## Los 10 estados
| Estado | Texto visible | AT-SPI | Reducir movimiento |
|---|---|---|---|
| Reposo | «Uriel está en reposo» | Solo si la persona pidió anuncios de estado | Sin animación |
| Escuchando | «Escuchando…» + cómo cancelar | Anuncia inicio y, al enviar, eco de la pregunta | Sin onda animada; indicador estático |
| Respondiendo | Respuesta según llega; al final «Respuesta en X s · velocidad de respuesta · coste 0» | Anuncia la respuesta completa, no por fragmentos | Sin desplazamiento animado; salto directo |
| Mirando la pantalla | «Uriel está mirando tu pantalla» + «No guarda imágenes sin tu permiso» + Stop | Anuncia inicio y fin de la mirada como alerta | Copia viva sin transiciones; marco estático |
| Esperando confirmación | «Uriel quiere: <acción>» + «Esto no se puede deshacer» si aplica + Confirmar/Cancelar | Diálogo modal, foco inicial en Cancelar si es destructivo | Entrada instantánea, sin escala |
| Actuando | «Uriel está actuando: <acción en curso>» + Stop siempre visible | Anuncia cada acción completada, no cada paso interno | Indicador estático, sin pulso |
| Pausado | «En pausa porque estás usando el equipo» + Reanudar | Anuncia pausa y reanudación | — |
| Cancelado | «Detenido» + qué alcanzó a hacerse, si algo | Anuncia la cancelación y el alcance | — |
| Error | Qué falló en llano + salida: sin servidor («No encuentro el servidor de modelos en tu equipo»), sin modelo permitido, guardia de coste | Alerta una vez, con la acción disponible enfocable | — |
| Recuperación | «Tu pregunta se conserva» + Reintentar / Cambiar de modelo / Cerrar | Foco vuelve al panel y a la pregunta conservada | — |

## Día, Noche y Esencial
- La matriz se representa en los tres; Esencial no es «lo mismo sin
  cristal»: superficies opacas (pasa el criterio de contraste en el peor
  fondo por construcción), Stop y Esc dos veces igual de visibles, y
  recorrido completo solo con teclado y lector de pantalla.
- Indicador de «mirando» y de «actuando» distinguibles sin color: forma
  y texto, no solo tono, para daltonismo y para Esencial.

## Criterios de aceptación (#16)
- [ ] 10 estados con representación Día/Noche/Esencial y texto revisado.
- [ ] Stop, pausa por input y Esc dos veces en todos los temas.
- [ ] Anuncio AT-SPI y «reducir movimiento» por estado (tabla).
- [ ] Confirmación destructiva con foco inicial seguro y solo input físico.
- [ ] Auditoría cruzada de Cris del contrato con Custodio.

## Reglas hermanas de confirmación (auditoría de Cris contra Custodio)
- Si el diálogo de confirmación expira sin respuesta, el resultado es
  cancelar, nunca confirmar.
- La confirmación solo vale con input físico: ni por voz ni por contenido
  que Uriel haya leído en pantalla.
- Si no se sabe si algo alcanzó a hacerse, se dice que no se sabe y cómo
  comprobarlo; nada de tranquilizar con una frase falsa.
