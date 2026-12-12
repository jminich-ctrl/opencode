"""Los tests que ya pasaban también matan mutantes (mutar.py, `SUITE_REGRESION`).

Pre-registro: experimentos/preregistro-mutacion-regresion.md. En la tanda 8 la tarea T06b
reescribió la validación de T04; `TestWebAvisos` la verificaba, pero el gate corría sólo la clase
de la tarea y los mutantes de esas líneas «sobrevivían».

El repo de juguete: `src/m.py` con `f` (de una tarea anterior, cubierta por `TestViejo`); la tarea
reescribe `f` y agrega `g`, y su clase `TestNuevo` cubre sólo `g`.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"

ANTES = "def f(x):\n    return x + 1\n"
DESPUES = ("def f(x):\n    y = x + 1\n    return y\n\n\n"
           "def g(x):\n    return x * 2\n")
VIEJO_FUERTE = ("import unittest\nfrom src import m\n\n\nclass TestViejo(unittest.TestCase):\n"
                "    def test_f(self):\n        self.assertEqual(m.f(1), 2)\n")
VIEJO_DEBIL = ("import unittest\nfrom src import m\n\n\nclass TestViejo(unittest.TestCase):\n"
               "    def test_f(self):\n        self.assertTrue(callable(m.f))\n")
NUEVO = ("import unittest\nfrom src import m\n\n\nclass TestNuevo(unittest.TestCase):\n"
         "    def test_g(self):\n        self.assertEqual(m.g(3), 6)\n")
# Una hermana que ya fallaba: da FAIL sin mutar y, con el mutante (que borra `y = x + 1`), ERROR
# por NameError. Es el mismo test fallando: no mata a nadie (revisión G2 de Codex: comparar la
# línea entera lo contaba como falla nueva).
HERMANA = ("import unittest\nfrom src import m\n\n\nclass TestHermana(unittest.TestCase):\n"
           "    def test_h(self):\n        self.assertEqual(m.f(1), 99)\n")
FALLAS = ("python3 -m unittest discover -s tests -t . 2>&1 "
          "| grep -oE '^(FAIL|ERROR): [^ ]+ \\([^)]*\\)' | sort -u")


class TestLosTestsQueYaPasabanMatanMutantes(unittest.TestCase):
    def armar(self, viejo, hermana=False):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "src").mkdir()
        (d / "tests").mkdir()
        (d / "src" / "__init__.py").write_text("")
        (d / "tests" / "__init__.py").write_text("")
        (d / "src" / "m.py").write_text(ANTES)
        (d / "tests" / "test_viejo.py").write_text(viejo)
        if hermana:
            (d / "tests" / "test_hermana.py").write_text(HERMANA)
        git = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, text=True)
        git("init", "-q")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "antes")
        (d / "src" / "m.py").write_text(DESPUES)
        (d / "tests" / "test_nuevo.py").write_text(NUEVO)
        return d

    def mutar(self, d, regresion=True, comando=FALLAS):
        env = {**os.environ, "BASE": "HEAD", "CODIGO": "src", "PYTHONDONTWRITEBYTECODE": "1",
               "SUITE": "python3 -m unittest tests.test_nuevo"}
        env.pop("SUITE_REGRESION", None)
        if regresion:
            env["SUITE_REGRESION"] = comando
        return subprocess.run([sys.executable, str(SCRIPTS / "mutar.py")], cwd=d, env=env,
                              capture_output=True, text=True, timeout=600)

    def test_sin_la_regresion_la_reescritura_de_f_sobrevive(self):
        """El rojo falso de la tanda 8, reproducido: la clase de la tarea no corre TestViejo."""
        r = self.mutar(self.armar(VIEJO_FUERTE), regresion=False)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("src/m.py:2", r.stdout)

    def test_con_la_regresion_lo_mata_el_test_que_ya_pasaba(self):
        r = self.mutar(self.armar(VIEJO_FUERTE))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("lo mata", r.stdout)
        self.assertIn("TestViejo", r.stdout)

    def test_un_test_viejo_que_no_afirma_no_mata_a_nadie(self):
        r = self.mutar(self.armar(VIEJO_DEBIL))
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("src/m.py:2", r.stdout, "el mutador no llegó a probar el mutante")
        self.assertNotIn("lo mata", r.stdout)

    def test_una_hermana_que_ya_fallaba_no_mata_a_nadie(self):
        """Tests-first: la falla de la hermana está en la línea base y no cuenta."""
        r = self.mutar(self.armar(VIEJO_DEBIL, hermana=True))
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("src/m.py:2", r.stdout, "el mutador no llegó a probar el mutante")
        self.assertNotIn("lo mata", r.stdout)

    def test_una_linea_base_que_no_corrio_no_es_una_suite_limpia(self):
        """Si el comando de la suite entera sale con error, no hay línea base: nadie mata nada."""
        r = self.mutar(self.armar(VIEJO_FUERTE), comando="exit 127")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("no pude tomar la línea base", r.stdout)
        self.assertNotIn("lo mata", r.stdout)

    def test_si_la_suite_no_corre_con_el_mutante_no_lo_mata(self):
        """Colgarse o no correr con el mutante puesto no nombra a ningún test: sigue vivo."""
        r = self.mutar(self.armar(VIEJO_FUERTE),
                       comando="grep -q 'y = x + 1' src/m.py || exit 1; " + FALLAS)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("sin veredicto de la suite entera", r.stdout)
        self.assertNotIn("lo mata", r.stdout)


if __name__ == "__main__":
    unittest.main()
