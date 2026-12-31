import os, tempfile, unittest
from empresa import Empresa, respaldar, restaurar
class TestRespaldo(unittest.TestCase):
    def test_respaldo_restauracion_y_no_sobrescribir(self):
        with tempfile.TemporaryDirectory() as d:
            base=os.path.join(d,"base.db"); copia=os.path.join(d,"copia.db"); restaurada=os.path.join(d,"restaurada.db")
            e=Empresa.abrir(base); e.cliente("Tienda"); e.registrar_caja("ingreso","venta",1000)
            respaldar(base,copia)
            with self.assertRaises(ValueError): respaldar(base,copia)
            restaurar(copia,restaurada)
            with self.assertRaises(ValueError): restaurar(copia,restaurada)
            self.assertEqual(Empresa.abrir(restaurada).balance_centavos(),1000)
if __name__=="__main__": unittest.main()
