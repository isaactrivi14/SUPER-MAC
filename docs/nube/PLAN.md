# LUCIUS en un PC en la nube

> Lo pediste el 22-12-2026: cargar LUCIUS en una máquina virtual en la nube, instalarlo ahí y, si se puede, que lo haga todo Claude Code. Estado: **plan, pendiente de tu aprobación**. Las fuentes y los detalles están en la [investigación](INVESTIGACION.md).

## Qué tendrás

LUCIUS encendido en un ordenador de Google, y tú manejándolo desde el móvil o el PC con una app de escritorio remoto. Sirve para probar el sistema de verdad antes de grabarlo en el SSD, sin tocar tu portátil.

**Coste: 0 €.** La prueba gratuita de Google Cloud da 300 USD para 90 días y no cobra sola: al acabar, se cierra. Pide una tarjeta para comprobar tu identidad. Una máquina de 4 núcleos y 16 GB cuesta unos 0,134 USD por hora, así que el crédito da para unas 2200 horas.

## Por qué no en GitHub

La CI ya arranca LUCIUS en una máquina virtual y saca capturas, y eso seguirá. Pero las condiciones de GitHub prohíben usar sus máquinas como escritorio remoto, incluso para probar.

## Opciones

| Opción | A favor | En contra |
|---|---|---|
| **A. Google Cloud, prueba gratuita** (recomendada) | 300 USD y 90 días; no cobra sola; acepta el disco de LUCIUS tal cual; saca capturas de la pantalla | Pide tarjeta; sin tarjeta gráfica |
| B. Azure | 200 USD | Solo 30 días; preparar el disco es más difícil |
| C. AWS | Hasta 200 USD; tiene una máquina con el perfil de tu portátil | El plan gratuito limita los tipos de máquina |
| D. Oracle, siempre gratis | Sin fecha de fin | Son procesadores Arm: LUCIUS es para Intel y AMD |

## Fases

| Fase | Qué se hace | Quién | Cómo se sabe que está | Esfuerzo |
|---|---|---|---|---|
| **N1 · Preparar** | Una variante de prueba, `lucius-nube`, con el escritorio remoto de Plasma (KRDP) y tu usuario. Se prueba en la CI, sin ninguna cuenta | Claude Code | La máquina de la CI arranca, KRDP responde y hay una captura del escritorio | high |
| **N2 · Encender** | El disco se sube a Google Cloud y se crea la máquina, con un workflow que lanzas a mano | Tú creas la cuenta y pegas una orden; Claude Code, el resto | Una captura del escritorio de LUCIUS tomada por Google Cloud | high |
| **N3 · Entrar** | Conexión privada desde tu móvil y tu PC | Tú instalas dos apps; Claude Code prepara el acceso | Abres el escritorio desde el móvil | high; la revisión del acceso, max |

### Tus pasos, cuando N1 esté en verde

1. Crear la cuenta con la prueba gratuita y una alerta de gasto. **Espera a que te avise:** los 90 días cuentan desde ese momento.
2. Pegar en Cloud Shell, la terminal de la web de Google, una orden que te daré preparada. Deja que la CI entre sin contraseñas ni claves guardadas.
3. Instalar Tailscale y «Windows App» (escritorio remoto) en el móvil o el PC.
4. Poner la contraseña del escritorio remoto en la propia máquina, nunca en el chat.
5. Apagar la máquina cuando no la uses: te daré un botón en GitHub.

## Seguridad

- El escritorio remoto **nunca se abre a Internet:** solo se llega por la red privada.
- La variante de prueba no se publica como el producto, y no lleva ninguna contraseña por defecto.
- La CI entra en Google Cloud con una identidad temporal limitada a este repositorio, sin claves guardadas.

## Riesgos

- **La fluidez:** sin tarjeta gráfica, el vídeo se comprime en el procesador. Va a servir para probar el sistema, no para juegos ni vídeo.
- **KRDP en Google Cloud no está probado.** N1 lo comprueba antes de que crees la cuenta. Si falla, queda ver el sistema con capturas y buscar otra vía.
- **Minutos de Actions:** cada disco nuevo gasta unos 45 de los 2000 al mes.

## Lo que decides tú

| # | Decisión | Recomendación |
|---|---|---|
| 1 | ¿Google Cloud, con la prueba gratuita y tu tarjeta solo para verificar? | Sí |
| 2 | ¿Permites **Tailscale**, un servicio de terceros gratuito para uso personal, solo en la variante de prueba? | Sí. La alternativa, WireGuard, ya viene en el sistema, pero hay que configurarla a mano en cada dispositivo |
| 3 | ¿Empieza N1? | Sí: no necesita ninguna cuenta |
