# Envío de archivos entre dispositivos cercanos en LUCIUS: investigación

- **Fecha de lectura de todas las fuentes:** 22-12-2026.
- **Estado:** versión completa (v1). Se puede ampliar con las pruebas de la sección 11.
- **Quién:** subagente de investigación de Claude Code (carril de sistema). Solo lectura: no se ha instalado, publicado ni creado nada fuera de este archivo.

## 0. Cómo leer este informe

- Cada dato lleva una referencia `[n]` a la lista de fuentes de la sección 12, con la URL. Todas se leyeron el **22-12-2026**.
- **(L)** = página leída directamente. **(B)** = solo el resumen del buscador, porque el proxy de la sesión bloquea el host o porque no se abrió la página. Lo marcado con (B) es **menos fiable** y conviene confirmarlo antes de decidir.
- **Verificado** = lo dice una fuente primaria (L). **No verificado** = fuente secundaria, solo (B), o deducción mía: siempre se dice.
- Hosts que el proxy rechazó y **no se reintentaron**: `ubuntuhandbook.org`, `f-droid.org`, `flathub.org`, `www.theregister.com`. El coordinador avisó además de `blog.google`, `invent.kde.org` y `develop.kde.org`. Para lo demás se usaron GitHub (sus páginas y `raw.githubusercontent.com`) y el buscador.
- Contexto del repositorio (archivos locales leídos el 22-12-2026) [77]: la imagen parte de `ghcr.io/ublue-os/kinoite-main:45` (`image/Containerfile`, líneas 20 y 30); `docs/INSPIRACION-MACOS.md` (línea 64) ya reserva **Enlace**, en la Fase 2, para «Continuidad: AirDrop, portapapeles universal y avisos del iPhone» con KDE Connect, y el prompt maestro (línea 120) habla de «KDE Connect o LocalSend».
- Nombres de terceros: «AirDrop», «Quick Share», «iPhone» o «Mac» se usan solo para hablar de compatibilidad, como piden las reglas del proyecto.

## 1. Resumen

1. **Lo que funciona hoy, con software libre y sin riesgo legal**, pide una app en el otro dispositivo: **KDE Connect** (ya viene en Kinoite) o **LocalSend** (habría que añadirlo, con permiso). Las dos exigen la **misma red** (o el punto de acceso de LUCIUS) y, en iPhone y iPad, tener la app **abierta en primer plano** para recibir.
2. **Android sin instalar nada:** LUCIUS puede hablar con el **Quick Share** nativo de Android con reimplementaciones libres: **Packet** (GPL-3.0, Flathub, con versiones en 2026 según las fechas de sus lanzamientos), sobre el núcleo de **rquickshare** (GPL-3.0). Solo por Wi-Fi en la misma red y con el Android visible para «Todos». Google no tiene cliente para Linux, aunque publica su biblioteca **Nearby** con licencia Apache-2.0.
3. **iPhone, iPad y Mac sin instalar nada (AirDrop nativo):** solo hay caminos **experimentales**, por ingeniería inversa de terceros: **Owly** (MIT, publicado el 8-10-2026) y **OpenDrop** con **OWL** (GPL-3.0; OWL, archivado el 12-10-2026). Piden una tarjeta Wi-Fi compatible, a menudo **cortan la Wi-Fi normal** mientras funcionan y solo van con el iPhone en «Todos durante 10 minutos».
4. **Novedades de 2025 y 2026:** Google hizo que Quick Share hable con AirDrop (Pixel 10 en noviembre de 2025; más de 70 Android en diciembre de 2026), sin ayuda de Apple y solo en modo «Todos». Es código cerrado dentro de Android: **no sirve en Linux**. Por la DMA, iOS 26 trae **Wi-Fi Aware** para apps; en Linux, Wi-Fi Aware (NAN) está **todavía en parches** (2025-2026) y macOS 26 no lo tiene. Apple no ha abierto AirDrop.
5. **Sin instalar nada en ningún móvil:** una **página web local con un código QR** vale para cualquier navegador, pero o va **sin cifrar** (HTTP) o con **avisos de certificado** (HTTPS autofirmado). LocalSend ya lo hace («compartir por enlace») y ha tenido fallos de seguridad justo ahí.
6. **Recomendación** (sección 10): **opción B**. En la fase 1, KDE Connect integrado y probado más LocalSend como Flatpak; en la fase 2, Packet para Android sin app y la página con QR; en la fase 3, solo investigación: AirDrop experimental y Wi-Fi Aware.

## 2. Qué se puede hacer con cada pareja

«Misma red» incluye que el móvil se conecte al punto de acceso de LUCIUS, salvo que se diga otra cosa. Todo lo de esta tabla está en las secciones 3 a 8, con sus fuentes.

### 2.1 LUCIUS ↔ LUCIUS (o cualquier Linux)

| Vía | En LUCIUS | En el otro | Red | Estado |
|---|---|---|---|---|
| KDE Connect | Ya en la imagen (heredado de Kinoite; comprobar) | Lo mismo | Misma red | El protocolo describe dos dispositivos cualesquiera, A y B [7] (L); falta probarlo entre dos VMs |
| LocalSend | Flatpak o RPM (dependencia nueva) | Lo mismo | Misma red | Multiplataforma, sin emparejar [20] (L) |
| Warpinator | Flatpak `org.x.Warpinator` (nueva) | Lo mismo, o Linux Mint | Misma subred | Es la herramienta de Linux Mint [68] (L) |
| Packet (Quick Share) | Flatpak (nueva) | Packet | Misma red | «Send and receive files to Android devices or another instance of Packet» [30] (B) |

### 2.2 LUCIUS ↔ iPhone o iPad

| Vía | En LUCIUS | En el iPhone | Red | Límites |
|---|---|---|---|---|
| KDE Connect | Ya en la imagen | App «KDE Connect» (gratis, App Store, iOS 14 o posterior) | Misma red | Solo responde en primer plano [9] (L); sin notificaciones [9] (L); no se puede enviar desde la hoja de compartir de iOS (tarea abierta en diciembre de 2025) [12] (B) |
| LocalSend | Flatpak o RPM (nueva) | App «LocalSend» (gratis, App Store, iOS 13 o posterior) | Misma red | Aparece en la hoja de compartir [21] (L); recibe solo con la app abierta [24] (B) |
| Página web con QR | Servicio propio, o LocalSend «compartir por enlace» | Nada (Safari) | Misma red | Sin cifrar, o con aviso de certificado (sección 7) |
| AirDrop nativo con Owly | Owly (MIT, nuevo y experimental) y una tarjeta Wi-Fi de la lista | Nada; AirDrop en «Todos durante 10 minutos» | No hace falta red común (AWDL) | Experimental; en modo «exclusivo» corta la Wi-Fi normal [49] (L) |
| Warpinator | Flatpak (nueva) | App «Warpinator» de un tercero (App Store) | Misma subred | Versión 1.1 de mayo de 2025, con un fallo de memoria por encima de 2 GB [69] (B) |

### 2.3 LUCIUS ↔ Mac

| Vía | En LUCIUS | En el Mac | Red | Límites |
|---|---|---|---|---|
| LocalSend | Flatpak o RPM (nueva) | App Store, Homebrew o DMG (macOS 11 o posterior) [20] (L) | Misma red | La más directa |
| KDE Connect | Ya en la imagen | La app de iOS en macOS 13 o posterior [9] (L), o versiones nocturnas de escritorio [15] (B) | Misma red | Para macOS, KDE solo publica versiones nocturnas [15] (B) |
| Quick Share | Packet (nueva) | NearDrop (Unlicense) [31] (L) | Misma red | **No verificado** que Packet y NearDrop se entiendan entre sí |
| AirDrop nativo | OpenDrop + OWL (experimental) | Nada; AirDrop en «Todos» | AWDL | OpenDrop dice enviar a iOS y macOS [47] (L); OWL está archivado [48] (L); Owly no menciona el Mac [49] (L) |
| Página web con QR | Servicio propio o LocalSend | Nada (Safari) | Misma red | Igual que con el iPhone |

### 2.4 LUCIUS ↔ Android

| Vía | En LUCIUS | En el Android | Red | Límites |
|---|---|---|---|---|
| KDE Connect | Ya en la imagen | App «KDE Connect» (Play Store o F-Droid) [13] (L) | Misma red | La más completa: archivos, portapapeles, notificaciones y control remoto [13] (L) |
| LocalSend | Flatpak o RPM (nueva) | App (Play Store o F-Droid, Android 7 o posterior) [20] (L) | Misma red | Desde la 1.18.0, transfiere en segundo plano [21] (L) |
| Quick Share nativo | Packet (Flatpak, nueva) o rquickshare | **Nada**: el Quick Share del sistema, visible para «Todos» | Misma red Wi-Fi | Solo Wi-Fi LAN; Bluetooth encendido en LUCIUS; fallos con algunos Samsung [29] [30] (L) |
| Página web con QR | Servicio propio o LocalSend | Nada (navegador) | Misma red | Igual que con el iPhone |

## 3. KDE Connect

### 3.1 En Fedora y en la imagen de LUCIUS

- **Kinoite lo incluye por defecto:** en la incidencia #283 del SIG de KDE de Fedora, un comentario dice que kde-connect ya va incluido en Kinoite y cita la #279 («Kinoite: Include kde-connect by default») [2] (B). En diciembre de 2022, un responsable de Kinoite explicó que lo meterían en la imagen porque como Flatpak no funcionaría bien [3] (B).
- **Universal Blue no lo quita:** en `packages.json` de `ublue-os/main`, las listas de Kinoite no lo añaden ni lo excluyen: añaden `icoutils`, `kate`, `ksshaskpass` y `plasma-browser-integration`, y excluyen `ffmpegthumbnailer`, `plasma-discover-rpm-ostree` y `kaccounts-fedora` [1] (L). **Deducción:** LUCIUS lo hereda. Hay que confirmarlo en la VM con `rpm -q kde-connect kdeconnectd`.
- **Versión en Fedora 45:** `kde-connect` y `kdeconnectd` 26.08.3-1.fc45 estable; 26.11.90 en Rawhide [4] [5] (B).
- **Paquetes:** `kde-connect`, `kde-connect-libs`, `kdeconnectd` (el servicio) y `kde-connect-nautilus` [4] (B).
- **Integración con Plasma:** el repositorio tiene `fileitemactionplugin` (acción del menú contextual de Dolphin), `plasmoid`, `kio`, `indicator`, `urlhandler` y `nautilus-extension` [6] (L). Falta probar qué muestra cada uno en LUCIUS.

### 3.2 Licencia

- Escritorio: GNU GPL v2 y GNU GPL v3, según el README [6] (L). Android: doble licencia GPL v2 y v3 [13] (L). iOS: GPLv3, con el compromiso de no perseguir el choque con las condiciones del App Store [10] (L).
- Compatible con distribuirlo dentro de un producto GPL-3.0-or-later.

### 3.3 Clientes

- **iPhone y iPad:** «KDE Connect», de K Desktop Environment e.V., en el App Store (`id1580245991`) [6] (L); gratis [11] (B). El README pide iOS 14 o posterior, o macOS 13 o posterior [9] (L).
  - Funciones, según la ficha: portapapeles compartido, envío de archivos, batería y estado de la red, panel táctil y teclado virtuales, mando de presentaciones y órdenes remotas, con TLS [11] (B).
  - Límites, según el README: «iOS is very much designed around foreground interactions»; que no responda en segundo plano es «more or less intended»; la sincronización de notificaciones no funciona porque las apps de iOS no pueden leer las de otras apps [9] (L).
  - No se puede enviar desde la hoja de compartir de iOS: hay una tarea abierta del 27-12-2025 [12] (B), aunque el repositorio tiene una carpeta «KDE Connect Share Extension» [9] (L). **No verificado** si ya funciona en la versión actual.
- **Android:** Play Store (`org.kde.kdeconnect_tp`) y F-Droid [6] [13] (L). Funciones: portapapeles, notificaciones (leer y contestar desde el escritorio), archivos y enlaces, mando multimedia, y panel táctil y teclado [13] (L). En F-Droid, la versión 1.36.0 se añadió el 15-10-2026 [14] (B).
- **Windows:** Microsoft Store (`9N93MRMSXBF0`) [6] (L); también Chocolatey e instalador sin conexión [15] (B).
- **macOS:** «hasn't yet been completely tested on MacOS» [6] (L); la web de descargas solo ofrece versiones nocturnas, para ARM o Intel [15] (B). En el Mac sirve también la app de iOS (macOS 13 o posterior) [9] (L).

### 3.4 Protocolo, red y puertos

- **Versión 8 del protocolo** [7] (L).
- **Descubrimiento:** al conectarse a una red o al arrancar, envía un paquete `kdeconnect.identity` por difusión UDP al puerto **1716**; además, anuncia por mDNS un servicio `_kdeconnect._udp` con su identificador como nombre [7] (L).
- **Conexión:** escucha en un puerto TCP («typically 1716») y los dos lados pasan a **TLS** [7] (L).
- **Puertos:** el servicio `kdeconnect` de firewalld («KDE Connect») abre **1714-1764 TCP y UDP** [8] (L).
- **Cortafuegos en Fedora:** hay informes de que, en Fedora 42, ni con el servicio abierto se veían los dispositivos, y de que hizo falta permitir tráfico UDP con origen en el 5353 (mDNS) [19] (B). La zona por defecto de Fedora KDE no está clara: **hay que comprobarla en la VM**.
- **Bluetooth:** las implementaciones de Android y C++ lo admiten [7] (L), pero es una opción de compilación (`BLUETOOTH_ENABLED`), experimental según informes antiguos [B: búsqueda «KDE Connect Bluetooth backend», resultados de 2017-2023]. **No verificado** si el paquete de Fedora lo activa. Para LUCIUS, se cuenta solo con la red local.

### 3.5 Emparejamiento y seguridad

- El certificado TLS de cada dispositivo lleva su identificador como nombre común [7] (L).
- Antes de emparejar se acepta cualquier certificado; ya emparejados, solo el guardado al emparejar (**fijación de certificado**) [7] (L).
- Emparejamiento: el que pide envía `kdeconnect.pair` con una marca de tiempo; el otro descarta el paquete si difiere en más de 30 minutos y pregunta al usuario [7] (L). La pantalla puede mostrar un código de verificación: los 8 primeros caracteres hexadecimales del SHA-256 de las dos claves públicas y la marca de tiempo [7] (L).
- **Fallos de 2025:**
  - 18-04-2025: cuatro avisos, entre ellos CVE-2025-32898 (el código de verificación se podía forzar por estar truncado) y CVE-2025-32899 (un paquete podía desemparejar dos dispositivos en Android); corregidos en Android 1.33.0 y en el escritorio 25.04 [18] (B).
  - 28-11-2025: **CVE-2025-66270, crítico:** suplantar dispositivos ya emparejados y saltarse la autenticación, por el paquete extra que añadió la versión 8 del protocolo. Afectaba al escritorio desde la 25.04 y antes de la 25.12. Aviso coordinado con GSConnect y Valent [16] (B). Versiones corregidas: escritorio 25.12, iOS 0.5.4, Android 1.34.4, GSConnect 68 y Valent 1.0.0.alpha.49, según SentinelOne, no según KDE [17] (B).
  - **Deducción:** la 26.08.3 de Fedora 45 es posterior a la 25.12, así que no estaría afectada.

## 4. LocalSend

### 4.1 Licencia, plataformas y estado

- **Qué es:** «LocalSend is a free, open-source app that allows you to securely share files and messages with nearby devices» [20] (L).
- **Licencia de la app:** Apache-2.0 [20] (L). La FSF la considera compatible con la GPLv3, en un solo sentido: lo Apache-2.0 puede entrar en un proyecto GPLv3, al revés no [27] [28] (B).
- **Plataformas y versiones mínimas:** Android 7.0, iOS 13.0, macOS 11 Big Sur y Windows 10; también Linux y Fire OS [20] (L).
- **Canales:** Windows, con Winget, Scoop, Chocolatey, instalador EXE y ZIP portátil; macOS, con App Store, Homebrew y DMG; Linux, con **Flathub**, Nixpkgs, Snap, AUR, TAR, DEB y AppImage; Android, con Play Store, **F-Droid** y APK; iOS, con App Store; Fire OS, con Amazon [20] (L). El README dice que no se actualiza sola [20] (L).
- **RPM:** desde la 1.19.0, «the rpm package for the first time (e.g. for Fedora users)», solo x86_64 [21] (L).
- **Fedora:** no está en los repositorios oficiales; la revisión de 2023 se cerró como NOTABUG [25] (B). Hay COPR de terceros [B: búsqueda «LocalSend Fedora COPR»].
- **Flathub:** el README lo enlaza [20] (L); el identificador `org.localsend.localsend_app` sale en buscadores [B: búsqueda «LocalSend Flathub»], porque flathub.org está bloqueado aquí.
- **Mantenimiento:** 105 400 estrellas [20] (L). Versiones [21] (L): 1.17.0 el 20 de febrero; 1.18.0 el 10 de agosto; 1.18.1 el 12 de agosto; 1.18.2 el 21 de agosto; 1.19.0 el 24 de noviembre; 1.19.1 el 12 de diciembre. La página no muestra los años: la 1.17.0 es de 2025, y la 1.18.0 y la 1.19.0, de 2026, según las URL fechadas de la prensa y del paquete de Chocolatey [26] (B). Que la 1.19.1 sea de 2026 es deducción mía.
- **Cambios de la 1.18.0** [21] (L): núcleo de red y de archivos reescrito en Rust y compartido con la app Flutter; IPv6; primera versión de la línea de órdenes; «receive via link»; sumas de comprobación activadas por defecto; en Android, transferencias en segundo plano; en Windows, LocalSend en la hoja de compartir; en Linux, decoraciones de ventana nativas.
- **Cambios de la 1.19.0** [21] (L): RPM; las sumas pasan a ser opcionales; distintivo HTTPS; diagnóstico de alcance de entrada y de salida; límite de conexiones simultáneas; «prevent senders without a client certificate from impersonating favorite devices while sharing via link»; el PIN deja de salir en la URL de las peticiones; en iOS 14 y 15, LocalSend vuelve a la hoja de compartir.
- **Cambios de la 1.19.1** [21] (L): «verify the saved fingerprint when sending to a favorite device» y un límite al tamaño del JSON de las peticiones.

### 4.2 Protocolo v2

- Documentado en `localsend/protocol`, titulado «LocalSend Protocol v2.2» [22] (L).
- Historial [22] (L): la 2.0 cambia `send-request` por `prepare-upload` y `send` por `upload`, y añade `sessionId`; la 2.1 añade el parámetro `pin`, los códigos 401 y 429 y `metadata`; la 2.2 añade el 422 cuando no coincide el `sha256`.
- Hay una carpeta `v3` con dos diagramas, `http-diagram.mermaid` y `webrtc-diagram.mermaid` [22] (L). **No verificado** su estado: la página no lo dice.
- **Descubrimiento:**
  - Multidifusión UDP a **224.0.0.167**, puerto **53317**. Se eligió el rango 224.0.0.0/24 porque algunos Android rechazan otros grupos [22] (L).
  - El anuncio lleva `alias`, `version`, `deviceModel`, `deviceType`, `fingerprint`, `port`, `protocol` (http o https), `download` y `announce` [22] (L).
  - Quien lo oye responde con `POST /api/localsend/v2/register` al origen o, si no puede, por UDP con `announce: false` [22] (L).
  - Si la multidifusión falla, modo heredado: `POST /api/localsend/v2/register` a todas las IP locales [22] (L).
- **Puntos de la API** [22] (L):

| Método | Ruta | Para qué |
|---|---|---|
| GET | `/api/localsend/v2/info` | Depuración; lo sustituye `/register` |
| POST | `/api/localsend/v2/register` | Descubrimiento en los dos sentidos |
| POST | `/api/localsend/v2/prepare-upload` | Metadatos; `?pin=` opcional |
| POST | `/api/localsend/v2/upload` | Datos (`sessionId`, `fileId`, `token`) |
| POST | `/api/localsend/v2/cancel` | Cancelar la sesión |
| POST | `/api/localsend/v2/prepare-download` | Pedir los metadatos al que envía (modo navegador) |
| GET | `/api/localsend/v2/download` | Descargar un archivo |

- **Puertos:** entrada TCP y UDP 53317; salida, cualquiera. El README recomienda desactivar el aislamiento de clientes del router, sobre todo en redes de invitados [20] (L).

### 4.3 Modelo de seguridad

- Cifrado: HTTPS, con un certificado TLS «generated on the fly on each device» [20] (L).
- La **huella** es el SHA-256 del certificado si se usa HTTPS, o una cadena aleatoria con HTTP; sirve para no descubrirse a sí mismo y para recordar dispositivos [22] (L).
- **PIN** opcional (`?pin=`): si falta o es incorrecto, 401 [22] (L).
- Cada archivo lleva un `token`; el servidor responde 403 si el token o la IP no valen [22] (L).
- El modo de descarga desde el navegador usa HTTP sin cifrar porque «browsers reject self-signed certificates» [22] (L).
- No hay emparejamiento como en KDE Connect: la confianza va por sesión, con los favoritos y el PIN. Que en la 1.19.1 se empiece a comprobar la huella al enviar a un favorito [21] (L) indica que antes no se hacía. **Deducción.**
- **Avisos de seguridad publicados (10)** [23] (L):
  - Crítico (01-08-2025): MitM por el descubrimiento UDP sin autenticar, CVE-2025-54792. Afectaba a la 1.17.0 y anteriores; corregido en la 1.18.0. Un atacante en la misma red falsifica el anuncio y se queda con los archivos, también con los favoritos [23] (L). El NVD da otra versión corregida (1.17.0) [B]: manda el aviso de GitHub.
  - Alto (25-02-2025): recorrido de rutas en la subida, con ejecución de órdenes.
  - Moderado (30-01-2026): XSS almacenado en la interfaz web por el nombre de archivo.
  - Alto (11-12-2026): compartir por la web desactiva la autenticación entre dispositivos y permite interceptar los archivos de los favoritos.
  - Del 14-12-2026, altos o moderados: inyección de órdenes con el nombre de archivo en «Mostrar en la carpeta» en Linux; el diálogo de favoritos se fía del cuerpo de la respuesta para la identidad TLS; memoria sin límite con el JSON; inyección de escapes en la terminal de la CLI (1.18.0-1.18.2); DLL hijacking en Windows; suplantación de una sala de señalización con `X-Forwarded-For`.
  - **Lectura:** el proyecto corrige deprisa, pero su superficie de red ha tenido fallos serios hasta hace una semana. Si entra en LUCIUS, tiene que actualizarse sola, por ejemplo por Flathub.
- **iOS:** en segundo plano el dispositivo desaparece de la lista; el mantenedor lo atribuye a los límites de iOS (incidencia #1468) [24] (B). Con archivos grandes y la app en segundo plano, la conexión cae a los pocos minutos (#2610) [24] (B).

### 4.4 ¿Pueden otros implementar el protocolo?

- El repositorio del protocolo **no muestra licencia**: ni archivo LICENSE ni licencia en la barra lateral. Tiene `v3/`, `.gitignore`, `CHANGELOG.md`, `README-zh-CN.md`, `README.md` y `v1.md` [22] (L).
- **Deducción y opinión, no asesoría legal:** sin licencia, el texto del documento no se puede copiar sin permiso. Aun así, implementar un protocolo a partir de su descripción es práctica común, y la propia app, que lo implementa, es Apache-2.0 [20] (L). Hay implementaciones independientes en Go, Rust y Python [B: búsqueda «localsend protocol implementations»].
- Si LUCIUS escribe la suya, conviene preguntar antes a los mantenedores. Sería una acción pública, así que necesita el visto bueno del responsable.

## 5. Quick Share de Android en Linux

### 5.1 Lo oficial de Google

- **Windows sí:** app «Quick Share» para Windows 10 de 64 bits o posterior, y Windows 11 en ARM [34] (B).
- **Linux no:** no hay cliente oficial ni anuncio en 2026 [B: búsquedas «Quick Share Linux official»].
- **Biblioteca libre de Google:** `google/nearby` reúne Nearby Connections, Nearby Presence y Nearby para sistemas empotrados; «Nearby is released under the Apache License 2.0» y «This is not an officially supported Google product» [32] (L). Tiene una carpeta `sharing` con `nearby_sharing_service.cc`, que parece la lógica de compartir (**deducción**), y plataformas `apple`, `g3`, `shared` y `windows`, sin `linux` a la vista [32] (L).
- **Bifurcación para Linux** (`kidfromjupiter/nearby`): Nearby Connections, Presence, Fast Pair y Quick Share en Linux, con systemd, NetworkManager y BlueZ 5.85 o posterior; app en Qt y AppImage [33] (L).
  - Advierte: «Things are buggy, builds may fail, documentation is non-existent, and we test in prod»; el Bluetooth clásico va a unos 20 KB/s; solo se dan por buenos Fedora 43 y Ubuntu 24.04 [33] (L).
  - La página no nombra la licencia [33] (L): presumiblemente Apache-2.0, por ser una bifurcación (**no verificado**).

### 5.2 Reimplementaciones libres

| Proyecto | Licencia | Plataforma | Qué funciona | Estado |
|---|---|---|---|---|
| **rquickshare** | GPL-3.0 | Linux (y macOS) | «Wi-Fi LAN only»; misma red; en Linux emite un anuncio Bluetooth para que Android publique su mDNS | Última versión 0.11.5, del 23-02-2025; DEB, RPM, AppImage y DMG [29] (L) |
| **Packet** | GPL-3.0 | Linux (GTK4 y libadwaita) | Solo Wi-Fi LAN; Bluetooth encendido; usa el núcleo de rquickshare | Flathub `io.github.nozwock.Packet` [30] (L)+(B); 0.7.3 el 2 de octubre, de 2026 según deduzco: la 0.5.4 es del 26 de agosto de 2025 y después vinieron la 0.6.0 (17 de abril) y la 0.7.x [30] (L) |
| **NearDrop** | Unlicense | Solo macOS | Recibe y envía; solo Wi-Fi LAN; sin Bluetooth, así que Android necesita un QR o un atajo | Documenta el protocolo en `PROTOCOL.md` [31] (L) |
| **NearShare** | MIT | Snap y DEB | Dice hablar con Android, Windows y NearDrop | Muy pocas estrellas [35] (B) |

- **Empaquetado en Fedora:** no se encontraron rquickshare ni Packet en los repositorios oficiales; rquickshare publica su propio RPM y Packet está en Flathub [29] (L) [B: búsqueda «rquickshare Fedora package»].
- **Detalles del protocolo** (de `PROTOCOL.md`, por ingeniería inversa de las fuentes de Chromium y de un APK descompilado de los servicios de Google) [31] (L):
  - Descubrimiento por mDNS (`_FC9F5ED42C8A._tcp`) y anuncio BLE (UUID `fe2c`).
  - Intercambio de claves UKEY2 (ECDSA y HKDF-SHA256); después, AES-CBC con HMAC-SHA256 y un PIN de 4 dígitos.
- **Límites comunes:**
  - Android no siempre publica su mDNS, «even when in "Everyone" mode»; los cambios de Samsung pueden romper los trucos [29] (L).
  - Ninguna implementa Wi-Fi Direct, punto de acceso ni Bluetooth como medio de transferencia [29] [30] [31] (L).
  - El modo «Contactos» de Quick Share requiere certificados de la cuenta de Google. **No verificado:** `PROTOCOL.md` solo supone que el paso «paired key encryption» tiene que ver con la visibilidad [31] (L).
- **Notas legales:**
  - No se encontró ninguna retirada ni queja de Google contra estos proyectos [B: búsqueda «rquickshare NearDrop takedown»].
  - «Quick Share» es una marca: solo se nombraría para hablar de compatibilidad.
  - Que Google publique Nearby con Apache-2.0 [32] (L) da una base legal más limpia que la ingeniería inversa, pero sin soporte para Linux.

## 6. AirDrop nativo

### 6.1 Quick Share ↔ AirDrop en Android (noviembre de 2025 en adelante)

- **Anuncio:** 20-11-2025. Envío en los dos sentidos entre Android y iPhone, iPad y Mac, empezando por los Pixel 10 [36] [37] [38] (B).
- **Requisito:** el aparato de Apple tiene que estar en AirDrop «Todos durante 10 minutos». Google dice que es «just the first step» y que querría trabajar con Apple para el modo «Solo contactos» [36] [37] (B).
- **Seguridad, según Google:** capa de interoperabilidad escrita en Rust; revisión independiente de NetSPI (agosto de 2025); el receptor aprueba cada archivo; de igual a igual, sin servidores [36] (B). Apple no participó [38] (B).
- **Cómo funciona por dentro:** Google no lo ha documentado. Las pruebas de 9to5Google indican que **no usa Wi-Fi Aware**, y en febrero de 2026 añadieron que la llegada de Wi-Fi Aware a iOS por la DMA probablemente no tuvo nada que ver [39] (B). Mishaal Rahman y Android Authority apuntan a una reimplementación de **AWDL** [39] [40] (B). Un informe dice que el modo «Solo contactos» depende de certificados de Apple que Google no puede generar [40] (B). **Todo esto, no verificado.**
- **Apple:** no ha dicho nada en público. Según Notebookcheck, Mark Gurman habría contado que Apple quería «kill this ASAP» (de segunda mano) [41] (B). No se encontró ningún bloqueo hasta diciembre de 2026 [B: búsqueda «Apple blocks Quick Share AirDrop»].
- **Expansión:**
  - Pixel 9, salvo el 9a: 17-02-2026 [42] (B). Google lo sacó de los Pixel al pasar la extensión de Quick Share a un APK de la Play Store [80] (B).
  - Samsung, en marzo y abril de 2026 [45] (B); dos móviles más, de Oppo y de Vivo, el 28-04-2026 [B: 9to5Google, 28-04-2026].
  - **Más de 70 dispositivos** el 08-12-2026 [43] (B).
  - La ayuda de Google cita Pixel 8a o posterior y algunos Samsung, Oppo, OnePlus, Vivo, Xiaomi, Honor, Transsion y Motorola; hasta 1000 archivos por sesión y 20 receptores de Apple a la vez [44] (B).
- **iOS 26.2** añadió los «códigos de AirDrop», para seguir en contacto 30 días con alguien que no está en tus contactos [46] (B). **No verificado** cómo afecta a Android o a Owly; Owly, de octubre de 2026, sigue pidiendo «Todos durante 10 minutos» [49] (L).
- **¿Sirve en Linux?** No: es una parte cerrada del Quick Share de Android. Lo más parecido en Linux es Owly (6.2).

### 6.2 OpenDrop, OWL y Owly (ingeniería inversa de terceros)

| | OpenDrop | OWL | Owly |
|---|---|---|---|
| Qué es | AirDrop en Python [47] (L) | AWDL para Linux y macOS [48] (L) | AWDL y AirDrop en Rust, con servicio `owlyd` y CLI [49] (L) |
| Licencia | GPL-3.0 [47] (L) | GPL-3.0 [48] (L) | MIT [49] (L) |
| Estado | «experimental software»; el autor no tiene tiempo para los límites conocidos; incidencias abiertas hasta el 20-11-2026 [47] (L) | «no longer maintained»; **archivado el 12-10-2026** [48] (L) | Publicado el 8-10-2026 [50] (B); 3500 estrellas y 27 PR abiertos [49] (L) |
| Hardware | Linux con OWL, o macOS [47] (L) | Monitor activo con inyección de tramas; probado con Atheros AR9280; ni VMs ni WSL [48] (L) | Lista por tarjeta (abajo) [49] (L) |
| Con iOS y macOS | Envía solo a quien es visible para «Todos»; «Solo contactos» exige certificados firmados por Apple; no verifica el certificado TLS; acepta cualquier archivo que le llegue; no envía varios archivos a la vez [47] (L) | Sin conexión simultánea a un punto de acceso; canales 6, 44 o 149 [48] (L) | El iPhone en «Todos durante 10 minutos»; «The iPhone can stop answering»; el Mac no se menciona [49] (L) |

- **Tarjetas de Owly** [49] (L):
  - **Funcionan:** Intel 9260, 9560, AX200, AX201, AX210, AX211 y BE200, en modo «exclusivo» (la Wi-Fi normal se cae mientras está activo); MediaTek MT7925 y varias Realtek rtw89, en modo «compartido» (exige el router en el canal 6, 44 o 149); Atheros ath9k.
  - **Fallan:** Qualcomm WCN6855 y WCN7850, Intel 7265, 3168, 8260 y 8265, MediaTek MT7927 y Realtek RTL8821CE, entre otras.
  - Paquete RPM para Fedora 44 o posterior. Hay que abrir el TCP 8771 en `awdl0`. Es lento en el canal 6: una foto de 2,4 MB tardó entre 10 y 17 s con una AX201.
- **Especificación de Owly** (`docs/SPEC.md`), que se declara independiente y sin relación con Apple [49] (L):
  - Capas: anuncio BLE para despertar al receptor, AWDL, IPv6 de enlace local, mDNS `_airdrop._tcp`, TLS (se aceptan certificados autofirmados) y HTTP/1.1 con plists binarios, en `/Discover`, `/Ask` y `/Upload` (archivo CPIO).
  - Un receptor en «Solo contactos» contesta 401 si el registro firmado por Apple no coincide con sus contactos.
- **Afirmación de terceros, no verificada:** OpenDrop sin parches no completa transferencias con iOS 26 [B: búsqueda «OpenDrop iOS 26»].
- **Riesgos para LUCIUS:**
  - Las reglas excluyen hacer ingeniería inversa de binarios de Apple. Usar una implementación ajena no es hacerla nosotros, pero el protocolo es privado de Apple: puede cambiarlo y romperlo en cualquier actualización.
  - La directiva europea 2009/24/CE (artículo 6) permite descompilar para lograr interoperabilidad solo con condiciones estrictas [76] (B). **No es asesoría legal:** habría que consultarlo.
  - Técnicos: el servicio se adueña de la tarjeta Wi-Fi [49] (L), depende del chip y solo funciona con el iPhone en «Todos».

### 6.3 La DMA de la UE y Wi-Fi Aware

- **Decisiones del 19-03-2025:** DMA.100203 (dispositivos conectados, 9 funciones) y DMA.100204 (proceso de solicitudes) [51] [54] (B).
- **Wi-Fi de igual a igual de alto ancho de banda:** la Comisión fijó la solución propuesta por Apple, **Wi-Fi Aware** en lugar de AWDL [B: búsqueda en digital-markets-act.ec.europa.eu]. Plazos: **Wi-Fi Aware 4.0 en iOS 26** y **Wi-Fi Aware 5.0** en la siguiente versión de iOS, como mucho nueve meses después de publicarse esa especificación [51] (B).
- **Transferencia de archivos de corto alcance:** «Apple will have to provide third parties with access to all features needed to offer a feature-rich close-range wireless file transfer service similar to AirDrop» [52] (B). Incluye descubrir dispositivos cercanos, transferencias de alto ancho de banda en segundo plano y que lo recibido aparezca en las apps correspondientes [52] (B). Plazo: transferencias **con la app de destino abierta, antes del 1-06-2026** [51] (B).
- **No obliga a abrir el protocolo de AirDrop:** según Macwelt, basta con ofrecer una alternativa al nivel del sistema, y Apple no tiene que usarla en sus apps [65] (B). Que se exija la misma elección «Todos o Solo contactos» para las apps de terceros sale de un extracto en un foro: **no verificado**.
- **Lo que Apple ha publicado:**
  - El **framework Wi-Fi Aware**, en iOS 26.0 y para todo el mundo [53] [55] (B). Funciona en iPhone 12 o posterior, según la nota técnica TN3111 [57] (B).
  - El emparejamiento se hace con **DeviceDiscoveryUI** (que admite dispositivos de Apple y de terceros) o con **AccessorySetupKit** [56] (B). Según el soporte técnico de Apple, emparejar es obligatorio [58] (B).
  - El 11-05-2026, la Comisión cita AccessorySetupKit, Wi-Fi Aware y DeviceDiscoveryUI como lo que permite a terceros hacer apps parecidas a AirDrop [53] (B).
- **Interoperabilidad real:**
  - Foros de Apple, durante iOS 26: emparejar iOS con Android falla o no se guarda; un caso se debió a que el anuncio del Android no traía el campo DCEA [58] (B).
  - Espressif enlazó un ESP32-C5 con un iPhone por Wi-Fi Aware (agosto de 2026): PIN de 6 dígitos, ESP-IDF 6.1 o posterior, iOS 26 [60] (B). Con AccessorySetupKit en iOS 26.5 hay errores («not Wi-Fi Aware capable») que, según un desarrollador, desaparecen en iOS 27 [60] (B).
  - **macOS 26 no tiene Wi-Fi Aware** [59] (B).
  - El iPhone nunca ha ofrecido Wi-Fi Direct a las apps, y su Wi-Fi de igual a igual (AWDL) no está documentado para terceros [57] (B).
- **Estado jurídico y político:**
  - Apple recurrió en junio de 2025 [61] (B); en septiembre de 2026, el recurso sobre las decisiones de especificación seguía pendiente [62] (B). La sentencia del 8-07-2026 trataba otra cosa: la designación de Apple como guardián [62] (B).
  - La FSFE (20-04-2026): de 56 solicitudes formales de interoperabilidad, ninguna resuelta a 22-03-2026 [63] (B).
- **2026:** no se encontró ningún anuncio de Apple que abra AirDrop ni un sucesor a terceros [B: varias búsquedas]. iOS 27 (presentado el 8-06-2026) promete un AirDrop «más rápido», sin abrirlo [66] (B).
- **¿Sirve en Linux?** **Todavía no.** En 2025 y 2026 se han enviado parches de NAN (Wi-Fi Aware) para cfg80211 y nl80211 (camino de datos), iwlwifi y wpa_supplicant (descubrimiento sincronizado, camino de datos y bootstrapping); un commit de FreeBSD dice que iwlwifi empezó a soportar Wi-Fi Aware en Linux 7.0 [67] (B). **No verificado** qué está ya en el núcleo, ni que Fedora 45 lo traiga.
  - Aunque llegue, solo serviría con una **app** en el iPhone que use Wi-Fi Aware (ni KDE Connect ni LocalSend lo usan; no se encontró ningún plan) y pasando el emparejamiento obligatorio de Apple.

## 7. Sin instalar nada en el otro lado

### 7.1 Página web local con código QR

- **El flujo:** LUCIUS abre un servidor web temporal y muestra un QR con `http(s)://<IP local>:<puerto>/<token>`. El móvil lo abre con la cámara y el navegador, y descarga lo compartido o sube archivos a LUCIUS, que pide confirmación.
- **Ya existe en LocalSend:**
  - Desde un QR o un enlace, quien no tiene la app puede descargar los archivos, uno a uno [B: búsqueda «LocalSend share via link»].
  - Desde la 1.18.0 hay «receive via link» [21] (L): una página en la que se pueden soltar archivos [B: búsqueda].
  - El protocolo lo describe como «Reverse File Transfer» (`prepare-download` y `download`) [22] (L).
- **Si el móvil no está en la misma red:** LUCIUS puede crear un punto de acceso con NetworkManager y mostrar antes un QR de Wi-Fi (`WIFI:S:<red>;T:WPA;P:<clave>;;`). La cámara del iPhone los lee desde iOS 11 [75] (B). **No verificado** en Android, ni que la tarjeta de cada equipo pueda dar punto de acceso y seguir conectada a otra red a la vez.
- **Riesgos:**
  1. **HTTP sin cifrar:** el propio LocalSend lo usa porque los navegadores rechazan los certificados autofirmados [22] (L). Cualquiera en la misma Wi-Fi podría leer o cambiar los archivos, y una red de invitados abierta empeora las cosas.
  2. **HTTPS autofirmado:** el navegador avisa y acostumbra a la gente a saltarse el aviso. Un certificado válido exige un dominio, que cuesta dinero o depende de terceros, y choca con el coste cero. Instalar una CA en el móvil ya es «instalar algo».
  3. **El enlace es una llave:** tiene que ser aleatorio, de un solo uso, caducar en minutos y servir para una sola sesión; mejor con un código corto que se compruebe en la pantalla de LUCIUS.
  4. **Superficie web en la LAN:** LocalSend ha tenido aquí recorrido de rutas (febrero de 2025), XSS por el nombre de archivo (enero de 2026), «Web sharing disables native peer authentication» (diciembre de 2026) e inyección de órdenes con el nombre de archivo en Linux (diciembre de 2026) [23] (L). Hay que sanear nombres, limitar tamaños y no cargar nada externo.
  5. **Redes con aislamiento de clientes**, como las de invitados o las públicas: no funciona [20] (L).
  6. **Cortafuegos:** abrir el puerto solo mientras dura el envío.
  7. **Navegadores móviles:** el tamaño máximo y el comportamiento con archivos grandes en Safari para iOS están **por probar**.
- **Alternativa:** alojar PairDrop en LUCIUS (GPL-3.0; WebRTC, con un servidor Node.js; PWA; hoja de compartir en Android, y en iOS con un Atajo de la comunidad) [72] (L)+(B). Añade Node.js como dependencia, y su TURN haría salir datos de la LAN si no se desactiva [72] (L).

### 7.2 Protocolos nativos, sin app

- **Android:** Packet o rquickshare reciben y envían al Quick Share del sistema (sección 5): es la opción sin app más sólida.
- **iPhone, iPad y Mac:** solo AirDrop por ingeniería inversa (Owly, OpenDrop): experimental (sección 6.2).

## 8. Otras opciones

- **Warpinator** (Linux Mint) [68] (L):
  - GPL-3.0; red local, en la misma subred.
  - Puerto 42000 para las transferencias y 42001 para la autenticación; ahora solo TCP.
  - «Código de grupo», por defecto «Warpinator», de 8 a 32 caracteres. El modo seguro se activa cambiándolo; mientras no se cambie, la app se cierra a los 60 minutos y hay que aprobar cada envío.
  - Aísla las carpetas con Landlock o Bubblewrap.
  - Flathub `org.x.Warpinator`. Clientes no oficiales para Android (slowscript) y Windows (winpinator, warpinator-windows).
  - Android: F-Droid 1.9, del 28-12-2025 [71] (B). iOS: app «Warpinator» de un tercero, iOS 13 o posterior, versión 1.1 del 30-05-2025 [69] (B); su repositorio, GPL-3.0, aún habla de TestFlight [70] (L).
  - Fedora: no se encontró en los repositorios oficiales [B: búsqueda «warpinator Fedora»].
  - Para LUCIUS, valdría para hablar con Linux Mint; no aporta nada para iPhone.
- **PairDrop y Snapdrop:**
  - PairDrop: GPL-3.0, «Inspired by Apple's AirDrop» y bifurcación de Snapdrop. WebRTC entre navegadores. En la misma red se ven solos; fuera de ella, por TURN. Emparejamiento persistente por secretos compartidos y salas públicas temporales. Autoalojable con Docker o Node.js [72] (L).
  - Snapdrop: «Snapdrop has been acquired by LimeWire» [73] (L), según PitchBook el 11-02-2025 [73] (B).
  - Usar el servicio público de un tercero va en contra de la privacidad de LUCIUS; autoalojarlo es la opción 7.1.
- **Wi-Fi Direct en Linux:**
  - NetworkManager tiene conexiones `wifi-p2p` desde la 1.16 (propiedad `peer`, la MAC del otro; dispositivo `p2p-dev-wlan0`) [74] (B). wpa_supplicant implementa P2P (**no verificado** aquí).
  - Sirve con Android, no con el iPhone [57] (B). Ni KDE Connect, ni rquickshare, ni Packet lo usan como medio [29] [30] (L) [78] (B).
- **En la hoja de compartir del iPhone, con una app:**
  - **LocalSend** sí aparece [21] (L).
  - **KDE Connect**, según una tarea abierta en diciembre de 2025, todavía no [12] (B).
  - **PairDrop**, con un Atajo de la comunidad [72] (B).
  - No hay ningún protocolo abierto que aparezca en el panel de AirDrop: eso solo es posible en el modo «Todos», haciéndose pasar por AirDrop (sección 6).

## 9. Tabla comparativa

| Opción | iPhone y iPad | Android | Mac | App en el otro lado | Misma red | Licencia | Madurez | Riesgo legal o técnico |
|---|---|---|---|---|---|---|---|---|
| KDE Connect | Sí, con la app abierta | Sí, completa | App de iOS (macOS 13 o posterior) o versión nocturna | Sí | Sí | GPL-2.0 y GPL-3.0 | Alta en Android, media en iOS | Bajo; CVE críticos en 2025, ya corregidos |
| LocalSend | Sí, con hoja de compartir y la app abierta para recibir | Sí | Sí | Sí, o el navegador por enlace | Sí | Apache-2.0 | Alta en uso; 10 avisos de seguridad, 7 de diciembre de 2026 | Medio: confianza sin emparejar; superficie web |
| Quick Share (Packet o rquickshare) | No | Sí, sin app | Quizá, con NearDrop (no verificado) | No en Android | Sí, por Wi-Fi | GPL-3.0 | Media: Packet, activo en 2026; rquickshare, parado desde febrero de 2025 | Medio: protocolo de Google por ingeniería inversa; Google o Samsung pueden romperlo |
| AirDrop con Owly | Sí, sin app, en «Todos» | No | No documentado | No | No (AWDL) | MIT | Baja: de octubre de 2026 | Alto: protocolo privado de Apple; según la tarjeta; corta la Wi-Fi |
| OpenDrop con OWL | Sí, en «Todos» | No | Sí, en «Todos» | No | No (AWDL) | GPL-3.0 | Baja: OWL, archivado | Alto: sin mantenimiento; inyección de tramas |
| Página web con QR | Sí, con Safari | Sí | Sí | No | Sí, o el punto de acceso de LUCIUS | La nuestra, GPL-3.0 | La de lo que hagamos | Medio: HTTP sin cifrar o aviso de certificado |
| Warpinator | App de un tercero | App no oficial | No | Sí | Sí | GPL-3.0 | Media | Bajo; clientes no oficiales |
| PairDrop autoalojado | Sí, con el navegador | Sí | Sí | No | Sí, o con TURN | GPL-3.0 | Media | Medio: Node.js; WebRTC |
| Wi-Fi Aware (futuro) | Solo con una app (iOS 26, iPhone 12 o posterior) | Sí, con una app | No: macOS 26 no lo tiene | Sí | No | — | Muy baja en Linux | Alto: parches en curso; emparejar con Apple da problemas |

## 10. Opciones y recomendación

### Opción A: Enlace solo con KDE Connect (lo mínimo)

- **Qué:** KDE Connect, que ya va en la imagen (comprobarlo), con estilo Áurea, la acción de Dolphin o Arca para enviar, el servicio `kdeconnect` en la zona activa del cortafuegos y una página de ayuda para instalar la app en iPhone y Android.
- **Dependencias nuevas:** ninguna.
- **Seguridad:** emparejamiento con fijación de certificado [7] (L); en 2025 tuvo un fallo crítico, ya corregido [16] (B). Hay que seguir sus avisos.
- **Límites:** en iPhone, solo con la app abierta y sin la hoja de compartir [9] (L) [12] (B); en Mac, flojo [15] (B).

### Opción B: Enlace con dos motores, KDE Connect y LocalSend (**recomendada**)

- **Fase 1:**
  - Opción A, más **LocalSend como Flatpak de Flathub**, que no hace falta superponer en la imagen y se actualiza con los Flatpak del sistema (hay que comprobar que la imagen los actualiza sola). Alternativa: su RPM oficial, solo x86_64.
  - Un servicio de firewalld propio para el 53317 TCP y UDP.
  - Un menú «Enviar» en Arca que ofrezca los dos.
- **Por qué:**
  - KDE Connect da la integración con Android: notificaciones, portapapeles y emparejamiento fuerte.
  - LocalSend da lo más parecido a AirDrop con iPhone, iPad, Mac y Windows: sin emparejar, en la hoja de compartir de iOS, con apps gratuitas en todas las tiendas.
- **Fase 2:**
  - **Packet** (Flatpak, GPL-3.0), como receptor opcional de Quick Share para Android sin app.
  - El envío **por enlace y QR**, reutilizando el de LocalSend antes que escribir uno.
- **Fase 3 (investigación y opcional):** Owly, para AirDrop sin app con tarjetas de la lista, desactivado por defecto y con aviso; seguir de cerca Wi-Fi Aware en Linux y la DMA.
- **Dependencias nuevas, para pedir permiso al responsable:** LocalSend (Apache-2.0), Packet (GPL-3.0) y, en la fase 3, Owly (MIT). Las tres son compatibles con GPL-3.0-or-later [27] (B).
- **Seguridad:**
  - El modelo de LocalSend es más débil que el de KDE Connect: sin emparejar, con el PIN opcional, y con muchos avisos, siete de ellos de diciembre de 2026 [23] (L).
  - Hay que tenerlo siempre al día, plantearse activar por defecto el PIN al recibir (existe desde la 1.15.3, según su registro de cambios [B: búsqueda «LocalSend require PIN»]) y no dejarlo visible en redes públicas.
  - Abrir el 53317 solo en la zona de las redes de confianza.

### Opción C: Enlace propio (un servicio de LUCIUS)

- **Qué:** un servicio GPL-3.0 que hable el protocolo v2.2 de LocalSend, documentado y con el código de referencia en Apache-2.0, y reciba Quick Share. Para Quick Share, el núcleo de rquickshare (GPL-3.0) o la biblioteca Nearby de Google (Apache-2.0). Con la página QR y la interfaz en Áurea.
- **Ventajas:** control total de la experiencia y de la seguridad, y una sola interfaz.
- **Costes:** mucho mantenimiento; una superficie de red nueva que auditar, con nivel **max** según AGENTS.md; protocolos de terceros que pueden cambiar; y, para LocalSend, preguntar antes a sus mantenedores (acción pública).
- **Cuándo:** solo si las opciones A y B se quedan cortas en la experiencia.

### Recomendación

- **La B, por fases:** con ella, LUCIUS funciona desde ya con iPhone, iPad, Mac, Android y Windows usando apps libres y gratuitas, sin escribir código de red propio.
- **AirDrop y Quick Share nativos,** como añadidos opcionales con su riesgo declarado.
- **La C,** solo si luego hace falta.
- **Esfuerzo:**
  - **high** para el plan y la integración de la fase 1: varios archivos y decisiones de cortafuegos y Flatpak.
  - **max** para la revisión de seguridad antes de exponer un servicio de red nuevo (fases 2 y 3, u opción C).

## 11. Qué falta probar

**En la VM de la CI:**

1. `rpm -q kde-connect kdeconnectd` en la imagen de LUCIUS, y que `kdeconnectd` arranque en la sesión.
2. `firewall-cmd --get-active-zones`, `--list-all` y `--info-service=kdeconnect`: que la zona activa deje pasar 1714-1764 y el mDNS (5353).
3. **Dos VMs de LUCIUS** en una red virtual que deje pasar difusión y multidifusión (con QEMU, una red de usuario no sirve; hace falta un puente o una red por socket): emparejar con KDE Connect, enviar un archivo y verlo en las capturas. Lo mismo con LocalSend (multidifusión 224.0.0.167:53317), si se aprueba.
4. La acción de Dolphin o Arca (`fileitemactionplugin`) y la bandeja (`indicator`) con el tema Áurea.

**Con dispositivos reales** (no se puede en la CI; lo haría el responsable, sin guardar datos personales en el repositorio):

5. iPhone o iPad con KDE Connect y con LocalSend: enviar y recibir; la app en segundo plano; la hoja de compartir.
6. Android con KDE Connect, con LocalSend y con el Quick Share del sistema hacia Packet (visibilidad «Todos»).
7. Mac con LocalSend, y con la app de KDE Connect de macOS 13 o posterior.
8. Redes: el router de casa, una red de invitados con aislamiento y el punto de acceso de LUCIUS con un QR de Wi-Fi.
9. Fase 3, opcional: Owly solo en un equipo con una tarjeta de la lista (por ejemplo, Intel AX2xx), viendo cuánto tiempo se cae la Wi-Fi, y la velocidad.

**Datos por confirmar** (marcados con (B)):

10. Los plazos exactos de la DMA, abriendo las decisiones en EUR-Lex.
11. La lista oficial de Android compatibles con AirDrop.
12. El estado de los parches de NAN en el núcleo (Linux 7.x) y en wpa_supplicant.
13. Si la extensión para la hoja de compartir de KDE Connect en iOS ya está publicada.
14. Las fichas de Flathub de LocalSend y de Packet: el host está bloqueado aquí.

## 12. Fuentes (todas leídas el 22-12-2026)

1. ublue-os/main, `packages.json`: https://github.com/ublue-os/main/blob/main/packages.json (L)
2. Fedora KDE SIG, incidencia #283: https://pagure.io/fedora-kde/SIG/issue/283 (B)
3. «KDE Connect in Kinoite», Fedora Discussion: https://ask.fedoraproject.org/t/kde-connect-in-kinoite/29541/3 (B)
4. Fedora Packages, kde-connect: https://packages.fedoraproject.org/pkgs/kde-connect/kde-connect/ (B)
5. Fedora Packages, kdeconnectd: https://packages.fedoraproject.org/pkgs/kde-connect/kdeconnectd/ (B)
6. KDE/kdeconnect-kde (réplica en GitHub), README y carpetas: https://github.com/KDE/kdeconnect-kde (L)
7. Protocolo de KDE Connect: https://raw.githubusercontent.com/KDE/kdeconnect-meta/master/protocol.md (L)
8. firewalld, `kdeconnect.xml`: https://github.com/firewalld/firewalld/blob/main/config/services/kdeconnect.xml (L)
9. KDE/kdeconnect-ios, README: https://github.com/KDE/kdeconnect-ios y https://raw.githubusercontent.com/KDE/kdeconnect-ios/master/README.md (L)
10. KDE/kdeconnect-ios, `License.md`: https://github.com/KDE/kdeconnect-ios/blob/master/License.md (L)
11. App Store, KDE Connect: https://apps.apple.com/us/app/kde-connect/id1580245991 (B)
12. KDE Phabricator T18405, «Send Files from Share Dialog on IOS»: https://phabricator.kde.org/T18405 (B)
13. KDE/kdeconnect-android, README: https://github.com/KDE/kdeconnect-android (L)
14. F-Droid, KDE Connect: https://f-droid.org/packages/org.kde.kdeconnect_tp (B)
15. Descargas de KDE Connect: https://kdeconnect.kde.org/download.html (B)
16. Aviso de seguridad de KDE, 28-11-2025: https://kde.org/info/security/advisory-20251128-1.txt (B)
17. SentinelOne, CVE-2025-66270: https://www.sentinelone.com/vulnerability-database/cve-2025-66270/ (B)
18. Avisos de seguridad de KDE, 18-04-2025: https://kde.org/info/security/advisory-20250418-1.txt (y -2, -3 y -4) (B)
19. Bug de KDE 509189: https://bugs.kde.org/show_bug.cgi?id=509189 (B)
20. localsend/localsend, README: https://github.com/localsend/localsend (L)
21. Versiones de LocalSend: https://github.com/localsend/localsend/releases, y las etiquetas v1.18.0, v1.19.0 y v1.19.1 (L)
22. localsend/protocol (README, CHANGELOG y v3): https://github.com/localsend/protocol y https://raw.githubusercontent.com/localsend/protocol/main/README.md (L)
23. Seguridad de LocalSend: https://github.com/localsend/localsend/security y https://github.com/localsend/localsend/security/advisories/GHSA-424h-5f6m-x63f (L)
24. Incidencias de LocalSend #1468 y #2610: https://github.com/localsend/localsend/issues/1468 y https://github.com/localsend/localsend/issues/2610 (B)
25. Revisión de paquete de Fedora para LocalSend: https://bugzilla.redhat.com/show_bug.cgi?id=2249172 (B)
26. Fechas de LocalSend 1.18 y 1.19: https://ubuntuhandbook.org/index.php/2026/11/localsend-1-19-0-released-with-rpm-package-for-fedora-rhel-opensuse/, https://ubuntuhandbook.org/index.php/2026/08/the-airdrop-alternative-localsend-1-18-0-released-with-cli-support/ y https://community.chocolatey.org/packages/localsend.portable/1.18.0.20260914 (B; solo las URL)
27. FSF, lista de licencias: https://www.gnu.org/licenses/license-list.html (B)
28. Apache, compatibilidad con la GPL: https://www.apache.org/licenses/GPL-compatibility.html (B)
29. rquickshare: https://github.com/Martichou/rquickshare y https://github.com/Martichou/rquickshare/releases (L)
30. Packet: https://github.com/nozwock/packet y https://github.com/nozwock/packet/releases (L); Flathub `io.github.nozwock.Packet` (B)
31. NearDrop: https://github.com/grishka/NearDrop y https://raw.githubusercontent.com/grishka/NearDrop/master/PROTOCOL.md (L)
32. google/nearby: https://github.com/google/nearby, https://github.com/google/nearby/tree/main/sharing y https://github.com/google/nearby/tree/main/internal/platform/implementation (L)
33. kidfromjupiter/nearby: https://github.com/kidfromjupiter/nearby (L)
34. Google, Quick Share con Windows: https://www.android.com/quick-share/with-windows-pc/ (B)
35. NearShare en Snapcraft: https://snapcraft.io/nearshare (B)
36. Blog de seguridad de Google, 11-2025: https://security.googleblog.com/2025/11/android-quick-share-support-for-airdrop-security.html (B; blog.google, bloqueado)
37. 9to5Google, 20-11-2025: https://9to5google.com/2025/11/20/android-quick-share-airdrop-pixel-10/ (B)
38. TechCrunch, 20-11-2025: https://techcrunch.com/2025/11/20/androids-quick-share-now-works-with-iphones-airdrop-starting-with-the-pixel-10-lineup (B)
39. 9to5Google, 21-11-2025 (con la nota de 02-2026): https://9to5google.com/2025/11/21/googles-airdrop-support-for-pixel-10-likely-exists-because-of-the-eus-apple-ruling/ (B)
40. Android Authority: https://www.androidauthority.com/amazed-concerned-google-bold-pixel-airdrop-move-3618462/ (B)
41. MacRumors, 20-11-2025: https://www.macrumors.com/2025/11/20/google-iphone-airdrop-surprise/, y Notebookcheck: https://www.notebookcheck.net/Apple-wants-to-kill-Android-to-iPhone-file-transfer-but-fears-regulatory-backlash.1168035.0.html (B)
42. MacRumors, 17-02-2026: https://www.macrumors.com/2026/02/17/android-iphone-airdrop-pixel-9-support/ (B)
43. 9to5Google, 08-12-2026: https://9to5google.com/2026/12/08/android-airdrop-expansion-list-of-devices/ (B)
44. Ayuda de Google, Quick Share: https://support.google.com/android/answer/9286773 (B)
45. MacRumors, 02-06-2026: https://www.macrumors.com/2026/06/02/google-airdrop-support-more-android-phones/ (B)
46. 9to5Mac, 12-12-2025, códigos de AirDrop: https://9to5mac.com/2025/12/12/ios-26-2-adds-new-airdrop-codes-feature-heres-how-it-works/ (B)
47. OpenDrop: https://github.com/seemoo-lab/opendrop y https://github.com/seemoo-lab/opendrop/issues (L)
48. OWL: https://github.com/seemoo-lab/owl (L)
49. Owly: https://github.com/t4t5/owly, https://raw.githubusercontent.com/t4t5/owly/main/README.md y https://raw.githubusercontent.com/t4t5/owly/main/docs/SPEC.md (L)
50. iPhoneSoft, 13-10-2026: https://iphonesoft.fr/2026/10/13/airdrop-fonctionne-linux-projet-open-source (B)
51. Comisión Europea, procedimientos de especificación de Apple: https://digital-markets-act.ec.europa.eu/businesses-portal/interoperability/apple-specification-proceedings-interoperability-connected-devices-and-request-based-process_en (B)
52. Resumen del caso DMA.100203: https://ec.europa.eu/competition/digital_markets_act/cases/20253/DMA_100203_1283.pdf (B)
53. Comisión Europea, ficha del 11-05-2026: https://digital-markets-act.ec.europa.eu/factsheet-how-dma-making-smartphones-better-interoperability-and-data-portability-case-studies-2026-05-11_en (B)
54. EUR-Lex, resumen de la decisión (C/2025/4646): https://eur-lex.europa.eu/eli/C/2025/4646/oj/eng (B)
55. MacRumors, 21-06-2025: https://www.macrumors.com/2025/06/21/ios-26-adding-two-new-wi-fi-features/ (B)
56. Apple, documentación de Wi-Fi Aware y DeviceDiscoveryUI: https://developer.apple.com/documentation/wifiaware y https://developer.apple.com/documentation/devicediscoveryui (B)
57. Apple, TN3111 (las API de Wi-Fi en iOS): https://developer.apple.com/documentation/technotes/tn3111-ios-wifi-api-overview (B)
58. Foros de Apple, «Wi-Fi Aware between iOS 26 and Android device»: https://developer.apple.com/forums/thread/790195 (B)
59. Foros de Apple, «macOS 26 (Tahoe) lacks Wi-Fi Aware support»: https://developer.apple.com/forums/thread/787701 (B)
60. Espressif, 08-2026: https://developer.espressif.com/blog/2026/08/wifi-aware-esp-to-iphone/ (B)
61. Recurso de Apple: https://daringfireball.net/2025/06/apple_appeals_eu_interop_requirements y https://www.macrumors.com/2025/06/02/apple-appeals-eu-dma-interoperability-rules/ (B)
62. The Mac Observer, 09-2026: https://www.macobserver.com/news/apple-eu-gatekeeper-status-july-ruling-appeal-deadline/ (B)
63. FSFE, 20-04-2026: https://fsfe.org/news/2026/news-20260420-01.html (B)
64. heise, plazos de la UE: https://heise.de/-10962179 (B)
65. Macwelt: https://www.macwelt.de/article/2824392/warum-airdrop-trotz-eu-verordnung-geschlossen-bleibt.html (B)
66. 9to5Mac, iOS 27: https://9to5mac.com/2026/06/08/ios-27-announcement/ (B)
67. Parches de NAN para Linux: https://lists.infradead.org/pipermail/hostap/2025-December/044132.html, https://lists.infradead.org/pipermail/hostap/2026-April/044670.html, https://lwn.net/Articles/1053322/ y https://lists.freebsd.org/archives/dev-commits-src-all/2026-April/071504.html (B)
68. linuxmint/warpinator: https://github.com/linuxmint/warpinator (L)
69. App Store, Warpinator (de un tercero): https://apps.apple.com/au/app/warpinator/id1609289992 (B)
70. williamMillington/warpinator-iOS: https://github.com/williamMillington/warpinator-iOS (L)
71. F-Droid, Warpinator para Android: https://f-droid.org/packages/slowscript.warpinator (B)
72. PairDrop: https://github.com/schlagmichdoch/PairDrop (L) y https://github.com/schlagmichdoch/pairdrop/blob/master/docs/faq.md (B)
73. Snapdrop, README: https://raw.githubusercontent.com/SnapDrop/snapdrop/master/README.md (L); PitchBook: https://pitchbook.com/profiles/company/752589-55 (B)
74. NetworkManager, NMSettingWifiP2P: https://networkmanager.dev/docs/libnm/1.34/NMSettingWifiP2P.html (B)
75. iOS 11 y los QR de Wi-Fi: https://www.idownloadblog.com/2017/06/09/ios-11-router-qr-code/ (B)
76. Directiva 2009/24/CE: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32009L0024 (B)
77. Archivos locales del repositorio: `image/Containerfile`, `docs/INSPIRACION-MACOS.md` y `prompts/LUCIUS_PROMPT_MAESTRO.md` (L)
78. KDE Discuss, Wi-Fi Direct en KDE Connect: https://discuss.kde.org/t/wifi-direct-p2p-support-in-kde-connect-on-android/39377 (B)
79. NVD, CVE-2025-54792: https://nvd.nist.gov/vuln/detail/CVE-2025-54792 (B)
80. Expansión de AirDrop en Android (Eric Kay, 02-2026): https://www.androidauthority.com/google-android-airdrop-expansion-3638222 y https://9to5google.com/2026/02/05/google-teases-airdrop-support-for-more-android-phones-exciting-announcements-very-soon/ (B)
