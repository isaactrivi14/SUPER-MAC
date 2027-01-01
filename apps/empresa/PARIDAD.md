# Paridad Empresa y Finanzas — Python / Blood / Rust

Actualizado: 2027-01-01. Misma especificación, dinero en centavos enteros,
sin facturación electrónica ni DIAN.

| Operación | Python (referencia) | Blood 0.0.28 | Rust |
|---|---|---|---|
| Clientes, proveedores, productos | real, SQLite | tipos y núcleo | núcleo en memoria |
| Cotización desde precios | real | real | real |
| Inventario sin stock negativo | real | real | real |
| Caja ingresos/gastos y balance | real | real | real |
| Flujo por periodo | real | real | real |
| Cartera cobrar/pagar, abonos, vencidas | real | real | real |
| Cartera abierta ordenada | real | real | real |
| Importación CSV validada | real, cabecera obligatoria, todo-o-nada | cabecera obligatoria | cabecera obligatoria |
| Exportación CSV | real | producto | producto |
| Cotización a venta una sola vez, atómica con duplicadas | real | regla probada | real |
| Búsqueda por nombre | real | real | real |
| Resumen tablero / stock bajo | real | real | real |
| CLI | real | resumen cableado | sin CLI |
| Persistencia | SQLite local, respaldo | serialización CSV en memoria con cabecera; `bsqlite` pendiente, sin archivo ni reinicio | sin persistencia |
| Pruebas | 18 OK el 2026-12-30 | 12 pasadas, lint 0 | 9 escritas, sin verificar |

Estados: «real» = código con prueba ejecutada en esa vía el 2026-12-30,
salvo Rust, cuyo código está escrito pero no ejecutado por falta de toolchain
local; su verificación queda para CI en la ventana agrupada.

| Lista de cobro priorizada | Sí, probada | Sí, probada | Espejo escrito |
| Reposición por rotación y plata dormida | Sí, probada | Sí, probada | Espejo escrito |
| Cierre de caja con descuadre y explicación | Sí, probado | Sí, probado | Espejo escrito |

Evidencia 2026-12-30: Python 18 pruebas OK; Blood 0.0.28, 12 pasadas y lint 0; Rust espejo con 9 pruebas escritas sin ejecutar hasta CI.
