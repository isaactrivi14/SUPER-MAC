# Estructura del repositorio

> Fase 0 · Génesis — entregable 6 (primera parte). Última revisión: 22-12-2026.

Un solo repositorio (monorepo) contiene todo LUCIUS: la imagen del sistema, el diseño, el shell, los servicios y la documentación. Así, un mismo commit puede cambiar un token de diseño y la imagen que lo usa, y la CI lo prueba todo junto.

## Árbol propuesto

La columna «Desde» indica la fase en la que aparece cada carpeta. Lo marcado con ✅ ya existe.

```text
lucius/                       ← hoy se llama SUPER-MAC (ver la pregunta 3 de la Fase 0)
├── README.md                 ✅ Qué es LUCIUS y por dónde empezar
├── AGENTS.md                 ✅ Reglas comunes de los agentes de IA: carriles, esfuerzo, ramas, comunicación y auditorías
├── CLAUDE.md                 ✅ El carril de Claude Code: sistema, Uriel e integración
├── GEMINI.md                 ✅ Los carriles de Antigravity (Gemini): diseño y experiencia, y laboratorio de IA
├── PROMPT_PRUEBAS_RENDIMIENTO.md ✅ El encargo de las pruebas de rendimiento
├── CHANGELOG.md              ✅ Cambios por versión
├── .claude/skills/           ✅ Órdenes propias de Claude Code: «/pruebas» repite las pruebas de rendimiento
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
│   │   ├── checks.yml        ✅ Tokens, contraste, enlaces, scripts, workflows y licencias en cada cambio
│   │   └── pruebas.yml       ✅ Ensayos de las pruebas de rendimiento, solo cuando el commit los pide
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
│   ├── diseno/               ✅ Carril de diseño: plan, progreso y cómo es el tema del escritorio (TEMA.md)
│   ├── enlace/               ✅ Plan para enviar archivos entre LUCIUS, iPhone, Mac y Android
│   ├── nube/                 ✅ Plan para usar LUCIUS en un PC en la nube
│   ├── capturas/             ✅ LUCIUS de verdad, en la máquina virtual de la CI (las enseña el README)
│   ├── rendimiento/          ✅ Plan de optimización frente a Windows: qué se cambiaría, en qué orden y qué medida lo decide
│   └── mediciones/           Resultados de rendimiento con fecha y hardware (Fase 1)
├── prompts/                  ✅ Prompt maestro, prompts por fase, especificación del asistente y arranque de Gemini
├── design/
│   ├── marca/                ✅ El Eclipse: símbolo, nombre e icono en 3D
│   ├── uriel/                ✅ La experiencia de Uriel en un prototipo que se abre en el navegador, con su guía
│   ├── escritorio/           ✅ El escritorio de la Fase 2 en otro prototipo, con su especificación
│   └── aurea/
│       ├── tokens/           ✅ Fuente de verdad del diseño (DTCG)
│       ├── contrast.json     ✅ Pares de contraste que se comprueban
│       ├── CONTRASTE.md      ✅ Informe generado
│       ├── preview.html      ✅ Vista previa generada desde los tokens (y sus capturas en preview/)
│       ├── kit/              ✅ Botones, campos, menús y ventanas en HTML, desde los tokens
│       ├── maquetas/         ✅ Cinco pantallas en Día y en Noche, con el kit
│       └── v1/               ✅ Áurea v1 «Luz y cristal»: las primeras maquetas y los renders de iconos y Cielos
├── image/                    ✅ Todo lo que entra en la imagen del sistema
│   ├── Containerfile         ✅ Receta de la imagen; las variantes se eligen con argumentos (lucius-nvidia en M4)
│   ├── build/                ✅ Scripts numerados que corren al construir: política de firmas, información de la imagen, nombre del sistema, idioma, ajustes de hardware, Uriel, el tema, los archivos del sistema, el primer arranque, la barra de Uriel, el cristal de las aplicaciones y la pantalla de arranque
│   ├── system_files/         ✅ Archivos que se copian tal cual a /: los valores de fábrica del escritorio y de la terminal, el cielo y el tema del inicio de sesión y del bloqueo, las opciones del núcleo y los discos que no se enseñan
│   └── disk_config/          Configuración de bootc-image-builder para la ISO y los discos de VM (Fase 1)
├── theme/                    ✅ El tema del escritorio, generado desde los tokens con tools/
│   ├── plasma/               ✅ Colores, estilo de Plasma, tema global, controles de las aplicaciones, terminal y fondo
│   ├── aurorae/              ✅ Decoración de ventanas, con las tres luces
│   ├── icons/                ✅ Los iconos 3D en todos los tamaños; los de línea se escriben al construir la imagen
│   ├── apps/                 ✅ Ajustes de aplicaciones de KDE: la barra de herramientas de Dolphin
│   ├── plasmoids/            ✅ Los tres applets de los paneles: el nombre de la aplicación, el reloj y la línea de la papelera
│   ├── setup/                ✅ El asistente del primer arranque: la página «Día o Noche» y el cielo de detrás
│   └── previews/             ✅ Las miniaturas del tema, sacadas de capturas reales
├── shell/                    Shell propio: Cénit, Nimbo, Lux, Mosaicos (Fase 2)
│   ├── cristal/              ✅ El cristal de los menús y las barras de las aplicaciones: un estilo de Qt, en C++
│   └── uriel/                ✅ La barra de Uriel, en C++ y QML
├── eter/                     Efectos y animaciones sobre KWin, en C++ y QML (Fase 2)
├── services/                 ✅ Servicios en Rust (workspace de Cargo): uriel-core, uriel-screen (lee la pantalla), el servicio urield y la orden uriel
├── apps/                     Apps Áurea: Bienvenida, Ajustes… (Fase 2 en adelante)
├── studios/                  Definición de cada Estudio: apps, ajustes y Misiones (Fase 4)
├── puente/                   Compatibilidad con Windows (Fase 5)
├── ia/                       ✅ Laboratorio de IA en Kaggle: evaluación y afinado de los modelos locales de Uriel (ADR-006)
├── pruebas/                  ✅ Pruebas de rendimiento de LUCIUS contra Windows en el mismo portátil, desde un USB
├── tools/                    ✅ Herramientas de desarrollo: tokens, enlaces, vista previa, escenas 3D, logotipo, kit, tema, decoración, iconos, cursores, sonidos y pantalla de arranque, con sus tests
└── tests/
    ├── image/                ✅ Tests de los scripts de construcción de la imagen
    ├── vm/                   ✅ Arranque automático en QEMU sobre un disco recién instalado, con informe, las comprobaciones de Uriel, el primer arranque con una cuenta nueva y un recorrido con capturas desde que se enciende hasta que se apaga
    └── visual/               Capturas de referencia para detectar cambios visuales (Fase 2)
```

## Reglas

- **Una sola fuente de verdad.** Los valores visuales viven en `design/aurea/tokens/`. Los archivos de `theme/` se generan a partir de ellos, así que no se editan a mano: se cambia el token o el generador, y un test avisa si lo subido se queda atrás.
- **La imagen se construye desde la raíz.** El contexto de construcción es la raíz del repositorio (`podman build -f image/Containerfile .`), para que la imagen pueda usar los tokens y las herramientas.
- **Variantes con argumentos, no con copias.** `lucius` y `lucius-nvidia` salen del mismo Containerfile, con argumentos de construcción distintos.
- **Nada de secretos en el repositorio.** La clave privada de firma vive solo como secreto de GitHub Actions; en el repositorio solo está `cosign.pub`.
- **Ramas y versiones.** `main` siempre construye. El trabajo se hace en ramas y entra por pull request con la CI en verde; qué rama es de cada agente está en [AGENTS.md](../AGENTS.md#ramas). En `main`, cada imagen se etiqueta con la versión de Fedora, la fecha y el commit (por ejemplo, `45-20270115-abc1234`); cuando su firma se verifica, `45` y `latest` pasan a apuntar a ella. Las imágenes de otras ramas llevan la etiqueta `br-<rama>`. Los canales Estable, Beta y Nightly llegan en la Fase 6.
- **Idiomas.** Código, identificadores y comentarios en inglés. Documentación y textos de la interfaz en español, preparados para traducción.
