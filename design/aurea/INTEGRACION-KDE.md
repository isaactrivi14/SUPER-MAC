# Áurea en KDE/SDDM — primera rebanada de integración

Estado: borrador para revisión de Tina (canon) y Gigi (QA). Sin pedir fusión;
nada de esto está en `main` ni en la ISO alfa declarada.

## Qué hace

`tools/aurea_kde.py` genera, de forma determinista y sin valores a mano, desde
los tokens **v0** de `design/aurea/tokens/` (core, dia, noche, esencial):

- Esquemas de color Plasma `LuciusAureaDia`, `LuciusAureaNoche`,
  `LuciusAureaDiaEsencial` y `LuciusAureaNocheEsencial`
  (`/usr/share/color-schemes/`). Las superficies translúcidas se componen
  sobre el fondo del tema porque el esquema Plasma es opaco.
- Tema Plasma `lucius-aurea` (`/usr/share/plasma/desktoptheme/`): metadatos,
  colores Día y fondo de panel SVG con el alfa del token
  `color.surface.glass-thick`.
- Tema SDDM `lucius-aurea` (`/usr/share/sddm/themes/`): metadatos,
  `theme.conf` y un `Main.qml` mínimo de acceso.
- Defaults solo para usuarios nuevos: `/etc/skel/.config/kdeglobals`
  (esquema Día) y `/etc/skel/.config/plasmarc` (tema `lucius-aurea`). No se
  reescribe la configuración de usuarios existentes.

`image/build/50-aurea.sh` lo instala en la imagen bootc y **corta el build
antes de instalar nada** si faltan tokens/herramientas o si
`tools/check_contrast.py` no pasa (WCAG 2.2 AA con peor fondo, tal como lo
define `CRITERIO-CONTRASTE-PEOR-FONDO.md`).

## Decisiones y límites honestos

- **v0 manda.** Áurea v1 está aprobada con condiciones y su contrato
  (`TOKENS-V1.md`) está en `main`, pero los tokens v1 aún no están migrados:
  v0 sigue siendo la fuente de verdad. Ningún valor v1 se copia aquí; en
  particular los tokens Noche v1 (puerta local 18/18 según Tina, aún sin PR)
  no se incluyen. Si el empaquetado los necesita, es bloqueo a Tina/Cris.
- **Cristal denso 88 % Día / 82 % Noche es objetivo v1, no valor v0.** El
  token v0 `color.surface.glass-thick` tiene alfa 0,86 en ambos temas; el
  generador usa el alfa del token y no inventa el objetivo. Subirlo es
  cambio de canon (Tina), no de empaquetado.
- **SDDM instalado, no activado.** El greeter no se ha ejercitado en VM; un
  greeter roto puede bloquear el inicio de sesión. `/etc/sddm.conf.d/
  10-lucius-aurea.conf` deja `Current=lucius-aurea` comentado hasta verificar
  arranque e inicio de sesión en Hyper-V con capturas etiquetadas.
- **Transición y rendimiento sin afirmar.** El fundido decorativo de 160 ms,
  la transición atómica y el presupuesto de 60 fps son contrato v1 por
  medir en hardware real; esta rebanada no los implementa ni los promete.
  Esencial/reducir movimiento: el perfil Esencial generado es opaco y sin
  blur por token, y eso sí se verifica en pruebas.
- **ISO sin tocar.** `image/iso/content.json` y el manifiesto de la prerelease
  alfa siguen declarando Áurea fuera. Meter el tema en la ISO exige actualizar
  manifiesto y presupuestos en el mismo PR y decisión de Isaac.
- **Modo de archivo:** el empuje por conector no conserva bit ejecutable;
  `image/build/build.sh` invoca los scripts con `bash`, así que `50-aurea.sh`
  no lo necesita, igual que el generador se invoca con `python3`.

## Verificación de esta rebanada

- `python3 tools/check_contrast.py` en verde (100 pares × Día/Noche ×
  Estándar/Esencial) antes de generar.
- `python3 -m unittest discover -s tools` — determinismo (mismos tokens →
  mismos archivos y hashes), paridad Día/Noche de rutas requeridas, Esencial
  opaco, alfa del panel desde el token, fallo ruidoso si falta un token.
- `python3 -m unittest discover -s tests/image` — `50-aurea.sh` instala en
  raíz temporal y corta sin instalar si el contraste no pasa.
- Pendiente: CI real del PR, revisión Tina/Gigi, VM Hyper-V (SDDM, Día/
  Noche/Esencial, reducir movimiento) y medición HW-1 antes de afirmar
  rendimiento o activar SDDM.
