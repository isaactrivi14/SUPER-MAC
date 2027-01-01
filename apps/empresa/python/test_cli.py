import io, os, tempfile, unittest
from contextlib import redirect_stdout, redirect_stderr
import cli
class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out): code = cli.main(["--db", self.db, *args])
        return code, out.getvalue().strip()
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db"); os.close(fd)
    def tearDown(self): os.unlink(self.db)
    def test_flujo_completo(self):
        self.assertEqual(self.run_cli("cliente", "Tienda"), (0, "1"))
        self.assertEqual(self.run_cli("producto", "Cuaderno", "150000", "--stock", "10"), (0, "1"))
        self.assertEqual(self.run_cli("cotizar", "1", "1:3"), (0, "1 450000"))
        self.assertEqual(self.run_cli("mover", "1", "-3", "venta"), (0, "7"))
        self.run_cli("caja", "ingreso", "venta", "450000")
        self.run_cli("caja", "gasto", "transporte", "50000")
        self.assertEqual(self.run_cli("balance"), (0, "400000"))
        code, csv = self.run_cli("exportar", "productos")
        self.assertEqual(code, 0); self.assertIn("Cuaderno", csv)
    def test_error_stock(self):
        self.run_cli("producto", "Lápiz", "1000", "--stock", "1")
        with redirect_stderr(io.StringIO()):
            code, _ = self.run_cli("mover", "1", "-2", "venta")
        self.assertEqual(code, 2)
if __name__ == "__main__": unittest.main()

class TestCliIdeas(unittest.TestCase):
    def test_cobro_y_cierre(self):
        import io, contextlib, tempfile, os
        from cli import main
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "e.db")
            def run(*args):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    main(["--db", db, *args])
                return out.getvalue()
            run("cuenta", "cobrar", "Tienda Sol", "fixture", "300000", "2026-12-01")
            self.assertIn("Tienda Sol", run("cobro", "--hoy", "2026-12-30"))
            run("caja", "ingreso", "ventas", "500000", "--fecha", "2026-12-30")
            run("caja", "gasto", "transporte", "5000", "--fecha", "2026-12-30")
            salida = run("cierre", "2026-12-30", "490000")
            self.assertIn("descuadre=-5000", salida)
            self.assertIn("transporte", salida)
