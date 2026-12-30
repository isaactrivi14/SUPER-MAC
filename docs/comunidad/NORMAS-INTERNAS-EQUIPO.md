# Normas internas del equipo · LUCIUS

> Borrador interno de Ruiz/Titi. El repositorio sigue sin publicar ni
> renombrar, así que esto no es un anuncio público ni un CONTRIBUTING externo
> todavía. Cuando Isaac confirme publicar, este texto se adapta.

## Carriles de esta noche

| Carril | Quién | Se encarga de |
|---|---|---|
| Sistema e integración | Isaac con Cris | Imagen, CI, Uriel, integración y verificación técnica |
| Diseño y experiencia | El compañero de Isaac con Tina | Áurea, experiencia y pulido visual |
| Calidad, pruebas y hardware | David con su Muse | Pruebas, medidas y hardware modesto |
| Documentación, comunidad y demo | Ruiz con Titi | Tabla de veracidad, normas internas y guion de demo |

## Reglas que no se negocian

1. Sin CI en verde no se fusiona.
2. Nada va a `main` sin confirmación de Isaac.
3. Cada afirmación pública o de demo lleva evidencia enlazable o se marca
   como diseño/objetivo.
4. Nada de recursos ni marcas de Apple/Microsoft; todo lo distribuido es
   original y libre según ADR-003.
5. Uriel a coste cero: modelos locales o gratuitos, ningún proveedor de pago
   en el producto (ADR-004).
6. Sin secretos ni datos personales en el repositorio.
7. Si una escritura exige aprobación, se aparca y se agrupa para revisión
   posterior; no se despierta a nadie por una tarjeta.

## Ramas y archivos

- Documentación/comunidad/demo: rama `ruiz/docs-demo`, solo archivos nuevos
  en `docs/demo/` y `docs/comunidad/`.
- `README.md`, `docs/ESTADO.md` y `CHANGELOG.md` los integra el carril de
  sistema; los demás carriles entregan propuestas de texto.
- Commits pequeños, de un solo tema, mensaje en inglés e imperativo.
- Documentación e interfaz en español; código y commits en inglés.

## Cómo se entrega trabajo entre carriles

Cada entrega dice: qué es, dónde está, qué se espera de quien la recibe y
cómo se comprueba. Quien la recibe contesta con la evidencia o con el
bloqueo concreto. Los avisos de empiezo/terminado/bloqueado van donde el
equipo los lea primero, sin menciones que despierten a personas sin necesidad.

## Para cuando se publique (borrador, no ejecutar)

- Adaptar este texto a `CONTRIBUTING.md` con licencia, código de conducta y
  plantillas de issue/PR.
- Revisar el primer commit y cualquier dato personal antes de hacer público
  el repositorio.
- Renombrar a `lucius` solo con confirmación de Isaac y fusionando el PR #8
  después del renombre, con CI en verde.
