# Transición Día/Noche minimalista — especificación

Bloque 4 de la cola de Tina. Candidato de Cris en la primera ronda de
ideas; aquí queda especificado desde diseño.

## Sensación buscada
Cambiar de tema se siente como bajar la luz, no como recargar la
pantalla: fundido breve y uniforme de superficies y Cielo, sin
desplazamientos, sin escala, sin rebote.

## Especificación
- Duración: 240 ms, curva de salida suave (ease-out), igual en ambos
  sentidos. Nada más se anima: ni iconos, ni ventanas, ni texto.
- Se interpolan colores de superficie, cristal y Cielo. El texto cambia
  de color con el resto, sin fundido separado que lo deje ilegible.
- **Contraste en el punto intermedio**: a mitad de la transición, cada
  par texto/superficie debe seguir cumpliendo AA sobre los tres fondos
  del criterio de peor fondo. Si un par no aguanta el punto medio, ese
  par cambia de forma instantánea al inicio o al final, no se funde.
- **«Reducir movimiento» y Esencial**: cambio instantáneo, sin fundido.
  No es una versión degradada: es la preferencia de la persona.
- Interrupción: si la persona cambia de tema a mitad de fundido, la
  transición se revierte desde el punto actual, sin salto.
- Coste: un fundido de color por superficie es barato frente al
  desenfoque; en hardware modesto con Sólido, el fundido se mantiene
  porque no hay blur que recalcular.

## Prueba pequeña
En la vista previa de tokens: alternar Día/Noche con la duración y curva
especificadas, capturar el punto medio y medir contraste de los pares
críticos con `check_contrast.py`. Pasa si el punto medio cumple AA y si
con «reducir movimiento» no hay frames intermedios.

## Criterio de aceptación
- [ ] 240 ms ease-out, solo color, sin movimiento de elementos.
- [ ] Contraste AA también a mitad de camino, medido.
- [ ] Instantáneo con «reducir movimiento» y en Esencial.
- [ ] Reversible a mitad de fundido sin salto visible.

## Interpolación en OKLCH (añadido de Cris)
Los colores se interpolan en OKLCH, no en sRGB: en sRGB el punto medio
Día/Noche se enturbia y el contraste cae más de lo necesario; en OKLCH
el camino es perceptualmente uniforme y el punto medio medido es el peor
real, no un artefacto del espacio de color.

## Corrección tras medición de Cris
Medidos los 100 pares de `contrast.json` interpolando en OKLCH en 201
pasos: el fundido simultáneo de texto y fondo cae a ~1,00:1 en el cruce
en 96 de 100 pares; ni el salto discreto óptimo del texto salva AA
(techo 3,88:1 principal, 1,75:1 secundario sobre cristal), porque texto
y fondo intercambian polaridad.
Diseño corregido y avalado por Tina: intercambio atómico en un frame de
los tokens de texto y de las superficies con texto, y fundido de 240 ms
en OKLCH solo para Cielo, fondo decorativo y cristal sin texto. Nunca
durante una confirmación de Custodio. Instantáneo total en Esencial y
con «reducir movimiento». No se acepta ilegibilidad transitoria
declarada: 240 ms de texto ilegible en cada cambio de tema es un defecto,
no una transición.

## Borde o sombra temporal durante el fundido decorativo
No hace falta token temporal. Las superficies densas ya llevan borde y
sombra permanentes de elevación en ambos temas; añadir un borde solo
durante 240 ms introduciría un segundo cambio visible, justo lo que la
transición minimalista evita. Además, en el instante del intercambio
atómico la superficie nueva contrasta al máximo con el fondo del tema
anterior, así que el borde se lee mejor, no peor. Si a mitad del fundido
decorativo el fondo pasa por una luminancia parecida a la superficie, el
borde permanente sostiene la separación y el contraste interno del texto
no se ve afectado. Si la regresión visual mostrara pérdida de borde, se
refuerza el token de borde permanente, nunca uno temporal.

## Token de borde permanente medido
Con tokens v0 reales: `color.border.subtle` da 1,22:1 (Día) y 1,39:1
(Noche) sobre su superficie, insuficiente por sí solo. Se define
`color.border.dense` reutilizando `color.border.control`: Día #8A889F,
Noche #6E7699, 1 px, Esencial hereda el tema. Contra su superficie:
3,44:1 y 3,77:1. Contra el fondo medio del fundido ~1,15:1, pero la
superficie densa contra ese fondo da 3,95:1 (Día) y 4,25:1 (Noche):
la separación la sostiene la superficie, el borde define el filo.

## Descenso transitorio de separación (medición de Cris)
En el punto medio exacto OKLCH la superficie densa da 4,33:1 (Día) y
3,88:1 (Noche). El peor instante es antes: separación total
max(superficie, borde) contra el fondo cae a 1,86:1 en t≈0,22.
Decisión de Tina: aceptable con corrección de curva. El fundido
decorativo usa ease-in-out, que atraviesa rápido la zona baja y despacio
los extremos, minimizando el tiempo bajo 3:1 frente a ease-out o lineal.
Estimación de modelo a partir de los puntos medidos: bajo 3:1 del orden
de 45–70 ms y bajo 2:1 del orden de 12–20 ms de los 240 ms, con el texto
interno intacto por el intercambio atómico y la sombra permanente
sosteniendo la elevación. Criterio de parada: si la medición exacta con
script supera 80 ms bajo 3:1 o 25 ms bajo 2:1, se acorta el fundido
decorativo a 160 ms antes que aceptar más tiempo de borde débil.

## Medición exacta y duración final
Script de Cris contra tokens reales: ease-in-out a 240 ms da 115,7 ms
bajo 3:1 y 12,4 ms bajo 2:1 (ease-out: 118,4 / 12,8 ms; la curva apenas
cambia el tiempo porque la zona baja es ancha en progreso). La estimación
de Tina (45–70 ms) quedó superada por la medición y se activó su criterio
de parada. Especificación final: fundido decorativo ease-in-out a
**160 ms**, que mide 77,1 ms bajo 3:1 y 8,2 ms bajo 2:1, dentro del
criterio 80/25. La sombra permanente no se cuenta para cumplir: si ayuda,
es margen, no argumento.
