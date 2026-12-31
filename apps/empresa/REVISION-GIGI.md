# Revisión cruzada de Gigi — Empresa y Finanzas

Para la puerta de calidad antes de pedir fusión. Nada a `main` sin CI verde
y confirmación de Isaac.

## Qué revisar
- [ ] Tabla de paridad `PARIDAD.md`: cada operación y su estado por vía.
- [ ] Blood 0.0.28 fijado, `BLOOD_CPU=generic`, 9 pruebas pasadas, lint 0 (2026-12-30).
- [ ] Python referencia: 13 pruebas OK, SQLite local, respaldo sin sobrescribir.
- [ ] Rust espejo: 6 pruebas escritas, sin verificar hasta CI. No dar por verde.
- [ ] Dinero en centavos enteros en las tres vías; sin DIAN ni facturación electrónica.
- [ ] Persistencia Blood: ida y vuelta CSV abierta; `bsqlite` pendiente por entorno.
- [ ] Límites honestos: núcleo probado con CLI de demostración, no app terminada.

## Evidencia
- `blood test` 9/9 y `blood lint` 0 avisos el 2026-12-30.
- `python3 -m unittest` 13 OK el 2026-12-30.
- Rust: verificación en CI de la ventana agrupada.
