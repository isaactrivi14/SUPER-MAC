# Plan de diseño y experiencia de LUCIUS (Áurea)

> Carril de **diseño y experiencia** (Antigravity / Gemini) en la rama `gemini/diseno`.
> Estado: **propuesta pendiente de aprobación**. No se ha modificado ningún token ni se ha creado ningún diseño nuevo.
> Última revisión: 21-12-2026.

## Resumen ejecutivo

LUCIUS ya tiene una base de diseño sólida y verificable (**Áurea v0**, fuente de verdad) y una propuesta ambiciosa (**Áurea v1 «Luz y cristal»**). El objetivo de este plan es cerrar Áurea v1 con rigor de sistema de diseño profesional (contraste, estados, radios concéntricos, identidad angelical propia y paridad Día/Noche/Sólido), entregar toda la identidad visual de la **Fase 1 · Alba** (E4, E6–E9 y CA5), especificar el escritorio de la **Fase 2 · Cielo** y diseñar la experiencia completa de **Uriel** (entrega [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2), fase A5) respetando [ADR-005](../adr/ADR-005-custodio.md).

---

## 1. Inventario actual de diseño

| Recurso | Ruta | Estado | Fuente de verdad | Resumen |
|---|---|---|---|---|
| Tokens DTCG 2025.10 (core) | [`design/aurea/tokens/core.tokens.json`](../../design/aurea/tokens/core.tokens.json) | Activo | **Sí (v0)** | 166 tokens: paleta, fuentes, tipografía, radios, forma, espaciado, tamaños, grosores de borde, materiales, movimiento y transiciones. |
| Tokens Día | [`design/aurea/tokens/dia.tokens.json`](../../design/aurea/tokens/dia.tokens.json) | Activo | **Sí (v0)** | 73 tokens semánticos (`color`, `shadow`). |
| Tokens Noche | [`design/aurea/tokens/noche.tokens.json`](../../design/aurea/tokens/noche.tokens.json) | Activo | **Sí (v0)** | 73 tokens semánticos con paridad exacta frente a Día. |
| Perfil Esencial | [`design/aurea/tokens/esencial.tokens.json`](../../design/aurea/tokens/esencial.tokens.json) | Activo | **Sí (v0)** | 14 tokens de sobrescritura (opaco, sin desenfoque, movimiento reducido). |
| Matriz e informe de contraste | [`design/aurea/contrast.json`](../../design/aurea/contrast.json), [`design/aurea/CONTRASTE.md`](../../design/aurea/CONTRASTE.md) | Activo | **Sí (v0)** | 100 pares por combinación (4 combinaciones, 0 fallos, 239 tokens resueltos por tema). |
| Vista previa generada | [`design/aurea/preview.html`](../../design/aurea/preview.html), [`design/aurea/preview/`](../../design/aurea/preview/) | Activo | Derivado de v0 | 2 capturas PNG (`dia.png`, `noche.png`). |
| Documentación de Áurea v0 | [`design/aurea/README.md`](../../design/aurea/README.md) | Activo | **Sí (v0)** | Contrato de nombres, reglas de uso y mapeo inicial a Plasma/KWin. |
| Propuesta Áurea v1 | [`design/aurea/v1/README.md`](../../design/aurea/v1/README.md) | **Propuesta** | No | Cambia materiales (Cristal, Velo, Sólido), acentos (4 opciones), luces, radios y estética 3D. |
| Capturas de maquetas v1 | [`design/aurea/v1/capturas/`](../../design/aurea/v1/capturas/) | **Propuesta** | No | 5 WebP (916 × 572): `escritorio-dia`, `lux-noche`, `centro-de-control`, `inicio-de-sesion`, `sistema`. |
| Iconos 3D v1 | [`design/aurea/v1/iconos/`](../../design/aurea/v1/iconos/) | **Propuesta** | No | 13 WebP (512 × 512, sin pérdida): `ajustes`, `arca`, `codigo`, `descargas`, `eden`, `foto`, `juegos`, `musica`, `navegador`, `papelera`, `terminal`, `uriel`, `video`. |
| Cielos 3D v1 | [`design/aurea/v1/cielos/`](../../design/aurea/v1/cielos/) | **Propuesta** | No | 2 WebP (1440 × 900): `cielo-alba` y `cielo-noche`. |
| Generador 3D | [`tools/aurea3d.py`](../../tools/aurea3d.py) | Activo | Herramienta | Escenas procedurales de Blender Cycles (sin recursos externos ni IA generativa). |
| Guía de referencia macOS | [`docs/INSPIRACION-MACOS.md`](../INSPIRACION-MACOS.md) | Activo | Referencia | Qué patrones se toman de macOS 26/27 y qué no se copia. |
| Carpetas `theme/`, `design/uriel/`, `docs/diseno/` | — | Inexistentes / nueva | — | No existen aún plantillas de tema Plasma, Aurorae, Plymouth, cursores, sonidos ni diseños de Uriel. |

> **Regla vigente:** hasta que el responsable apruebe la migración de Áurea v1 (y se valide con las comprobaciones de contraste y DTCG), los tokens de **Áurea v0** siguen siendo la única fuente de verdad.

---

## 2. Crítica honesta de Áurea v1 (listón: macOS 26 Tahoe / 26.1 / 27)

Evaluación tras inspeccionar las cinco capturas de [`design/aurea/v1/capturas/`](../../design/aurea/v1/capturas/), `cielo-alba.webp`, `cielo-noche.webp`, `arca.webp`, `eden.webp` y `uriel.webp`, frente al listón de macOS actual (Liquid Glass con modo Transparente/Tintado, sombras suaves, jerarquía óptica impecable y control riguroso de densidad).

### 2.1 Lo que sí está a la altura

1. **Coherencia de materiales y enfoque «legibilidad primero»:** ofrecer tres niveles (**Cristal**, **Velo** por defecto y **Sólido**) supera incluso la primera versión de Liquid Glass de macOS 26, anticipando la corrección de macOS 26.1 (Transparente/Tintado) y el control de transparencia de macOS 27.
2. **Canal 3D propio y reproducible:** [`tools/aurea3d.py`](../../tools/aurea3d.py) produce iconos y Cielos con una misma cámara y una misma luz superior izquierda, completamente libres de Apple y sin depender de activos de terceros.
3. **Acentos accesibles:** los cuatro acentos propuestos (Celeste `#2459D6`, Rosa `#B8284A`, Violeta `#6B3FC9`, Grafito `#4A5060`) superan 4,5:1 tanto como texto sobre Velo de día como fondo de botón con texto blanco.
4. **Claridad compositiva de Lux (`lux-noche.webp`):** la paleta de comandos con acción sugerida de Uriel, metadatos en chips compactos y atajos al pie (`Intro`, `Tab`, `Esc`) tiene el ritmo visual y la serenidad de un producto maduro.
5. **Inicio de sesión limpio (`inicio-de-sesion.webp`):** la estructura (reloj protagonista arriba, tarjeta minimalista de usuario con huella/contraseña, controles discretos de energía y distribución de teclado) está bien planteada.

### 2.2 Lo que todavía no está a la altura y por qué

| Área | Hallazgo concreto en v1 | Por qué importa frente a macOS actual |
|---|---|---|
| **Identidad angelical diluida** | El «Oro aureola» y el *nácar* del [prompt maestro](../../prompts/LUCIUS_PROMPT_MAESTRO.md#5-identidad-visual-lenguaje-de-diseño-áurea) casi desaparecen: el escritorio de día tira hacia rosa/lila pastel y el acento azul estándar. Ninguno de los cuatro acentos es dorado ni cálido. | Frente a macOS, lo que impide que LUCIUS parezca un clon genérico es precisamente su firma de luz serena y dorada. |
| **Legibilidad del cristal en extremos** | El propio README de v1 documenta caídas a **3,3:1** (acento) y **3,7:1** (texto secundario) sobre fondos oscuros en Día, y **2,8:1** sobre brillos en Noche. En `inicio-de-sesion.webp`, el reloj `7:42` cruza directamente el borde brillante y oscuro del anillo 3D sin sombra ni *scrim* protector. | macOS 26.1/27 resolvió exactamente esto con mayor tintado y sombras sutiles. Un sistema operativo no puede depender de dónde cae el fondo de pantalla. |
| **Cielo de noche demasiado cálido** | `cielo-noche.webp` tiene un centro melocotón/anaranjado intenso en vez de una noche estrellada serena (`#0C1024`), y reutiliza la misma geometría del anillo que `cielo-alba.webp`. | Compite con el cristal oscuro y hace que el modo Noche parezca «atardecer intenso» en lugar de descanso visual nocturno. |
| **Ruido de render en Cielos** | `cielo-alba.webp` muestra ruido visible (*fireflies* / bandas) en el interior de la refracción de cristal (128 muestras sin filtro de reducción de ruido suficiente). | A 2880 × 1800 en pantallas HiDPI ese ruido se notará de inmediato y restará calidad percibida. |
| **Iconos 3D mejorables** | En `uriel.webp`, la aureola toca y se incrusta en la esfera blanca (a tamaño pequeño se lee como pesa rusa o auriculares, no como halo). En `eden.webp`, el brote se ve plano y la baldosa blanca casi desaparece contra superficies claras por falta de borde/sombra sutil. | En macOS los iconos mantienen siluetas inequívocas desde 16 px hasta 512 px y un volumen/acabado homogéneo. |
| **Logotipo provisional en inicio de sesión** | En `inicio-de-sesion.webp`, la esquina inferior izquierda muestra un óvalo liso y «LUCIUS» en sans-serif corriente, no las **capitales romanas con aureola sobre la «I»** definidas en E4 y el prompt maestro. | Es el primer sello de marca que ve el usuario al arrancar. |
| **Inconsistencia de atajos en maqueta** | En `escritorio-dia.webp`, el widget de Uriel dice `Alt + Espacio`, mientras el plan y el prompt maestro fijan `Super + Espacio` (Lux) y `Super + U` (Uriel). | Rompe la coherencia antes de empezar a programar el shell. |
| **Nimbo incompleto** | No hay indicador de app abierta (el pequeño halo del prompt maestro 6), ni separador visual antes de Descargas/Papelera, ni estados hover/ampliación o pilas. | En el Dock de macOS los indicadores de estado y la agrupación son esenciales para orientarse en un vistazo. |
| **Centro de control recargado y sin separación** | En `centro-de-control.webp`, las dos notificaciones («Edén» y «Guardián») se acercan demasiado al borde del panel. Las píldoras activas «Modo juego» (verde sólido) y «Uriel» (azul sólido) pesan demasiado sobre el cristal. Falta el indicador de batería, el selector de **Material** (Cristal/Velo/Sólido) y la distinción entre tarjeta de aviso y control. | En macOS, el peso visual de los estados activos se equilibra con la translucidez del contenedor; el ruido cromático rompe la serenidad. |
| **Selección eléctrica en Arca** | La fila seleccionada de `escritorio-dia.webp` usa `#2459D6` sólido de punta a punta sobre un fondo muy suave y translúcido, con una barra de desplazamiento/espaciado y densidad mejorables. | Una selección con tinte suave o radio concéntrico integrado con el panel respira mejor sobre cristal. |
| **Radios no concéntricos y sin validación en Plasma** | v1 sube ventanas de 12 px a 20 px, widgets a 26 px, avisos a 22 px y Nimbo a 28 px. Varios contenedores anidados no siguen `R_interno = max(0, R_externo − padding)`. Además, no está comprobado si Aurorae/Plasma 6.8.4 renderiza 20 px sin artefactos en sombras ni menús. | La geometría concéntrica es uno de los rasgos más sutiles y determinantes de la calidad de macOS. |
| **Faltan piezas de un sistema de diseño completo** | v1 no define **estados interactivos** (reposo, encima, pulsado, foco, desactivado), ni **escala tipográfica completa** (solo 5 ejemplos), ni **componentes de formulario** (inputs, checkboxes, toggles, sliders, tabs, tooltips, menús contextuales), ni **alto contraste («Luz pura»)**, ni **tokens de movimiento Éter** actualizados, ni el **contrato de migración desde v0**. | Sin esos estados no se puede generar el tema completo ni mantener consistencia entre Plasma, apps y Uriel. |

---

## 3. Qué falta por diseñar

### 3.1 Identidad de la Fase 1 · Alba (E4, E6–E9 y CA5)

| Entregable | Qué falta desde diseño y experiencia | Carpeta destino |
|---|---|---|
| **E4 · Marca del sistema** | Logotipo definitivo en variantes clara, oscura y monocroma, isotipo (icono solo) (**hecho el 22-12-2026:** el responsable eligió [Eclipse](../../design/marca/README.md), en lugar de las capitales romanas con aureola), favicon/emblema para «Acerca de este sistema» y textos de marca en español para sustituir «Fedora Remix» (el asistente de primer arranque se integra con Claude Code). | `design/marca/`, `theme/` |
| **E6 · Escritorio Áurea (`org.lucius.aurea`)** | Especificación visual exacta de Cénit (30 px o medida aprobada, menú global, bandeja, reloj, halo provisional), Nimbo (altura, tamaño de iconos, indicador de app abierta, separadores, ocultación inteligente), tipografía (Inter 4 con eje óptico y JetBrains Mono), parámetros de desenfoque/saturación calibrados para KWin 6.8.4 y velocidad de animación según los tokens. | `theme/plasma/`, `docs/diseno/` |
| **E7 · Decoración de ventanas** | Tema Aurorae (SVG) con las tres luces a la izquierda (oro rosa, champán y celeste), glifos en hover/foco/ventana inactiva, radios y sombras coherentes con los tokens (más alternativa de posición a la derecha para el perfil Windows). | `theme/aurorae/` |
| **E8 · Arranque e inicio de sesión** | Storyboard y recursos SVG/WebP para **Plymouth** (la luz asoma detrás del disco hasta formar el logotipo Eclipse) y diseño adaptado a **Plasma Login Manager 6.8.4** (sin SDDM, comprobado en la imagen), asegurando contraste sobre `cielo-noche` y estado de huella/error de contraseña. | `theme/plymouth/`, `theme/plasma-login/` |
| **E9 · Cursores, iconos, sonidos y Cielos** | **Cursores Pluma** (set SVG completo: flecha, mano, texto, espera, redimensionar, prohibido, cruz, ayuda… con hotspot documentado para conversión a Xcursor). **Iconos base Áurea** (apps del sistema + plantilla de placa uniforme para terceros + revisión de `uriel` y `eden`). **Sonidos** (diseño/especificación y síntesis por código o grabación libre de «Acorde de Luz» < 2 s, notificación, error y papelera). **4 Cielos** definitivos (`alba`, `día`, `ocaso`, `noche estrellada`) en ≥ 2880 × 1800 px sin ruido, con pares Día/Noche. | `theme/cursors/`, `theme/icons/`, `theme/sounds/`, `design/aurea/cielos/` |
| **CA5 · Comprobación completa** | Lista de verificación visual Día y Noche con capturas de referencia para contrastar con las capturas reales de la VM que devuelva Claude Code. | `docs/diseno/` |

### 3.2 Escritorio de la Fase 2 · Cielo

Especificaciones y prototipos navegables (HTML/CSS/SVG verificados en el navegador de Antigravity, con capturas WebP) para:

1. **Cénit** (menú global, fallback para apps GTK4 sin menú exportado, estado derecho, halo de Uriel).
2. **Nimbo** (ampliación opcional, indicador de app abierta, pilas de carpetas, papelera, ocultación inteligente, vistas previas al pasar el cursor).
3. **Lux** (`Super + Espacio`: apps y cuadrícula tipo Launchpad, archivos, ajustes, cálculos, acciones, comandos de menú y salto con `Tab` a Uriel).
4. **Mosaicos** (selector desplegable al pasar sobre la luz celeste, zonas de anclaje, Alt + Tab por ventanas).
5. **Centro de control** (interruptores equilibrados sobre cristal, brillo, volumen, Enfoque, control de Material Cristal/Velo/Sólido, Enlace, Rendimiento Ahorro/Equilibrado/Máximo y batería).
6. **Notificaciones y widgets** (Centro de notificaciones, widgets de calendario/música/Uriel, agrupación y silencio/Enfoque).
7. **Éter** (especificación de física de muelles, duraciones y guiones de movimiento para **Ascensión**, **Rayo**, **Pluma**, **Halo**, **Respiración** y **opacidad adaptativa** del cristal, más degradación «Reducir movimiento»).
8. **Bienvenida** (asistente de primer arranque en español: idioma, red, cuenta, «¿Vienes de Mac o de Windows?», Estudios, proveedor de IA local/coste 0, privacidad y apariencia).

### 3.3 Experiencia de Uriel (entrega #2 · fase A5)

Todos los estados de la incidencia [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2), en **Día** y en **Noche** (y variante **Sólido**), en `design/uriel/`:

| Estado | Origen | Qué debe mostrar y reglas de [ADR-005](../adr/ADR-005-custodio.md) |
|---|---|---|
| **Pregunta y respuesta** | A1 | Panel derecho de cristal (o modo flotante compacto): respuesta en streaming, línea de medidas al final (primer token, tokens/s, «coste 0»), proveedor/modelo actual. |
| **Errores** | A1 | Sin servidor de modelos local, modelo fuera de lista blanca, guardia de coste bloqueando una dirección pública o modelo `cloud`, con mensaje claro en español y acción sugerida. |
| **Mirando la pantalla** | A2 | Indicador/halo en estado de percepción (copia viva activa), etiqueta clara del alcance («Uriel mira · local» / modo nube gratuita si se activa en A6). |
| **Esperando confirmación** | A3 | **Diálogo de confianza dibujado por Custodio (KWin):** estética diferenciada e inconfundible (imposible confundir con un diálogo de app normal), texto plano de la acción exacta, marca visual clara de acción destructiva, aviso de que **solo acepta clic/tecla físico**. Sin opción de «aprobar con IA». |
| **Actuando** | A4 | **Píldora/indicador siempre visible** encima de cualquier ventana: estado («Uriel actúa · local»), botón **Stop** siempre a mano, aviso de atajo **Esc × 2**, estado de **pausa automática** cuando el usuario mueve el ratón o teclea (con cuenta atrás de reanudación o botón continuar). |
| **Overlay anotado** | A5 | Capa transparente que deja pasar los clics: círculos, flechas y etiquetas para señalar controles («¿dónde cambio el fondo de pantalla?»), con contraste garantizado sobre fondos claros y oscuros. |

Además, se incluyen las vistas de **Local vs. Nube gratuita (A6)** (aviso visible cuando salen datos de la red) y **Revisión con pausa de 5 s** (nivel Revisión de la sección 3.6 del plan del asistente), porque completan el modelo mental del usuario sin salirse de la entrega #2.

---

## 4. Plan por fases (prefijo D)

> Ninguna fase empieza sin aprobación explícita del responsable. Al cerrar cada fase se actualiza `docs/diseno/PROGRESO.md`, se abre un pull request en borrador hacia `main` para auditoría de Claude Code y se informa en la incidencia #1.

| Fase | Objetivo | Entregables | Criterios de aceptación | Cómo se comprueba | Riesgos | Esfuerzo recomendado |
|---|---|---|---|---|---|---|
| **D1 · Cierre de Áurea v1 y tokens** | Decidir los cambios respecto a v0, corregir los defectos de v1 y pasarlos a los tokens fuente de verdad (manteniendo contrato de nombres salvo entrega). | Propuesta de cambios en `docs/diseno/propuestas/` (si cambia el contrato), tokens actualizados en `design/aurea/tokens/` (`core`, `dia`, `noche`, `esencial` + variantes de material y acento), `CONTRASTE.md`, `preview.html` y capturas WebP; estados interactivos, escala tipográfica, radios concéntricos y «Luz pura» documentados. | 100 % de los pares de contraste en 0 fallos (incluidos peores fondos de cristal), paridad Día/Noche verificada, aprobación del responsable sobre los valores v1 y las mejoras (oro, noche serena, radios). | `python3 tools/check_contrast.py`, `python3 -m unittest discover -s tools -v`, `tools/check_dtcg.sh`, revisión visual en el navegador de `preview.html` y auditoría de Claude Code. | Renombrar tokens rompería el futuro generador E5; el cristal muy transparente puede no pasar contraste en peores fondos si no se eleva la opacidad o se añade *scrim*. | **high** |
| **D2 · Marca y piezas de escritorio (E4, E6, E7)** | Completar la identidad visual de la Fase 1 lista para el hito M2. | Logotipo definitivo en SVG (claro, oscuro, monocromo, isotipo): [Eclipse](../../design/marca/README.md), elegido el 22-12-2026; especificación de `org.lucius.aurea` y plantillas iniciales en `theme/plasma/`; tema de decoración Aurorae en `theme/aurorae/` con tres luces (izquierda y opción derecha) y estados hover/inactivo. | El logotipo es legible desde 16 px hasta portada; el tema Aurorae respeta tokens y no corta sombras; las especificaciones de Cénit y Nimbo cubren Día, Noche y Sólido; texto 100 % español y sin referencias de marca de Apple. | Previsualización SVG/HTML en el navegador + entrega a Claude Code para construir la imagen e inspeccionar capturas reales de la VM de la CI (CA5 parcial). | Aurorae puede ser lento o recortar radios grandes (20 px) en KWin; si ocurre, se documenta como fallback el ajuste a 12 px o adelantar decoración nativa. | **high** |
| **D3 · Arranque, login, cursores, iconos, sonidos y Cielos (E8, E9)** | Cerrar el paquete completo de identidad de la Fase 1 (hito M3 / CA5 completo). | Plantillas y activos de Plymouth y **Plasma Login Manager 6.8.4**; set completo de cursores **Pluma** (SVG + metadatos de hotspot); iconos base Áurea pulidos (`uriel` con aro flotante, `eden` con volumen/sombra, placa uniforme para terceros) en `tools/aurea3d.py` y `theme/icons/`; 4 sonidos originales en `theme/sounds/`; 4 Cielos (`alba`, `día`, `ocaso`, `noche estrellada`) en ≥ 2880 × 1800 px sin ruido. | Contraste WCAG AA en reloj/tarjeta del inicio de sesión; «Acorde de Luz» < 2 s; cursores claros sobre fondos claros y oscuros; 0 ruido visible en los 4 Cielos; todos los activos ≤ 5 MB (preferencia SVG/WebP) y con licencia CC BY-SA 4.0. | Revisión visual de cada Cielo a 100 % y cada icono a 16/32/64/512 px; prueba de los sonidos; validación de tamaño de archivos; entrega a Claude Code para integración y capturas de la VM (CA5). | Renders 3D de Cycles en CPU son lentos (~95 s a 1440 × 900; más a 2880 × 1800); la síntesis de audio necesita verificación de calidad antes de incluirla. | **high** |
| **D4 · Experiencia de Uriel (entrega #2 · A5)** | Diseñar y prototipar todos los estados de la interfaz de Uriel en Día, Noche y Sólido. | Prototipo interactivo HTML/CSS/SVG en `design/uriel/` cubriendo: pregunta y respuesta, errores, mirando la pantalla, esperando confirmación (Custodio), actuando (indicador + Stop + pausa + Esc × 2), revisión (5 s), aviso local/nube gratuita y overlay layer-shell; capturas WebP y guía de implementación QML/Custodio. | Todos los estados de la incidencia [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2) cubiertos en Día y Noche; el diálogo de confirmación de Custodio se distingue inequívocamente de cualquier ventana de app y solo documenta input físico; Stop y Esc × 2 visibles siempre; aprobado por el responsable y auditado por Claude Code (viabilidad en Plasma y cumplimiento de ADR-005). | Recorrido completo del prototipo en el navegador con capturas WebP en Día y Noche; auditoría técnica de Claude Code en la incidencia #2. | El diseño del overlay o de Custodio no puede exigir efectos de KWin imposibles en Wayland ni ralentizar la respuesta en tiempo real. | **high** |
| **D5 · Prototipos de la Fase 2 · Cielo** | Diseñar y prototipar el escritorio propio completo. | Especificaciones y prototipos navegables en `design/escritorio/` para Cénit, Nimbo, Lux, Mosaicos, Centro de control, Notificaciones/widgets, Éter (curvas, muelles, opacidad adaptativa y firmas) y Bienvenida («¿vienes de Mac o de Windows?»). | Coherencia total con los tokens aprobados de D1; flujo navegable en prototipo; degradación «Reducir movimiento» y «Sólido» especificada; sin duplicidad de ajustes ni contradicciones de atajos (`Super + Espacio`, `Super + U`). | Revisión interactiva en el navegador con capturas WebP + visto bueno del responsable y validación de viabilidad técnica por Claude Code antes de la Fase 2. | Diseñar interacciones de Mosaicos o Éter demasiado complejas de mantener en KWin 6.x; se prioriza lo implementable con muelles estándar. | **high** |
| **D6 · Revisión visual de la VM e iteración** | Ajustar el diseño real tras verlo corriendo en LUCIUS. | Informe de diferencias visuales comparando las maquetas frente a las capturas reales de la VM (CA5) y ajustes puntuales a `theme/` o tokens. | Ningún problema grave de contraste, recorte, fuentes o espaciado en la sesión real de Plasma 6.8.4 (Día y Noche). | Comparación lado a lado de capturas de la VM (entregadas por Claude Code) frente a maquetas de D2–D4; tests de tokens en verde. | Diferencias de renderizado de Qt/KWin respecto a CSS (p. ej., desenfoque o curvas superelipse). | **medium** |

---

## 5. Entregas entre carriles

| Dirección | Entrega | Estado | Contenido / qué se espera |
|---|---|---|---|
| **Claude Code → Antigravity** | Incidencia [#2](https://github.com/isaactrivi14/SUPER-MAC/issues/2) | Abierta | Estados de Uriel que debe mostrar la interfaz (A5). Se atiende en **D4**. |
| **Antigravity → Claude Code** | Contrato y migración de tokens v1 + reglas `REUSE.toml` para `theme/` | Propuesta (se abre al finalizar este plan) | Antes de D1/D2: confirmar si `theme/` necesita licencia específica en `REUSE.toml` (hoy hereda `GPL-3.0-or-later`; los SVG/activos de diseño deberían ir bajo `CC-BY-SA-4.0`) y coordinar los nuevos nombres de tokens de material/acento antes de escribir el generador E5 (`tools/aurea_build.py`). |
| **Antigravity → Claude Code** | Paquete de identidad Fase 1 (M2 y M3) | Pendiente (tras D2 y D3) | Logotipo, `org.lucius.aurea`, Aurorae, Plymouth, Plasma Login Manager, cursores Pluma, iconos base, sonidos y 4 Cielos listos para integrar en la imagen y devolver capturas de la VM. |
| **Antigravity → Claude Code** | Especificación de Uriel A5 | Pendiente (tras D4) | Entrega de cierre en la incidencia #2 con maquetas/prototipo en `design/uriel/` para construir panel, overlay y diálogo de Custodio. |
| **Claude Code → Antigravity** | Capturas de la VM de la CI (CA5) y datos reales de Plasma 6.8.4 | Pendiente (tras integración M2/M3) | Capturas reales de arranque, inicio de sesión, escritorio Día/Noche, decoración y cursores, además de si el asistente del primer arranque lee `os-release`. |

---

## 6. Dependencias propuestas (pendientes de aprobación)

Ninguna se instala en el repositorio ni en la imagen sin aprobación del responsable. Las herramientas de diseño que se usan solo al generar activos corren en el entorno de Antigravity.

| Dependencia / recurso | Para qué | Licencia | Dónde corre |
|---|---|---|---|
| **Inter 4** (variable, con eje óptico) | Tipografía principal de interfaz (ya aprobada en el prompt maestro y ADR-003) | SIL OFL 1.1 | Imagen de LUCIUS y prototipos |
| **JetBrains Mono** | Tipografía monoespaciada (ya aprobada en el prompt maestro) | SIL OFL 1.1 | Imagen de LUCIUS y prototipos |
| **Blender como módulo `bpy` (5.3.1)** | Renderizar iconos y Cielos 3D con [`tools/aurea3d.py`](../../tools/aurea3d.py) | GPL-3.0-or-later | Entorno de generación (no entra en la imagen) |
| **`xcursorgen` / `cairosvg` o `rsvg-convert`** | Convertir cursores SVG Pluma a Xcursor en la construcción o pregeneración | MIT / LGPL-2.1+ | Entorno de build / CI (confirmar con Claude Code) |
| **Python (`numpy` / `scipy` o módulo `wave`/`math` estándar)** | Síntesis procedural de los sonidos («Acorde de Luz» y tonos breves) sin depender de librerías ni muestras externas | Biblioteca estándar de Python (PSF) — preferida; `numpy`/`scipy` BSD-3 solo si hacen falta | Entorno de generación |
| **Node.js 20+ con Terrazzo** (ya en [`tools/check_dtcg.sh`](../../tools/check_dtcg.sh)) | Validación independiente de tokens DTCG 2025.10 | MIT | Entorno local y CI |
| **`reuse`** | Verificar cumplimiento de licencias SPDX en el repositorio | GPL-3.0-or-later | Entorno local y CI |

---

## 7. Preguntas para el responsable (máximo 5)

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | **¿Cómo resolvemos el equilibrio entre cristal, identidad dorada y contraste de Áurea v1?** | **A.** Aprobar la dirección de Áurea v1 (Cristal / Velo / Sólido y estética 3D), recuperando el **Oro aureola** como quinto acento opcional y como toque de marca/nácar, enfriando `cielo-noche` hacia azul medianoche estrellado y fijando opacidad adaptativa / *scrims* para cumplir 4,5:1 siempre. · **B.** Mantener los 4 acentos y el `cielo-noche` cálido actuales tal cual. · **C.** Volver a los valores conservadores de Áurea v0 (72 % / 86 % blanco). | **A.** Conserva el salto de calidad y modernidad de v1, pero recupera la firma angelical propia de LUCIUS y elimina las caídas de contraste sobre fondos extremos. |
| 2 | **¿Qué radios adoptamos para ventanas y widgets en la Fase 1 (con Aurorae)?** | **A.** Unificar a los radios de v1 (**20 px** ventana, **26 px** widgets, **28 px** Nimbo) con la regla estricta `R_interno = R_externo − padding`, y comprobar en M2 que Aurorae los renderiza limpios; si no, bajar temporalmente la ventana a 12 px hasta Éter. · **B.** Mantener **12 px** de v0 en toda la Fase 1 y subir a 20 px solo con Éter en la Fase 2. | **A.** Permite evaluar cuanto antes la silueta moderna inspirada en macOS con plan B seguro y medible en la VM. |
| 3 | **¿Cómo preparamos la firma de marca definitiva (E4: logotipo romano con aureola sobre la «I»)?** | **A.** Vectorizarlo a mano en SVG puro en **D2** (tres variantes: completa, isotipo y monocroma), sin usar fuentes propietarias ni IA generativa. · **B.** Mantener temporalmente el óvalo simple de `inicio-de-sesion.webp` durante toda la Fase 1. | **A.** Es rápido, 100 % original, nítido a cualquier tamaño y cumple literalmente el criterio E4 y CA5. |
| 4 | **¿Cómo producimos los cuatro sonidos del sistema («Acorde de Luz», notificación, error y papelera)?** | **A.** Síntesis procedural en Python (armónicos suaves de celesta/campana/arpa, sin muestras externas, 100 % reproducible y CC BY-SA 4.0) con revisión de oído del responsable. · **B.** Buscar muestras libres CC0 de terceros y documentar su procedencia. | **A.** Garantiza originalidad total, peso mínimo y coherencia tímbrica entre los cuatro sonidos. |
| 5 | **¿Añadimos la regla para `theme/` en `REUSE.toml` y nuevas claves de tokens antes de D1?** | **A.** Sí: pedir a Claude Code (vía incidencia `entrega`) que los activos SVG/WebP/audio de `theme/` usen `CC-BY-SA-4.0` (dejando scripts de build bajo `GPL-3.0-or-later`) y acordar los tokens nuevos de materiales/acentos sin romper los nombres de v0. · **B.** Dejar todo `theme/` bajo `GPL-3.0-or-later`. | **A.** Respeta [ADR-003](../adr/ADR-003-licencias.md) (diseño en CC BY-SA 4.0, código en GPL-3.0-or-later) y protege el futuro generador E5. |

---

## 8. Siguiente paso recomendado

Tras aprobar este plan y responder a las 5 preguntas anteriores: iniciar la **fase D1 · Cierre de Áurea v1 y tokens** con nivel de esfuerzo **high** (varios archivos de tokens, nuevas combinaciones de contraste, vistas previas regeneradas y decisiones de diseño).
