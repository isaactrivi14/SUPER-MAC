# Estructura del repositorio

> Fase 0 · Génesis — entregable 6 (primera parte). Última revisión: 21-12-2026.

Un solo repositorio (monorepo) contiene todo LUCIUS: la imagen del sistema, el diseño, el shell, los servicios y la documentación. Así, un mismo commit puede cambiar un token de diseño y la imagen que lo usa, y la CI lo prueba todo junto.

## Árbol propuesto

La columna «Desde» indica la fase en la que aparece cada carpeta. Lo marcado con ✅ ya existe.

```text
lucius/                       ← hoy se llama SUPER-MAC (ver la pregunta 3 de la Fase 0)
├── README.md                 ✅ Qué es LUCIUS y por dónde empezar
├── AGENTS.md                 ✅ Reglas comunes de los agentes de IA: carriles, esfuerzo, ramas, comunicación y auditorías
├── CLAUDE.md                 ✅ El carril de Claude Code: sistema, Uriel e integración
├── GEMINI.md                 ✅ Los carriles de Antigravity (Gemini): diseño y experiencia, y laboratorio de IA
├── CHANGELOG.md              ✅ Cambios por versión
├── .gitignore                ✅ Lo que Git no guarda: cachés, imágenes de disco y claves privadas
├── .containerignore          ✅ Lo que no hace falta para construir la imagen
├── LICENSE                   ✅ Licencia del código: GPL-3.0-or-later
├── LICENSES/                 ✅ Textos de las licencias (GPL-3.0-or-later y CC BY-SA 4.0); las de terceros llegan con cada recurso
├── REUSE.toml                ✅ Licencia y autoría de cada archivo, en el formato REUSE
├── Justfile                  Recetas: just build, just vm, just iso, just check (Fase 1)
├── cosign.pub                Clave pública con la que se verifican las imágenes (Fase 1, cuando crees la clave)
├── .github/
│   ├── workflows/
│   │   ├── build.yml         ✅ Construye, comprueba, arranca en una VM, firma y publica las imágenes
│   │   ├── iso.yml           Genera la ISO instalable bajo demanda (Fase 1, hito M4)
│   │   └── checks.yml        ✅ Tokens, contraste, enlaces, scripts, workflows y licencias en cada cambio
│   ├── scripts/              ✅ Scripts de la CI: preparar el ejecutor, metadatos y verificación de la firma
│   └── renovate.json5        ✅ Propone las actualizaciones de digests y versiones
├── docs/
│   ├── VISION.md             ✅ Visión y supuestos
│   ├── ARQUITECTURA.md       ✅ Capas y componentes
│   ├── INSPIRACION-MACOS.md  ✅ Lo mejor de macOS y cómo llega a LUCIUS
│   ├── ESTRUCTURA.md         ✅ Este documento
│   ├── ESTADO.md             ✅ Dónde estamos, para retomar en cualquier conversación
│   ├── adr/                  ✅ Decisiones de arquitectura (ADR)
│   ├── fases/                ✅ Plan detallado de cada fase
│   ├── guias/                ✅ Guías paso a paso: hoy, la clave de firma y probar Uriel con un modelo local; después, probar en una VM, instalar y volver atrás
│   ├── asistente/            ✅ Plan y progreso del asistente Uriel (PLAN.md y PROGRESO.md)
│   ├── diseno/               Carril de diseño (Antigravity): plan y progreso; lo crea su primer plan
│   └── mediciones/           Resultados de rendimiento con fecha y hardware (Fase 1)
├── prompts/                  ✅ Prompt maestro, prompts por fase, especificación del asistente y arranque de Gemini
├── design/
│   └── aurea/
│       ├── tokens/           ✅ Fuente de verdad del diseño (DTCG)
│       ├── contrast.json     ✅ Pares de contraste que se comprueban
│       ├── CONTRASTE.md      ✅ Informe generado
│       ├── preview.html      ✅ Vista previa generada desde los tokens (y sus capturas en preview/)
│       ├── v1/               ✅ Propuesta Áurea v1 «Luz y cristal»: maquetas, iconos y Cielos en 3D
│       └── assets/           Fuentes editables: logotipo, iconos, cursores, Cielos y sonidos (Fase 1)
├── image/                    ✅ Todo lo que entra en la imagen del sistema
│   ├── Containerfile         ✅ Receta de la imagen; las variantes se eligen con argumentos (lucius-nvidia en M4)
│   ├── build/                ✅ Scripts numerados que corren al construir: política de firmas, información de la imagen, ajustes de hardware y Uriel
│   ├── system_files/         Archivos que se copian tal cual a / (/usr y /etc) (Fase 1)
│   └── disk_config/          Configuración de bootc-image-builder para la ISO y los discos de VM (Fase 1)
├── theme/                    Plantillas del tema que se rellenan con los tokens (Fase 1)
│   ├── plasma/               Esquemas de color, estilo de Plasma y paquete de aspecto
│   ├── decoration/           Decoración de ventanas Áurea
│   ├── plymouth/             Animación de arranque
│   ├── login/                Pantalla de inicio de sesión
│   └── cursors/              Cursores Pluma (SVG que se convierten a Xcursor)
├── shell/                    Shell propio: Cénit, Nimbo, Lux, Mosaicos (Fase 2)
├── eter/                     Efectos y animaciones sobre KWin, en C++ y QML (Fase 2)
├── services/                 ✅ Servicios en Rust (workspace de Cargo): uriel-core, el servicio urield y la orden uriel (fase A1 del asistente)
├── apps/                     Apps Áurea: Bienvenida, Ajustes… (Fase 2 en adelante)
├── studios/                  Definición de cada Estudio: apps, ajustes y Misiones (Fase 4)
├── puente/                   Compatibilidad con Windows (Fase 5)
├── ia/                       Laboratorio de IA en Kaggle (Antigravity): evaluación y afinado de los modelos locales de Uriel (ADR-006)
├── tools/                    ✅ Herramientas de desarrollo: tokens, enlaces, vista previa, escenas 3D (aurea3d.py) y sus tests
└── tests/
    ├── image/                ✅ Tests de los scripts de construcción de la imagen
    ├── vm/                   ✅ Arranque automático en QEMU, con informe, captura y las comprobaciones de Uriel
    └── visual/               Capturas de referencia para detectar cambios visuales (Fase 2)
```

## Reglas

- **Una sola fuente de verdad.** Los valores visuales viven en `design/aurea/tokens/`. Los archivos de tema se generan a partir de ellos al construir la imagen, así que no se editan a mano.
- **La imagen se construye desde la raíz.** El contexto de construcción es la raíz del repositorio (`podman build -f image/Containerfile .`), para que la imagen pueda usar los tokens y las herramientas.
- **Variantes con argumentos, no con copias.** `lucius` y `lucius-nvidia` salen del mismo Containerfile, con argumentos de construcción distintos.
- **Nada de secretos en el repositorio.** La clave privada de firma vive solo como secreto de GitHub Actions; en el repositorio solo está `cosign.pub`.
- **Ramas y versiones.** `main` siempre construye. El trabajo se hace en ramas y entra por pull request con la CI en verde; qué rama es de cada agente está en [AGENTS.md](../AGENTS.md#ramas). En `main`, cada imagen se etiqueta con la versión de Fedora, la fecha y el commit (por ejemplo, `45-20270115-abc1234`); cuando su firma se verifica, `45` y `latest` pasan a apuntar a ella. Las imágenes de otras ramas llevan la etiqueta `br-<rama>`. Los canales Estable, Beta y Nightly llegan en la Fase 6.
- **Idiomas.** Código, identificadores y comentarios en inglés. Documentación y textos de la interfaz en español, preparados para traducción.
