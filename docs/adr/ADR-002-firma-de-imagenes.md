# ADR-002 · Firma y verificación de las imágenes

- **Estado:** Aceptado el 21-12-2026
- **Fecha:** 21-12-2026
- **Decide:** el responsable del producto (pregunta 5 de la Fase 0)

## Contexto

Cada PC con LUCIUS descarga sus actualizaciones de ghcr.io. Antes de instalarlas tiene que poder comprobar que las publicó LUCIUS y que nadie las cambió por el camino. Hay dos verificadores:

- **El propio sistema.** bootc descarga las imágenes con containers/image, la biblioteca de Podman, que aplica las reglas de `/etc/containers/policy.json`.
- **Cualquier persona**, con `cosign verify`.

Restricciones: una persona mantiene el proyecto, todo vive en GitHub y no hay servidores propios. La clave privada no puede pasar nunca por el chat ni por el repositorio.

## Opciones

| Opción | Qué sería |
|---|---|
| **(a) cosign con un par de claves** | La CI firma con una clave privada guardada como secreto de GitHub Actions. La clave pública va en el repositorio y dentro de la imagen. |
| **(b) cosign sin claves** | La CI firma con un certificado de un solo uso que Sigstore (Fulcio) emite para la identidad del workflow de GitHub; la firma queda en el registro público Rekor. |
| **(c) Sin firma** | Se confía en HTTPS y en la cuenta de GitHub. |

## Criterios

1. El sistema instalado puede verificar la firma por sí mismo. Es obligatorio.
2. Hay pocos secretos que custodiar.
3. Si algo se filtra o se pierde, el daño es limitado y se puede reparar.
4. Las herramientas están probadas con bootc.

## Comparación

| Criterio | (a) Par de claves | (b) Sin claves | (c) Sin firma |
|---|---|---|---|
| Lo verifica el sistema instalado | Sí, con una regla `sigstoreSigned` y la clave pública. | No con GitHub Actions: en `policy.json`, un certificado de Fulcio se identifica por su correo (`subjectEmail`), y los que se emiten para un workflow llevan una URL, no un correo. | No |
| Lo verifica cualquiera | Sí, con `cosign.pub`. | Sí, con la identidad del workflow. | No |
| Secretos que custodiar | La clave privada y su contraseña. | Ninguno. | Ninguno. |
| Si se filtra la clave | Hay que cambiarla (regla 8). | No hay clave que filtrar. | — |
| Experiencia con bootc | Universal Blue firma así Bazzite, Aurora y Bluefin. | Poca. | — |

La opción (b) sería la mejor si cumpliera el criterio 1, pero hoy no lo cumple. La (c) tampoco.

## Decisión

**Se elige la opción (a)**, con estas reglas:

1. **La clave.** Un par de claves de cosign. La privada y su contraseña viven solo en los secretos del repositorio `COSIGN_PRIVATE_KEY` y `COSIGN_PASSWORD`. La pública está en `cosign.pub` y, dentro de la imagen, en `/etc/pki/containers/lucius.pub`.
2. **Quién la genera.** El responsable del producto, en su PC, con los pasos de [la guía de la clave de firma](../guias/clave-de-firma.md). Guarda una copia de la clave y de la contraseña fuera de GitHub, por ejemplo en un gestor de contraseñas. Esto cambia la recomendación de la Fase 0, que proponía generarla en el contenedor de Claude Code: el proxy de esas sesiones no deja escribir secretos de GitHub, y la única alternativa sería pasar la clave por el chat. A cambio, hay copia de seguridad desde el primer día.
3. **Qué se firma.** El digest de cada imagen publicada, una sola vez. Todas sus etiquetas apuntan a ese digest.
4. **Formato.** La firma se guarda en la etiqueta `sha256-<digest>.sig` del registro, que es lo que lee containers/image cuando `registries.d` activa `use-sigstore-attachments`. La CI comprueba que esa etiqueta existe.
5. **Política dentro de la imagen.** `/etc/containers/policy.json` exige, para `ghcr.io/<cuenta>/lucius`, una firma `sigstoreSigned` con la clave de LUCIUS y la identidad `matchRepository`. `/etc/containers/registries.d/lucius.yaml` activa la lectura de las firmas.
6. **Comprobación en la CI.** Después de firmar, `cosign verify --key cosign.pub` y una copia de la imagen con `skopeo` que aplica la política de la propia imagen, como hará bootc.
7. **Solo `main` publica, y sin clave no se publica.** La CI solo publica y firma desde un push o una ejecución manual sobre `main`; las ramas y los pull requests construyen y prueban la imagen, pero nunca la publican. Si faltan los secretos o `cosign.pub`, tampoco se publica.
8. **Rotación.** Para cambiar de clave, se publica una imagen firmada con la clave antigua que ya trae la nueva; las siguientes se firman con la nueva.

## Consecuencias

**Lo que ganamos**

- El sistema instalado rechaza imágenes sin firma o firmadas con otra clave, cuando la política está activa (ver riesgos).
- Cualquiera puede verificar una imagen con un solo comando.

**Lo que cuesta**

- Custodiar una clave y su contraseña.
- Un paso manual, de unos diez minutos, para generar la clave y guardarla en GitHub.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Se filtra la clave privada. | Solo los workflows de este repositorio leen los secretos; los pull requests que vienen de forks no los reciben. Si ocurre, se cambia de clave según la regla 8. |
| Se pierde la clave, por ejemplo si se borra el repositorio. | La copia de seguridad del responsable. |
| Una versión nueva de cosign cambia el formato de las firmas. | La CI comprueba la etiqueta `.sig` y la verificación con skopeo, y la versión de cosign se fija. |
| Un sistema instalado desde la ISO o desde un disco de VM no aplica la política porque su origen está marcado como «sin verificar». | En el hito M4 de la Fase 1, el primer arranque pasa el sistema a la imagen verificada (`bootc switch --enforce-container-sigpolicy`), y el criterio CA4 lo comprueba. |
| La política solo protege los repositorios de LUCIUS (y los de Universal Blue): para cualquier otro registro, la regla por defecto de la base es `insecureAcceptAnything`, así que un `bootc switch` a una imagen ajena no se verifica. | Es lo esperado: Podman y Distrobox tienen que poder descargar imágenes de cualquier registro. Solo un administrador puede cambiar de imagen. En la Fase 6 se valorará que Guardián avise si el sistema sigue una imagen que no es de LUCIUS. |

## Cuándo revisar esta decisión

- Si containers/image permite verificar firmas sin claves por la identidad del workflow: la opción (b) eliminaría los secretos.
- Si la clave se filtra o se pierde.
- Si Sigstore o cosign retiran el formato `.sig`.

## Evidencias

Consultadas y ensayadas el 21-12-2026.

- **Base.** La imagen `kinoite-main:45` publica su firma en la etiqueta `.sig` de su digest (ver el [ADR-001](ADR-001-base-del-sistema.md#evidencias)).
- **Por qué la CI fija cosign v2.6.6.** cosign v3.1.7 (17-12-2026, la última) firma por defecto con `--new-bundle-format=true` y guarda la firma como un artefacto OCI 1.1 que hace referencia a la imagen (notas de la v3.0.0). La opción para volver al formato antiguo ya está marcada como obsoleta: «this will be the only supported format in future versions». En cambio, containers/image v5.42.1 (10-11-2026, la última versión de la biblioteca que usan Podman, skopeo y bootc) solo lee las firmas de la etiqueta `sha256-<digest>.sig`. cosign v2.6.6 escribe ahí por defecto. Comprobado en el código fuente de las dos.
- **Por qué no sirve la firma sin claves.** En containers/image v5.42.1, `signature/fulcio_cert.go` solo compara la identidad del certificado con sus direcciones de correo (`subjectEmail`), y un comentario `FIXME` deja pendiente aceptar otros tipos. Los certificados de GitHub Actions llevan una URL, así que el sistema instalado no podría verificarlos. Esto confirma, con el código, lo que la primera versión de este ADR daba por supuesto.
- **La clave sirve con cualquier cosign reciente.** Una clave creada con cosign v3.1.7 firma y se verifica con v2.6.6: las dos versiones usan el mismo formato (`ENCRYPTED SIGSTORE PRIVATE KEY`) y el mismo cifrado.
- **Ensayo completo con una clave desechable.** Registro local, cosign v2.6.6, skopeo y la política que genera `image/build/10-signature-policy.sh`, con el mismo `verify-signature.sh` que usa la CI. Sin registro de transparencia, porque este entorno no llega a Rekor; la CI sí lo usa.

  | Prueba | Resultado |
  |---|---|
  | `cosign verify` con la clave pública | Correcta |
  | La firma está en la etiqueta `sha256-<digest>.sig` | Sí |
  | La política de la propia imagen acepta la imagen firmada | Aceptada |
  | La misma política con otra clave | Rechazada: «cryptographic signature verification failed» |
  | La imagen firmada, por la etiqueta `latest` tras moverla con `skopeo copy --preserve-digests` | Aceptada |
  | Una imagen sin firma en el mismo repositorio | Rechazada: «A signature was required, but no signature exists» |
  | La firma de `lucius` copiada a `lucius-nvidia` | Rechazada: «Signature for identity … is not accepted» (regla `matchRepository`) |
  | Una imagen de otro repositorio, fuera de la política | Aceptada, por la regla por defecto (ver los riesgos) |

- **Pendiente.** Las pruebas de la CI (regla 6) se anotarán aquí cuando se publique la primera imagen firmada, y la verificación desde un sistema instalado, en el hito M4.
