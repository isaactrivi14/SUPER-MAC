# Cómo crear la clave de firma de LUCIUS

> Se hace una sola vez, en tu PC con Windows, y lleva unos diez minutos. Por qué se hace así: [ADR-002](../adr/ADR-002-firma-de-imagenes.md).

La CI firma cada imagen de LUCIUS con una clave privada, y cada PC comprueba esa firma con la clave pública antes de instalar una actualización. En esta guía creas las dos claves, guardas la privada en GitHub y te quedas una copia de seguridad.

**Regla de oro:** la clave privada (`cosign.key`) y su contraseña no se pegan nunca en el chat, ni en un issue, ni en un commit, ni en un correo. La clave pública (`cosign.pub`) sí se puede compartir.

## 1. Descarga cosign

cosign es la herramienta de firma del proyecto Sigstore.

1. Abre <https://github.com/sigstore/cosign/releases/latest> en el navegador.
2. En la sección **Assets**, descarga `cosign-windows-amd64.exe`.
3. Crea la carpeta `C:\lucius-clave`, mueve allí el archivo y cámbiale el nombre a `cosign.exe`.

Windows puede avisarte de que el archivo viene de internet. Es normal: es la herramienta oficial de Sigstore.

Sirve la última versión (la 3.1.7 el 21-12-2026). La CI firma con cosign 2.6.6, y una clave creada con cosign 3 funciona igual con ella: se comprobó el 21-12-2026 ([ADR-002 · Evidencias](../adr/ADR-002-firma-de-imagenes.md#evidencias)).

## 2. Crea el par de claves

1. Abre la carpeta `C:\lucius-clave` en el Explorador, escribe `powershell` en la barra de direcciones y pulsa Intro. Se abre PowerShell en esa carpeta.
2. Escribe este comando y pulsa Intro:

   ```powershell
   .\cosign.exe generate-key-pair
   ```

3. Te pedirá una contraseña dos veces. Elige una larga, por ejemplo cinco palabras al azar, y guárdala en tu gestor de contraseñas. Mientras escribes no se ve nada en pantalla, y es normal.
4. Si todo va bien, verás `Private key written to cosign.key` y `Public key written to cosign.pub`, y los dos archivos aparecerán en la carpeta.

## 3. Guarda la clave privada en GitHub

1. En GitHub, abre el repositorio y ve a **Settings → Secrets and variables → Actions**.
2. Pulsa **New repository secret** y crea el primero:
   - **Name:** `COSIGN_PRIVATE_KEY`
   - **Secret:** el contenido completo de `cosign.key`. Para copiarlo, escribe `notepad cosign.key` en PowerShell, pulsa Ctrl+A y Ctrl+C, y pégalo en GitHub. Debe empezar por `-----BEGIN ENCRYPTED SIGSTORE PRIVATE KEY-----` y terminar por `-----END ENCRYPTED SIGSTORE PRIVATE KEY-----`.
3. Pulsa **Add secret** y crea el segundo:
   - **Name:** `COSIGN_PASSWORD`
   - **Secret:** la contraseña del paso 2.
4. En la lista deberías ver los dos nombres. GitHub no vuelve a mostrar los valores, ni a ti ni a nadie.

## 4. Guarda la copia de seguridad

Guarda `cosign.key` y la contraseña juntos y fuera de GitHub: en tu gestor de contraseñas (como archivo adjunto o nota segura) o en una memoria USB que guardes aparte. Después borra `cosign.key` de la carpeta y vacía la papelera.

Si algún día se perdiera el repositorio, esta copia permite seguir firmando sin que los PCs con LUCIUS dejen de recibir actualizaciones.

## 5. Comparte la clave pública

Abre `cosign.pub` con `notepad cosign.pub` y copia su contenido. Empieza por `-----BEGIN PUBLIC KEY-----`. Pégalo en el chat con Claude, que lo añadirá al repositorio como `cosign.pub`. Como es pública, compartirla no tiene ningún riesgo.

## Qué pasa después

Con los dos secretos y `cosign.pub` en el repositorio, la siguiente construcción publica la imagen y la firma. En GitHub, en **Actions → Imagen**, abre la ejecución más reciente y después el trabajo «Construir y probar lucius». Estos pasos, que hasta ahora aparecían como omitidos, deberían salir en verde:

1. «Instalar cosign»
2. «Publicar en ghcr.io»
3. «Firmar la imagen»
4. «Verificar la firma como lo hará el sistema instalado»
5. «Mover las etiquetas a la imagen verificada»

Al final del resumen de la ejecución aparece el comando para comprobar la firma tú mismo con `cosign verify`.

## Si algo sale mal

| Problema | Solución |
|---|---|
| PowerShell dice que `cosign.exe` no se reconoce. | No estás en la carpeta de la clave, o falta el `.\` delante. Vuelve al paso 2.1. |
| La CI falla en «Firmar la imagen» con un error de contraseña o de descifrado. | El secreto no se copió entero o la contraseña no coincide. Repite el paso 3. |
| Has olvidado la contraseña o has perdido la clave. | Mientras ningún PC dependa todavía de ella, basta con repetir la guía entera. Después habrá que [cambiar de clave](../adr/ADR-002-firma-de-imagenes.md#decisión) con una imagen puente. |
