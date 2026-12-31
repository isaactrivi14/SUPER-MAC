import unittest
from empresa import Empresa
class TestResumen(unittest.TestCase):
    def test_tablero(self):
        e=Empresa.abrir(); e.producto("Cuaderno",150000,stock=3); e.producto("Mesa",900000,stock=20)
        e.cuenta("cobrar","Tienda","venta",100000,"2026-12-01")
        e.cuenta("pagar","Proveedor","insumos",40000,"2027-01-10")
        e.registrar_caja("ingreso","venta",50000,"2026-12-30")
        r=e.resumen("2026-12-30",umbral_stock=5)
        self.assertEqual(r["por_cobrar_centavos"],100000); self.assertEqual(r["por_pagar_centavos"],40000)
        self.assertEqual(r["vencidas"],1); self.assertEqual(r["balance_centavos"],50000)
        self.assertEqual([b["nombre"] for b in r["stock_bajo"]],["Cuaderno"])
if __name__=="__main__": unittest.main()
