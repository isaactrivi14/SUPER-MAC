# Enlace: enviar archivos entre LUCIUS, iPhone, iPad, Mac y Android

> Lo pediste el 22-12-2026: «una especie de AirDrop, pero para el sistema operativo propio, y hacerlo funcional con otros dispositivos tanto de Apple como Android». Estado: **plan, pendiente de tu aprobación**. Las fuentes y los detalles están en la [investigación](INVESTIGACION.md).

## Qué tendrás

Clic derecho en un archivo, **Enviar con Enlace**, y eliges el dispositivo que tienes cerca. Lo que te envían llega con un aviso para aceptarlo, y se guarda en Descargas. Gratis, sin cuentas y sin pasar por ningún servidor: los archivos van directos por tu red.

| Entre LUCIUS y… | Qué funciona hoy con software libre | Qué hay que instalar en el otro |
|---|---|---|
| iPhone o iPad | Enviar y recibir. Desde el iPhone, con el botón Compartir | La app gratuita LocalSend. Para recibir, tiene que estar abierta |
| Mac | Enviar y recibir | La app gratuita LocalSend |
| Android | Archivos, portapapeles y avisos | La app gratuita KDE Connect, o LocalSend |
| Android, sin instalar nada | Enviar y recibir con el Quick Share del propio móvil, por Wi-Fi (fase E2) | Nada |
| Cualquier móvil, sin instalar nada | Descargar un archivo leyendo un código QR (fase E2) | Nada: el navegador |
| Otro PC con LUCIUS | Todo lo anterior | Nada |

**Lo que no se puede prometer:** aparecer en el AirDrop de un iPhone sin instalar una app. Apple no lo ha abierto. Solo hay proyectos experimentales que lo imitan: dependen de la tarjeta Wi-Fi, cortan la conexión mientras funcionan y pueden dejar de ir con cualquier actualización de iOS. Lo que Google anunció para Android es código cerrado dentro de sus móviles.

## Opciones

| Opción | A favor | En contra |
|---|---|---|
| A. Solo KDE Connect | Ninguna dependencia nueva; el emparejamiento más fuerte | En el iPhone no sale en el botón Compartir; flojo en Mac |
| **B. KDE Connect y LocalSend** (recomendada) | Cubre iPhone, iPad, Mac, Android y Windows desde el primer día, con apps gratuitas en todas las tiendas | Dos motores por debajo; LocalSend ha tenido 10 avisos de seguridad, 7 en diciembre de 2026, y hay que llevarlo siempre al día |
| C. Un servicio propio | Control total de la experiencia | Mucho mantenimiento y una puerta nueva a la red que auditar. Solo si la B se queda corta |

## Fases

| Fase | Qué se hace | Cómo se sabe que está | Esfuerzo |
|---|---|---|---|
| **E1 · Enviar y recibir** | KDE Connect y LocalSend listos al encender; «Enviar con Enlace» en Arca; las reglas del cortafuegos; una guía para conectar el iPhone y otra para el Android | En la CI, dos máquinas con LUCIUS se encuentran y se pasan un archivo de 100 MB con el mismo SHA-256. En tus dispositivos: una foto de ida y otra de vuelta | high |
| **E2 · Sin instalar nada** | El Quick Share de Android con Packet, el envío por código QR y un panel propio de Enlace en el Centro de control, con los dispositivos cercanos y arrastrar para enviar | Un Android sin apps envía una foto a LUCIUS, y un iPhone descarga un archivo con la cámara y Safari | high; la revisión de seguridad, max |
| **E3 · AirDrop directo** | Solo investigación: los proyectos experimentales y Wi-Fi Aware, el estándar abierto que Apple ya usa en iOS 26 y que en Linux aún está en desarrollo | Un informe con lo que funciona y con qué tarjetas. Nada se activa sin tu permiso | high |

## Seguridad

- **Nada se acepta solo:** cada envío pide permiso, y LocalSend sale con el PIN activado para quien no conoces.
- **Solo en redes de confianza:** los puertos se abren en la zona de casa del cortafuegos, nunca en la de redes públicas.
- **Sin nube:** ni servidores de terceros ni cuentas.
- **Al día:** LocalSend llega como Flatpak y se actualiza solo. Si tiene un aviso grave sin corregir, Enlace lo desactiva.

## Lo que decides tú

| # | Decisión | Recomendación |
|---|---|---|
| 1 | ¿Opción A, B o C? | B |
| 2 | ¿Permites añadir **LocalSend** (Apache-2.0, gratuito) en E1? | Sí |
| 3 | ¿Permites añadir **Packet** (GPL-3.0, gratuito) en E2? | Sí, con la revisión de seguridad antes |
| 4 | ¿Cuándo empieza E1? | Al terminar la percepción de Uriel (A2). Estaba prevista para la Fase 2 del sistema, y se puede adelantar porque no depende del escritorio nuevo |

En E1 necesitaré que pruebes con un iPhone y un Android de verdad: la CI no puede.

## Sin verificar

- Que KDE Connect ya venga en la imagen: lo dice la documentación de Kinoite, y se comprueba en la siguiente prueba de arranque.
- Las fichas de Flathub de LocalSend y de Packet: esa web no se abre desde el entorno de Claude Code.
- El comportamiento en redes que aíslan los dispositivos entre sí, como algunas de invitados. Ahí, la salida es el punto de acceso del propio LUCIUS.
