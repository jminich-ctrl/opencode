"""El .gitignore no puede esconder lo que una tarea entrega.

Medido el 2026-12-22 en clasificados-v2 (T01): el arquitecto agregó `datos/` al .gitignore para
la carpeta de datos y escondió también `src/datos/avisos.py`. Un archivo ignorado no sale en el
diff y no se commitea, pero sigue en el disco y los tests lo importan: el validador tomó el
.gitignore como toda la implementación y acusó al test de «pasar con el código de antes», y del
lado del ejecutor el gate daba verde a una tarea que se integraba sin su módulo.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"


class TestElGateNoDejaPasarUnEntregableEscondido(tm.CasoBase):
    def preparar(self, patron):
        self.p.declarar("src/cosa.py, .gitignore")
        self.p.implementar()
        with (self.p.dir / ".gitignore").open("a") as f:
            f.write(f"{patron}\n")

    def test_un_patron_que_esconde_lo_entregado_da_rojo_y_dice_cual(self):
        self.preparar("cosa*")
        r = self.p.gate("T01")
        self.assertRojo(r, "el entregable no se commitearía", motivo="el .gitignore esconde archivos que T01 entrega")
        self.assertRegex(r.stdout, r"src/cosa\.py \(lo esconde (\S+/)?\.gitignore:\d+:cosa\*\)")

    def test_un_directorio_declarado_e_ignorado_entero_da_rojo(self):
        self.p.declarar("src/, .gitignore")
        self.p.implementar()
        with (self.p.dir / ".gitignore").open("a") as f:
            f.write("src/\n")
        r = self.p.gate("T01")
        self.assertRojo(r, "el directorio entregado no se commitearía", motivo="el .gitignore esconde archivos que T01 entrega")
        self.assertIn("→ src/ (lo esconde", r.stdout)

    def test_un_patron_que_no_lo_toca_sigue_verde(self):
        """El par: ignorar la carpeta de datos es legítimo."""
        self.preparar("/datos/")
        r = self.p.gate("T01")
        self.assertNotIn("el .gitignore esconde", r.stdout)
        self.assertVerde(r, "un .gitignore que no esconde lo entregado no es motivo de rojo")


class TestEntregablesEscondidos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-escondidos-")
        self.dir = pathlib.Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.dir, check=True)
        (self.dir / ".gitignore").write_text("*.log\ndatos/\n")
        (self.dir / "src" / "datos").mkdir(parents=True)
        (self.dir / "src" / "seguido.log").write_text("x")
        subprocess.run(["git", "add", "-f", "src/seguido.log"], cwd=self.dir, check=True)

    def tearDown(self):
        self.tmp.cleanup()

    def escondidos(self, *rutas):
        r = subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; entregables_escondidos'],
                           cwd=self.dir, input="\n".join(rutas) + "\n", capture_output=True, text=True, timeout=30)
        self.assertEqual(0, r.returncode, r.stderr)
        return r.stdout.splitlines()

    def test_nombra_el_escondido_con_el_patron_que_lo_esconde(self):
        self.assertEqual(["src/datos/avisos.py (lo esconde .gitignore:2:datos/)"],
                         self.escondidos("src/datos/avisos.py", "src/otro.py", "src/"))

    def test_un_directorio_declarado_cuenta_si_lo_nuevo_adentro_queda_ignorado(self):
        """`backend/migraciones/` declarado y `datos/` ignorado: si la tarea entrega el directorio
        `src/datos/`, se pierde entero. El de arriba, `src/`, no está ignorado por tener uno adentro."""
        self.assertEqual(["src/datos/ (lo esconde .gitignore:2:datos/)"],
                         self.escondidos("src/datos/", "src/"))

    def test_un_directorio_con_archivos_seguidos_tambien_cuenta(self):
        """Git no marca como ignorado un directorio que ya tiene archivos seguidos, aunque todo lo
        nuevo que caiga adentro quede ignorado: ahí es donde la tarea entregaría a ciegas."""
        (self.dir / "lib").mkdir()
        (self.dir / "lib" / "a.py").write_text("x = 1\n")
        subprocess.run(["git", "add", "lib/a.py"], cwd=self.dir, check=True)
        with (self.dir / ".gitignore").open("a") as f:
            f.write("lib/\n")
        self.assertEqual(["lib/ (lo esconde .gitignore:3:lib/)"], self.escondidos("lib/"))

    def test_un_archivo_seguido_no_esta_escondido(self):
        """Git commitea los cambios de un archivo que ya sigue aunque el patrón lo nombre."""
        self.assertEqual([], self.escondidos("src/seguido.log"))

    def test_escribir_tests_lo_mira_con_el_test_y_las_rutas_de_la_tarea(self):
        """Forma: antes de validar el test contra la implementación, que es donde se acusaba."""
        s = (RAIZ / "scripts" / "escribir-tests.sh").read_text()
        i = s.index('| entregables_escondidos)"')
        self.assertIn('"$ruta" "$RUTAS_OK" | entregables_escondidos', s[i - 80:i + 30])
        self.assertLess(i, s.index("paso falla_sin_implementacion"))


if __name__ == "__main__":
    unittest.main()
