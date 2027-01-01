import unittest
from empresa import Empresa
class TestEmpresa(unittest.TestCase):
    def setUp(self):
        self.e = Empresa.abrir()
        self.cliente = self.e.cliente("Tienda Ejemplo")
        self.e.proveedor("Proveedor Ejemplo")
        self.prod = self.e.producto("Cuaderno", 150000, stock=10)
    def test_cotizacion_total_en_centavos(self):
        _, total = self.e.cotizar(self.cliente, [(self.prod, 3)])
        self.assertEqual(total, 450000)
    def test_inventario_no_negativo(self):
        self.assertEqual(self.e.mover_inventario(self.prod, -4, "venta"), 6)
        with self.assertRaises(ValueError): self.e.mover_inventario(self.prod, -7, "venta")
    def test_balance_y_exportacion_abierta(self):
        self.e.registrar_caja("ingreso", "venta", 450000)
        self.e.registrar_caja("gasto", "transporte", 50000)
        self.assertEqual(self.e.balance_centavos(), 400000)
        self.assertIn("Cuaderno", self.e.exportar_csv("productos"))
        with self.assertRaises(ValueError): self.e.exportar_csv("sqlite_master")
if __name__ == "__main__": unittest.main()
