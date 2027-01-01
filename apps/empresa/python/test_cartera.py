import unittest
from empresa import Empresa
class TestCartera(unittest.TestCase):
    def test_cobrar_pagar_abonos_y_vencidas(self):
        e=Empresa.abrir()
        c=e.cuenta("cobrar","Tienda","venta",100000,"2026-12-01")
        e.cuenta("pagar","Proveedor","insumos",50000,"2027-01-15")
        self.assertEqual(e.abonar(c,40000),60000)
        with self.assertRaises(ValueError): e.abonar(c,60001)
        cartera=e.cartera("2026-12-30")
        self.assertEqual([(x["tipo"],x["saldo_centavos"],x["vencida"]) for x in cartera],[("cobrar",60000,True),("pagar",50000,False)])
        self.assertEqual(e.abonar(c,60000),0)
        self.assertEqual(len(e.cartera("2026-12-30")),1)
if __name__=="__main__": unittest.main()
