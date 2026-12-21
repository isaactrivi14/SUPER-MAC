# Visión de LUCIUS

> Fase 0 · Génesis — entregable 1. Última revisión: 21-12-2026.

## La visión en diez líneas

1. LUCIUS es un sistema operativo de escritorio para PC, sereno y luminoso, hecho para quienes crean.
2. Se siente como un Mac (coherente, fluido y cuidado al detalle) y funciona en el hardware libre de un PC, como Windows.
3. Por dentro es Linux: kernel, controladores y Mesa recientes, sobre una base Fedora Atomic que se actualiza de una pieza y vuelve atrás si algo falla.
4. Por fuera es Áurea: luz, cristal, aureolas y movimiento con física, con un único lenguaje de diseño en todo el sistema.
5. Su escritorio propio (Cénit, Nimbo, Lux y Arca) nace de KDE Plasma y KWin, el cimiento más maduro para Wayland, HDR y VRR.
6. Es ligero por diseño: el sistema base es pequeño y lo pesado llega solo con los Estudios que cada persona elige.
7. Siete Estudios (Foto, Video, Música, Juegos, Código, IA y Contenido) instalan con un clic las apps, los ajustes y los flujos de cada oficio.
8. Uriel, su asistente, ve la pantalla y actúa sobre el sistema con herramientas, en tiempo real, a coste cero (con modelos locales o gratuitos) y siempre con permiso.
9. Puente abre programas y juegos de Windows con Proton y Wine, y recurre a una máquina virtual integrada cuando no queda otra opción.
10. Privado por defecto, accesible, en español de primera clase y medible: cada promesa de fluidez tiene su métrica.

## Supuestos

Estos son los supuestos con los que trabajo. Los que dependían de las preguntas de la Fase 0 quedaron confirmados el 21-12-2026, al aceptarse las recomendaciones; el resto los doy por buenos salvo que me digas lo contrario.

| # | Supuesto | Por qué importa | Estado |
|---|---|---|---|
| S1 | Una persona desarrolla a tiempo parcial (10–15 h por semana) con ayuda de Claude Code; tú decides el producto. | Todas las estimaciones de esfuerzo parten de aquí. | Asumido |
| S2 | Toda la infraestructura vive en GitHub (este repositorio, Actions y ghcr.io), sin servidores propios. | Coste cero si el repositorio es público. | Asumido |
| S3 | El repositorio es privado hoy. | En privado, el plan gratuito de GitHub no alcanza para imágenes de sistema de varios GB. | Comprobado (API de GitHub, 21-12-2026). Decidido: pasa a público (pregunta 3); el cambio lo haces tú en GitHub |
| S4 | La base es la imagen `kinoite-main` de Universal Blue sobre Fedora 45 (kernel 7.3.9 en la imagen del 21-12-2026). | Es la recomendación del [ADR-001](adr/ADR-001-base-del-sistema.md). | Comprobado en ghcr.io · aceptado (ADR-001) |
| S5 | El objetivo es x86-64 con UEFI; ARM64 queda fuera de la versión 1. | Simplifica la CI, las pruebas y los controladores. | Asumido (sección 8 del prompt maestro) |
| S6 | Todo se prueba primero en QEMU/KVM y después en tu PC, en un disco aparte y nunca sobre tu Windows. | Protege tus datos. | Confirmado (preguntas 1 y 2); falta conocer el hardware de tu PC |
| S7 | La sesión es solo Wayland; las apps X11 funcionan mediante Xwayland. | KDE y Fedora ya van en esa dirección; menos superficie que mantener. | Asumido |
| S8 | Licencias: el código, GPL-3.0-or-later; el arte y la documentación, CC BY-SA 4.0. | Compatible con KDE y con lo que heredamos. | Confirmado ([ADR-003](adr/ADR-003-licencias.md)) |
| S9 | «LUCIUS» es un nombre de trabajo: la marca se comprueba antes de cualquier lanzamiento público. | Sección 15 del prompt maestro. | Asumido |
| S10 | La interfaz se escribe en español neutro; es-ES, es-MX y es-419 se afinan en la Fase 7. | Evita reescribir textos dos veces. | Asumido |
| S11 | Para la Fase 3 tendrás una cuenta de Claude Console; se factura aparte de Claude Pro o Max. | Sin ella, Uriel solo podría usar modelos locales. | Descartado el 21-12-2026: Uriel funciona a coste cero ([ADR-004](adr/ADR-004-uriel-coste-cero.md)) y Claude sigue como Claude Code, con tu suscripción |
| S12 | No hay lanzamiento público hasta la Fase 7; las imágenes intermedias son para pruebas. | Reduce el compromiso de soporte mientras el sistema cambia. | Asumido |

## Fuera del alcance de LUCIUS 1 «Ángel»

- Un kernel propio o un compositor propio (ver [ADR-001](adr/ADR-001-base-del-sistema.md) y la sección 4 del prompt maestro).
- ARM64, tabletas y móviles.
- Ejecutar apps de macOS o iOS.
- Juegos con antitrampas de kernel que no admiten Linux: se documentan como limitación conocida.
