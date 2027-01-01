import unittest
from empresa import Empresa
class TestFlujo(unittest.TestCase):
    def test_flujo_por_periodo(self):
        e=Empresa.abrir()
        e.registrar_caja("ingreso","venta",100000,"2026-12-01")
        e.registrar_caja("gasto","transporte",30000,"2026-12-15")
        e.registrar_caja("ingreso","otra",999999,"2027-01-05")
        r=e.informe_flujo("2026-12-01","2026-12-31")
        self.assertEqual(r,{"desde":"2026-12-01","hasta":"2026-12-31","ingresos_centavos":100000,"gastos_centavos":30000,"neto_centavos":70000})
        with self.assertRaises(ValueError): e.informe_flujo("2026-12-31","2026-12-01")
        with self.assertRaises(ValueError): e.registrar_caja("ingreso","x",1,"30-12-2026")
if __name__=="__main__": unittest.main()
