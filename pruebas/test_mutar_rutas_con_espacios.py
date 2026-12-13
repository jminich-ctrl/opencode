"""mutar.py con una ruta con espacios (`src/mi modulo.py`): era una sola ruta partida en dos, y
si era el único archivo, mutar.py informaba «no hay código que mutar» (revisión G2 de Codex,
preexistente). Sirve tanto la ruta que sale de git como la que llega por `ARCHIVOS`."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
TEST = ("import importlib.util, unittest\n"
        "spec = importlib.util.spec_from_file_location('mm', 'src/mi modulo.py')\n"
        "mm = importlib.util.module_from_spec(spec); spec.loader.exec_module(mm)\n\n\n"
        "class TestMM(unittest.TestCase):\n"
        "    def test_doble(self):\n        self.assertEqual(mm.doble(3), 6)\n")


class TestRutasConEspacios(unittest.TestCase):
    def armar(self, trackeado):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "src").mkdir()
        (d / "tests").mkdir()
        (d / "tests" / "__init__.py").write_text("")
        (d / "tests" / "test_mm.py").write_text(TEST)
        git = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, text=True)
        git("init", "-q")
        if trackeado:
            (d / "src" / "mi modulo.py").write_text("def doble(x):\n    return x\n")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
        (d / "src" / "mi modulo.py").write_text("def doble(x):\n    return x * 2\n")
        return d

    def mutar(self, d, archivos=""):
        env = {**os.environ, "BASE": "HEAD", "CODIGO": "src", "PYTHONDONTWRITEBYTECODE": "1",
               "SUITE": "python3 -m unittest tests.test_mm", "ARCHIVOS": archivos}
        env.pop("SUITE_REGRESION", None)
        return subprocess.run([sys.executable, str(SCRIPTS / "mutar.py")], cwd=d, env=env,
                              capture_output=True, text=True, timeout=300)

    def test_la_ruta_que_sale_de_git(self):
        r = self.mutar(self.armar(trackeado=True))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("mutante(s) probados", r.stdout)

    def test_la_ruta_que_llega_por_archivos_una_por_linea(self):
        """Archivo nuevo (sin trackear): sólo `ARCHIVOS` lo nombra, y llega con su salto de línea."""
        r = self.mutar(self.armar(trackeado=False), archivos="src/mi modulo.py\n")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("mutante(s) probados", r.stdout)


if __name__ == "__main__":
    unittest.main()
