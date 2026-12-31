import unittest
from empresa import Empresa
class TestListaCobro(unittest.TestCase):
    def test_prioriza_vencidas_que_abonan(self):
        e = Empresa.abrir()
        a = e.cuenta("cobrar", "Sin abonos", "fixture", 500000, "2026-12-01")
        b = e.cuenta("cobrar", "Abona", "fixture", 300000, "2026-12-01")
        e.abonar(b, 100000)
        c = e.cuenta("cobrar", "Por vencer", "fixture", 900000, "2027-01-15")
        lista = e.lista_cobro(hoy="2026-12-30")
        self.assertEqual([x["id"] for x in lista], [b, a, c])
if __name__ == "__main__":
    unittest.main()
