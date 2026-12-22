# Cómo probar Uriel con un modelo local

> Fases A1 y A2 del asistente ([plan](../asistente/PLAN.md)). Coste cero: el modelo corre en tu PC y Uriel no usa nada de pago ([ADR-004](../adr/ADR-004-uriel-coste-cero.md)).

Uriel responde preguntas en la terminal con un modelo de tu PC, y mira la pantalla cuando la pregunta habla de ella. Todavía no la maneja: eso llega en la fase A4. Esta guía sirve para elegir el modelo más rápido de tu PC y comprobar que todo va bien.

**Antes de empezar:** necesitas LUCIUS arrancado, en una máquina virtual o en tu PC. Hasta que la imagen se publique (falta [la clave de firma](clave-de-firma.md)), solo la arranca la CI.

## 1. Instala Ollama en Windows

1. Descarga Ollama para Windows desde su web oficial e instálalo.
2. Abre PowerShell y descarga un modelo. Para empezar, uno pequeño y rápido:

   ```powershell
   ollama pull qwen3.5:4b
   ```

3. Comprueba que responde: `ollama run qwen3.5:4b "hola"`.

Si `ollama pull` no encuentra el nombre, busca el modelo en la biblioteca de Ollama y usa el nombre exacto que aparezca allí. Después añádelo a la lista blanca de Uriel (paso 4).

### Qué modelo elegir

| Tu PC | Modelos para probar |
|---|---|
| Sin tarjeta gráfica, 8–16 GB de RAM | `qwen3.5:2b`, `gemma4:e2b` y, para lo más rápido, `qwen3.5:0.8b` |
| Tarjeta gráfica con 8 GB | `qwen3.5:4b`, `gemma4:e4b` |
| Tarjeta gráfica con 16 GB o más | `gemma4:26b` (unos 4000 millones de parámetros activos por token, y unos 16 GB a 4 bits), `qwen3.5:9b` |

Son orientativos; las cifras, aproximadas. El paso 5 mide cuál va mejor en tu PC. Por qué estos modelos: [sección 7.6 del plan](../asistente/PLAN.md#76-el-modelo-más-eficiente).

## 2. Haz que LUCIUS llegue a Ollama

Ollama escucha en `127.0.0.1:11434`, es decir, solo en tu PC. Lo que cambia es cómo llega LUCIUS hasta ahí.

**LUCIUS en una VM de QEMU con red de usuario** (la de las pruebas de la CI). Desde la VM, tu PC es `10.0.2.2`, y QEMU lleva esas conexiones al `127.0.0.1` de tu PC. No hay que cambiar nada en Ollama.

**LUCIUS en otra VM o en otro PC de tu red.** Ollama tiene que escuchar en la red:

1. Cierra Ollama desde el icono de la barra de tareas.
2. En PowerShell: `setx OLLAMA_HOST 0.0.0.0:11434`
3. Abre otra vez Ollama desde el menú Inicio.
4. Abre el puerto en el cortafuegos, en una PowerShell de administrador:

   ```powershell
   New-NetFirewallRule -DisplayName "Ollama (LUCIUS)" -Direction Inbound -Protocol TCP -LocalPort 11434 -Action Allow -Profile Private
   ```

5. Apunta la dirección IP de tu PC en la red: `ipconfig` (por ejemplo, `192.168.1.20`).

Ojo: así, cualquiera de tu red puede usar tu Ollama, porque no pide contraseña. Hazlo solo en una red de confianza, de tipo «Privada».

## 3. Comprueba la conexión desde LUCIUS

En una terminal de LUCIUS (Konsole):

```bash
curl http://10.0.2.2:11434/v1/models
```

Con otro PC, cambia `10.0.2.2` por su IP. Tiene que salir una lista con tus modelos.

## 4. Configura Uriel

Crea el archivo `~/.config/uriel/uriel.toml` con solo lo que cambias. Lo demás sale de `/usr/share/uriel/uriel.toml`.

```toml
[local]
base_url = "http://10.0.2.2:11434/v1"
```

Con otro PC, pon su IP. Si tu modelo no está en la lista blanca, añádelo. La lista entera se sustituye, así que escríbela completa:

```toml
[models]
allow = ["qwen3.5:4b", "mi-modelo:7b"]
```

Uriel lee el archivo antes de cada pregunta: no hace falta reiniciar nada.

La guardia de coste rechaza, sin conectarse, cualquier dirección que no sea de tu PC o de tu red local, cualquier `https://` y los modelos «cloud» de Ollama, que se ejecutan fuera de tu PC.

## 5. Mide qué modelo va más rápido

```bash
uriel bench
```

Uriel carga cada modelo de la lista blanca que tengas instalado, le hace la misma pregunta tres veces y muestra lo que tarda en cargar, el tiempo hasta el primer token y los tokens por segundo. Marca con ✓ los que cumplen el objetivo de tiempo real: el primer token en 300 ms o menos y 20 tokens por segundo o más. Después recomienda uno y te dice qué poner en el archivo:

```toml
[local]
model = "qwen3.5:4b"
```

`uriel bench` no cambia nada por su cuenta. Con `--model` mide solo los que digas, y con `--rounds 5`, cinco preguntas por modelo.

## 6. Pregunta

```bash
uriel ask "hola"
```

La respuesta sale según llega. Al final, Uriel escribe una línea con las medidas, por ejemplo `— local · qwen3.5:4b · primer token 180 ms · 41,5 tokens/s · coste 0`. Ctrl+C para la respuesta. `uriel ask -q` no muestra esa línea, y `uriel ask --json` da la respuesta y las medidas en JSON.

`uriel status` muestra el servidor, el modelo que usa y las preguntas en curso. No comprueba si el servidor está en marcha: para eso, `uriel ask "hola"` o el paso 3.

### Pregunta por lo que tienes en la pantalla

```bash
uriel ask "¿qué hay en mi pantalla?"
```

Uriel lee las ventanas abiertas y lo que hay en la que estás usando, y se lo pasa al modelo con tu pregunta. En la línea de medidas pone `pantalla leída en 45 ms`: si no lo pone, no la ha mirado.

| Qué quieres | Cómo |
|---|---|
| Que la mire solo cuando hace falta (así viene) | Nada: basta con hablar de ella, como en «resume esto» o «¿qué pone este correo?» |
| Que la mire en una pregunta concreta | `uriel ask --screen "¿lo termino hoy?"` |
| Que no la mire en una pregunta concreta | `uriel ask --no-screen "…"` |
| Que no la mire nunca por su cuenta | `screen = "never"` en `[assistant]` |
| Que la mire siempre | `screen = "always"` en `[assistant]` |

- Lo que lee va solo al modelo de tu PC o de tu red, y no se guarda en ningún sitio. Los campos de contraseña no se leen.
- El modelo tarda más, porque tiene más que leer: una ventana corriente son entre 100 y 600 tokens. En un PC sin tarjeta gráfica puede ser cuestión de segundos.
- Los modelos muy pequeños se equivocan más al contar lo que ven. Cuál lo hace mejor lo medirá el laboratorio de IA.

## Para que responda antes

- **El modelo, siempre cargado.** Ollama descarga el modelo a los 5 minutos sin uso, y la siguiente pregunta espera a que vuelva a cargarse. Para evitarlo, en Windows: `setx OLLAMA_KEEP_ALIVE 30m` y reinicia Ollama. A cambio, el modelo ocupa memoria todo ese tiempo.
- **Calentamiento.** Uriel arranca con tu sesión y precarga el modelo con una pregunta de un solo token. Si no quieres que lo haga, pon `warmup = false` en `[local]`.
- **Respuestas rápidas.** Uriel pide al modelo que no use su modo de pensar (`fast = true`). Si el servidor no lo admite, Uriel sigue sin pedirlo.

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| «no hay ningún servidor de modelos en…» | Ollama no está abierto o la dirección no es la correcta: repite el paso 3. |
| «no hay instalado ningún modelo de la lista blanca» | Descarga uno con `ollama pull` o añade el tuyo a `[models] allow`. |
| «el servidor no encuentra el modelo…» | El modelo de `model =` no está instalado en Ollama. |
| «la guardia de coste no lo permite…» | La dirección no es local, empieza por `https://` o el modelo es «cloud». |
| «error en la configuración…» | El archivo tiene una errata. El mensaje dice qué clave y en qué archivo. |

El registro del servicio está en `journalctl --user -u urield`. Las medidas de cada respuesta, sin el texto de las preguntas ni de las respuestas, quedan en `~/.local/state/uriel/metrics.jsonl` y no salen de tu PC.

Para apagar Uriel: `systemctl --user mask --now urield.service`. Para volver a encenderlo: `systemctl --user unmask urield.service` y vuelve a iniciar sesión.
