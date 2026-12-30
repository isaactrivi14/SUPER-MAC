# Revisión: Áurea v1 (#18) y estados de Uriel A5 (#2/#16)

Estado: fusionado en main con el PR #23; Áurea v1 aprobada con condiciones por Isaac en #18 el 30-12-2026.
La decisión escrita de Isaac en #18 aprueba Áurea v1 con las condiciones de este documento.
Fuentes: `design/aurea/README.md`, `design/aurea/v1/README.md`, issues #2, #16 y #18 de isaactrivi14/lucius.

## 1. Áurea v1 «Luz y cristal»

### Se aprueba (dirección)
- Tres materiales con nombre: Cristal, Velo (defecto) y Sólido.
- Sólido = perfil Esencial («Reducir transparencia»): más contraste, menos GPU.
- Cuatro acentos (Celeste #2459D6, Rosa #B8284A, Violeta #6B3FC9, Grafito #4A5060)
  con contraste medido en ambos sentidos, todos ≥ 4,5:1 en el caso medido.
- v0 sigue siendo la fuente de verdad en tokens hasta aprobación escrita de v1.

### Condiciones cerradas antes de pasar v1 a tokens
1. **Contraste en el peor fondo (bloqueante).** La propuesta reconoce caídas a
   ~3,3:1 (acento sobre fondo oscuro), ~3,7:1 (secundario) y 2,8:1 (secundario
   de noche sobre brillo fuerte). La opacidad adaptativa es de Fase 2.
   - `tools/check_contrast.py` comprueba cada material sobre el fondo más claro
     y el más oscuro posibles, antes de pasar v1 a tokens. (Criterio: Tina.
     Implementación de la comprobación: Cris.)
   - Hasta que exista opacidad adaptativa, los paneles con texto usan cristal
     denso por defecto, no Velo.
   - Ningún par de texto queda por debajo de WCAG 2.2 AA (4,5:1 texto normal,
     3:1 texto grande/elementos esenciales) en el peor fondo.
2. **Coste en hardware modesto medido.** Desenfoque 26–34 px y saturación
   180–190 % en todo el sistema, iconos y Cielos 3D.
   - Medida simple y repetible: mismo escritorio en Cristal, Velo y Sólido,
     con CPU/GPU y fluidez anotadas (conecta con #19).
   - Si Velo no rinde en hardware modesto, el defecto en ese hardware es Sólido.
3. **Paso a tokens como entregable cerrado.**
   - Rutas nuevas explícitas: materiales, acentos, tres luces más saturadas.
   - Contraste de las tres luces comprobado, no solo el de los acentos.
   - Paridad Día/Noche/Esencial verificada por herramienta, como en v0.
   - Sin renombrar ni reestructurar tokens fuera de este entregable.

### Decisión que falta
- [ ] Isaac aprueba, ajusta o rechaza v1 por escrito en #18, con estas
      condiciones como parte de la aprobación si la hay.

## 2. Estados de la interfaz de Uriel (A5)

Base: los cinco estados de #2. Se añaden reposo/escuchando, pausado,
cancelado y recuperación tras error. Cada estado se define en Día, Noche y
Esencial, con anuncio AT-SPI y comportamiento con «reducir movimiento».
Reglas que no se relajan: indicador siempre visible actuando, Stop a mano,
pausa al tocar ratón/teclado, Esc dos veces para parar, confirmación de
Custodio solo con input físico (ADR-005).

| Estado | Qué ve la persona | Texto (es) | AT-SPI | Reducir movimiento |
|---|---|---|---|---|
| Reposo | Indicador discreto, sin panel | «Uriel está en reposo» | Anuncia solo al entrar/salir si la persona lo pidió | Sin animación |
| Escuchando / pregunta | Panel con la pregunta según se escribe/dicta | «Escuchando…» | Eco de la pregunta al enviarla | Cursor sin parpadeo animado |
| Respondiendo | Respuesta según llega; al final medidas (primer token, velocidad de respuesta, «coste 0») | Medidas en lenguaje llano: «velocidad de respuesta», sin «tok/s» ni jerga a la vista (detalle técnico solo si la persona lo pide) | Anuncia respuesta completa, no token a token | Sin desplazamiento animado |
| Mirando la pantalla | Copia viva activa + indicador inequívoco | «Uriel está mirando tu pantalla» + qué no guarda | Anuncia inicio y fin de la mirada | Copia sin transiciones |
| Esperando confirmación | Diálogo de Custodio, acciones destructivas marcadas | Qué va a hacer, qué es irreversible | Diálogo modal anunciado con foco inicial seguro | Sin entrada animada |
| Actuando | Indicador visible, Stop a mano | «Uriel está actuando: <acción>» | Anuncia cada acción completada | Indicador estático, sin pulso |
| Pausado | Indicador en pausa (ratón/teclado) | «En pausa porque estás usando el equipo» | Anuncia pausa y reanudación | — |
| Cancelado | Confirmación breve de parada | «Detenido. No se hizo ningún cambio más» (si es verdad) | Anuncia la cancelación | — |
| Error | Qué falló y qué puede hacer la persona | Sin servidor / sin modelo de la lista blanca / guardia de coste, cada uno con salida | Alerta anunciada una vez, con acción disponible | — |
| Recuperación | Reintentar, cambiar de modelo o cerrar, sin perder la pregunta | «Tu pregunta se conserva» | Foco vuelve al panel | — |

### Criterios de aceptación (#16)
- [ ] Cada estado tiene representación en Día, Noche y Esencial y texto en
      español revisado.
- [ ] Indicador visible, Stop y Esc dos veces respetados también en Esencial.
- [ ] Anuncio AT-SPI y «reducir movimiento» definidos por estado (tabla).
- [ ] «Mirando la pantalla» con indicador inequívoco y texto de privacidad.
- [ ] #2 cerrada con evidencia (maquetas/capturas) o resto explícito con dueño.
- [ ] Auditoría cruzada de Cris del contrato con Custodio.

## 3. Orden y dependencias
- Sin CI «Uriel (Rust)» en verde (#11) no se fusiona ningún PR, ni de diseño.
- #14 (integrar `gemini/perf`) después de la CI en verde.
- #19 (hardware modesto) al final del M1, con imagen que probar.
