import pathlib
import unittest

from empresa import Empresa, importar_productos_csv

FIXTURE = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "casos.txt"


def cargar_fixture():
    datos = {}
    for linea in FIXTURE.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#"):
            clave, valor = linea.split("=", 1)
            datos[clave] = valor
    return datos


class TestFixturesCompartidos(unittest.TestCase):
    def test_casos_comunes_desde_fixture_compartido(self):
        f = cargar_fixture()
        precio = int(f["precio_centavos"])
        e = Empresa.abrir()
        cliente = e.cliente("Tienda Sol")
        e.proveedor("Soluciones SA")
        mesa = e.producto("Mesa", precio, stock=int(f["stock"]))
        e.producto("Parasol", 5000, stock=2)
        _, total = e.cotizar(cliente, [(mesa, int(f["cantidad"]))])
        self.assertEqual(total, int(f["total_centavos"]))
        with self.assertRaises(ValueError):
            e.cotizar(cliente, [(mesa, 0)])
        self.assertEqual(e.mover_inventario(mesa, int(f["delta"]), "fixture"), int(f["stock_final"]))
        with self.assertRaises(ValueError):
            e.mover_inventario(mesa, -4, "fixture")
        e.registrar_caja("ingreso", "fixture", int(f["ingreso_centavos"]), fecha="2026-12-05")
        e.registrar_caja("gasto", "fixture", int(f["gasto_centavos"]), fecha="2026-12-20")
        e.registrar_caja("ingreso", "fixture", 900000, fecha="2027-01-05")
        flujo = e.informe_flujo("2026-12-01", "2026-12-31")
        self.assertEqual(flujo["neto_centavos"], int(f["flujo_neto_centavos"]))
        cuenta = e.cuenta("cobrar", "Tienda Sol", "fixture", int(f["cuenta_total_centavos"]), "2026-12-01")
        self.assertEqual(e.abonar(cuenta, int(f["abonado_centavos"])), int(f["saldo_centavos"]))
        with self.assertRaises(ValueError):
            e.abonar(cuenta, int(f["saldo_centavos"]) + 1)
        abiertas = e.cartera(hoy="2026-12-30")
        self.assertTrue(any(c["id"] == cuenta and c["vencida"] and c["saldo_centavos"] == int(f["saldo_centavos"]) for c in abiertas))
        r = e.buscar(f["busqueda_texto"])
        self.assertEqual(sum(len(v) for v in r.values()), int(f["busqueda_esperados"]))
        with self.assertRaises(ValueError):
            importar_productos_csv(e, f["csv_cabecera"] + "\nMesa,abc,3\n")
        with self.assertRaises(ValueError):
            importar_productos_csv(e, f["csv_fila"] + "\n")
        ids = importar_productos_csv(e, f["csv_cabecera"] + "\nCuaderno,150000,3\n")
        self.assertEqual(len(ids), 1)

    def test_conversion_atomica_lineas_duplicadas(self):
        f = cargar_fixture()
        e = Empresa.abrir()
        cliente = e.cliente("Tienda Sol")
        mesa = e.producto("Mesa", int(f["precio_centavos"]), stock=int(f["atomico_stock"]))
        linea = int(f["atomico_linea"])
        cot, _ = e.cotizar(cliente, [(mesa, linea), (mesa, linea)])
        with self.assertRaises(ValueError):
            e.convertir_cotizacion(cot, fecha="2026-12-30")
        stock = e.db.execute("SELECT stock FROM productos WHERE id=?", (mesa,)).fetchone()[0]
        self.assertEqual(stock, int(f["atomico_stock"]))
        self.assertEqual(e.cartera(hoy="2026-12-30"), [])
        convertida = e.db.execute("SELECT convertida FROM cotizaciones WHERE id=?", (cot,)).fetchone()[0]
        self.assertEqual(convertida, 0)


if __name__ == "__main__":
    unittest.main()
