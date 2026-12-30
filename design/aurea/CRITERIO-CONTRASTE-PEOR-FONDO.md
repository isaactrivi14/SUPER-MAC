# Criterio de contraste en el peor fondo — Áurea v1 (#18)

Bloque 1 de la cola de Tina. Fuentes: `design/aurea/v1/README.md`
(materiales, opacidades, textos y acentos) y WCAG 2.2 AA.
Cálculo: composición alfa del cristal sobre el fondo extremo y contraste
relativo WCAG. Sin desenfoque ni saturación: es la cota pesimista que
`check_contrast.py` debe reproducir; el desenfoque solo puede acercar el
fondo a su media local, nunca garantizarla.

## Hallazgo principal
Con fondo extremo puro (negro tras el cristal de Día, blanco tras el de
Noche), **solo la superficie de contenido pasa AA para texto secundario,
y ni siquiera ella pasa para todos los acentos**: contenido Velo Día
86 % da secundario 5,00:1 pero Celeste como texto 4,38:1, por debajo de
AA. El mínimo de 88 % Día propuesto es el que cierra también ese hueco. Cénit, Nimbo, widgets/paneles y barra lateral en Cristal o Velo
quedan muy por debajo para cualquier texto que no sea el principal, y ni
el principal pasa en Cénit/Nimbo.

Ejemplos calculados (Día, cristal blanco sobre negro):
- Cénit Velo 30 %: principal 2,08:1 · secundario 1,23:1 · Celeste 1,41:1
- Paneles Velo 50 %: principal 4,46:1 · secundario 1,74:1 · Celeste 1,52:1
- Barra lateral Velo 58 %: principal 5,84:1 · secundario 2,27:1
- Contenido Cristal 76 %: principal 9,93:1 · secundario 3,87:1 · Celeste 3,39:1
- Contenido Velo 86 %: principal 12,84:1 · secundario 5,00:1 · Celeste 4,38:1

Noche (cristal violeta oscuro supuesto #1B1826 sobre blanco; la propuesta
no fija el color base, hay que fijarlo en tokens):
- Paneles Velo 62 %: principal 4,41:1 · secundario 2,44:1 · acento 2,31:1
- Contenido Cristal 84 %: principal 9,58:1 · secundario 5,29:1 · acento 5,01:1

Esto no contradice la propuesta: ella midió sobre el Cielo, donde los
acentos dan 4,8–6,4:1, y ya reconoce caídas a 3,3:1 / 2,8:1 sobre fondos
extremos concretos (#9A6FB8, #FFE8D8). El fondo de un usuario puede ser
cualquier imagen, así que el criterio no puede ser «sobre el Cielo pasa».

## Opacidad mínima para AA (4,5:1) en el peor fondo
Día (blanco sobre negro): principal 50 % · secundario 82 % ·
Celeste 87 % · Rosa 87 % · Violeta 84 % · Grafito 76 %.
Noche (violeta supuesto sobre blanco): principal 63 % · secundario 80 % ·
acento 81 %.

## Criterio que debe comprobar check_contrast.py
1. Cada par texto/superficie se compone sobre **tres fondos**: el Cielo del
   tema, el fondo claro extremo y el fondo oscuro extremo. Pasa solo si
   pasa en los tres (4,5:1 texto normal, 3:1 texto grande y elementos
   esenciales no textuales).
2. Superficies con texto secundario o acento como texto: opacidad mínima
   **88 % en Día y 82 % en Noche** (redondeo seguro de la tabla) hasta que
   exista opacidad adaptativa medida. En la práctica: cristal denso, como
   ya hacen menús, avisos y diálogos en v0.
3. Cénit y Nimbo pueden seguir translúcidos solo si su texto se trata como
   elemento esencial con respaldo: o sube la opacidad, o el texto lleva
   una superficie densa propia, o se acepta por escrito que sobre fondos
   extremos no cumple AA (no recomendado).
4. El color base del cristal de Noche se fija en tokens; sin él, el
   contraste de Noche no es comprobable.
5. La transición Día/Noche se mide también en el punto intermedio.
6. Esencial/Sólido: opaco, pasa por construcción; se comprueba igual.

## Qué desbloquea y qué no
- Con este criterio, Áurea v1 puede aprobarse con paneles de texto densos
  y cristal translúcido donde no hay texto crítico.
- La opacidad adaptativa (Éter, Fase 2) podrá bajar esos mínimos solo
  cuando demuestre, medida, que mantiene AA sobre cualquier fondo.
