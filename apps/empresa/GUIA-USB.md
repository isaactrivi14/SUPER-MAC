# Empresa y Finanzas en la imagen USB de LUCIUS — guía en lenguaje llano

Estado al 2026-12-30. Esta guía dice qué hay, cómo se comprueba y qué
todavía no se promete. Si algo no está medido, lo dice sin disfraz.

## Qué es

Empresa y Finanzas es el piloto de negocio de LUCIUS: clientes,
proveedores, productos, cotizaciones, inventario, caja, cartera por
cobrar y por pagar, importación y exportación CSV, búsqueda, resumen,
lista de cobro priorizada, reposición por rotación, plata dormida y
cierre de caja con explicación del descuadre. El dinero se guarda en
centavos enteros, nunca en decimales con error.

## Qué contiene el paquete `apps/empresa/`

- `python/` — la referencia: modelo, CLI y pruebas. Es la vía que
  define el comportamiento esperado.
- `blood/` — la misma especificación en Blood 0.0.28 (versión fijada),
  con CLI de resumen cableada y `PERSISTENCIA-BSQLITE.md` con el
  borrador de persistencia.
- `rust/` — espejo en Rust de la misma especificación.
- `PARIDAD.md` — tabla operación por operación: qué hace cada vía y
  con qué evidencia.
- `FIXTURES.md` — casos comunes de entrada y salida esperada para las
  tres vías.
- `REVISION-GIGI.md` — lista de revisión de calidad pendiente antes de
  pedir fusión.

## Cómo se verifica

Evidencia ejecutada el 2026-12-30:

- Python: **18 pruebas OK** (`python3 -m unittest` en `python/`).
- Blood 0.0.28: **12 pruebas pasadas, 0 fallidas**, `blood lint` en 0
  avisos, con `BLOOD_CPU=generic`. El resumen de producción imprime las
  tres ideas de la junta: `cobro=1 sugerido=19 dormido=600000
  descuadre=-5000 explica=1`.
- Rust: espejo escrito con pruebas, **sin verificar** hasta que CI lo
  ejecute. Nadie afirma `cargo test` en verde antes de esa corrida.

## Persistencia, declarada sin disfraz

- Python guarda en SQLite local, con respaldo y restauración con
  verificación de integridad.
- Blood tiene ida y vuelta CSV probada. La persistencia `bsqlite`
  está **pendiente por entorno**: el paquete no se pudo descargar en
  el entorno de desarrollo (fallo de certificado y tiempo de clon),
  no es un fallo demostrado de Blood. El borrador de ida y vuelta está
  en `blood/PERSISTENCIA-BSQLITE.md`, marcado como inferencia de
  sintaxis sin ejecutar hasta que el paquete entre o CI lo compile.
- Rust todavía no tiene persistencia ni CLI.

## Qué no se promete

- **Sin facturación electrónica ni declaraciones DIAN.** No se promete
  ni se simula.
- **Sin arranque en hardware real sin medición.** Que la imagen USB
  arranque y corra en la HP de referencia (Celeron N4500, 8 GB, Intel
  UHD integrada) se afirma solo con medición enlazada: fecha, commit o
  digest, tiempo de arranque en frío y video sin cortes. Hasta
  entonces es objetivo, no hecho.
- Sin paridad demostrada de Rust hasta CI, y sin fusión a `main` sin
  CI verde, revisión de calidad y confirmación de Isaac.
- Las ideas de cobro, reposición y cierre son experimentos ejecutables
  con métrica propuesta; todavía no tienen usuario real que las valide.

## Cómo contarlo en la demo

«Empresa y Finanzas ya corre en tres vías con la misma especificación:
Python como referencia con 17 pruebas, Blood 0.0.28 con 12 y lint en
cero, y Rust espejo esperando CI. Guarda datos en local, no promete
DIAN, y su persistencia Blood está declarada como pendiente, no
simulada.»
