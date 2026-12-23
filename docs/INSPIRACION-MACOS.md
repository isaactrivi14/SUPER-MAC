# Lo mejor de macOS, en LUCIUS

> Fase 1 · Alba. Última revisión: 21-12-2026.

macOS es la inspiración principal de LUCIUS (decisión del 21-12-2026). Este documento recoge lo mejor que tiene en diseño, funciones y optimización, y dice, para cada idea, cómo se llama en LUCIUS, con qué pieza de Plasma o de Fedora se construye y en qué fase llega. Las fases y los componentes son los de la [arquitectura](ARQUITECTURA.md).

Una regla vale para todo: **tomamos ideas y patrones, nunca recursos**. No usamos la fuente SF, SF Symbols, iconos, fondos, sonidos, cursores, capturas ni nombres de Apple (criterio CA9 de la [Fase 1](fases/FASE-1-ALBA.md)). Hay dos razones: la ley (marcas y derechos de autor) y la identidad, porque LUCIUS tiene que reconocerse a primera vista como LUCIUS.

## Qué hace que un Mac se sienta un Mac

| Cualidad | En macOS | En LUCIUS |
|---|---|---|
| Coherencia | Todas las apps comparten controles, atajos, menús y tipografía. | Una sola fuente de verdad, los tokens de Áurea, genera el tema de Plasma, la decoración de las ventanas y las apps. |
| Fluidez | Animaciones con física que se pueden interrumpir, y la interfaz responde antes que nada. | Éter (muelles sobre KWin) y prioridad para el compositor y la app activa. |
| Todo a un gesto | Spotlight, Vista rápida y Mission Control. | Lux, Vista y la Vista general. |
| Seguridad sin fricción | Sistema sellado, actualizaciones con vuelta atrás y Touch ID. | bootc con imágenes firmadas, y huella donde haya lector. |
| Continuidad | El Mac, el iPhone y el iPad trabajan juntos. | Enlace, con el móvil Android o iPhone. |

## Lo que hay hoy (diciembre de 2026)

| Versión | Lo que importa para LUCIUS |
|---|---|
| macOS 26 Tahoe (2025) | Liquid Glass: un material translúcido que refleja y refracta lo que tiene detrás, en barras, menús y controles. Barra de menús transparente, Centro de control personalizable y Spotlight con acciones. |
| macOS 26.1 | Ajuste «Liquid Glass» con dos opciones: Transparente y Tintado (más opaco). En Accesibilidad sigue «Reducir transparencia», que es la opción fuerte. |
| macOS 27 Golden Gate (anunciado el 8-6-2026) | Según la cobertura del anuncio: sombras más suaves para leer mejor, un deslizador para la transparencia de Liquid Glass, un índice de Spotlight reconstruido para que sea más rápido y estable, el foco puesto en el rendimiento y el fin del soporte para los Mac con Intel. El framework Foundation Models puede usar modelos en la nube, como Claude. |
| KDE Plasma 6.8 (14-10-2026) | La base de LUCIUS: Fedora 45 trae la 6.8.4 (comprobado en la imagen). Solo Wayland, HDR mejorado, Union (el nuevo motor de estilos, en beta, que ya llega a las apps de Qt Widgets), Kup para copias de seguridad, reglas de ventana que añaden esquinas redondeadas y sombras, y menos memoria. |

La lección de Liquid Glass es doble: el cristal da profundidad y carácter, pero si deja de leerse bien hay que poder bajarlo. Por eso Áurea v1 trae desde el primer día el control de material y mide el contraste de cada texto sobre cada cristal ([Áurea v1](../design/aurea/v1/README.md#contraste)).

## 1. Diseño

| En macOS | En LUCIUS | Cómo se construye | Fase |
|---|---|---|---|
| Liquid Glass: materiales translúcidos con un borde de luz | Cristal y Velo | Efecto de desenfoque de KWin y tema de Plasma; la refracción y el brillo del borde, con Éter | 1 · 2 |
| Transparente o Tintado (26.1), deslizador de transparencia (27) y «Reducir transparencia» | Control «Material»: Cristal, Velo o Sólido | Tres variantes del tema generadas desde los tokens; Sólido es el perfil Esencial | 1 · 2 |
| Barra de menús con el menú de la app activa | Cénit | Panel de Plasma con el applet de menú global | 1 · 2 |
| Dock | Nimbo | Panel flotante de Plasma con el gestor de tareas solo de iconos | 1 · 2 |
| Botones de la ventana a la izquierda: cerrar, minimizar y ampliar | Las tres luces (rosa, champán y celeste), en el mismo orden | Decoración Áurea: tema Aurorae y, en la Fase 2, decoración nativa | 1 · 2 |
| SF Pro, con tamaño óptico | Inter 4 variable, con eje óptico | Fuente libre (licencia OFL) en la imagen | 1 |
| Iconos con la misma retícula, la misma luz y los mismos materiales | Iconos Áurea en 3D | [`tools/aurea3d.py`](../tools/aurea3d.py): escenas de Blender Cycles hechas con código | 1 · 2 |
| Fondos que cambian con la hora | Cielos: alba, día, ocaso y noche | Paquete de fondos de Plasma con variantes clara y oscura | 1 (M3) |
| Modo claro y oscuro | Día y Noche | Esquemas de color generados desde los tokens | 1 (M2) |
| Animaciones con muelles que se pueden interrumpir | Éter | Efectos de KWin en C++ y QML | 2 |
| Esquinas continuas (superelipse) | Las mismas, en ventanas, widgets e iconos | Éter; hasta entonces, el arco normal con el mismo radio | 2 |
| Pantalla de bloqueo con la hora grande | Inicio de sesión Áurea | Tema de Plasma Login Manager, el gestor que trae Fedora 45 (comprobado: `plasma-login-manager` 6.8.4 y sin SDDM) | 1 (M3) |
| Sonidos discretos | «Acorde de Luz» y los sonidos del sistema | Tema de sonidos de freedesktop | 1 (M3) |

## 2. Funciones

| En macOS | En LUCIUS | Cómo se construye | Fase |
|---|---|---|---|
| Spotlight: apps, archivos, ajustes, cálculos y acciones | Lux (Super + Espacio), con Uriel dentro | KRunner y su indexador, Baloo, limitado a la carpeta personal; interfaz propia | 1 (atajo) · 2 |
| Mission Control y Spaces | Vista general y escritorios | Efecto Vista general de KWin y escritorios virtuales | 1 · 2 |
| Mosaico de ventanas (desde macOS 15) | Mosaicos | Mosaico rápido y personalizado de KWin | 2 |
| Vista rápida con la barra espaciadora | Vista | Visor propio integrado en Arca | 2 |
| Finder | Arca | Dolphin con el tema en la Fase 1; app propia después | 1 · 2 |
| Centro de control | Centro de control | Plasmoides propios sobre Plasma | 2 |
| Centro de notificaciones y widgets | Avisos y widgets | Notificaciones y widgets de Plasma con el estilo de Áurea | 2 |
| Enfoque | Enfoque | «No molestar» de Plasma, con perfiles por actividad | 2 |
| Night Shift | Luz cálida | Luz nocturna de KWin | 1 |
| Modo de bajo consumo | Rendimiento: Ahorro, Equilibrado y Máximo | tuned (comprobado: arranca en la imagen) y el applet de energía de Plasma; los Estudios cambian el perfil | 1 · 4 |
| Time Machine | Guardián | Instantáneas de Btrfs de la carpeta personal y copias con Kup | 6 |
| Actualizaciones en segundo plano sobre un sistema sellado | Edén y bootc | Imagen completa y firmada ([ADR-002](adr/ADR-002-firma-de-imagenes.md)), aplicada al reiniciar y con vuelta atrás | 1 (M1 y M4) |
| Continuidad: AirDrop, portapapeles universal y avisos del iPhone | Enlace | KDE Connect, con Android e iPhone | 2 |
| Atajos y Automator | Misiones | Flujos de Uriel y de los Estudios | 3 · 4 |
| Apple Intelligence y Siri | Uriel | Modelos locales o gratuitos ([ADR-004](adr/ADR-004-uriel-coste-cero.md)), que ven la pantalla por el árbol de accesibilidad y actúan en tiempo real, con herramientas MCP, permisos y bitácora | 1 · 3 |
| Touch ID | Huella | fprintd, con los lectores compatibles con libfprint | 1 · 6 |
| FileVault | Disco cifrado | LUKS2, desbloqueado con el TPM 2.0 | 6 |
| Gatekeeper | Apps aisladas | Flatpak con portales; Edén muestra los permisos de cada app | 1 · 6 |
| Llavero | Llavero | KWallet, compatible con Secret Service | 1 |
| Captura de pantalla (Mayús + Cmd + 5) | Captura | Spectacle, que graba el audio del sistema y el del micrófono por separado | 1 |
| Asistentes de configuración y de migración | Bienvenida, con «¿vienes de Mac o de Windows?» | App propia. Hoy el primer arranque muestra la bienvenida de Plasma (comprobado en la CI) | 2 |

## 3. Optimización

| En macOS | En LUCIUS | Cómo se construye | Estado el 21-12-2026 |
|---|---|---|---|
| Compresión de memoria | zram | zram-generator de Fedora | ✅ Comprobado en la imagen: swap en `/dev/zram0` |
| Gestión de la presión de memoria | systemd-oomd | Cierra lo que sobra antes de que el sistema se trabe | ✅ Comprobado: activo |
| Clases de calidad de servicio (QoS): lo que ves va primero | Prioridades | Slices de systemd: más CPU y E/S para el compositor y la app activa | Fases 1 y 7 |
| App Nap y agrupación de temporizadores | Reposo de las apps en segundo plano | Por estudiar | Fase 7 |
| Metal | Vulkan | Mesa (RADV, ANV y NVK) y, en `lucius-nvidia`, el controlador de NVIDIA | Mesa 26.2.8 en la imagen; NVIDIA en M4 |
| ProMotion y frecuencia variable | VRR, HDR y escalado fraccional | KWin | En la base |
| Core Audio de baja latencia | Coro | PipeWire, con RealtimeKit | En la base; rtkit activo |
| Modo Juego | Modo juego | GameMode, Gamescope y MangoHud en el Estudio Juegos | Fase 4 |
| Volumen del sistema sellado y firmado | Raíz inmutable y verificable | composefs y la imagen firmada con cosign | En curso (M1) |
| Índice de Spotlight rápido | Índice de Lux | Baloo, limitado y medido | Fases 2 y 7 |
| Arranque rápido | Arranque medido | `systemd-analyze` en cada prueba | Entre 42,1 y 73,4 s en la VM de la CI (2 CPU y sin GPU), según el ejecutor. `fedora-atomic-desktop-mandb-update` se lleva entre 21 y 34 s; se estudiará retrasarlo (Fase 7) |

## Y de Windows

LUCIUS promete el estilo del Mac con las ventajas de Windows. Estas son las que se toman de Windows:

| En Windows | En LUCIUS |
|---|---|
| Funciona en casi cualquier PC | Fedora con kernel y Mesa recientes, y una variante para NVIDIA |
| Snap Layouts: rejillas al pasar el cursor sobre «maximizar» | Mosaicos hace lo mismo sobre la luz celeste |
| Mica: un material que toma el color del fondo | Velo satura el color del Cielo que tiene detrás |
| Juegos | Estudio Juegos, con Steam y Proton |
| Programas `.exe` | Puente |

## Lo que no copiamos

| De macOS | Por qué no | En LUCIUS |
|---|---|---|
| Sus recursos: fuentes, iconos, fondos, sonidos y nombres | La ley y la identidad | Todo es original (criterio CA9) |
| Un único fabricante de hardware | LUCIUS es para cualquier PC | x86-64 con UEFI, desde PCs de 2014 |
| Dejar sin soporte el hardware antiguo (macOS 27 abandona los Mac con Intel) | Un PC de hace diez años debe seguir sirviendo | El perfil Esencial (material Sólido) para GPUs modestas |
| Cuenta obligatoria y una sola tienda | Privado por defecto | Flathub y Edén, sin cuentas obligatorias |
| Transparencia que cuesta leer | La legibilidad va primero | Contraste medido en cada material y control de transparencia |

## Cómo se ve

Las maquetas de Áurea v1, con Cénit, Nimbo, Arca, Lux, Uriel, el Centro de control y el inicio de sesión, están en [design/aurea/v1](../design/aurea/v1/README.md).

![Escritorio de día de LUCIUS con Áurea v1](../design/aurea/v1/capturas/escritorio-dia.webp)

## Fuentes

Consultadas el 21-12-2026.

- Apple: [Liquid Glass](https://developer.apple.com/documentation/technologyoverviews/liquid-glass) y la sesión [Meet Liquid Glass de la WWDC25](https://developer.apple.com/videos/play/wwdc2025/219/).
- macOS 26.1: [MacRumors, «Apple Releases macOS Tahoe 26.1 With New Liquid Glass Setting»](https://www.macrumors.com/2025/11/03/apple-releases-macos-tahoe-26-1/), [OSXDaily, Transparente o Tintado](https://osxdaily.com/2025/11/10/how-to-switch-from-clear-or-tinted-appearance-in-macos-tahoe/) y [Tom's Guide, cómo reducir la transparencia](https://www.tomsguide.com/computing/macos/you-can-reduce-liquid-glass-transparency-on-macos-tahoe-heres-how).
- macOS 27: [9to5Mac, anuncio de macOS Golden Gate](https://9to5mac.com/2026/06/08/apple-announces-macos-golden-gate-27/), [BGR, cinco novedades](https://bgr.com/2190090/macos-27-golden-gate-new-features-wwdc-2026/) y [MacStories, resumen](https://www.macstories.net/news/macos-27-golden-gate-the-macstories-overview/).
- Plasma 6.8: [Phoronix, «KDE Plasma 6.8 Released»](https://phoronix.com/news/KDE-Plasma-6.8-Released) y [OMG! Ubuntu](https://omgubuntu.co.uk/2026/10/kde-plasma-6-8-released).
- Windows: [Fluent 2, materiales](https://fluent2.microsoft.design/material) y [Mica](https://learn.microsoft.com/windows/apps/design/style/mica).
- LUCIUS: el informe de la prueba de arranque de la CI del 21-12-2026 (versiones de los paquetes, servicios activos y tiempos de arranque), guardado como artefacto de cada ejecución del workflow «Imagen».
