# Presupuesto gráfico de Áurea — hardware de referencia

Máquina: Intel Celeron N4500 (2 núcleos, 2 hilos), Intel UHD Graphics
integrada, 8 GB de RAM compartida. Objetivo: 1920 × 1080 a 60 fps
sostenidos con Áurea completo, no Esencial disfrazado. Si algo se
degrada, se declara, se mide y se decide.

## Presupuesto por frame (16,7 ms)
- Desenfoque de cristal: techo 40 % del frame. Calculado a media
  resolución o menos y escalado; radio con techo medido en esta máquina.
- Saturación del cristal: fusionada en el mismo shader, sin pasada extra.
- Sombras: precalculadas y cacheadas, coste casi cero por frame.
- Cielos e iconos 3D: prerenderizados, nunca render en vivo.
- Animaciones: solo opacidad y transformación en el compositor.
- Máximo dos capas translúcidas con desenfoque una sobre otra; la
  segunda, si existe, sin blur propio reutilizando el fondo ya borroso.

## Restricciones de la máquina
- Memoria compartida: cada textura a pantalla completa compite con el
  sistema y con Uriel local. Cachés con límite explícito y desalojo.
- CPU de 2 núcleos: el compositor no puede robarle el hilo a Uriel ni a
  la app en primer plano; nada de trabajo gráfico en CPU por frame.
- El coste que manda es el ancho de banda de memoria, no los shaders:
  menos pasadas a pantalla completa gana a shaders más listos.

## Cómo se demuestra
Recorrido medido en la máquina real: escritorio en reposo, abrir Nimbo,
Lux y Centro de Control, transición Día/Noche y un estado de Uriel,
con fps, tiempo de frame (media y 1 % peor) y RAM anotados. Pasa si
sostiene 60 fps sin tirones visibles en ese recorrido; si no, se declara
qué efecto se degrada, cuánto gana y quién lo decide.
