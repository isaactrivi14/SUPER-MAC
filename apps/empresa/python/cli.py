"""CLI pequeña de Empresa y Finanzas. Uso: python3 cli.py --db datos.db <comando> ..."""
import argparse, sys
from empresa import Empresa, respaldar, restaurar

def main(argv=None):
    p = argparse.ArgumentParser(prog="empresa")
    p.add_argument("--db", default="empresa.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    for nombre in ("cliente", "proveedor"):
        s = sub.add_parser(nombre); s.add_argument("nombre"); s.add_argument("--contacto", default="")
    s = sub.add_parser("producto"); s.add_argument("nombre"); s.add_argument("precio_centavos", type=int); s.add_argument("--stock", type=int, default=0)
    s = sub.add_parser("cotizar"); s.add_argument("cliente_id", type=int); s.add_argument("lineas", help="producto:cantidad,producto:cantidad")
    s = sub.add_parser("mover"); s.add_argument("producto_id", type=int); s.add_argument("delta", type=int); s.add_argument("motivo")
    s = sub.add_parser("caja"); s.add_argument("tipo", choices=["ingreso", "gasto"]); s.add_argument("concepto"); s.add_argument("monto_centavos", type=int); s.add_argument("--fecha", default=None)
    s = sub.add_parser("flujo"); s.add_argument("desde"); s.add_argument("hasta")
    sub.add_parser("balance")
    s = sub.add_parser("exportar"); s.add_argument("tabla")
    s = sub.add_parser("convertir"); s.add_argument("cotizacion_id", type=int); s.add_argument("--fecha", default=None); s.add_argument("--vencimiento", default=None)
    s = sub.add_parser("cuenta"); s.add_argument("tipo", choices=["cobrar","pagar"]); s.add_argument("contraparte"); s.add_argument("concepto"); s.add_argument("monto_centavos", type=int); s.add_argument("vencimiento")
    s = sub.add_parser("abonar"); s.add_argument("cuenta_id", type=int); s.add_argument("monto_centavos", type=int)
    s = sub.add_parser("cartera"); s.add_argument("--hoy", default=None)
    s = sub.add_parser("resumen"); s.add_argument("--hoy", default=None); s.add_argument("--umbral", type=int, default=5)
    s = sub.add_parser("buscar"); s.add_argument("texto")
    s = sub.add_parser("cobro"); s.add_argument("--hoy", default=None)
    s = sub.add_parser("cierre"); s.add_argument("fecha"); s.add_argument("contado_centavos", type=int)
    s = sub.add_parser("respaldar"); s.add_argument("destino")
    s = sub.add_parser("restaurar"); s.add_argument("respaldo"); s.add_argument("destino")
    a = p.parse_args(argv); e = Empresa.abrir(a.db)
    try:
        if a.cmd == "cliente": print(e.cliente(a.nombre, a.contacto))
        elif a.cmd == "proveedor": print(e.proveedor(a.nombre, a.contacto))
        elif a.cmd == "producto": print(e.producto(a.nombre, a.precio_centavos, a.stock))
        elif a.cmd == "cotizar":
            lineas = [(int(x.split(":")[0]), int(x.split(":")[1])) for x in a.lineas.split(",")]
            cid, total = e.cotizar(a.cliente_id, lineas); print(f"{cid} {total}")
        elif a.cmd == "mover": print(e.mover_inventario(a.producto_id, a.delta, a.motivo))
        elif a.cmd == "caja": print(e.registrar_caja(a.tipo, a.concepto, a.monto_centavos, a.fecha))
        elif a.cmd == "flujo":
            r = e.informe_flujo(a.desde, a.hasta); print(f"{r['desde']} {r['hasta']} ingresos={r['ingresos_centavos']} gastos={r['gastos_centavos']} neto={r['neto_centavos']}")
        elif a.cmd == "balance": print(e.balance_centavos())
        elif a.cmd == "exportar": sys.stdout.write(e.exportar_csv(a.tabla))
        elif a.cmd == "convertir": print(e.convertir_cotizacion(a.cotizacion_id, a.fecha, a.vencimiento))
        elif a.cmd == "cuenta": print(e.cuenta(a.tipo, a.contraparte, a.concepto, a.monto_centavos, a.vencimiento))
        elif a.cmd == "abonar": print(e.abonar(a.cuenta_id, a.monto_centavos))
        elif a.cmd == "cartera":
            for c in e.cartera(a.hoy): print(f"{c['id']} {c['tipo']} {c['contraparte']} saldo={c['saldo_centavos']} vence={c['vencimiento']}{' VENCIDA' if c['vencida'] else ''}")
        elif a.cmd == "resumen":
            r=e.resumen(a.hoy,a.umbral); print(f"hoy={r['hoy']} por_cobrar={r['por_cobrar_centavos']} por_pagar={r['por_pagar_centavos']} vencidas={r['vencidas']} balance={r['balance_centavos']} stock_bajo={len(r['stock_bajo'])}")
            for b in r["stock_bajo"]: print(f"  stock_bajo {b['id']} {b['nombre']} {b['stock']}")
        elif a.cmd == "buscar":
            for tabla, filas in e.buscar(a.texto).items():
                for id_, nombre in filas: print(f"{tabla} {id_} {nombre}")
        elif a.cmd == "cobro":
            for c in e.lista_cobro(a.hoy): print(f"{c['id']} {c['contraparte']} saldo={c['saldo_centavos']} vence={c['vencimiento']}{' VENCIDA' if c['vencida'] else ''}")
        elif a.cmd == "cierre":
            r = e.cierre_caja(a.fecha, a.contado_centavos)
            print(f"fecha={r['fecha']} esperado={r['esperado_centavos']} contado={r['contado_centavos']} descuadre={r['descuadre_centavos']}")
            for x in r["explicaciones"]: print(f"  posible {x['hipotesis']}: {x['tipo']} {x['concepto']} {x['monto_centavos']}")
        elif a.cmd == "respaldar": print(respaldar(a.db, a.destino))
        elif a.cmd == "restaurar": print(restaurar(a.respaldo, a.destino))
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": raise SystemExit(main())
