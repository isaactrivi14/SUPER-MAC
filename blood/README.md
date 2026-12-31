# Blood en LUCIUS

Workspace inicial de [Blood](https://github.com/anomalyco/blood) para LUCIUS.
LUCIUS se desarrolla en doble vía, Blood y Rust, con la misma especificación y
las mismas pruebas de comportamiento en ambas implementaciones.

## Reglas

- **Versión fijada:** Blood `0.0.28`, declarada en `workspace.blood`
  (`toolchain: "0.0.28"`) y afirmada por `ci.sh`, que falla si la versión
  instalada difiere. Nunca `latest`. El job «Blood» propio de CI está
  pendiente de permiso de workflows: todavía no existe en `checks.yml`.
  Mientras tanto la puerta se ejecuta en CI dentro del job de herramientas,
  vía `tools/test_blood_gate.py`, que descarga el tarball fijado de la
  release, verifica su SHA-256 fijado en el test y corre `blood/ci.sh`
  fail-closed; en local también se puede correr directamente con
  `blood/ci.sh`. Cuando el job propio entre, ese test se retira para que la
  puerta corra una sola vez.
- **CPU genérica:** todo binario Blood de LUCIUS se construye con
  `BLOOD_CPU=generic`. El defecto de Blood es x86-64-v3 (AVX2) y el hardware
  modesto de referencia de LUCIUS no tiene AVX2.
- **Puerta por release:** cada versión nueva entra en rama propia, leyendo
  `UPGRADE.md` y `api-diff.txt`, con `blood check`, `blood test`,
  `blood lint` y medición en genérico en verde antes de fusionar.
- **Ruta de confianza:** Custodio y la firma se quedan en Rust. La
  criptografía y el TLS nativos de Blood están sin auditar y no se usan;
  si una aplicación necesita TLS, `crypto.awslc`/`tls.awslc` (AWS-LC) o la
  ruta Rust.
- **Problemas de Blood:** todo problema real que un agente encuentre se
  reporta a los [issues de anomalyco/blood](https://github.com/anomalyco/blood/issues)
  con ejemplo mínimo reproducido y búsqueda previa de duplicados; los de
  seguridad, por el canal privado del repositorio, nunca en un issue público.

## Paquetes

- `smoke/`: paquete mínimo que demuestra que el workspace compila, pasa
  pruebas y lint con la versión fijada. Los pilotos (Empresa y Finanzas,
  Comunicación y Diseño) entran como paquetes propios en sus ramas.

## Comprobaciones locales

```sh
blood/ci.sh
```

O paso a paso:

```sh
cd blood
BLOOD_CPU=generic blood check
BLOOD_CPU=generic blood test
BLOOD_CPU=generic blood lint
```
