# Áurea para KDE Plasma — paquete revisión 2 sobre el canon v1

Archivos para repo e imagen, generados desde una sola fuente:
`tokens/aurea-v1.json` → `python3 generar.py` produce esquemas de color,
temas Plasma (con SVG de panel/diálogos), paquetes Look-and-Feel con
splash, Cielos SVG 1920×1080 y tres temas de login SDDM
(Día/Noche/Esencial). Editar un archivo derivado a mano es deriva:
`python3 generar.py --check` y `verificar.py` la detectan.

## Qué garantiza la verificación local (y qué no)

`python3 verificar.py --mutaciones` comprueba sobre los archivos reales:
contraste WCAG AA (≥4,5:1 texto, ≥3:1 decoración/borde) de cada par
declarado en los esquemas y de texto/acentos sobre el cristal compuesto
en el peor fondo (negro, blanco y Cielo); que la opacidad del cristal
(88 % Día / 82 % Noche / 100 % Esencial) está en los SVG de Plasma y en
SDDM, no solo en tokens; que cada referencia de `defaults` (esquema,
tema, Cielo, splash) resuelve a un archivo del paquete; que Esencial no
es Día renombrado (paleta propia de alto contraste, opaco, sin blur, sin
animación, panel fijo de 64 px); metadatos con Id = directorio; e
instalación en sandbox con la semántica DESTDIR/PREFIX estándar. Las
mutaciones demuestran que el verificador falla cuando algo se rompe.

No probado, declarado sin maquillar: nada de esto se ha ejecutado en
Plasma real, en la ISO/Hyper-V ni en Celeron; el desenfoque del cristal
depende del efecto blur de KWin y el render FrameSvg de los SVG de
panel está sin ver; el login SDDM no se ha probado contra el greeter de
la imagen; la decoración de ventana sigue siendo Breeze; Plasma no
garantiza el fundido OKLCH de 160 ms sin compositor propio (es contrato
en tokens). No son capturas reales del sistema arrancado.

## Decisiones que parecen fallos y no lo son

- Día y Noche comparten geometría de panel (flotante, 56 px, mismos
  widgets): cambiar de tema no debe mover la interfaz; la transición es
  atómica. Esencial sí difiere (fijo, 64 px, sin showdesktop).
- La selección Día es blanco sobre celeste y la Noche oscuro sobre
  celeste claro: es lo que pasa AA (antes 2,93:1 y 1,88:1).
- `Colors:Complementary` reutiliza superficie alterna: contraste
  garantizado antes que una paleta decorativa sin medir.

## Instalación

    ./install.sh --user                          # ~/.local/share, sin SDDM
    DESTDIR=/ruta/staging ./install.sh --prefix /usr   # imagen: staging/usr/share

## Pendiente fuera de este paquete

Prueba en Plasma/ISO con capturas reales Día/Noche/Esencial, greeter
SDDM de la imagen y rendimiento en Celeron. La paleta Esencial y la
selección nueva son canon aprobado por Isaac («OK canon Áurea v2 Tina»,
vía Cris, 2027-01-01). El panel usa widgets KDE (Arca/Kickoff, tareas,
bandeja, reloj): Cénit y Nimbo aún no existen como componentes propios
(QA-16), no se fingen con widgets renombrados. Hay tres temas SDDM;
el login por defecto de la imagen debe ser Noche (decisión de canon),
la activación la hace la integración tras verificar en VM. Los tokens
v1 de este paquete son la fuente del paquete KDE; v0 sigue mandando en
el resto del repo hasta completar la migración (QA-13).
