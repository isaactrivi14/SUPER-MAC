# Tabla de veracidad M1 · LUCIUS

> Borrador interno de Ruiz/Titi para el hito M1 (issue #9). No es anuncio público.
> Regla: una afirmación solo se dice como hecho si tiene evidencia enlazable y
> fecha. Si no, se marca «diseño/objetivo» o «no verificado».
> Última revisión de esta tabla: 29-12-2026 (noche, hora del equipo).

## Hechos con evidencia

| Afirmación | Evidencia | Estado |
|---|---|---|
| LUCIUS es un sistema para creadores sobre Fedora Atomic/KDE Plasma con bootc, diseño Áurea y Uriel como asistente local a coste cero | `README.md`, `docs/VISION.md`, ADR-001 y ADR-004 | Hecho (definición del proyecto) |
| Fase 1 Alba en curso, hito M1 | `docs/ESTADO.md`, issue #9 | Hecho |
| M1 se coordina en el issue paraguas #9 con sub-issues #10–#20 | Issue #9 y sub-issues leídos el 29-12-2026, todos abiertos | Hecho |
| El PR #3 ya se fusionó en `main` el 22-12-2026 | https://github.com/isaactrivi14/SUPER-MAC/pull/3, `merged: true` | Hecho con evidencia enlazada |
| PR #7 abierto: actualiza `docs/ESTADO.md` a 29-12-2026, solo ese archivo | PR #7 (`cris/estado-actualizado` → `main`) | Hecho, sin fusionar |
| PR #8 abierto en borrador: prepara referencias para renombrar el repo a `lucius`; no fusionar antes del renombre | PR #8 (`cris/rename-lucius` → `main`, draft) | Hecho, sin ejecutar el renombre |
| CI «Uriel (Rust)» en rojo en PR #7 y PR #8; el resto de comprobaciones listadas en verde | Check runs de PR #7 y PR #8, 30-12-2026 UTC | Hecho |
| La causa es `zbus 6.8.0` marcado por RUSTSEC-2026-0724 y RUSTSEC-2026-0740 en cargo-deny; corrección planificada a `zbus 6.10` en PR propio, sin excepciones | Confirmado por Cris; check runs PR #7/#8; issue #11 | Hecho con evidencia parcial; enlace al log y PR de corrección pendientes |
| La CI construyó la imagen y la arrancó en QEMU/KVM hasta `graphical.target` | `docs/ESTADO.md`: ejecución 50852821229 y artefacto `prueba-de-arranque-lucius` | Hecho a 21-12-2026; revalidar si se cita en demo |
| Uriel A1 terminado: responde en terminal con modelo local a coste 0; A2.1, A2.2 y A2.3 hechos en la rama `asistente-ia` el 21/22-12-2026 | `docs/ESTADO.md`, `docs/asistente/PROGRESO.md` en `main` y en la rama `asistente-ia` | A1 hecho; A2 hecho en rama, pendiente de integrar en PR pequeños |
| Áurea v1 «Luz y cristal» es la propuesta actual; hasta aprobarla, los tokens v0 son la fuente de verdad | `docs/ESTADO.md`, issue #18 | Hecho; decisión final de Isaac pendiente |
| Clave de firma creada; publicación y firma de la imagen pendientes de autorización de Isaac (#17) | Cris verificó el 2026-12-30 que ambos secretos existen en GitHub Actions, sin ver valores, y que la clave pública es P-256 válida; `cosign.pub` aún no está en el repo, sin imagen publicada ni firmada | Hecho reportado por Cris, sin digest ni verificación enlazables todavía |
| La instrucción del equipo era no publicar ni renombrar sin confirmación de Isaac | Confirmado por Cris el 29-12-2026 | Instrucción, no visibilidad comprobada; ver sección de visibilidad al final |

## Diseño / objetivo, no hecho demostrable todavía

| Afirmación | Qué falta para decirla como hecho | Dueño de la evidencia |
|---|---|---|
| Centro de Control funcionando en la demo | Captura/clip del sistema real o PR integrado que lo implemente | Diseño + sistema |
| Lux como parte usable del escritorio | Evidencia en imagen/VM, no solo en visión/maqueta | Diseño + sistema |
| Rollback de actualización en vivo | Ensayo grabado de actualización + vuelta atrás en VM o hardware | Sistema / calidad |
| Uriel viendo la pantalla y actuando en tiempo real con confirmación de Custodio | Evidencia A2/A5 integrada; hoy A1 es terminal y A2 está en curso según ESTADO | Sistema |
| Escritorio Día tal como se ve en la maqueta Áurea v1 | Aprobación de Áurea v1 (#18) e integración en imagen con captura de VM | Diseño + Isaac |
| Prueba en hardware modesto con medidas | Registro del issue #19 | Hardware / calidad |
| Imagen publicada en ghcr.io, firmada y verificada | Autorización explícita de Isaac para subir `cosign.pub`, restringir publicación a `main`, fusionar con CI verde y publicar/firmar; digest y verificación enlazables (#17). Nadie debe añadir `cosign.pub` en una rama: con los secretos presentes, una rama normal publicaría una imagen `br-<rama>` firmada antes de `main` | Isaac + sistema |
| Repo público llamado `lucius` | Renombre ejecutado, PR #8 fusionado tras CI verde y confirmación de Isaac | Isaac |

## No verificado en esta revisión

- Si las entregas #2, #5 y #6 ya tienen PR pequeños en curso (issues #14–#16 abiertos).
- Acceso completo del Muse del compañero (issue #10 abierto).
- Cualquier cifra de rendimiento posterior al 21-12-2026.

## Cómo usarla

1. Antes de actualizar `README.md` o `docs/ESTADO.md`, cada frase nueva se
   contrasta con esta tabla.
2. En la demo, cada escena cita su fila: hecho, diseño u objetivo.
3. Cuando una fila cambie de estado, se añade el enlace a la evidencia y la
   fecha; no se borra el historial.


## Visibilidad del repositorio · comprobado el 29-12-2026

| Afirmación | Evidencia | Estado |
|---|---|---|
| `isaactrivi14/SUPER-MAC` es público | Búsqueda de repositorios de GitHub el 29-12-2026: `private: false`, `visibility: public`, rama por defecto `main` | Hecho con fecha; no coincide con la instrucción de no publicar |
| El acceso de lectura de Ruiz/Titi es solo de lectura | Mismos datos: `permissions.pull: true`, `push: false`, `admin: false` | Hecho; escritura aparcada con razón |
| Publicar o volver a privado es decisión de Isaac | Instrucción del equipo: no publicar ni renombrar sin confirmación de Isaac | Decisión pendiente de Isaac; correcciones de Prioridad 1 urgentes |
