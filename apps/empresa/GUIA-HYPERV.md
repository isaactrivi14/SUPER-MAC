# Probar LUCIUS sin USB, sin tocar Windows

## La idea en una frase
No se instala encima de Windows. Se descarga la imagen de LUCIUS y se arranca
dentro de una máquina virtual de Hyper-V: Windows sigue intacto y, si algo
falla, se cierra la ventana y no pasó nada.

## Antes de empezar
- Windows con Hyper-V activado. Si no aparece, buscar «Activar o desactivar
  las características de Windows» y marcar Hyper-V; pide reiniciar una vez.
- La ISO de LUCIUS descargada. Hoy la imagen y las llaves de firma están
  aparcadas por decisión de Isaac: no hay ISO pública firmada que prometer.
  Cuando exista, su enlace y su huella SHA-256 van aquí, verificados.

## Pasos, sin vueltas
1. Abrir «Administrador de Hyper-V» y crear máquina virtual nueva.
2. Generación 2, memoria 4096 MB, disco virtual de 20 GB.
3. En la instalación, elegir «Instalar un sistema operativo desde un archivo
   de imagen» y señalar la ISO descargada.
4. Antes de arrancar: en Seguridad, desactivar el arranque seguro si la
   imagen aún no firma con clave reconocida. Esto se declara, no se esconde.
5. Arrancar. LUCIUS corre dentro de la ventana; Windows no se toca.
6. Para salir: apagar la máquina virtual. Nada quedó instalado en el disco
   real.

## Qué no se promete
- No es arranque en hardware real: es máquina virtual. La medición en la HP
  de referencia (Celeron N4500, 8 GB, gráfica integrada) sigue pendiente y
  es la que vale para hablar de rendimiento.
- Sin ISO firmada publicada, nadie debe descargar imágenes de terceros
  haciéndose pasar por LUCIUS.
- Dual boot con VHDX queda como opción posterior, con respaldo previo y
  guía propia; no es el primer paso para probar.

## Si algo falla
Anotar el mensaje exacto y en qué paso salió. Un fallo en Hyper-V no prueba
que LUCIUS no arranque en hardware, ni al revés: son evidencias distintas y
se cuentan por separado.
