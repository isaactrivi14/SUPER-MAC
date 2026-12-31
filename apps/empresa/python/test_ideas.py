import unittest
from empresa import Empresa
class TestIdeas(unittest.TestCase):
    def test_reposicion_y_dormida(self):
        e = Empresa.abrir()
        e.producto("Arroz", 150000, 2)
        e.producto("Adorno", 200000, 4)
        self.assertEqual(e.reposicion({"Arroz": 3}, 7),
                         [{"producto": "Arroz", "stock": 2, "sugerido": 19}])
        self.assertEqual(e.plata_dormida({"Arroz": 3}),
                         [{"producto": "Adorno", "stock": 4, "valor_centavos": 800000}])
    def test_cierre_caja(self):
        e = Empresa.abrir()
        e.registrar_caja("ingreso", "ventas", 500000, "2026-12-30")
        cierre = e.cierre_caja("2026-12-30", 495000)
        self.assertEqual(cierre["descuadre_centavos"], -5000)
        e.registrar_caja("gasto", "transporte", 5000, "2026-12-30")
        cierre = e.cierre_caja("2026-12-30", 490000)
        self.assertEqual(cierre["descuadre_centavos"], -5000)
        self.assertEqual(len(cierre["explicaciones"]), 1)
        self.assertEqual(cierre["explicaciones"][0]["concepto"], "transporte")
if __name__ == "__main__":
    unittest.main()
