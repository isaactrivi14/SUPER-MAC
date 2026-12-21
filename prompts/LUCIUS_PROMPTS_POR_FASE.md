# LUCIUS — Prompts por fase

Úsalos después del prompt maestro, en la misma conversación o proyecto, cuando hayas revisado y aprobado la entrega anterior. Puedes copiarlos tal cual o ajustarlos.

## Fase 1 · Alba — imagen base arrancable

```text
Aprobado. Empieza la Fase 1 · Alba siguiendo el ADR-001 y el plan de la Fase 0.

Construye la imagen base de LUCIUS: Containerfile para bootc, scripts de construcción y un
workflow de GitHub Actions que publique la imagen firmada en ghcr.io y genere la ISO instalable.
Incluye la identidad Áurea v0 (colores, estilo de Plasma, decoraciones de ventana con los
controles de LUCIUS, iconos base, cursores Pluma, sonidos, fondos Cielos, animación de arranque
y pantalla de inicio de sesión), ajustes por defecto, controladores AMD, Intel y NVIDIA (con una
variante para GPUs NVIDIA antiguas) y códecs.

Dame instrucciones exactas para probarla primero en una máquina virtual y después en mi PC.

Criterios de aceptación: arranca, se instala, se actualiza, vuelve a la versión anterior y se
reconoce como LUCIUS a primera vista.
```

## Fase 2 · Cielo — el escritorio

```text
Aprobado. Empieza la Fase 2 · Cielo: el escritorio propio de LUCIUS.

Implementa Cénit (menú global, estado, Centro de control y Centro de notificaciones), Nimbo,
Lux, Mosaicos (con el selector al pasar el cursor sobre maximizar), la pantalla de bloqueo y
Bienvenida con la pregunta "¿Vienes de Mac o de Windows?". Aplica el motor Éter: Ascensión,
Rayo, Pluma, Halo y Respiración, con física de muelles y alternativa para "Reducir movimiento".

Mide antes y después los fotogramas perdidos, la RAM en reposo y el tiempo de apertura, en al
menos un equipo modesto y uno potente.
```

## Fase 3 · Uriel — el asistente de IA

```text
Aprobado. Empieza la Fase 3 · Uriel.

Sigue el plan del asistente (docs/asistente/PLAN.md) y su progreso (docs/asistente/PROGRESO.md):
urield (servicio de usuario), el panel de Uriel en el escritorio, la capa de proveedores a coste
cero (ruta sin IA, modelos locales por defecto y nube gratuita opcional, con la guardia de coste
del ADR-004), el servidor MCP del sistema con sus primeras 15 herramientas, los permisos por
niveles, la bitácora, la voz local y el medidor de tokens y de cupo gratuito.

Incluye pruebas contra la inyección de instrucciones y explícame paso a paso cómo instalar y
elegir el modelo local en mi PC.
```

## Fase 4 · Estudios — las especializaciones

```text
Aprobado. Empieza la Fase 4 · Estudios.

Define el formato de un Estudio (un manifiesto con apps, plugins, ajustes, plantillas, Misiones
y color de prisma) e implementa los siete: Foto, Video, Música, Juegos, Código, IA y Contenido.
Prioriza estos flujos: "Preparar para edición" en Video, el perfil de baja latencia de Coro en
Música, el cómputo por GPU en IA y el modo juego en Juegos.

Cada Estudio se instala y se desinstala con un clic sin dejar restos. Demuéstralo.
```

## Fase 5 · Puente — compatibilidad con Windows

```text
Aprobado. Empieza la Fase 5 · Puente.

Haz que abrir un .exe o un .msi simplemente funcione: detección del tipo de programa, elección
automática de Proton o Wine, un entorno aislado por app con su icono en el menú y paso a una
máquina virtual de Windows con ventanas integradas para lo que no funcione. Crea la base de
datos de compatibilidad y muestra al usuario qué esperar antes de instalar.

Pruébalo con al menos 10 programas y 10 juegos populares y entrégame una tabla con los
resultados reales.
```

## Fase 6 · Guardián y Edén — seguridad, copias y tienda

```text
Aprobado. Empieza la Fase 6 · Guardián y Edén.

Guardián: instantáneas y copias con línea de tiempo visual, cifrado con TPM2 y PIN, cortafuegos,
permisos de apps al estilo de macOS y recuperación del sistema desde el menú de arranque.
Edén: tienda unificada (Flathub, Estudios y apps verificadas por Puente) y canales de
actualización Estable, Beta y Nightly.

Demuestra una restauración completa de archivos y una vuelta atrás del sistema.
```

## Fase 7 · Gloria — pulido y lanzamiento

```text
Aprobado. Empieza la Fase 7 · Gloria.

Haz una auditoría completa con la matriz de hardware de referencia y entrégame un informe con
cada métrica de la sección 9: objetivo, valor medido y acciones. Revisa la accesibilidad
(WCAG 2.2 AA), las traducciones, la documentación de usuario y las pruebas automáticas de
instalación. Prepara la lista de comprobación para publicar LUCIUS 1 "Ángel".
```

## Extra · Revisión de calidad

```text
Revisa todo lo construido hasta ahora como lo harían a la vez un equipo de lanzamiento de Apple
y otro de Microsoft. Lista los 10 problemas más importantes de diseño, rendimiento,
estabilidad, seguridad y licencias, con la evidencia y la corrección propuesta, ordenados por
impacto. Después corrige los tres primeros.
```

## Extra · Error en hardware real

```text
LUCIUS falla en mi PC. Equipo: (modelo, CPU, GPU y RAM). Qué pasa: (descripción y pasos para
reproducirlo). Te adjunto la salida de journalctl -b -p 3, lspci -k e inxi -Fxz.

Dime la causa más probable, cómo comprobarla y la corrección permanente para la imagen de
LUCIUS.
```

## Extra · Iconos y fondos

```text
Diseña los iconos Áurea de las apps del sistema y de los siete Estudios como SVG, siguiendo la
sección 5 (superelipse, luz desde arriba, glifos de 1.5 px y colores de prisma), y una página de
muestra con todos en modo Día y Noche. Después propón los cuatro fondos Cielos (alba, día, ocaso
y noche) y descríbelos para crearlos en Blender.
```
