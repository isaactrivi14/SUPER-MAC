# Estructura del repositorio

> Fase 0 · Génesis — entregable 6 (primera parte). Última revisión: 21-12-2026.

Un solo repositorio (monorepo) contiene todo LUCIUS: la imagen del sistema, el diseño, el shell, los servicios y la documentación. Así, un mismo commit puede cambiar un token de diseño y la imagen que lo usa, y la CI lo prueba todo junto.

## Árbol propuesto

La columna «Desde» indica la fase en la que aparece cada carpeta. Lo marcado con ✅ ya existe.

```text
lucius/                       ← hoy se llama SUPER-MAC (ver la pregunta 3 de la Fase 0)
├── README.md                 ✅ Qué es LUCIUS y por dónde empezar
├── CHANGELOG.md              ✅ Cambios por versión
├── .gitignore                ✅ Lo que Git no guarda: cachés, imágenes de disco y claves privadas
├── LICENSE                   Licencia del código (Fase 1, tras la pregunta 3)
├── LICENSES/                 Licencias de terceros: fuentes, NVIDIA, códecs (Fase 1)
├── Justfile                  Recetas: just build, just vm, just iso, just check (Fase 1)
├── cosign.pub                Clave pública con la que se verifican las imágenes (Fase 1)
├── .github/
│   ├── workflows/
│   │   ├── build.yml         Construye, comprueba, firma y publica las imágenes (Fase 1)
│   │   ├── iso.yml           Genera la ISO instalable bajo demanda (Fase 1)
│   │   └── checks.yml        Tokens, contraste, enlaces y lint en cada cambio (Fase 1)
│   └── renovate.json5        Propone las actualizaciones de digests y versiones (Fase 1)
├── docs/
│   ├── VISION.md             ✅ Visión y supuestos
│   ├── ARQUITECTURA.md       ✅ Capas y componentes
│   ├── ESTRUCTURA.md         ✅ Este documento
│   ├── ESTADO.md             ✅ Dónde estamos, para retomar en cualquier conversación
│   ├── adr/                  ✅ Decisiones de arquitectura (ADR)
│   ├── fases/                ✅ Plan detallado de cada fase
│   ├── guias/                Cómo probar en una VM, cómo instalar, cómo volver atrás (Fase 1)
│   └── mediciones/           Resultados de rendimiento con fecha y hardware (Fase 1)
├── prompts/                  ✅ Prompt maestro y prompts por fase
├── design/
│   └── aurea/
│       ├── tokens/           ✅ Fuente de verdad del diseño (DTCG)
│       ├── contrast.json     ✅ Pares de contraste que se comprueban
│       ├── CONTRASTE.md      ✅ Informe generado
│       ├── preview.html      ✅ Vista previa generada desde los tokens (y sus capturas en preview/)
│       └── assets/           Fuentes editables: logotipo, iconos, cursores, Cielos y sonidos (Fase 1)
├── image/                    Todo lo que entra en la imagen del sistema (Fase 1)
│   ├── Containerfile         Receta de la imagen; las variantes se eligen con argumentos
│   ├── build/                Scripts numerados que corren al construir (paquetes, marca, NVIDIA)
│   ├── system_files/         Archivos que se copian tal cual a / (/usr y /etc)
│   └── disk_config/          Configuración de bootc-image-builder para la ISO y los discos de VM
├── theme/                    Plantillas del tema que se rellenan con los tokens (Fase 1)
│   ├── plasma/               Esquemas de color, estilo de Plasma y paquete de aspecto
│   ├── decoration/           Decoración de ventanas Áurea
│   ├── plymouth/             Animación de arranque
│   ├── login/                Pantalla de inicio de sesión
│   └── cursors/              Cursores Pluma (SVG que se convierten a Xcursor)
├── shell/                    Shell propio: Cénit, Nimbo, Lux, Mosaicos (Fase 2)
├── eter/                     Efectos y animaciones sobre KWin, en C++ y QML (Fase 2)
├── services/                 Servicios en Rust (workspace de Cargo): urield… (Fase 3)
├── apps/                     Apps Áurea: Bienvenida, Ajustes… (Fase 2 en adelante)
├── studios/                  Definición de cada Estudio: apps, ajustes y Misiones (Fase 4)
├── puente/                   Compatibilidad con Windows (Fase 5)
├── tools/                    ✅ Herramientas de desarrollo: comprobador de tokens, generadores y sus tests
└── tests/
    ├── vm/                   Arranque automático en QEMU con capturas (Fase 1)
    └── visual/               Capturas de referencia para detectar cambios visuales (Fase 2)
```

## Reglas

- **Una sola fuente de verdad.** Los valores visuales viven en `design/aurea/tokens/`. Los archivos de tema se generan a partir de ellos al construir la imagen, así que no se editan a mano.
- **La imagen se construye desde la raíz.** El contexto de construcción es la raíz del repositorio (`podman build -f image/Containerfile .`), para que la imagen pueda usar los tokens y las herramientas.
- **Variantes con argumentos, no con copias.** `lucius` y `lucius-nvidia` salen del mismo Containerfile, con argumentos de construcción distintos.
- **Nada de secretos en el repositorio.** La clave privada de firma vive solo como secreto de GitHub Actions; en el repositorio solo está `cosign.pub`.
- **Ramas y versiones.** `main` siempre construye. El trabajo se hace en ramas y entra por pull request con la CI en verde. Cada imagen se etiqueta con la versión de Fedora, la fecha y el commit (por ejemplo, `45-20270115-abc1234`), y además `latest`. Los canales Estable, Beta y Nightly llegan en la Fase 6.
- **Idiomas.** Código, identificadores y comentarios en inglés. Documentación y textos de la interfaz en español, preparados para traducción.
