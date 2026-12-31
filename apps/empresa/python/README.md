# Empresa y Finanzas (piloto LUCIUS)

Primera rebanada local y probada: clientes, proveedores, productos,
cotizaciones convertibles en venta (sale inventario y nace cuenta por
cobrar, una sola vez), cartera por cobrar y pagar con abonos y vencidas,
inventario, ingresos y gastos con fecha, informe de flujo, importación
CSV de productos validada todo-o-nada,
respaldo/restauración y exportación abierta CSV. Solo biblioteca estándar
de Python y SQLite local; coste cero. Dinero en centavos enteros.

## Uso

```bash
python3 cli.py --db empresa.db cliente "Tienda Ejemplo"
python3 cli.py --db empresa.db producto "Cuaderno" 150000 --stock 10
python3 cli.py --db empresa.db cotizar 1 1:3
python3 cli.py --db empresa.db mover 1 -3 venta
python3 cli.py --db empresa.db caja ingreso venta 450000 --fecha 2026-12-30
python3 cli.py --db empresa.db convertir 1 --vencimiento 2027-01-29
python3 cli.py --db empresa.db cartera
python3 cli.py --db empresa.db flujo 2026-12-01 2026-12-31
python3 cli.py --db empresa.db exportar productos
python3 cli.py --db empresa.db respaldar copia.db
python3 -m unittest -v
```

## Límites

No es facturación electrónica ni hace declaraciones DIAN; eso no se promete
ni se simula. Sin nube ni cuentas. El respaldo y la restauración no
sobrescriben archivos existentes.
