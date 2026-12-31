import unittest
from empresa import Empresa
class TestVenta(unittest.TestCase):
    def test_convertir_una_sola_vez(self):
        e=Empresa.abrir(); c=e.cliente("Tienda"); p=e.producto("Cuaderno",150000,stock=10)
        q,_=e.cotizar(c,[(p,3)])
        cuenta=e.convertir_cotizacion(q,"2026-12-30","2027-01-29")
        self.assertIn("7", e.exportar_csv("productos"))
        cartera=e.cartera("2026-12-30")
        self.assertEqual([(x["id"],x["saldo_centavos"]) for x in cartera],[(cuenta,450000)])
        with self.assertRaises(ValueError): e.convertir_cotizacion(q)
    def test_sin_stock_no_cambia_nada(self):
        e=Empresa.abrir(); c=e.cliente("Tienda"); p=e.producto("Cuaderno",150000,stock=1)
        q,_=e.cotizar(c,[(p,3)])
        with self.assertRaises(ValueError): e.convertir_cotizacion(q)
        self.assertEqual(e.cartera("2026-12-30"),[])
if __name__=="__main__": unittest.main()
