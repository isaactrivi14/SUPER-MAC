# Fixtures compartidos de paridad

Casos comunes que Python, Blood y Rust deben cumplir con la misma entrada
y la misma salida esperada. Dinero en centavos enteros.

| Caso | Entrada | Salida esperada |
|---|---|---|
| Cotización | precio 150000, cantidad 2 | total 300000 |
| Cotización inválida | precio 150000, cantidad 0 | error |
| Inventario | stock 3, delta -2 | stock 1 |
| Inventario negativo | stock 3, delta -4 | error |
| Caja | ingreso 500000, gasto 100000 | balance 400000 |
| Cartera | total 300000, abonado 100000, vence 2026-12-01 | saldo 200000, vencida el 2026-12-30 |
| Abono excesivo | saldo 200000, abono 200001 | error |
| Flujo diciembre | ingreso 2026-12-05 500000, gasto 2026-12-20 100000, ingreso 2027-01-05 900000 | neto 400000 en diciembre |
| Conversión | stock 3, precio 150000, cantidad 2, no convertida | total 300000 |
| Conversión repetida | ya convertida | error |
| Búsqueda | Tienda Sol, Mesa, Parasol; texto «sol» | 2 resultados |
| CSV producto | `Mesa,150000,3` | nombre Mesa, precio 150000, stock 3 |
| CSV inválido | `Mesa,abc,3` | error |

Estado el 2026-12-30, tras verificación cruzada caso por caso:
Blood cubre los 13 casos exactos en pruebas ejecutadas (12 pasadas en total con las ideas de la junta, lint 0).
Python cubre los casos comunes en `test_fixtures.py` ejecutado (18 pruebas OK
en total), con dos diferencias de alcance honestas: su CSV exige cabecera
y su búsqueda agrupa por clientes, proveedores y productos (3 resultados
para «sol», no 2 de una lista única).
Rust tiene los casos escritos en sus 9 pruebas espejo, sin ejecutar hasta CI;
su búsqueda también agrupa por tabla y su CSV es por fila sin cabecera.

## Ideas de la junta, fixtures comunes (2026-12-30)
- Lista de cobro: vencida con abonos antes que vencida sin abonos antes que por vencer.
- Reposición: stock 2, ventas 3/día, cobertura 7 → sugerido 19. Plata dormida: 150000 × 4 con rotación 0 → 600000.
- Cierre: esperado 500000, contado 495000 → descuadre -5000. Explicación: movimiento del día de 5000 coincide con el descuadre → hipótesis omisión/duplicado con evidencia.
