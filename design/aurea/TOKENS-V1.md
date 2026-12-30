# Paso de Áurea v1 a tokens — entregable cerrado

Áurea v1 aprobada con condiciones por Isaac en #18 el 30-12-2026.
Este documento fija el contrato que la migración de tokens debe cumplir;
la migración entra en PR propio con CI verde y confirmación de Isaac.

## Condiciones vigentes
1. **Cristal denso en superficies con texto**: opacidad mínima 88 % en
   Día y 82 % en Noche en paneles, barra lateral y contenido con texto
   secundario o de acento, hasta que la opacidad adaptativa demuestre
   AA por medición sobre los fondos de prueba.
2. **Contraste AA en el peor fondo**: `check_contrast.py` compone cada
   par texto/superficie sobre Cielo del tema, fondo claro extremo y
   fondo oscuro extremo; debe pasar los tres. También Esencial opaco y
   el punto medio de la transición Día/Noche.
3. **Transición atómica**: texto y superficies con texto se intercambian
   en un frame; solo Cielo, fondo decorativo y cristal sin texto funden,
   ease-in-out a 160 ms (77,1 ms bajo 3:1 y 8,2 ms bajo 2:1 medidos).
   Nunca durante una confirmación de Custodio; instantánea en Esencial
   y con «reducir movimiento».
4. **Presupuesto gráfico**: Áurea completo a 60 fps sostenidos en
   Celeron N4500 con Intel UHD integrada y 8 GB, 1920 × 1080, medido en
   hardware real. Desenfoque con techo del 40 % del frame a media
   resolución, saturación fusionada en el shader, sombras precalculadas,
   Cielos e iconos prerenderizados, máximo dos capas con blur.

## Tokens nuevos o corregidos en la migración
- `color.border.dense`: Día `#8A889F`, Noche `#6E7699`, 1 px, permanente
  en superficies densas; Esencial hereda el tema activo. Separación
  contra su superficie: 3,44:1 Día y 3,77:1 Noche. Sin borde temporal.
- Color base violeta del cristal de Noche fijado en tokens: sin él, el
  contraste de Noche no es comprobable y la migración no pasa.
- Rutas nuevas de v1 (Cristal, Velo, Sólido) con paridad Día, Noche y
  Esencial; luces de ventana saturadas según la propuesta.
- Los tokens v0 dejan de ser fuente de verdad solo cuando la migración
  fusiona con CI verde; hasta entonces, v0 manda.

## Verificación de la migración
- `check_contrast.py` en verde con el criterio de tres fondos.
- Regresión visual de tokens en CI con render determinista, y un PR que
  rompa un token a propósito debe poner la CI en rojo.
- Recorrido medido en el Celeron: reposo, Nimbo, Lux, Centro de
  Control, transición y un estado de Uriel, con fps, tiempo de frame
  medio y 1 % peor, y RAM. Si algo se degrada, se declara y se mide.
