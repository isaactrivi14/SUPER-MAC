import unittest
from empresa import Empresa, importar_productos_csv
class TestImportar(unittest.TestCase):
    def test_importa_y_rechaza_todo_si_falla_una_fila(self):
        e=Empresa.abrir()
        ids=importar_productos_csv(e,"nombre,precio_centavos,stock\nCuaderno,150000,10\nLápiz,1000,5\n")
        self.assertEqual(len(ids),2)
        with self.assertRaises(ValueError):
            importar_productos_csv(e,"nombre,precio_centavos,stock\nBorrador,500,1\nMalo,-1,1\n")
        self.assertNotIn("Borrador", e.exportar_csv("productos"))
if __name__=="__main__": unittest.main()
