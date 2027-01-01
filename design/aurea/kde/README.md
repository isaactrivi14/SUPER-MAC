# Áurea para KDE Plasma (implementable, no maqueta)

Archivos reales para repo e imagen: esquemas de color Día/Noche/Esencial,
temas Plasma, paquetes Look-and-Feel con panel flotante y Arca (lanzador
Kickoff), Cielos SVG 1920×1080, tema de login SDDM y tokens v1.

Condiciones #18 aplicadas: cristal denso 88 % Día / 82 % Noche / Esencial
opaco, borde dense, acentos Noche derivados por OKLCH, transición atómica
con fundido decorativo de 160 ms (contrato en tokens; Plasma no garantiza
el fundido OKLCH sin compositor propio).

Límites honestos: no probado aún en la ISO/Hyper-V ni en Celeron real;
el tema Plasma reutiliza decoración Breeze y no trae SVG de panel propios,
así que el cristal real depende del blur de KWin; login SDDM sin probar
contra el greeter de la imagen. Nada de esto es captura real.
