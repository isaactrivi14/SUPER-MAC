# Registro de cambios

Aquí se anotan los cambios importantes de LUCIUS, con un formato inspirado en [Keep a Changelog](https://keepachangelog.com/). Hasta que haya imágenes publicadas (Fase 1), los cambios se agrupan por fase; después, cada versión tendrá su número.

## [Sin publicar]

### Fase 0 · Génesis — 21-12-2026

#### Añadido

- Prompt maestro y prompts por fase (`prompts/`).
- Visión en diez líneas y supuestos (`docs/VISION.md`).
- Arquitectura por capas, con diagramas Mermaid (`docs/ARQUITECTURA.md`).
- ADR-001 «Base del sistema», en estado propuesto: Fedora Atomic con KDE Plasma y bootc, a partir de `ghcr.io/ublue-os/kinoite-main:45` (`docs/adr/`).
- Tokens de diseño Áurea v0 en formato DTCG: núcleo, temas Día y Noche y perfil Esencial (`design/aurea/tokens/`).
- Comprobador de tokens y de contraste WCAG 2.2, con sus tests y su informe (`tools/check_contrast.py`, `tools/test_check_contrast.py`, `design/aurea/CONTRASTE.md`).
- Vista previa de Áurea generada desde los tokens, con capturas de Día y Noche (`tools/preview_tokens.py`, `design/aurea/preview.html`, `design/aurea/preview/`).
- Estructura del repositorio (`docs/ESTRUCTURA.md`) y plan de la Fase 1 · Alba con criterios de aceptación (`docs/fases/FASE-1-ALBA.md`).
- Estado del proyecto (`docs/ESTADO.md`), este registro de cambios y `.gitignore`.

#### Cambiado

- `README.md`: enlaces a los documentos de la Fase 0.
