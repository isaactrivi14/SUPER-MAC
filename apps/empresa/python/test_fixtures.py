import unittest
from empresa import Empresa, importar_productos_csv

class TestFixturesCompartidos(unittest.TestCase):
    def test_casos_comunes(self):
        e = Empresa.abrir()
        cliente = e.cliente("Tienda Sol"); e.proveedor("Soluciones SA")
        mesa = e.producto("Mesa", 150000, stock=3)
        e.producto("Parasol", 5000, stock=2)
        cot, total = e.cotizar(cliente, [(mesa, 2)])
        self.assertEqual(total, 300000)
        with self.assertRaises(ValueError):
            e.cotizar(cliente, [(mesa, 0)])
        self.assertEqual(e.mover_inventario(mesa, -2, "fixture"), 1)
        with self.assertRaises(ValueError):
            e.mover_inventario(mesa, -4, "fixture")
        e.registrar_caja("ingreso", "fixture", 500000, fecha="2026-12-05")
        e.registrar_caja("gasto", "fixture", 100000, fecha="2026-12-20")
        e.registrar_caja("ingreso", "fixture", 900000, fecha="2027-01-05")
        flujo = e.informe_flujo("2026-12-01", "2026-12-31")
        self.assertEqual((flujo["ingresos_centavos"], flujo["gastos_centavos"], flujo["neto_centavos"]), (500000, 100000, 400000))
        cuenta = e.cuenta("cobrar", "Tienda Sol", "fixture", 300000, "2026-12-01")
        self.assertEqual(e.abonar(cuenta, 100000), 200000)
        with self.assertRaises(ValueError):
            e.abonar(cuenta, 200001)
        abiertas = e.cartera(hoy="2026-12-30")
        self.assertTrue(any(c["id"] == cuenta and c["vencida"] and c["saldo_centavos"] == 200000 for c in abiertas))
        r = e.buscar("sol")
        self.assertEqual(sum(len(v) for v in r.values()), 3)
        with self.assertRaises(ValueError):
            importar_productos_csv(e, "nombre,precio_centavos,stock\nMesa,abc,3\n")
        ids = importar_productos_csv(e, "nombre,precio_centavos,stock\nCuaderno,150000,3\n")
        self.assertEqual(len(ids), 1)
if __name__ == "__main__":
    unittest.main()
