# Contraste de Áurea v1

Informe generado con `python3 tools/check_contrast.py --markdown`. No lo edites a mano.

Mínimos de WCAG 2.2 AA: 4,5:1 para texto normal y 3:1 para texto grande y para componentes de la interfaz (bordes, iconos, foco). «Peor fondo» compone el cristal sobre negro (Día) o blanco (Noche). Luz pura, el perfil de alto contraste, sube los mínimos a 7:1 para texto y a 4,5:1 para texto grande y componentes.

| Tema | Perfil | Tokens | Pares | Fallos | Peor margen |
|---|---|---:|---:|---:|---|
| Día | Estándar | 379 | 191 | 0 | 4.52:1 (mín. 4.5) · Texto dorado sobre fondo hundido |
| Día | Esencial | 379 | 191 | 0 | 4.52:1 (mín. 4.5) · Texto dorado sobre fondo hundido |
| Día | Luz pura | 379 | 191 | 0 | 7.05:1 (mín. 7.0) · Texto del Estudio Código sobre fondo hundido |
| Noche | Estándar | 379 | 191 | 0 | 4.62:1 (mín. 4.5) · Acento Violeta: texto sobre el botón, con el cursor encima |
| Noche | Esencial | 379 | 191 | 0 | 4.62:1 (mín. 4.5) · Acento Violeta: texto sobre el botón, con el cursor encima |
| Noche | Luz pura | 379 | 191 | 0 | 7.08:1 (mín. 7.0) · Acento Rosa: texto sobre el botón, al pulsar |

Paridad Día/Noche: sin diferencias.

## Día · Estándar

| Uso | Texto o elemento | Fondo | Resultado |
|---|---|---|---|
| Texto principal sobre fondo | `text.primary` #16181F | `background.base` #FAF8F4 | ✅ 16.71:1 (mín. 4.5) |
| Texto principal sobre superficie elevada | `text.primary` #16181F | `background.raised` #FFFFFF | ✅ 17.73:1 (mín. 4.5) |
| Texto principal sobre fondo hundido | `text.primary` #16181F | `background.sunken` #F5F2EC | ✅ 15.87:1 (mín. 4.5) |
| Texto secundario sobre fondo | `text.secondary` #545A69 | `background.base` #FAF8F4 | ✅ 6.51:1 (mín. 4.5) |
| Texto secundario sobre superficie elevada | `text.secondary` #545A69 | `background.raised` #FFFFFF | ✅ 6.90:1 (mín. 4.5) |
| Texto secundario sobre fondo hundido | `text.secondary` #545A69 | `background.sunken` #F5F2EC | ✅ 6.18:1 (mín. 4.5) |
| Enlace sobre fondo | `text.link` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 4.5) |
| Enlace sobre superficie elevada | `text.link` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 4.5) |
| Enlace sobre fondo hundido | `text.link` #2459D6 | `background.sunken` #F5F2EC | ✅ 5.41:1 (mín. 4.5) |
| Texto dorado sobre fondo | `text.gold` #8A6A1F | `background.base` #FAF8F4 | ✅ 4.76:1 (mín. 4.5) |
| Texto dorado sobre superficie elevada | `text.gold` #8A6A1F | `background.raised` #FFFFFF | ✅ 5.05:1 (mín. 4.5) |
| Texto dorado sobre fondo hundido | `text.gold` #8A6A1F | `background.sunken` #F5F2EC | ✅ 4.52:1 (mín. 4.5) |
| Texto principal sobre cristal | `text.primary` #16181F | `surface.glass` #FEFDFC | ✅ 17.42:1 (mín. 4.5) |
| Texto principal sobre cristal denso | `text.primary` #16181F | `surface.glass-thick` #FEFEFE | ✅ 17.60:1 (mín. 4.5) |
| Texto secundario sobre cristal | `text.secondary` #545A69 | `surface.glass` #FEFDFC | ✅ 6.78:1 (mín. 4.5) |
| Texto secundario sobre cristal denso | `text.secondary` #545A69 | `surface.glass-thick` #FEFEFE | ✅ 6.85:1 (mín. 4.5) |
| Enlace sobre cristal | `text.link` #2459D6 | `surface.glass` #FEFDFC | ✅ 5.94:1 (mín. 4.5) |
| Enlace sobre cristal denso | `text.link` #2459D6 | `surface.glass-thick` #FEFEFE | ✅ 6.00:1 (mín. 4.5) |
| Texto principal sobre cristal, peor fondo | `text.primary` #16181F | `surface.glass` (peor fondo) #B2B2B2 | ✅ 8.41:1 (mín. 4.5) |
| Texto principal sobre cristal denso, peor fondo | `text.primary` #16181F | `surface.glass-thick` (peor fondo) #E0E0E0 | ✅ 13.48:1 (mín. 4.5) |
| Texto secundario sobre cristal denso, peor fondo | `text.secondary` #545A69 | `surface.glass-thick` (peor fondo) #E0E0E0 | ✅ 5.25:1 (mín. 4.5) |
| Texto secundario sobre cristal, peor fondo (solo textos no esenciales) | `text.secondary` #545A69 | `surface.glass` (peor fondo) #B2B2B2 | ✅ 3.27:1 (mín. 3.0) |
| Tinta de cristal sobre cristal | `text.on-glass` #3F4552 | `surface.glass` #FEFDFC | ✅ 9.45:1 (mín. 4.5) |
| Tinta de cristal sobre cristal, peor fondo | `text.on-glass` #3F4552 | `surface.glass` (peor fondo) #B2B2B2 | ✅ 4.56:1 (mín. 4.5) |
| Texto principal con el cursor encima | `text.primary` #16181F | `surface.hover` sobre `background.raised` #F1F1F2 | ✅ 15.72:1 (mín. 4.5) |
| Texto principal al pulsar | `text.primary` #16181F | `surface.pressed` sobre `background.raised` #E8E8E9 | ✅ 14.46:1 (mín. 4.5) |
| Texto principal sobre superficie especial | `text.primary` #16181F | `surface.special` #ECE7FF | ✅ 14.72:1 (mín. 4.5) |
| Texto principal seleccionado | `text.primary` #16181F | `selection.background` #E3EBFC | ✅ 14.82:1 (mín. 4.5) |
| Texto principal sobre acento suave | `text.primary` #16181F | `accent.subtle` #E3EBFC | ✅ 14.82:1 (mín. 4.5) |
| Texto secundario con el cursor encima | `text.secondary` #545A69 | `surface.hover` sobre `background.raised` #F1F1F2 | ✅ 6.12:1 (mín. 4.5) |
| Texto secundario al pulsar | `text.secondary` #545A69 | `surface.pressed` sobre `background.raised` #E8E8E9 | ✅ 5.63:1 (mín. 4.5) |
| Texto secundario sobre superficie especial | `text.secondary` #545A69 | `surface.special` #ECE7FF | ✅ 5.73:1 (mín. 4.5) |
| Texto secundario seleccionado | `text.secondary` #545A69 | `selection.background` #E3EBFC | ✅ 5.77:1 (mín. 4.5) |
| Texto secundario sobre acento suave | `text.secondary` #545A69 | `accent.subtle` #E3EBFC | ✅ 5.77:1 (mín. 4.5) |
| Texto principal sobre nácar (start) | `text.primary` #16181F | `nacar.start` #ECE7FF | ✅ 14.72:1 (mín. 4.5) |
| Texto principal sobre nácar (middle) | `text.primary` #16181F | `nacar.middle` #FFFFFF | ✅ 17.73:1 (mín. 4.5) |
| Texto principal sobre nácar (end) | `text.primary` #16181F | `nacar.end` #F8EFD9 | ✅ 15.48:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill` #2459D6 | ✅ 6.04:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-hover` #1F4CBA | ✅ 7.50:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-pressed` #1A409E | ✅ 9.25:1 (mín. 4.5) |
| Texto seleccionado | `selection.text` #16181F | `selection.background` #E3EBFC | ✅ 14.82:1 (mín. 4.5) |
| Texto de éxito sobre fondo | `state.success.text` #1E7A52 | `background.base` #FAF8F4 | ✅ 5.00:1 (mín. 4.5) |
| Texto de éxito sobre superficie elevada | `state.success.text` #1E7A52 | `background.raised` #FFFFFF | ✅ 5.30:1 (mín. 4.5) |
| Texto de éxito sobre fondo hundido | `state.success.text` #1E7A52 | `background.sunken` #F5F2EC | ✅ 4.75:1 (mín. 4.5) |
| Texto sobre relleno de éxito | `state.success.on-fill` #FFFFFF | `state.success.fill` #1E7A52 | ✅ 5.30:1 (mín. 4.5) |
| Icono de éxito sobre fondo | `state.success.solid` #2E9E6E | `background.base` #FAF8F4 | ✅ 3.18:1 (mín. 3.0) |
| Icono de éxito sobre superficie elevada | `state.success.solid` #2E9E6E | `background.raised` #FFFFFF | ✅ 3.37:1 (mín. 3.0) |
| Texto de aviso sobre fondo | `state.warning.text` #8A5A00 | `background.base` #FAF8F4 | ✅ 5.59:1 (mín. 4.5) |
| Texto de aviso sobre superficie elevada | `state.warning.text` #8A5A00 | `background.raised` #FFFFFF | ✅ 5.93:1 (mín. 4.5) |
| Texto de aviso sobre fondo hundido | `state.warning.text` #8A5A00 | `background.sunken` #F5F2EC | ✅ 5.30:1 (mín. 4.5) |
| Texto sobre relleno de aviso | `state.warning.on-fill` #16181F | `state.warning.fill` #D99A00 | ✅ 7.24:1 (mín. 4.5) |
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
| Anillo de foco sobre fondo | `focus.ring` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 3.0) |
| Anillo de foco sobre superficie elevada | `focus.ring` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 3.0) |
| Anillo de foco sobre fondo hundido | `focus.ring` #2459D6 | `background.sunken` #F5F2EC | ✅ 5.41:1 (mín. 3.0) |
| Anillo de foco sobre cristal | `focus.ring` #2459D6 | `surface.glass` #FEFDFC | ✅ 5.94:1 (mín. 3.0) |
| Borde de campo sobre fondo | `border.control` #8A889F | `background.base` #FAF8F4 | ✅ 3.24:1 (mín. 3.0) |
| Borde de campo sobre superficie elevada | `border.control` #8A889F | `background.raised` #FFFFFF | ✅ 3.44:1 (mín. 3.0) |
| Borde de campo sobre fondo hundido | `border.control` #8A889F | `background.sunken` #F5F2EC | ✅ 3.08:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre fondo | `accent.fill` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 3.0) |
| Indicador de acento sobre fondo | `accent.base` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre superficie elevada | `accent.fill` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 3.0) |
| Indicador de acento sobre superficie elevada | `accent.base` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título | `window-control.close.ring` #D9485C | `background.raised` #FFFFFF | ✅ 4.17:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título de cristal | `window-control.close.ring` #D9485C | `surface.glass` #FEFDFC | ✅ 4.10:1 (mín. 3.0) |
| Símbolo de cerrar | `window-control.close.glyph` #740A17 | `window-control.close.fill` #F26D7D | ✅ 4.04:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título | `window-control.minimize.ring` #B07A0E | `background.raised` #FFFFFF | ✅ 3.73:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título de cristal | `window-control.minimize.ring` #B07A0E | `surface.glass` #FEFDFC | ✅ 3.66:1 (mín. 3.0) |
| Símbolo de minimizar | `window-control.minimize.glyph` #5C4512 | `window-control.minimize.fill` #F2C66D | ✅ 5.65:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título | `window-control.maximize.ring` #1B86DD | `background.raised` #FFFFFF | ✅ 3.82:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título de cristal | `window-control.maximize.ring` #1B86DD | `surface.glass` #FEFDFC | ✅ 3.75:1 (mín. 3.0) |
| Símbolo de maximizar | `window-control.maximize.glyph` #1D3A8F | `window-control.maximize.fill` #64B5F6 | ✅ 4.62:1 (mín. 3.0) |
| Luces sin foco sobre barra de título | `window-control.inactive.ring` #8A889F | `background.raised` #FFFFFF | ✅ 3.44:1 (mín. 3.0) |
| Luces sin foco sobre barra de título de cristal | `window-control.inactive.ring` #8A889F | `surface.glass` #FEFDFC | ✅ 3.38:1 (mín. 3.0) |
| Texto principal sobre Velo | `text.primary` #16181F | `surface.veil` #FEFEFD | ✅ 17.56:1 (mín. 4.5) |
| Texto secundario sobre Velo | `text.secondary` #545A69 | `surface.veil` #FEFEFD | ✅ 6.84:1 (mín. 4.5) |
| Enlace sobre Velo | `text.link` #2459D6 | `surface.veil` #FEFEFD | ✅ 5.99:1 (mín. 4.5) |
| Texto principal sobre Velo, peor fondo | `text.primary` #16181F | `surface.veil` (peor fondo) #D6D6D6 | ✅ 12.22:1 (mín. 4.5) |
| Texto secundario sobre Velo, peor fondo | `text.secondary` #545A69 | `surface.veil` (peor fondo) #D6D6D6 | ✅ 4.76:1 (mín. 4.5) |
| Anillo de foco sobre Velo | `focus.ring` #2459D6 | `surface.veil` #FEFEFD | ✅ 5.99:1 (mín. 3) |
| Anillo de foco sobre cristal denso | `focus.ring` #2459D6 | `surface.glass-thick` #FEFEFE | ✅ 6.00:1 (mín. 3) |
| Acento Celeste: texto sobre el botón principal | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill` #2459D6 | ✅ 6.04:1 (mín. 4.5) |
| Acento Celeste: texto sobre el botón, con el cursor encima | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill-hover` #1F4CBA | ✅ 7.50:1 (mín. 4.5) |
| Acento Celeste: texto sobre el botón, al pulsar | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill-pressed` #1A409E | ✅ 9.25:1 (mín. 4.5) |
| Acento Celeste: botón o casilla marcada sobre fondo | `accent-option.celeste.fill` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 3) |
| Acento Celeste: botón o casilla marcada sobre superficie elevada | `accent-option.celeste.fill` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 3) |
| Acento Celeste: botón o casilla marcada sobre fondo hundido | `accent-option.celeste.fill` #2459D6 | `background.sunken` #F5F2EC | ✅ 5.41:1 (mín. 3) |
| Acento Celeste: enlace sobre fondo | `accent-option.celeste.text` #2459D6 | `background.base` #FAF8F4 | ✅ 5.70:1 (mín. 4.5) |
| Acento Celeste: enlace sobre superficie elevada | `accent-option.celeste.text` #2459D6 | `background.raised` #FFFFFF | ✅ 6.04:1 (mín. 4.5) |
| Acento Celeste: enlace sobre fondo hundido | `accent-option.celeste.text` #2459D6 | `background.sunken` #F5F2EC | ✅ 5.41:1 (mín. 4.5) |
| Acento Celeste: enlace sobre Velo | `accent-option.celeste.text` #2459D6 | `surface.veil` #FEFEFD | ✅ 5.99:1 (mín. 4.5) |
| Acento Celeste: enlace sobre cristal denso | `accent-option.celeste.text` #2459D6 | `surface.glass-thick` #FEFEFE | ✅ 6.00:1 (mín. 4.5) |
| Acento Celeste: texto principal sobre su fondo suave | `text.primary` #16181F | `accent-option.celeste.subtle` #E3EBFC | ✅ 14.82:1 (mín. 4.5) |
| Acento Celeste: texto secundario sobre su fondo suave | `text.secondary` #545A69 | `accent-option.celeste.subtle` #E3EBFC | ✅ 5.77:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón principal | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill` #B8284A | ✅ 6.10:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón, con el cursor encima | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill-hover` #A01F40 | ✅ 7.59:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón, al pulsar | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill-pressed` #861935 | ✅ 9.53:1 (mín. 4.5) |
| Acento Rosa: botón o casilla marcada sobre fondo | `accent-option.rosa.fill` #B8284A | `background.base` #FAF8F4 | ✅ 5.75:1 (mín. 3) |
| Acento Rosa: botón o casilla marcada sobre superficie elevada | `accent-option.rosa.fill` #B8284A | `background.raised` #FFFFFF | ✅ 6.10:1 (mín. 3) |
| Acento Rosa: botón o casilla marcada sobre fondo hundido | `accent-option.rosa.fill` #B8284A | `background.sunken` #F5F2EC | ✅ 5.46:1 (mín. 3) |
| Acento Rosa: enlace sobre fondo | `accent-option.rosa.text` #B8284A | `background.base` #FAF8F4 | ✅ 5.75:1 (mín. 4.5) |
| Acento Rosa: enlace sobre superficie elevada | `accent-option.rosa.text` #B8284A | `background.raised` #FFFFFF | ✅ 6.10:1 (mín. 4.5) |
| Acento Rosa: enlace sobre fondo hundido | `accent-option.rosa.text` #B8284A | `background.sunken` #F5F2EC | ✅ 5.46:1 (mín. 4.5) |
| Acento Rosa: enlace sobre Velo | `accent-option.rosa.text` #B8284A | `surface.veil` #FEFEFD | ✅ 6.05:1 (mín. 4.5) |
| Acento Rosa: enlace sobre cristal denso | `accent-option.rosa.text` #B8284A | `surface.glass-thick` #FEFEFE | ✅ 6.06:1 (mín. 4.5) |
| Acento Rosa: texto principal sobre su fondo suave | `text.primary` #16181F | `accent-option.rosa.subtle` #FBE4E8 | ✅ 14.66:1 (mín. 4.5) |
| Acento Rosa: texto secundario sobre su fondo suave | `text.secondary` #545A69 | `accent-option.rosa.subtle` #FBE4E8 | ✅ 5.71:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón principal | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill` #6B3FC9 | ✅ 6.60:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón, con el cursor encima | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill-hover` #5C33B0 | ✅ 8.22:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón, al pulsar | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill-pressed` #4D2996 | ✅ 10.13:1 (mín. 4.5) |
| Acento Violeta: botón o casilla marcada sobre fondo | `accent-option.violeta.fill` #6B3FC9 | `background.base` #FAF8F4 | ✅ 6.23:1 (mín. 3) |
| Acento Violeta: botón o casilla marcada sobre superficie elevada | `accent-option.violeta.fill` #6B3FC9 | `background.raised` #FFFFFF | ✅ 6.60:1 (mín. 3) |
| Acento Violeta: botón o casilla marcada sobre fondo hundido | `accent-option.violeta.fill` #6B3FC9 | `background.sunken` #F5F2EC | ✅ 5.91:1 (mín. 3) |
| Acento Violeta: enlace sobre fondo | `accent-option.violeta.text` #6B3FC9 | `background.base` #FAF8F4 | ✅ 6.23:1 (mín. 4.5) |
| Acento Violeta: enlace sobre superficie elevada | `accent-option.violeta.text` #6B3FC9 | `background.raised` #FFFFFF | ✅ 6.60:1 (mín. 4.5) |
| Acento Violeta: enlace sobre fondo hundido | `accent-option.violeta.text` #6B3FC9 | `background.sunken` #F5F2EC | ✅ 5.91:1 (mín. 4.5) |
| Acento Violeta: enlace sobre Velo | `accent-option.violeta.text` #6B3FC9 | `surface.veil` #FEFEFD | ✅ 6.54:1 (mín. 4.5) |
| Acento Violeta: enlace sobre cristal denso | `accent-option.violeta.text` #6B3FC9 | `surface.glass-thick` #FEFEFE | ✅ 6.56:1 (mín. 4.5) |
| Acento Violeta: texto principal sobre su fondo suave | `text.primary` #16181F | `accent-option.violeta.subtle` #ECE6FA | ✅ 14.58:1 (mín. 4.5) |
| Acento Violeta: texto secundario sobre su fondo suave | `text.secondary` #545A69 | `accent-option.violeta.subtle` #ECE6FA | ✅ 5.67:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón principal | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill` #4A5060 | ✅ 8.05:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón, con el cursor encima | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill-hover` #3D4250 | ✅ 10.03:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón, al pulsar | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill-pressed` #313540 | ✅ 12.25:1 (mín. 4.5) |
| Acento Grafito: botón o casilla marcada sobre fondo | `accent-option.grafito.fill` #4A5060 | `background.base` #FAF8F4 | ✅ 7.59:1 (mín. 3) |
| Acento Grafito: botón o casilla marcada sobre superficie elevada | `accent-option.grafito.fill` #4A5060 | `background.raised` #FFFFFF | ✅ 8.05:1 (mín. 3) |
| Acento Grafito: botón o casilla marcada sobre fondo hundido | `accent-option.grafito.fill` #4A5060 | `background.sunken` #F5F2EC | ✅ 7.21:1 (mín. 3) |
| Acento Grafito: enlace sobre fondo | `accent-option.grafito.text` #4A5060 | `background.base` #FAF8F4 | ✅ 7.59:1 (mín. 4.5) |
| Acento Grafito: enlace sobre superficie elevada | `accent-option.grafito.text` #4A5060 | `background.raised` #FFFFFF | ✅ 8.05:1 (mín. 4.5) |
| Acento Grafito: enlace sobre fondo hundido | `accent-option.grafito.text` #4A5060 | `background.sunken` #F5F2EC | ✅ 7.21:1 (mín. 4.5) |
| Acento Grafito: enlace sobre Velo | `accent-option.grafito.text` #4A5060 | `surface.veil` #FEFEFD | ✅ 7.98:1 (mín. 4.5) |
| Acento Grafito: enlace sobre cristal denso | `accent-option.grafito.text` #4A5060 | `surface.glass-thick` #FEFEFE | ✅ 8.00:1 (mín. 4.5) |
| Acento Grafito: texto principal sobre su fondo suave | `text.primary` #16181F | `accent-option.grafito.subtle` #E9EAEE | ✅ 14.75:1 (mín. 4.5) |
| Acento Grafito: texto secundario sobre su fondo suave | `text.secondary` #545A69 | `accent-option.grafito.subtle` #E9EAEE | ✅ 5.74:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón principal | `accent-option.oro.on-fill` #FFFFFF | `accent-option.oro.fill` #8C6500 | ✅ 5.28:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón, con el cursor encima | `accent-option.oro.on-fill` #FFFFFF | `accent-option.oro.fill-hover` #7A5C14 | ✅ 6.23:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón, al pulsar | `accent-option.oro.on-fill` #FFFFFF | `accent-option.oro.fill-pressed` #674D0F | ✅ 7.94:1 (mín. 4.5) |
| Acento Oro: botón o casilla marcada sobre fondo | `accent-option.oro.fill` #8C6500 | `background.base` #FAF8F4 | ✅ 4.98:1 (mín. 3) |
| Acento Oro: botón o casilla marcada sobre superficie elevada | `accent-option.oro.fill` #8C6500 | `background.raised` #FFFFFF | ✅ 5.28:1 (mín. 3) |
| Acento Oro: botón o casilla marcada sobre fondo hundido | `accent-option.oro.fill` #8C6500 | `background.sunken` #F5F2EC | ✅ 4.73:1 (mín. 3) |
| Acento Oro: enlace sobre fondo | `accent-option.oro.text` #8C6500 | `background.base` #FAF8F4 | ✅ 4.98:1 (mín. 4.5) |
| Acento Oro: enlace sobre superficie elevada | `accent-option.oro.text` #8C6500 | `background.raised` #FFFFFF | ✅ 5.28:1 (mín. 4.5) |
| Acento Oro: enlace sobre fondo hundido | `accent-option.oro.text` #8C6500 | `background.sunken` #F5F2EC | ✅ 4.73:1 (mín. 4.5) |
| Acento Oro: enlace sobre Velo | `accent-option.oro.text` #8C6500 | `surface.veil` #FEFEFD | ✅ 5.23:1 (mín. 4.5) |
| Acento Oro: enlace sobre cristal denso | `accent-option.oro.text` #8C6500 | `surface.glass-thick` #FEFEFE | ✅ 5.24:1 (mín. 4.5) |
| Acento Oro: texto principal sobre su fondo suave | `text.primary` #16181F | `accent-option.oro.subtle` #F6ECD2 | ✅ 15.07:1 (mín. 4.5) |
| Acento Oro: texto secundario sobre su fondo suave | `text.secondary` #545A69 | `accent-option.oro.subtle` #F6ECD2 | ✅ 5.86:1 (mín. 4.5) |
| Texto principal sobre un botón (arriba) | `text.primary` #16181F | `control.surface-top` #FFFFFF | ✅ 17.73:1 (mín. 4.5) |
| Texto principal sobre un botón (abajo) | `text.primary` #16181F | `control.surface-bottom` #F7F5F9 | ✅ 16.36:1 (mín. 4.5) |
| Texto principal sobre un botón en una superficie elevada | `text.primary` #16181F | `control.surface-bottom` sobre `background.raised` #F7F5F9 | ✅ 16.36:1 (mín. 4.5) |
| Texto secundario sobre un botón | `text.secondary` #545A69 | `control.surface-bottom` #F7F5F9 | ✅ 6.37:1 (mín. 4.5) |
| Texto principal sobre un pozo | `text.primary` #16181F | `control.well` #EFEDEA | ✅ 15.16:1 (mín. 4.5) |
| Texto principal sobre un pozo en una superficie elevada | `text.primary` #16181F | `control.well` sobre `background.raised` #F3F4F4 | ✅ 16.07:1 (mín. 4.5) |
| Texto principal sobre un pozo en un fondo hundido | `text.primary` #16181F | `control.well` sobre `background.sunken` #EAE7E2 | ✅ 14.40:1 (mín. 4.5) |
| Texto secundario sobre un pozo | `text.secondary` #545A69 | `control.well` #EFEDEA | ✅ 5.90:1 (mín. 4.5) |
| Texto secundario sobre un pozo en una superficie elevada | `text.secondary` #545A69 | `control.well` sobre `background.raised` #F3F4F4 | ✅ 6.26:1 (mín. 4.5) |
| Texto secundario sobre un pozo en un fondo hundido | `text.secondary` #545A69 | `control.well` sobre `background.sunken` #EAE7E2 | ✅ 5.61:1 (mín. 4.5) |
| Texto del segmento elegido | `text.primary` #16181F | `control.thumb` #FFFFFF | ✅ 17.73:1 (mín. 4.5) |
| Texto del segmento elegido en una superficie elevada | `text.primary` #16181F | `control.thumb` sobre `background.raised` #FFFFFF | ✅ 17.73:1 (mín. 4.5) |
| Icono de acento sobre Velo, peor fondo | `accent.base` #2459D6 | `surface.veil` (peor fondo) #D6D6D6 | ✅ 4.17:1 (mín. 3.0) |
| Icono sobre el relleno de un deslizador del Centro de control | `control.on-knob` #545A69 | `control.knob` #FFFFFF | ✅ 6.90:1 (mín. 3.0) |
| Texto principal sobre cristal fino | `text.primary` #16181F | `surface.glass-thin` #FDFCFA | ✅ 17.24:1 (mín. 4.5) |
| Texto principal sobre cristal fino, peor fondo (Cénit, Nimbo y widgets) | `text.primary` #16181F | `surface.glass-thin` (peor fondo) #858585 | ✅ 4.78:1 (mín. 4.5) |
| Anillo de foco sobre cristal fino | `focus.ring` #2459D6 | `surface.glass-thin` #FDFCFA | ✅ 5.88:1 (mín. 3.0) |

## Noche · Estándar

| Uso | Texto o elemento | Fondo | Resultado |
|---|---|---|---|
| Texto principal sobre fondo | `text.primary` #F4F2FA | `background.base` #0C1024 | ✅ 16.97:1 (mín. 4.5) |
| Texto principal sobre superficie elevada | `text.primary` #F4F2FA | `background.raised` #151B3A | ✅ 15.14:1 (mín. 4.5) |
| Texto principal sobre fondo hundido | `text.primary` #F4F2FA | `background.sunken` #080B1A | ✅ 17.64:1 (mín. 4.5) |
| Texto secundario sobre fondo | `text.secondary` #B9B4CC | `background.base` #0C1024 | ✅ 9.38:1 (mín. 4.5) |
| Texto secundario sobre superficie elevada | `text.secondary` #B9B4CC | `background.raised` #151B3A | ✅ 8.37:1 (mín. 4.5) |
| Texto secundario sobre fondo hundido | `text.secondary` #B9B4CC | `background.sunken` #080B1A | ✅ 9.75:1 (mín. 4.5) |
| Enlace sobre fondo | `text.link` #8FB1FF | `background.base` #0C1024 | ✅ 8.88:1 (mín. 4.5) |
| Enlace sobre superficie elevada | `text.link` #8FB1FF | `background.raised` #151B3A | ✅ 7.92:1 (mín. 4.5) |
| Enlace sobre fondo hundido | `text.link` #8FB1FF | `background.sunken` #080B1A | ✅ 9.23:1 (mín. 4.5) |
| Texto dorado sobre fondo | `text.gold` #E6C46A | `background.base` #0C1024 | ✅ 11.18:1 (mín. 4.5) |
| Texto dorado sobre superficie elevada | `text.gold` #E6C46A | `background.raised` #151B3A | ✅ 9.98:1 (mín. 4.5) |
| Texto dorado sobre fondo hundido | `text.gold` #E6C46A | `background.sunken` #080B1A | ✅ 11.62:1 (mín. 4.5) |
| Texto principal sobre cristal | `text.primary` #F4F2FA | `surface.glass` #121834 | ✅ 15.69:1 (mín. 4.5) |
| Texto principal sobre cristal denso | `text.primary` #F4F2FA | `surface.glass-thick` #141A38 | ✅ 15.34:1 (mín. 4.5) |
| Texto secundario sobre cristal | `text.secondary` #B9B4CC | `surface.glass` #121834 | ✅ 8.68:1 (mín. 4.5) |
| Texto secundario sobre cristal denso | `text.secondary` #B9B4CC | `surface.glass-thick` #141A38 | ✅ 8.48:1 (mín. 4.5) |
| Enlace sobre cristal | `text.link` #8FB1FF | `surface.glass` #121834 | ✅ 8.21:1 (mín. 4.5) |
| Enlace sobre cristal denso | `text.link` #8FB1FF | `surface.glass-thick` #141A38 | ✅ 8.03:1 (mín. 4.5) |
| Texto principal sobre cristal, peor fondo | `text.primary` #F4F2FA | `surface.glass` (peor fondo) #575B71 | ✅ 6.05:1 (mín. 4.5) |
| Texto principal sobre cristal denso, peor fondo | `text.primary` #F4F2FA | `surface.glass-thick` (peor fondo) #2C324E | ✅ 11.33:1 (mín. 4.5) |
| Texto secundario sobre cristal denso, peor fondo | `text.secondary` #B9B4CC | `surface.glass-thick` (peor fondo) #2C324E | ✅ 6.26:1 (mín. 4.5) |
| Texto secundario sobre cristal, peor fondo (solo textos no esenciales) | `text.secondary` #B9B4CC | `surface.glass` (peor fondo) #575B71 | ✅ 3.34:1 (mín. 3.0) |
| Tinta de cristal sobre cristal | `text.on-glass` #D8D4E6 | `surface.glass` #121834 | ✅ 12.01:1 (mín. 4.5) |
| Tinta de cristal sobre cristal, peor fondo | `text.on-glass` #D8D4E6 | `surface.glass` (peor fondo) #575B71 | ✅ 4.62:1 (mín. 4.5) |
| Texto principal con el cursor encima | `text.primary` #F4F2FA | `surface.hover` sobre `background.raised` #262C49 | ✅ 12.28:1 (mín. 4.5) |
| Texto principal al pulsar | `text.primary` #F4F2FA | `surface.pressed` sobre `background.raised` #2F3551 | ✅ 10.87:1 (mín. 4.5) |
| Texto principal sobre superficie especial | `text.primary` #F4F2FA | `surface.special` #231E4A | ✅ 13.96:1 (mín. 4.5) |
| Texto principal seleccionado | `text.primary` #F4F2FA | `selection.background` #1C2A52 | ✅ 12.60:1 (mín. 4.5) |
| Texto principal sobre acento suave | `text.primary` #F4F2FA | `accent.subtle` #1C2A52 | ✅ 12.60:1 (mín. 4.5) |
| Texto secundario con el cursor encima | `text.secondary` #B9B4CC | `surface.hover` sobre `background.raised` #262C49 | ✅ 6.79:1 (mín. 4.5) |
| Texto secundario al pulsar | `text.secondary` #B9B4CC | `surface.pressed` sobre `background.raised` #2F3551 | ✅ 6.01:1 (mín. 4.5) |
| Texto secundario sobre superficie especial | `text.secondary` #B9B4CC | `surface.special` #231E4A | ✅ 7.72:1 (mín. 4.5) |
| Texto secundario seleccionado | `text.secondary` #B9B4CC | `selection.background` #1C2A52 | ✅ 6.96:1 (mín. 4.5) |
| Texto secundario sobre acento suave | `text.secondary` #B9B4CC | `accent.subtle` #1C2A52 | ✅ 6.96:1 (mín. 4.5) |
| Texto principal sobre nácar (start) | `text.primary` #F4F2FA | `nacar.start` #231E4A | ✅ 13.96:1 (mín. 4.5) |
| Texto principal sobre nácar (middle) | `text.primary` #F4F2FA | `nacar.middle` #151B3A | ✅ 15.14:1 (mín. 4.5) |
| Texto principal sobre nácar (end) | `text.primary` #F4F2FA | `nacar.end` #2A2436 | ✅ 13.48:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill` #3265DC | ✅ 5.21:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-hover` #3B6BDE | ✅ 4.83:1 (mín. 4.5) |
| Texto sobre botón principal | `text.on-accent` #FFFFFF | `accent.fill-pressed` #295EDB | ✅ 5.65:1 (mín. 4.5) |
| Texto seleccionado | `selection.text` #F4F2FA | `selection.background` #1C2A52 | ✅ 12.60:1 (mín. 4.5) |
| Texto de éxito sobre fondo | `state.success.text` #4CC38A | `background.base` #0C1024 | ✅ 8.50:1 (mín. 4.5) |
| Texto de éxito sobre superficie elevada | `state.success.text` #4CC38A | `background.raised` #151B3A | ✅ 7.59:1 (mín. 4.5) |
| Texto de éxito sobre fondo hundido | `state.success.text` #4CC38A | `background.sunken` #080B1A | ✅ 8.83:1 (mín. 4.5) |
| Texto sobre relleno de éxito | `state.success.on-fill` #FFFFFF | `state.success.fill` #1E7A52 | ✅ 5.30:1 (mín. 4.5) |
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
| Texto sobre relleno de error | `state.error.on-fill` #FFFFFF | `state.error.fill` #C23545 | ✅ 5.40:1 (mín. 4.5) |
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
| Anillo de foco sobre fondo | `focus.ring` #8FB1FF | `background.base` #0C1024 | ✅ 8.88:1 (mín. 3.0) |
| Anillo de foco sobre superficie elevada | `focus.ring` #8FB1FF | `background.raised` #151B3A | ✅ 7.92:1 (mín. 3.0) |
| Anillo de foco sobre fondo hundido | `focus.ring` #8FB1FF | `background.sunken` #080B1A | ✅ 9.23:1 (mín. 3.0) |
| Anillo de foco sobre cristal | `focus.ring` #8FB1FF | `surface.glass` #121834 | ✅ 8.21:1 (mín. 3.0) |
| Borde de campo sobre fondo | `border.control` #6E7699 | `background.base` #0C1024 | ✅ 4.23:1 (mín. 3.0) |
| Borde de campo sobre superficie elevada | `border.control` #6E7699 | `background.raised` #151B3A | ✅ 3.77:1 (mín. 3.0) |
| Borde de campo sobre fondo hundido | `border.control` #6E7699 | `background.sunken` #080B1A | ✅ 4.39:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre fondo | `accent.fill` #3265DC | `background.base` #0C1024 | ✅ 3.61:1 (mín. 3.0) |
| Indicador de acento sobre fondo | `accent.base` #8FB1FF | `background.base` #0C1024 | ✅ 8.88:1 (mín. 3.0) |
| Botón principal o casilla marcada sobre superficie elevada | `accent.fill` #3265DC | `background.raised` #151B3A | ✅ 3.22:1 (mín. 3.0) |
| Indicador de acento sobre superficie elevada | `accent.base` #8FB1FF | `background.raised` #151B3A | ✅ 7.92:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título | `window-control.close.ring` #F26D7D | `background.raised` #151B3A | ✅ 5.81:1 (mín. 3.0) |
| Luz de cerrar sobre barra de título de cristal | `window-control.close.ring` #F26D7D | `surface.glass` #121834 | ✅ 6.02:1 (mín. 3.0) |
| Símbolo de cerrar | `window-control.close.glyph` #740A17 | `window-control.close.fill` #F26D7D | ✅ 4.04:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título | `window-control.minimize.ring` #F2C66D | `background.raised` #151B3A | ✅ 10.46:1 (mín. 3.0) |
| Luz de minimizar sobre barra de título de cristal | `window-control.minimize.ring` #F2C66D | `surface.glass` #121834 | ✅ 10.84:1 (mín. 3.0) |
| Símbolo de minimizar | `window-control.minimize.glyph` #5C4512 | `window-control.minimize.fill` #F2C66D | ✅ 5.65:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título | `window-control.maximize.ring` #64B5F6 | `background.raised` #151B3A | ✅ 7.59:1 (mín. 3.0) |
| Luz de maximizar sobre barra de título de cristal | `window-control.maximize.ring` #64B5F6 | `surface.glass` #121834 | ✅ 7.86:1 (mín. 3.0) |
| Símbolo de maximizar | `window-control.maximize.glyph` #1D3A8F | `window-control.maximize.fill` #64B5F6 | ✅ 4.62:1 (mín. 3.0) |
| Luces sin foco sobre barra de título | `window-control.inactive.ring` #6E7699 | `background.raised` #151B3A | ✅ 3.77:1 (mín. 3.0) |
| Luces sin foco sobre barra de título de cristal | `window-control.inactive.ring` #6E7699 | `surface.glass` #121834 | ✅ 3.91:1 (mín. 3.0) |
| Texto principal sobre Velo | `text.primary` #F4F2FA | `surface.veil` #141937 | ✅ 15.42:1 (mín. 4.5) |
| Texto secundario sobre Velo | `text.secondary` #B9B4CC | `surface.veil` #141937 | ✅ 8.53:1 (mín. 4.5) |
| Enlace sobre Velo | `text.link` #8FB1FF | `surface.veil` #141937 | ✅ 8.07:1 (mín. 4.5) |
| Texto principal sobre Velo, peor fondo | `text.primary` #F4F2FA | `surface.veil` (peor fondo) #363B56 | ✅ 9.90:1 (mín. 4.5) |
| Texto secundario sobre Velo, peor fondo | `text.secondary` #B9B4CC | `surface.veil` (peor fondo) #363B56 | ✅ 5.47:1 (mín. 4.5) |
| Anillo de foco sobre Velo | `focus.ring` #8FB1FF | `surface.veil` #141937 | ✅ 8.07:1 (mín. 3) |
| Anillo de foco sobre cristal denso | `focus.ring` #8FB1FF | `surface.glass-thick` #141A38 | ✅ 8.03:1 (mín. 3) |
| Acento Celeste: texto sobre el botón principal | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill` #3265DC | ✅ 5.21:1 (mín. 4.5) |
| Acento Celeste: texto sobre el botón, con el cursor encima | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill-hover` #3B6BDE | ✅ 4.83:1 (mín. 4.5) |
| Acento Celeste: texto sobre el botón, al pulsar | `accent-option.celeste.on-fill` #FFFFFF | `accent-option.celeste.fill-pressed` #295EDB | ✅ 5.65:1 (mín. 4.5) |
| Acento Celeste: botón o casilla marcada sobre fondo | `accent-option.celeste.fill` #3265DC | `background.base` #0C1024 | ✅ 3.61:1 (mín. 3) |
| Acento Celeste: botón o casilla marcada sobre superficie elevada | `accent-option.celeste.fill` #3265DC | `background.raised` #151B3A | ✅ 3.22:1 (mín. 3) |
| Acento Celeste: botón o casilla marcada sobre fondo hundido | `accent-option.celeste.fill` #3265DC | `background.sunken` #080B1A | ✅ 3.76:1 (mín. 3) |
| Acento Celeste: enlace sobre fondo | `accent-option.celeste.text` #8FB1FF | `background.base` #0C1024 | ✅ 8.88:1 (mín. 4.5) |
| Acento Celeste: enlace sobre superficie elevada | `accent-option.celeste.text` #8FB1FF | `background.raised` #151B3A | ✅ 7.92:1 (mín. 4.5) |
| Acento Celeste: enlace sobre fondo hundido | `accent-option.celeste.text` #8FB1FF | `background.sunken` #080B1A | ✅ 9.23:1 (mín. 4.5) |
| Acento Celeste: enlace sobre Velo | `accent-option.celeste.text` #8FB1FF | `surface.veil` #141937 | ✅ 8.07:1 (mín. 4.5) |
| Acento Celeste: enlace sobre cristal denso | `accent-option.celeste.text` #8FB1FF | `surface.glass-thick` #141A38 | ✅ 8.03:1 (mín. 4.5) |
| Acento Celeste: texto principal sobre su fondo suave | `text.primary` #F4F2FA | `accent-option.celeste.subtle` #1C2A52 | ✅ 12.60:1 (mín. 4.5) |
| Acento Celeste: texto secundario sobre su fondo suave | `text.secondary` #B9B4CC | `accent-option.celeste.subtle` #1C2A52 | ✅ 6.96:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón principal | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill` #C92C51 | ✅ 5.30:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón, con el cursor encima | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill-hover` #D3365B | ✅ 4.72:1 (mín. 4.5) |
| Acento Rosa: texto sobre el botón, al pulsar | `accent-option.rosa.on-fill` #FFFFFF | `accent-option.rosa.fill-pressed` #B8284A | ✅ 6.10:1 (mín. 4.5) |
| Acento Rosa: botón o casilla marcada sobre fondo | `accent-option.rosa.fill` #C92C51 | `background.base` #0C1024 | ✅ 3.55:1 (mín. 3) |
| Acento Rosa: botón o casilla marcada sobre superficie elevada | `accent-option.rosa.fill` #C92C51 | `background.raised` #151B3A | ✅ 3.17:1 (mín. 3) |
| Acento Rosa: botón o casilla marcada sobre fondo hundido | `accent-option.rosa.fill` #C92C51 | `background.sunken` #080B1A | ✅ 3.69:1 (mín. 3) |
| Acento Rosa: enlace sobre fondo | `accent-option.rosa.text` #FF8FA3 | `background.base` #0C1024 | ✅ 8.71:1 (mín. 4.5) |
| Acento Rosa: enlace sobre superficie elevada | `accent-option.rosa.text` #FF8FA3 | `background.raised` #151B3A | ✅ 7.77:1 (mín. 4.5) |
| Acento Rosa: enlace sobre fondo hundido | `accent-option.rosa.text` #FF8FA3 | `background.sunken` #080B1A | ✅ 9.05:1 (mín. 4.5) |
| Acento Rosa: enlace sobre Velo | `accent-option.rosa.text` #FF8FA3 | `surface.veil` #141937 | ✅ 7.91:1 (mín. 4.5) |
| Acento Rosa: enlace sobre cristal denso | `accent-option.rosa.text` #FF8FA3 | `surface.glass-thick` #141A38 | ✅ 7.87:1 (mín. 4.5) |
| Acento Rosa: texto principal sobre su fondo suave | `text.primary` #F4F2FA | `accent-option.rosa.subtle` #3A1C28 | ✅ 13.75:1 (mín. 4.5) |
| Acento Rosa: texto secundario sobre su fondo suave | `text.secondary` #B9B4CC | `accent-option.rosa.subtle` #3A1C28 | ✅ 7.60:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón principal | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill` #7D57D0 | ✅ 5.06:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón, con el cursor encima | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill-hover` #845FD2 | ✅ 4.62:1 (mín. 4.5) |
| Acento Violeta: texto sobre el botón, al pulsar | `accent-option.violeta.on-fill` #FFFFFF | `accent-option.violeta.fill-pressed` #7147CB | ✅ 6.06:1 (mín. 4.5) |
| Acento Violeta: botón o casilla marcada sobre fondo | `accent-option.violeta.fill` #7D57D0 | `background.base` #0C1024 | ✅ 3.72:1 (mín. 3) |
| Acento Violeta: botón o casilla marcada sobre superficie elevada | `accent-option.violeta.fill` #7D57D0 | `background.raised` #151B3A | ✅ 3.32:1 (mín. 3) |
| Acento Violeta: botón o casilla marcada sobre fondo hundido | `accent-option.violeta.fill` #7D57D0 | `background.sunken` #080B1A | ✅ 3.86:1 (mín. 3) |
| Acento Violeta: enlace sobre fondo | `accent-option.violeta.text` #B9A2FF | `background.base` #0C1024 | ✅ 8.68:1 (mín. 4.5) |
| Acento Violeta: enlace sobre superficie elevada | `accent-option.violeta.text` #B9A2FF | `background.raised` #151B3A | ✅ 7.74:1 (mín. 4.5) |
| Acento Violeta: enlace sobre fondo hundido | `accent-option.violeta.text` #B9A2FF | `background.sunken` #080B1A | ✅ 9.02:1 (mín. 4.5) |
| Acento Violeta: enlace sobre Velo | `accent-option.violeta.text` #B9A2FF | `surface.veil` #141937 | ✅ 7.88:1 (mín. 4.5) |
| Acento Violeta: enlace sobre cristal denso | `accent-option.violeta.text` #B9A2FF | `surface.glass-thick` #141A38 | ✅ 7.84:1 (mín. 4.5) |
| Acento Violeta: texto principal sobre su fondo suave | `text.primary` #F4F2FA | `accent-option.violeta.subtle` #2A2050 | ✅ 13.32:1 (mín. 4.5) |
| Acento Violeta: texto secundario sobre su fondo suave | `text.secondary` #B9B4CC | `accent-option.violeta.subtle` #2A2050 | ✅ 7.36:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón principal | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill` #656D83 | ✅ 5.16:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón, con el cursor encima | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill-hover` #697288 | ✅ 4.81:1 (mín. 4.5) |
| Acento Grafito: texto sobre el botón, al pulsar | `accent-option.grafito.on-fill` #FFFFFF | `accent-option.grafito.fill-pressed` #5C6377 | ✅ 5.99:1 (mín. 4.5) |
| Acento Grafito: botón o casilla marcada sobre fondo | `accent-option.grafito.fill` #656D83 | `background.base` #0C1024 | ✅ 3.65:1 (mín. 3) |
| Acento Grafito: botón o casilla marcada sobre superficie elevada | `accent-option.grafito.fill` #656D83 | `background.raised` #151B3A | ✅ 3.26:1 (mín. 3) |
| Acento Grafito: botón o casilla marcada sobre fondo hundido | `accent-option.grafito.fill` #656D83 | `background.sunken` #080B1A | ✅ 3.79:1 (mín. 3) |
| Acento Grafito: enlace sobre fondo | `accent-option.grafito.text` #C5CAD6 | `background.base` #0C1024 | ✅ 11.47:1 (mín. 4.5) |
| Acento Grafito: enlace sobre superficie elevada | `accent-option.grafito.text` #C5CAD6 | `background.raised` #151B3A | ✅ 10.24:1 (mín. 4.5) |
| Acento Grafito: enlace sobre fondo hundido | `accent-option.grafito.text` #C5CAD6 | `background.sunken` #080B1A | ✅ 11.92:1 (mín. 4.5) |
| Acento Grafito: enlace sobre Velo | `accent-option.grafito.text` #C5CAD6 | `surface.veil` #141937 | ✅ 10.42:1 (mín. 4.5) |
| Acento Grafito: enlace sobre cristal denso | `accent-option.grafito.text` #C5CAD6 | `surface.glass-thick` #141A38 | ✅ 10.37:1 (mín. 4.5) |
| Acento Grafito: texto principal sobre su fondo suave | `text.primary` #F4F2FA | `accent-option.grafito.subtle` #262A35 | ✅ 12.92:1 (mín. 4.5) |
| Acento Grafito: texto secundario sobre su fondo suave | `text.secondary` #B9B4CC | `accent-option.grafito.subtle` #262A35 | ✅ 7.14:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón principal | `accent-option.oro.on-fill` #0C1024 | `accent-option.oro.fill` #E6C46A | ✅ 11.18:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón, con el cursor encima | `accent-option.oro.on-fill` #0C1024 | `accent-option.oro.fill-hover` #F0D488 | ✅ 12.98:1 (mín. 4.5) |
| Acento Oro: texto sobre el botón, al pulsar | `accent-option.oro.on-fill` #0C1024 | `accent-option.oro.fill-pressed` #D9B456 | ✅ 9.52:1 (mín. 4.5) |
| Acento Oro: botón o casilla marcada sobre fondo | `accent-option.oro.fill` #E6C46A | `background.base` #0C1024 | ✅ 11.18:1 (mín. 3) |
| Acento Oro: botón o casilla marcada sobre superficie elevada | `accent-option.oro.fill` #E6C46A | `background.raised` #151B3A | ✅ 9.98:1 (mín. 3) |
| Acento Oro: botón o casilla marcada sobre fondo hundido | `accent-option.oro.fill` #E6C46A | `background.sunken` #080B1A | ✅ 11.62:1 (mín. 3) |
| Acento Oro: enlace sobre fondo | `accent-option.oro.text` #E6C46A | `background.base` #0C1024 | ✅ 11.18:1 (mín. 4.5) |
| Acento Oro: enlace sobre superficie elevada | `accent-option.oro.text` #E6C46A | `background.raised` #151B3A | ✅ 9.98:1 (mín. 4.5) |
| Acento Oro: enlace sobre fondo hundido | `accent-option.oro.text` #E6C46A | `background.sunken` #080B1A | ✅ 11.62:1 (mín. 4.5) |
| Acento Oro: enlace sobre Velo | `accent-option.oro.text` #E6C46A | `surface.veil` #141937 | ✅ 10.16:1 (mín. 4.5) |
| Acento Oro: enlace sobre cristal denso | `accent-option.oro.text` #E6C46A | `surface.glass-thick` #141A38 | ✅ 10.11:1 (mín. 4.5) |
| Acento Oro: texto principal sobre su fondo suave | `text.primary` #F4F2FA | `accent-option.oro.subtle` #33290F | ✅ 12.92:1 (mín. 4.5) |
| Acento Oro: texto secundario sobre su fondo suave | `text.secondary` #B9B4CC | `accent-option.oro.subtle` #33290F | ✅ 7.14:1 (mín. 4.5) |
| Texto principal sobre un botón (arriba) | `text.primary` #F4F2FA | `control.surface-top` #2C2F42 | ✅ 11.86:1 (mín. 4.5) |
| Texto principal sobre un botón (abajo) | `text.primary` #F4F2FA | `control.surface-bottom` #232639 | ✅ 13.40:1 (mín. 4.5) |
| Texto principal sobre un botón en una superficie elevada | `text.primary` #F4F2FA | `control.surface-bottom` sobre `background.raised` #2B304D | ✅ 11.56:1 (mín. 4.5) |
| Texto secundario sobre un botón | `text.secondary` #B9B4CC | `control.surface-bottom` #232639 | ✅ 7.41:1 (mín. 4.5) |
| Texto principal sobre un pozo | `text.primary` #F4F2FA | `control.well` #1E2235 | ✅ 14.18:1 (mín. 4.5) |
| Texto principal sobre un pozo en una superficie elevada | `text.primary` #F4F2FA | `control.well` sobre `background.raised` #262C49 | ✅ 12.28:1 (mín. 4.5) |
| Texto principal sobre un pozo en un fondo hundido | `text.primary` #F4F2FA | `control.well` sobre `background.sunken` #1A1D2C | ✅ 15.02:1 (mín. 4.5) |
| Texto secundario sobre un pozo | `text.secondary` #B9B4CC | `control.well` #1E2235 | ✅ 7.84:1 (mín. 4.5) |
| Texto secundario sobre un pozo en una superficie elevada | `text.secondary` #B9B4CC | `control.well` sobre `background.raised` #262C49 | ✅ 6.79:1 (mín. 4.5) |
| Texto secundario sobre un pozo en un fondo hundido | `text.secondary` #B9B4CC | `control.well` sobre `background.sunken` #1A1D2C | ✅ 8.30:1 (mín. 4.5) |
| Texto del segmento elegido | `text.primary` #F4F2FA | `control.thumb` #35384B | ✅ 10.39:1 (mín. 4.5) |
| Texto del segmento elegido en una superficie elevada | `text.primary` #F4F2FA | `control.thumb` sobre `background.raised` #3C415D | ✅ 8.96:1 (mín. 4.5) |
| Icono de acento sobre Velo, peor fondo | `accent.base` #8FB1FF | `surface.veil` (peor fondo) #363B56 | ✅ 5.18:1 (mín. 3.0) |
| Icono sobre el relleno de un deslizador del Centro de control | `control.on-knob` #0C1024 | `control.knob` #F4F2FA | ✅ 16.97:1 (mín. 3.0) |
| Texto principal sobre cristal fino | `text.primary` #F4F2FA | `surface.glass-thin` #121732 | ✅ 15.83:1 (mín. 4.5) |
| Texto principal sobre cristal fino, peor fondo (Cénit, Nimbo y widgets) | `text.primary` #F4F2FA | `surface.glass-thin` (peor fondo) #676B7F | ✅ 4.76:1 (mín. 4.5) |
| Anillo de foco sobre cristal fino | `focus.ring` #8FB1FF | `surface.glass-thin` #121732 | ✅ 8.28:1 (mín. 3.0) |

