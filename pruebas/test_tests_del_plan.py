"""scripts/_tests_del_plan.py: qué tests declara el plan y si una anotación nombra a uno.

Un caso por cada defecto que la revisión G2 de Codex reprodujo en los `grep -E` anteriores.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "_tests_del_plan.py"

PLAN = """# Plan

## Cambiar test_viejo.py de lugar

| tarea | test | clase |
|---|---|---|
| T01a | tests/test_viejo.py | TestViejo |
| T02 | `tests/test_vistas+ui.py` | TestVistasUi |
| T03 |tests/test_pegado.py|TestPegado|
"""


class TestTestsDelPlan(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)

    def correr(self, *args, plan=PLAN, decisiones=None):
        (self.d / "PLAN.md").write_text(plan, encoding="utf-8")
        a = [sys.executable, str(SCRIPT), args[0], str(self.d / "PLAN.md")]
        if decisiones is not None:
            (self.d / "dec.txt").write_text(decisiones, encoding="utf-8")
            a.append(str(self.d / "dec.txt"))
        return subprocess.run(a + list(args[1:]), capture_output=True, text=True, timeout=30).returncode

    def test_declarado_con_caracteres_de_regex_y_sin_espacios(self):
        self.assertEqual(0, self.correr("declarado", "tests/test_vistas+ui.py"))
        self.assertEqual(0, self.correr("declarado", "tests/test_pegado.py"))
        self.assertEqual(1, self.correr("declarado", "tests/test_otro.py"))

    def test_anotado_por_ruta_o_por_nombre_unico(self):
        self.assertEqual(0, self.correr("anotado", "tests/test_viejo.py",
                                        decisiones="- `tests/test_viejo.py`: se renombra."))
        self.assertEqual(0, self.correr("anotado", "tests/test_viejo.py",
                                        decisiones="- Test de T01a (`test_viejo.py`) actualizado."))
        self.assertEqual(0, self.correr("anotado", "tests/test_vistas+ui.py",
                                        decisiones="- Se ajusta test_vistas+ui.py."))

    def test_un_titulo_de_tarea_no_cuenta_como_homonimo(self):
        """«## Cambiar test_viejo.py de lugar» no es una fila de la tabla de tests."""
        self.assertEqual(0, self.correr("anotado", "tests/test_viejo.py",
                                        decisiones="- Se actualiza test_viejo.py."))

    def test_el_nombre_seguido_de_otra_extension_no_anota(self):
        self.assertEqual(1, self.correr("anotado", "tests/test_viejo.py",
                                        decisiones="- Se actualiza test_viejo.py.disabled"))

    def test_una_ruta_que_contiene_la_otra_no_la_anota(self):
        plan = PLAN + "| T04 | otros/tests/test_viejo.py | TestOtro |\n"
        self.assertEqual(1, self.correr("anotado", "tests/test_viejo.py", plan=plan,
                                        decisiones="- Se ajusta otros/tests/test_viejo.py."))

    def test_con_homonimos_el_nombre_suelto_no_alcanza(self):
        plan = PLAN + "| T05 |test_viejo.py|TestRaiz|\n"
        self.assertEqual(1, self.correr("anotado", "tests/test_viejo.py", plan=plan,
                                        decisiones="- Se actualiza test_viejo.py."))
        self.assertEqual(0, self.correr("anotado", "tests/test_viejo.py", plan=plan,
                                        decisiones="- Se actualiza tests/test_viejo.py."))

    def test_un_punto_final_de_oracion_vale(self):
        self.assertEqual(0, self.correr("anotado", "tests/test_viejo.py",
                                        decisiones="Se actualizó tests/test_viejo.py."))


if __name__ == "__main__":
    unittest.main()
