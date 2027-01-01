# Tabla de veracidad M1 · LUCIUS

> Borrador interno de Ruiz/Titi para el hito M1 (issue #9). No es anuncio público.
> Regla: una afirmación solo se dice como hecho si tiene evidencia enlazable y
> fecha. Si no, se marca «diseño/objetivo» o «no verificado».
> Última revisión de esta tabla: 31-12-2026 (Áurea v1, Blood e ISO alfa del PR #34).

## Hechos con evidencia

| Afirmación | Evidencia | Estado |
|---|---|---|
| LUCIUS es un sistema para creadores sobre Fedora Atomic/KDE Plasma con bootc, diseño Áurea y Uriel como asistente local a coste cero | `README.md`, `docs/VISION.md`, ADR-001 y ADR-004 | Hecho (definición del proyecto) |
| Fase 1 Alba en curso, hito M1 | `docs/ESTADO.md`, issue #9 | Hecho |
| M1 se coordina en el issue paraguas #9 con sub-issues #10–#20 | Issue #9 y sub-issues leídos el 29-12-2026, todos abiertos | Hecho |
| El PR #3 ya se fusionó en `main` el 22-12-2026 | Cuerpo del PR #7 | Hecho según PR #7; verificar al fusionarlo |
| PR #7 abierto: actualiza `docs/ESTADO.md` a 29-12-2026, solo ese archivo | PR #7 (`cris/estado-actualizado` → `main`) | Hecho, sin fusionar |
| PR #8 abierto en borrador: prepara referencias para renombrar el repo a `lucius`; no fusionar antes del renombre | PR #8 (`cris/rename-lucius` → `main`, draft) | Hecho, sin ejecutar el renombre |
| CI «Uriel (Rust)» en rojo en PR #7 y PR #8; el resto de comprobaciones listadas en verde | Check runs de PR #7 y PR #8, 30-12-2026 UTC | Hecho |
| La causa es `zbus 6.8.0` marcado en cargo-deny y la corrección acordada es `zbus 6.10` | Confirmado por Cris (sistema/integración); issue #11 | Hecho según Cris; falta enlace al log/PR de corrección |
| La CI construyó la imagen y la arrancó en QEMU/KVM hasta `graphical.target` | `docs/ESTADO.md`: ejecución 50852821229 y artefacto `prueba-de-arranque-lucius` | Hecho a 21-12-2026; revalidar si se cita en demo |
| Uriel A1 terminado: responde en terminal con modelo local a coste 0; A2 percepción viva en curso | `docs/ESTADO.md`, `docs/asistente/PROGRESO.md` | Hecho a 21-12-2026; estado actual de A2 por confirmar |
| Áurea v1 está aprobada con condiciones y el contrato de paso a tokens ya está en main; v0 sigue siendo la fuente de verdad en tokens hasta completar ese paso, así que los tokens v1 todavía no están aplicados | Issue #18, comentario 8226864639; PR #23 y PR #25 fusionados | Hecho con condiciones: cristal denso 88 % Día / 82 % Noche en paneles con texto, contraste AA en el peor fondo y transición atómica con fundido decorativo de 160 ms ease-in-out |
| El workspace Blood con pin 0.0.28 ya está en `main`, en doble vía Blood + Rust | PR #27 fusionado | Hecho; no demuestra paridad de una app ni una app terminada |
| La ISO alfa del PR #34 declara Uriel dentro y Custodio, los pilotos Empresa/Comunicación, el tema Áurea y el instalador de primera experiencia fuera; la ISO aún no se ha generado ni arrancado en VM y la firma sigue aparcada | PR #34 abierto; issue #17, ADR-002 | Declarado en el PR, no demostrado ni publicado; no basta decir solo «imagen aparcada» |
| El repo sigue sin publicar ni renombrar | Confirmado por Cris el 29-12-2026 | Hecho por ahora |

## Diseño / objetivo, no hecho demostrable todavía

| Afirmación | Qué falta para decirla como hecho | Dueño de la evidencia |
|---|---|---|
| Centro de Control funcionando en la demo | Captura/clip del sistema real o PR integrado que lo implemente | Diseño + sistema |
| Lux como parte usable del escritorio | Evidencia en imagen/VM, no solo en visión/maqueta | Diseño + sistema |
| Rollback de actualización en vivo | Ensayo grabado de actualización + vuelta atrás en VM o hardware | Sistema / calidad |
| Uriel viendo la pantalla y actuando en tiempo real con confirmación de Custodio | Evidencia A2/A5 integrada; hoy A1 es terminal y A2 está en curso según ESTADO | Sistema |
| Escritorio Día tal como se ve en la maqueta Áurea v1, con los tokens v1 aplicados y capturas reales desde la ISO alfa | Integración posterior del tema Áurea y de los tokens v1, generación y arranque de la ISO y captura de VM; la ISO del PR #34, tal como está declarada, no basta para obtener esas capturas | Diseño + sistema |
| Áurea completo a 60 fps en Celeron N4500 con Intel UHD | Medición en hardware real; hoy es presupuesto, no resultado demostrado | Diseño + hardware |
| Prueba en hardware modesto con medidas | Registro del issue #19 | Hardware / calidad |
| Comunicación y Diseño terminada, con paridad Blood/Rust demostrada | Ejecutar la comparación canónica de paridad con la misma especificación y los fixtures compartidos acordados con Gigi; por ahora es maqueta/prototipo en curso | Diseño + calidad |
| ISO alfa generada, arrancada en VM y publicada, e imagen firmada y verificada | Generar y arrancar la ISO del PR #34 y publicar cualquier prerelease alfa sin firmar mientras la firma siga aparcada; para la imagen firmada, que Isaac retome la firma y se cierre el issue #17 | Isaac + sistema |
| Repo público llamado `lucius` | Renombre ejecutado, PR #8 fusionado tras CI verde y confirmación de Isaac | Isaac |

## No verificado en esta revisión

- Estado actual de A2 más allá de lo que dice `docs/ESTADO.md` a 21-12-2026.
- Si las entregas #2, #5 y #6 ya tienen PR pequeños en curso (issues #14–#16 abiertos).
- Acceso completo del Muse del compañero (issue #10 abierto).
- Cualquier cifra de rendimiento posterior al 21-12-2026.

## Cómo usarla

1. Antes de actualizar `README.md` o `docs/ESTADO.md`, cada frase nueva se
   contrasta con esta tabla.
2. En la demo, cada escena cita su fila: hecho, diseño u objetivo.
3. Cuando una fila cambie de estado, se añade el enlace a la evidencia y la
   fecha; no se borra el historial.
