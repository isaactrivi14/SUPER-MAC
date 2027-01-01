# Áurea en KDE/SDDM — integración en imagen

Estado: borrador para revisión de Tina (canon) y Gigi (QA). Sin pedir
fusión; nada de esto está en `main` ni en la ISO alfa declarada.

## Una sola ruta: el canon manda, la integración consume

El paquete Áurea KDE de Tina (canon v1 revisión 2, aprobado por Isaac
como «OK canon Áurea v2 Tina» vía Cris el 2027-01-01) entró a `main`
con el PR #37 y vive en `design/aurea/kde/`: esquemas Día/Noche/
Esencial, temas Plasma con cristal 88 %/82 %/100 % en los archivos,
Look-and-Feel con splash y panel, Cielos SVG y tres temas SDDM.

Esta rebanada ya no genera un tema propio. El generador v0
(`tools/aurea_kde.py`, alfa 0,86) se retiró junto con su test para no
duplicar la ruta: Tina define el canon y Titi integra/empaqueta.

`image/build/50-aurea.sh` hace solo integración:

1. Preflight del paquete completo antes de copiar nada: cada árbol
   que instala `install.sh` debe estar presente para Día, Noche y
   Esencial, y su verificador (`verificar.py`) y su puerta de
   contraste (`puerta_contraste.py`, WCAG 2.2 AA en peor fondo)
   deben pasar. Si algo falta o falla, el build corta sin dejar
   instalación parcial.
2. Instala el paquete con su propio `install.sh` en semántica
   estándar `DESTDIR` + `--prefix /usr`.
3. Deja defaults solo para usuarios nuevos en `/etc/skel`,
   espejando el `defaults` completo del paquete Día leído de su
   propio archivo (Cielo `aurea-cielo-dia`, esquema `AureaDia`,
   Breeze, `blurEnabled=true`, splash `org.lucius.aurea.dia`), más
   `LookAndFeelPackage=org.lucius.aurea.dia`. No reescribe la
   configuración de usuarios existentes.

## Límites honestos

- **SDDM instalado, no activado.** Los temas `aurea-dia`,
  `aurea-noche` y `aurea-esencial` quedan en la imagen; el login por
  defecto del canon es Noche, pero
  `/etc/sddm.conf.d/10-lucius-aurea.conf` deja
  `Current=aurea-noche` comentado hasta verificar arranque e inicio
  de sesión en VM con capturas etiquetadas. Un greeter roto puede
  bloquear el inicio de sesión.
- **Sin probar en Plasma real, ISO/Hyper-V ni hardware modesto.**
  El cristal real depende del blur de KWin y el render FrameSvg de
  los SVG de panel está sin ver; la medición en la HP de referencia
  (Celeron N4500, 8 GB) sigue pendiente. Transición de 160 ms y
  presupuesto de 60 fps son contrato por medir, no afirmados.
- **QA-13 / QA-16 abiertos.** Los tokens v1 son la fuente del
  paquete KDE y v0 sigue mandando en el resto del repo hasta
  completar la migración; Cénit y Nimbo aún no existen como
  componentes propios y el panel usa widgets KDE sin renombrarlos.
- **ISO sin tocar.** Meter Áurea en la próxima ISO exige manifiesto
  coherente con test y decisión de Isaac; esta rebanada instala el
  tema en la imagen bootc y no declara nada sobre la ISO alfa.

## Verificación de esta rebanada

- `python3 design/aurea/kde/verificar.py` y
  `python3 design/aurea/kde/puerta_contraste.py` en verde antes de
  instalar (puerta fail-closed en el build).
- `python3 -m unittest discover -s tests/image` — instalación del
  paquete en raíz temporal con los nombres del canon, ausencia del
  tema v0 retirado, defaults solo en skel, SDDM sin activar, y corte
  sin instalar si falta el paquete o falla la puerta de contraste.
- Pendiente: CI real del PR, revisión Tina/Gigi, VM Hyper-V (SDDM,
  Día/Noche/Esencial, reducir movimiento) y medición en hardware
  modesto antes de afirmar rendimiento o activar SDDM.
