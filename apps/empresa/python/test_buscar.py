import unittest
from empresa import Empresa
class TestBuscar(unittest.TestCase):
    def test_busca_en_tres_tablas(self):
        e=Empresa.abrir(); e.cliente("Tienda Sol"); e.proveedor("Soluciones SA"); e.producto("Parasol",5000,stock=2); e.producto("Mesa",9000,stock=1)
        r=e.buscar("sol")
        self.assertEqual([x[1] for x in r["clientes"]],["Tienda Sol"])
        self.assertEqual([x[1] for x in r["proveedores"]],["Soluciones SA"])
        self.assertEqual([x[1] for x in r["productos"]],["Parasol"])
if __name__=="__main__": unittest.main()
