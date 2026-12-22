# Contraste de Áurea v0

Informe generado con `python3 tools/check_contrast.py --markdown`. No lo edites a mano.

Mínimos de WCAG 2.2 AA: 4,5:1 para texto normal y 3:1 para texto grande y para componentes de la interfaz (bordes, iconos, foco). «Peor fondo» compone el cristal sobre negro (Día) o blanco (Noche).

| Tema | Perfil | Tokens | Pares | Fallos | Peor margen |
|---|---|---:|---:|---:|---|
| Día | Estándar | 239 | 100 | 0 | 4.52:1 (mín. 4.5) · Texto dorado sobre fondo hundido |
| Día | Esencial | 239 | 100 | 0 | 4.52:1 (mín. 4.5) · Texto dorado sobre fondo hundido |
| Noche | Estándar | 239 | 100 | 0 | 3.02:1 (mín. 3.0) · Texto secundario sobre cristal, peor fondo (solo textos no esenciales) |
| Noche | Esencial | 239 | 100 | 0 | 5.07:1 (mín. 4.5) · Texto del Estudio Código sobre superficie elevada |

Paridad Día/Noche: sin diferencias.

## Día · Estándar

| Uso | Texto o elemento | Fondo | Resultado |
|---|---|---|---|
| Texto principal sobre fondo | `text.primary` #1B1A2B | `background.base` #FAF8F4 | ✅ 16.10:1 (mín. 4.5) |
| Texto principal sobre superficie elevada | `text.primary` #1B1A2B | `background.raised` #FFFFFF | ✅ 17.08:1 (mín. 4.5) |
| Texto principal sobre fondo hundido | `text.primary` #1B1A2B | `background.sunken` #F5F2EC | ✅ 15.29:1 (mín. 4.5) |
| Texto secundario sobre fondo | `text.secondary` #5A5970 | `background.base` #FAF8F4 | ✅ 6.39:1 (mín. 4.5) |
| Texto secundario sobre superficie elevada | `text.secondary` #5A5970 | `background.raised` #FFFFFF | ✅ 6.78:1 (mín. 4.5) |
| Texto secundario sobre fondo hundido | `text.secondary` #5A5970 | `background.sunken` #F5F2EC | ✅ 6.07:1 (mín. 4.5) |
| Enlace sobre fondo | `text.link` #2F5FE0 | `background.base` #FAF8F4 | ✅ 5.16:1 (mín. 4.5) |
| Enlace sobre superficie elevada | `text.link` #2F5FE0 | `background.raised` #FFFFFF | ✅ 5.48:1 (mín. 4.5) |
| Enlace sobre fondo hundido | `text.link` #2F5FE0 | `background.sunken` #F5F2EC | ✅ 4.90:1 (mín. 4.5) |
| Texto dorado sobre fondo | `text.gold` #8A6A1F | `background.base` #FAF8F4 | ✅ 4.76:1 (mín. 4.5) |
| Texto dorado sobre superficie elevada | `text.gold` #8A6A1F | `background.raised` #FFFFFF | ✅ 5.05:1 (mín. 4.5) |
| Texto dorado sobre fondo hundido | `text.gold` #8A6A1F | `background.sunken` #F5F2EC | ✅ 4.52:1 (mín. 4.5) |
| Texto principal sobre cristal | `text.primary` #1B1A2B | `surface.glass` #FEFDFC | ✅ 16.80:1 (mín. 4.5) |
| Texto principal sobre cristal denso | `text.primary` #1B1A2B | `surface.glass-thick` #FEFEFD | ✅ 16.94:1 (mín. 4.5) |
| Texto secundario sobre cristal | `text.secondary` #5A5970 | `surface.glass` #FEFDFC | ✅ 6.67:1 (mín. 4.5) |
| Texto secundario sobre cristal denso | `text.secondary` #5A5970 | `surface.glass-thick` #FEFEFD | ✅ 6.72:1 (mín. 4.5) |
| Enlace sobre cristal | `text.link` #2F5FE0 | `surface.glass` #FEFDFC | ✅ 5.39:1 (mín. 4.5) |
| Enlace sobre cristal denso | `text.link` #2F5FE0 | `surface.glass-thick` #FEFEFD | ✅ 5.43:1 (mín. 4.5) |
| Texto principal sobre cristal, peor fondo | `text.primary` #1B1A2B | `surface.glass` (peor fondo) #B8B8B8 | ✅ 8.57:1 (mín. 4.5) |
| Texto principal sobre cristal denso, peor fondo | `text.primary` #1B1A2B | `surface.glass-thick` (peor fondo) #DBDBDB | ✅ 12.37:1 (mín. 4.5) |
| Texto secundario sobre cristal denso, peor fondo | `text.secondary` #5A5970 | `surface.glass-thick` (peor fondo) #DBDBDB | ✅ 4.91:1 (mín. 4.5) |
| Texto secundario sobre cristal, peor fondo (solo textos no esenciales) | `text.secondary` #5A5970 | `surface.glass` (peor fondo) #B8B8B8 | ✅ 3.40:1 (mín. 3.0) |
| Texto principal con el cursor encima | `text.primary` #1B1A2B | `surface.hover` sobre `background.raised` #F1F1F2 | ✅ 15.17:1 (mín. 4.5) |
| Texto principal al pulsar | `text.primary` #1B1A2B | `surface.pressed` sobre `background.raised` #E8E8EA | ✅ 13.97:1 (mín. 4.5) |
| Texto principal sobre superficie especial | `text.primary` #1B1A2B | `surface.special` #ECE7FF | ✅ 14.19:1 (mín. 4.5) |
| Texto principal seleccionado | `text.primary` #1B1A2B | `selection.background` #ECE7FF | ✅ 14.19:1 (mín. 4.5) |
| Texto principal sobre acento suave | `text.primary` #1B1A2B | `accent.subtle` #ECE7FF | ✅ 14.19:1 (mín. 4.5) |
| Texto secundario con el cursor encima | `text.secondary` #5A5970 | `surface.hover` sobre `background.raised` #F1F1F2 | ✅ 6.02:1 (mín. 4.5) |
| Texto secundario al pulsar | `text.secondary` #5A5970 | `surface.pressed` sobre `background.raised` #E8E8EA | ✅ 5.55:1 (mín. 4.5) |
| Texto secundario sobre superficie especial | `text.secondary` #5A5970 | `surface.special` #ECE7FF | ✅ 5.63:1 (mín. 4.5) |
| Texto secundario seleccionado | `text.secondary` #5A5970 | `selection.background` #ECE7FF | ✅ 5.63:1 (mín. 4.5) |
| Texto secundario sobre acento suave | `text.secondary` #5A5970 | `accent.subtle` #ECE7FF | ✅ 5.63:1 (mín. 4.5) |
| Texto principal sobre nácar (start) | `text.primary` #1B1A2B | `nacar.start` #ECE7FF | ✅ 14.19:1 (mín. 4.5) |
| Texto principal sobre nácar (middle) | `text.primary` #1B1A2B | `nacar.middle` #FFFFFF | ✅ 17.08:1 (mín. 4.5) |
| Texto principal sobre nácar (end) | `text.primary` #1B1A2B | `nacar.end` #F8EFD9 | ✅ 14.92:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill` #3A6BF0 | ✅ 4.62:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-hover` #2F5FE0 | ✅ 5.48:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-pressed` #2550C8 | ✅ 6.86:1 (mín. 4.5) |
| Texto seleccionado | `selection.text` #1B1A2B | `selection.background` #ECE7FF | ✅ 14.19:1 (mín. 4.5) |
| Texto de éxito sobre fondo | `state.success.text` #1E7A52 | `background.base` #FAF8F4 | ✅ 5.00:1 (mín. 4.5) |
| Texto de éxito sobre superficie elevada | `state.success.text` #1E7A52 | `background.raised` #FFFFFF | ✅ 5.30:1 (mín. 4.5) |
| Texto de éxito sobre fondo hundido | `state.success.text` #1E7A52 | `background.sunken` #F5F2EC | ✅ 4.75:1 (mín. 4.5) |
| Texto sobre relleno de éxito | `state.success.on-fill` #FFFFFF | `state.success.fill` #1E7A52 | ✅ 5.30:1 (mín. 4.5) |
| Icono de éxito sobre fondo | `state.success.solid` #2E9E6E | `background.base` #FAF8F4 | ✅ 3.18:1 (mín. 3.0) |
| Icono de éxito sobre superficie elevada | `state.success.solid` #2E9E6E | `background.raised` #FFFFFF | ✅ 3.37:1 (mín. 3.0) |
| Texto de aviso sobre fondo | `state.warning.text` #8A5A00 | `background.base` #FAF8F4 | ✅ 5.59:1 (mín. 4.5) |
| Texto de aviso sobre superficie elevada | `state.warning.text` #8A5A00 | `background.raised` #FFFFFF | ✅ 5.93:1 (mín. 4.5) |
| Texto de aviso sobre fondo hundido | `state.warning.text` #8A5A00 | `background.sunken` #F5F2EC | ✅ 5.30:1 (mín. 4.5) |
| Texto sobre relleno de aviso | `state.warning.on-fill` #1B1A2B | `state.warning.fill` #D99A00 | ✅ 6.97:1 (mín. 4.5) |
| Icono de aviso sobre fondo | `state.warning.solid` #B37A00 | `background.base` #FAF8F4 | ✅ 3.47:1 (mín. 3.0) |
| Icono de aviso sobre superficie elevada | `state.warning.solid` #B37A00 | `background.raised` #FFFFFF | ✅ 3.68:1 (mín. 3.0) |
| Texto de error sobre fondo | `state.error.text` #B42E3E | `background.base` #FAF8F4 | ✅ 5.82:1 (mín. 4.5) |
| Texto de error sobre superficie elevada | `state.error.text` #B42E3E | `background.raised` #FFFFFF | ✅ 6.17:1 (mín. 4.5) |
| Texto de error sobre fondo hundido | `state.error.text` #B42E3E | `background.sunken` #F5F2EC | ✅ 5.53:1 (mín. 4.5) |
| Texto sobre relleno de error | `state.error.on-fill` #FFFFFF | `state.error.fill` #C23545 | ✅ 5.40:1 (mín. 4.5) |
| Icono de error sobre fondo | `state.error.solid` #D94B5A | `background.base` #FAF8F4 | ✅ 3.88:1 (mín. 3.0) |
| Icono de error sobre superficie elevada | `state.error.solid` #D94B5A | `background.raised` #FFFFFF | ✅ 4.11:1 (mín. 3.0) |
| Texto del Estudio Foto sobre fondo | `prism.foto.text` #996004 | `background.base` #FAF8F4 | ✅ 4.91:1 (mín. 4.5) |
| Texto del Estudio Foto sobre superficie elevada | `prism.foto.text` #996004 | `background.raised` #FFFFFF | ✅ 5.21:1 (mín. 4.5) |
| Texto del Estudio Foto sobre fondo hundido | `prism.foto.text` #996004 | `background.sunken` #F5F2EC | ✅ 4.66:1 (mín. 4.5) |
| Texto del Estudio Video sobre fondo | `prism.video.text` #C83730 | `background.base` #FAF8F4 | ✅ 4.89:1 (mín. 4.5) |
| Texto del Estudio Video sobre superficie elevada | `prism.video.text` #C83730 | `background.raised` #FFFFFF | ✅ 5.19:1 (mín. 4.5) |
| Texto del Estudio Video sobre fondo hundido | `prism.video.text` #C83730 | `background.sunken` #F5F2EC | ✅ 4.65:1 (mín. 4.5) |
| Texto del Estudio Música sobre fondo | `prism.musica.text` #7A54D5 | `background.base` #FAF8F4 | ✅ 4.88:1 (mín. 4.5) |
| Texto del Estudio Música sobre superficie elevada | `prism.musica.text` #7A54D5 | `background.raised` #FFFFFF | ✅ 5.18:1 (mín. 4.5) |
| Texto del Estudio Música sobre fondo hundido | `prism.musica.text` #7A54D5 | `background.sunken` #F5F2EC | ✅ 4.63:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre fondo | `prism.juegos.text` #017D56 | `background.base` #FAF8F4 | ✅ 4.87:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre superficie elevada | `prism.juegos.text` #017D56 | `background.raised` #FFFFFF | ✅ 5.16:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre fondo hundido | `prism.juegos.text` #017D56 | `background.sunken` #F5F2EC | ✅ 4.62:1 (mín. 4.5) |
| Texto del Estudio Código sobre fondo | `prism.codigo.text` #1869DA | `background.base` #FAF8F4 | ✅ 4.86:1 (mín. 4.5) |
| Texto del Estudio Código sobre superficie elevada | `prism.codigo.text` #1869DA | `background.raised` #FFFFFF | ✅ 5.16:1 (mín. 4.5) |
| Texto del Estudio Código sobre fondo hundido | `prism.codigo.text` #1869DA | `background.sunken` #F5F2EC | ✅ 4.62:1 (mín. 4.5) |
| Texto del Estudio IA sobre fondo | `prism.ia.text` #856A01 | `background.base` #FAF8F4 | ✅ 4.88:1 (mín. 4.5) |
| Texto del Estudio IA sobre superficie elevada | `prism.ia.text` #856A01 | `background.raised` #FFFFFF | ✅ 5.17:1 (mín. 4.5) |
| Texto del Estudio IA sobre fondo hundido | `prism.ia.text` #856A01 | `background.sunken` #F5F2EC | ✅ 4.63:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre fondo | `prism.contenido.text` #C13579 | `background.base` #FAF8F4 | ✅ 4.88:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre superficie elevada | `prism.contenido.text` #C13579 | `background.raised` #FFFFFF | ✅ 5.18:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre fondo hundido | `prism.contenido.text` #C13579 | `background.sunken` #F5F2EC | ✅ 4.64:1 (mín. 4.5) |
| Anillo de foco sobre fondo | `focus.ring` #4C7DFF | `background.base` #FAF8F4 | ✅ 3.48:1 (mín. 3.0) |
| Anillo de foco sobre superficie elevada | `focus.ring` #4C7DFF | `background.raised` #FFFFFF | ✅ 3.69:1 (mín. 3.0) |
| Anillo de foco sobre fondo hundido | `focus.ring` #4C7DFF | `background.sunken` #F5F2EC | ✅ 3.31:1 (mín. 3.0) |
| Anillo de foco sobre cristal | `focus.ring` #4C7DFF | `surface.glass` #FEFDFC | ✅ 3.63:1 (mín. 3.0) |
| Borde de campo sobre fondo | `border.control` #8A889F | `background.base` #FAF8F4 | ✅ 3.24:1 (mín. 3.0) |
| Borde de campo sobre superficie elevada | `border.control` #8A889F | `background.raised` #FFFFFF | ✅ 3.44:1 (mín. 3.0) |
| Borde de campo sobre fondo hundido | `border.control` #8A889F | `background.sunken` #F5F2EC | ✅ 3.08:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre fondo | `accent.fill` #3A6BF0 | `background.base` #FAF8F4 | ✅ 4.36:1 (mín. 3.0) |
| Indicador de acento sobre fondo | `accent.base` #4C7DFF | `background.base` #FAF8F4 | ✅ 3.48:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre superficie elevada | `accent.fill` #3A6BF0 | `background.raised` #FFFFFF | ✅ 4.62:1 (mín. 3.0) |
| Indicador de acento sobre superficie elevada | `accent.base` #4C7DFF | `background.raised` #FFFFFF | ✅ 3.69:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título | `window-control.close.ring` #A8665C | `background.raised` #FFFFFF | ✅ 4.45:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título de cristal | `window-control.close.ring` #A8665C | `surface.glass` #FEFDFC | ✅ 4.38:1 (mín. 3.0) |
| Símbolo de cerrar | `window-control.close.glyph` #5E2A22 | `window-control.close.fill` #D9958A | ✅ 4.71:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título | `window-control.minimize.ring` #A88A45 | `background.raised` #FFFFFF | ✅ 3.29:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título de cristal | `window-control.minimize.ring` #A88A45 | `surface.glass` #FEFDFC | ✅ 3.23:1 (mín. 3.0) |
| Símbolo de minimizar | `window-control.minimize.glyph` #5C4512 | `window-control.minimize.fill` #E2C27E | ✅ 5.29:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título | `window-control.maximize.ring` #4C7DFF | `background.raised` #FFFFFF | ✅ 3.69:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título de cristal | `window-control.maximize.ring` #4C7DFF | `surface.glass` #FEFDFC | ✅ 3.63:1 (mín. 3.0) |
| Símbolo de maximizar | `window-control.maximize.glyph` #1D3A8F | `window-control.maximize.fill` #8EB0FF | ✅ 4.77:1 (mín. 3.0) |
| Luces sin foco sobre barra de título | `window-control.inactive.ring` #8A889F | `background.raised` #FFFFFF | ✅ 3.44:1 (mín. 3.0) |
| Luces sin foco sobre barra de título de cristal | `window-control.inactive.ring` #8A889F | `surface.glass` #FEFDFC | ✅ 3.39:1 (mín. 3.0) |

## Noche · Estándar

| Uso | Texto o elemento | Fondo | Resultado |
|---|---|---|---|
| Texto principal sobre fondo | `text.primary` #EEF0FA | `background.base` #0C1024 | ✅ 16.57:1 (mín. 4.5) |
| Texto principal sobre superficie elevada | `text.primary` #EEF0FA | `background.raised` #151B3A | ✅ 14.79:1 (mín. 4.5) |
| Texto principal sobre fondo hundido | `text.primary` #EEF0FA | `background.sunken` #080B1A | ✅ 17.22:1 (mín. 4.5) |
| Texto secundario sobre fondo | `text.secondary` #A7ADC8 | `background.base` #0C1024 | ✅ 8.48:1 (mín. 4.5) |
| Texto secundario sobre superficie elevada | `text.secondary` #A7ADC8 | `background.raised` #151B3A | ✅ 7.56:1 (mín. 4.5) |
| Texto secundario sobre fondo hundido | `text.secondary` #A7ADC8 | `background.sunken` #080B1A | ✅ 8.81:1 (mín. 4.5) |
| Enlace sobre fondo | `text.link` #8EB0FF | `background.base` #0C1024 | ✅ 8.79:1 (mín. 4.5) |
| Enlace sobre superficie elevada | `text.link` #8EB0FF | `background.raised` #151B3A | ✅ 7.84:1 (mín. 4.5) |
| Enlace sobre fondo hundido | `text.link` #8EB0FF | `background.sunken` #080B1A | ✅ 9.14:1 (mín. 4.5) |
| Texto dorado sobre fondo | `text.gold` #E6C46A | `background.base` #0C1024 | ✅ 11.18:1 (mín. 4.5) |
| Texto dorado sobre superficie elevada | `text.gold` #E6C46A | `background.raised` #151B3A | ✅ 9.98:1 (mín. 4.5) |
| Texto dorado sobre fondo hundido | `text.gold` #E6C46A | `background.sunken` #080B1A | ✅ 11.62:1 (mín. 4.5) |
| Texto principal sobre cristal | `text.primary` #EEF0FA | `surface.glass` #121834 | ✅ 15.32:1 (mín. 4.5) |
| Texto principal sobre cristal denso | `text.primary` #EEF0FA | `surface.glass-thick` #141937 | ✅ 15.06:1 (mín. 4.5) |
| Texto secundario sobre cristal | `text.secondary` #A7ADC8 | `surface.glass` #121834 | ✅ 7.84:1 (mín. 4.5) |
| Texto secundario sobre cristal denso | `text.secondary` #A7ADC8 | `surface.glass-thick` #141937 | ✅ 7.70:1 (mín. 4.5) |
| Enlace sobre cristal | `text.link` #8EB0FF | `surface.glass` #121834 | ✅ 8.13:1 (mín. 4.5) |
| Enlace sobre cristal denso | `text.link` #8EB0FF | `surface.glass-thick` #141937 | ✅ 7.99:1 (mín. 4.5) |
| Texto principal sobre cristal, peor fondo | `text.primary` #EEF0FA | `surface.glass` (peor fondo) #575B71 | ✅ 5.90:1 (mín. 4.5) |
| Texto principal sobre cristal denso, peor fondo | `text.primary` #EEF0FA | `surface.glass-thick` (peor fondo) #363B56 | ✅ 9.66:1 (mín. 4.5) |
| Texto secundario sobre cristal denso, peor fondo | `text.secondary` #A7ADC8 | `surface.glass-thick` (peor fondo) #363B56 | ✅ 4.94:1 (mín. 4.5) |
| Texto secundario sobre cristal, peor fondo (solo textos no esenciales) | `text.secondary` #A7ADC8 | `surface.glass` (peor fondo) #575B71 | ✅ 3.02:1 (mín. 3.0) |
| Texto principal con el cursor encima | `text.primary` #EEF0FA | `surface.hover` sobre `background.raised` #262C49 | ✅ 11.98:1 (mín. 4.5) |
| Texto principal al pulsar | `text.primary` #EEF0FA | `surface.pressed` sobre `background.raised` #2F3551 | ✅ 10.61:1 (mín. 4.5) |
| Texto principal sobre superficie especial | `text.primary` #EEF0FA | `surface.special` #231E4A | ✅ 13.63:1 (mín. 4.5) |
| Texto principal seleccionado | `text.primary` #EEF0FA | `selection.background` #26315F | ✅ 10.95:1 (mín. 4.5) |
| Texto principal sobre acento suave | `text.primary` #EEF0FA | `accent.subtle` #1F2A55 | ✅ 12.15:1 (mín. 4.5) |
| Texto secundario con el cursor encima | `text.secondary` #A7ADC8 | `surface.hover` sobre `background.raised` #262C49 | ✅ 6.13:1 (mín. 4.5) |
| Texto secundario al pulsar | `text.secondary` #A7ADC8 | `surface.pressed` sobre `background.raised` #2F3551 | ✅ 5.43:1 (mín. 4.5) |
| Texto secundario sobre superficie especial | `text.secondary` #A7ADC8 | `surface.special` #231E4A | ✅ 6.97:1 (mín. 4.5) |
| Texto secundario seleccionado | `text.secondary` #A7ADC8 | `selection.background` #26315F | ✅ 5.60:1 (mín. 4.5) |
| Texto secundario sobre acento suave | `text.secondary` #A7ADC8 | `accent.subtle` #1F2A55 | ✅ 6.22:1 (mín. 4.5) |
| Texto principal sobre nácar (start) | `text.primary` #EEF0FA | `nacar.start` #231E4A | ✅ 13.63:1 (mín. 4.5) |
| Texto principal sobre nácar (middle) | `text.primary` #EEF0FA | `nacar.middle` #151B3A | ✅ 14.79:1 (mín. 4.5) |
| Texto principal sobre nácar (end) | `text.primary` #EEF0FA | `nacar.end` #2A2436 | ✅ 13.16:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #0C1024 | `accent.fill` #8EB0FF | ✅ 8.79:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #0C1024 | `accent.fill-hover` #A6C1FF | ✅ 10.49:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #0C1024 | `accent.fill-pressed` #7A9DF0 | ✅ 7.09:1 (mín. 4.5) |
| Texto seleccionado | `selection.text` #EEF0FA | `selection.background` #26315F | ✅ 10.95:1 (mín. 4.5) |
| Texto de éxito sobre fondo | `state.success.text` #4CC38A | `background.base` #0C1024 | ✅ 8.50:1 (mín. 4.5) |
| Texto de éxito sobre superficie elevada | `state.success.text` #4CC38A | `background.raised` #151B3A | ✅ 7.59:1 (mín. 4.5) |
| Texto de éxito sobre fondo hundido | `state.success.text` #4CC38A | `background.sunken` #080B1A | ✅ 8.83:1 (mín. 4.5) |
| Texto sobre relleno de éxito | `state.success.on-fill` #0C1024 | `state.success.fill` #4CC38A | ✅ 8.50:1 (mín. 4.5) |
| Icono de éxito sobre fondo | `state.success.solid` #4CC38A | `background.base` #0C1024 | ✅ 8.50:1 (mín. 3.0) |
| Icono de éxito sobre superficie elevada | `state.success.solid` #4CC38A | `background.raised` #151B3A | ✅ 7.59:1 (mín. 3.0) |
| Texto de aviso sobre fondo | `state.warning.text` #F0B429 | `background.base` #0C1024 | ✅ 10.10:1 (mín. 4.5) |
| Texto de aviso sobre superficie elevada | `state.warning.text` #F0B429 | `background.raised` #151B3A | ✅ 9.01:1 (mín. 4.5) |
| Texto de aviso sobre fondo hundido | `state.warning.text` #F0B429 | `background.sunken` #080B1A | ✅ 10.50:1 (mín. 4.5) |
| Texto sobre relleno de aviso | `state.warning.on-fill` #0C1024 | `state.warning.fill` #F0B429 | ✅ 10.10:1 (mín. 4.5) |
| Icono de aviso sobre fondo | `state.warning.solid` #F0B429 | `background.base` #0C1024 | ✅ 10.10:1 (mín. 3.0) |
| Icono de aviso sobre superficie elevada | `state.warning.solid` #F0B429 | `background.raised` #151B3A | ✅ 9.01:1 (mín. 3.0) |
| Texto de error sobre fondo | `state.error.text` #FF7A85 | `background.base` #0C1024 | ✅ 7.51:1 (mín. 4.5) |
| Texto de error sobre superficie elevada | `state.error.text` #FF7A85 | `background.raised` #151B3A | ✅ 6.70:1 (mín. 4.5) |
| Texto de error sobre fondo hundido | `state.error.text` #FF7A85 | `background.sunken` #080B1A | ✅ 7.80:1 (mín. 4.5) |
| Texto sobre relleno de error | `state.error.on-fill` #0C1024 | `state.error.fill` #FF7A85 | ✅ 7.51:1 (mín. 4.5) |
| Icono de error sobre fondo | `state.error.solid` #FF7A85 | `background.base` #0C1024 | ✅ 7.51:1 (mín. 3.0) |
| Icono de error sobre superficie elevada | `state.error.solid` #FF7A85 | `background.raised` #151B3A | ✅ 6.70:1 (mín. 3.0) |
| Texto del Estudio Foto sobre fondo | `prism.foto.text` #F2A541 | `background.base` #0C1024 | ✅ 9.18:1 (mín. 4.5) |
| Texto del Estudio Foto sobre superficie elevada | `prism.foto.text` #F2A541 | `background.raised` #151B3A | ✅ 8.19:1 (mín. 4.5) |
| Texto del Estudio Foto sobre fondo hundido | `prism.foto.text` #F2A541 | `background.sunken` #080B1A | ✅ 9.54:1 (mín. 4.5) |
| Texto del Estudio Video sobre fondo | `prism.video.text` #FF6B5E | `background.base` #0C1024 | ✅ 6.74:1 (mín. 4.5) |
| Texto del Estudio Video sobre superficie elevada | `prism.video.text` #FF6B5E | `background.raised` #151B3A | ✅ 6.01:1 (mín. 4.5) |
| Texto del Estudio Video sobre fondo hundido | `prism.video.text` #FF6B5E | `background.sunken` #080B1A | ✅ 7.00:1 (mín. 4.5) |
| Texto del Estudio Música sobre fondo | `prism.musica.text` #9D7BFF | `background.base` #0C1024 | ✅ 6.02:1 (mín. 4.5) |
| Texto del Estudio Música sobre superficie elevada | `prism.musica.text` #9D7BFF | `background.raised` #151B3A | ✅ 5.37:1 (mín. 4.5) |
| Texto del Estudio Música sobre fondo hundido | `prism.musica.text` #9D7BFF | `background.sunken` #080B1A | ✅ 6.25:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre fondo | `prism.juegos.text` #2FBF8A | `background.base` #0C1024 | ✅ 8.02:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre superficie elevada | `prism.juegos.text` #2FBF8A | `background.raised` #151B3A | ✅ 7.15:1 (mín. 4.5) |
| Texto del Estudio Juegos sobre fondo hundido | `prism.juegos.text` #2FBF8A | `background.sunken` #080B1A | ✅ 8.33:1 (mín. 4.5) |
| Texto del Estudio Código sobre fondo | `prism.codigo.text` #3D8BFF | `background.base` #0C1024 | ✅ 5.68:1 (mín. 4.5) |
| Texto del Estudio Código sobre superficie elevada | `prism.codigo.text` #3D8BFF | `background.raised` #151B3A | ✅ 5.07:1 (mín. 4.5) |
| Texto del Estudio Código sobre fondo hundido | `prism.codigo.text` #3D8BFF | `background.sunken` #080B1A | ✅ 5.90:1 (mín. 4.5) |
| Texto del Estudio IA sobre fondo | `prism.ia.text` #E3C15A | `background.base` #0C1024 | ✅ 10.80:1 (mín. 4.5) |
| Texto del Estudio IA sobre superficie elevada | `prism.ia.text` #E3C15A | `background.raised` #151B3A | ✅ 9.64:1 (mín. 4.5) |
| Texto del Estudio IA sobre fondo hundido | `prism.ia.text` #E3C15A | `background.sunken` #080B1A | ✅ 11.22:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre fondo | `prism.contenido.text` #FF6FAE | `background.base` #0C1024 | ✅ 7.30:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre superficie elevada | `prism.contenido.text` #FF6FAE | `background.raised` #151B3A | ✅ 6.51:1 (mín. 4.5) |
| Texto del Estudio Contenido sobre fondo hundido | `prism.contenido.text` #FF6FAE | `background.sunken` #080B1A | ✅ 7.58:1 (mín. 4.5) |
| Anillo de foco sobre fondo | `focus.ring` #8EB0FF | `background.base` #0C1024 | ✅ 8.79:1 (mín. 3.0) |
| Anillo de foco sobre superficie elevada | `focus.ring` #8EB0FF | `background.raised` #151B3A | ✅ 7.84:1 (mín. 3.0) |
| Anillo de foco sobre fondo hundido | `focus.ring` #8EB0FF | `background.sunken` #080B1A | ✅ 9.14:1 (mín. 3.0) |
| Anillo de foco sobre cristal | `focus.ring` #8EB0FF | `surface.glass` #121834 | ✅ 8.13:1 (mín. 3.0) |
| Borde de campo sobre fondo | `border.control` #6E7699 | `background.base` #0C1024 | ✅ 4.23:1 (mín. 3.0) |
| Borde de campo sobre superficie elevada | `border.control` #6E7699 | `background.raised` #151B3A | ✅ 3.77:1 (mín. 3.0) |
| Borde de campo sobre fondo hundido | `border.control` #6E7699 | `background.sunken` #080B1A | ✅ 4.39:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre fondo | `accent.fill` #8EB0FF | `background.base` #0C1024 | ✅ 8.79:1 (mín. 3.0) |
| Indicador de acento sobre fondo | `accent.base` #8EB0FF | `background.base` #0C1024 | ✅ 8.79:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre superficie elevada | `accent.fill` #8EB0FF | `background.raised` #151B3A | ✅ 7.84:1 (mín. 3.0) |
| Indicador de acento sobre superficie elevada | `accent.base` #8EB0FF | `background.raised` #151B3A | ✅ 7.84:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título | `window-control.close.ring` #D9958A | `background.raised` #151B3A | ✅ 6.89:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título de cristal | `window-control.close.ring` #D9958A | `surface.glass` #121834 | ✅ 7.14:1 (mín. 3.0) |
| Símbolo de cerrar | `window-control.close.glyph` #5E2A22 | `window-control.close.fill` #D9958A | ✅ 4.71:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título | `window-control.minimize.ring` #E2C27E | `background.raised` #151B3A | ✅ 9.80:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título de cristal | `window-control.minimize.ring` #E2C27E | `surface.glass` #121834 | ✅ 10.16:1 (mín. 3.0) |
| Símbolo de minimizar | `window-control.minimize.glyph` #5C4512 | `window-control.minimize.fill` #E2C27E | ✅ 5.29:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título | `window-control.maximize.ring` #8EB0FF | `background.raised` #151B3A | ✅ 7.84:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título de cristal | `window-control.maximize.ring` #8EB0FF | `surface.glass` #121834 | ✅ 8.13:1 (mín. 3.0) |
| Símbolo de maximizar | `window-control.maximize.glyph` #1D3A8F | `window-control.maximize.fill` #8EB0FF | ✅ 4.77:1 (mín. 3.0) |
| Luces sin foco sobre barra de título | `window-control.inactive.ring` #6E7699 | `background.raised` #151B3A | ✅ 3.77:1 (mín. 3.0) |
| Luces sin foco sobre barra de título de cristal | `window-control.inactive.ring` #6E7699 | `surface.glass` #121834 | ✅ 3.91:1 (mín. 3.0) |

