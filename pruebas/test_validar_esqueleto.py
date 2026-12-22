"""El chequeo «pendiente pero su código ya está commiteado» de `validar-plan.py` no acusa a una
tarea por tocar un archivo que el método mismo pone en todo proyecto.

Medido el 2026-12-22 (clasificados desde cero): el objetor pidió ignorar el archivo de datos, T01
sumó `.gitignore` a sus archivos, el chequeo dijo «su código ya está commiteado: .gitignore» y el
planificador, siguiendo el «o la tarea se marca hecha», marcó hecha una tarea sin código. Punto
muerto. El par es un archivo de código ya commiteado, que sigue siendo rojo; y la lista de
exentos se cruza contra el esqueleto REAL que arma `metodo`, para que no sean dos listas.
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parent.parent
VALIDAR = RAIZ / "scripts" / "validar-plan.py"


def exentos():
    m = re.search(r"^ARCHIVOS_DEL_ESQUELETO = (\{.*\})$", VALIDAR.read_text(), re.M)
    assert m, "validar-plan.py no declara ARCHIVOS_DEL_ESQUELETO"
    return eval(m.group(1))  # noqa: S307 — un literal de conjunto del propio repo


class TestUnArchivoDelEsqueletoNoEsCodigoDeLaTarea(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()
        self.addCleanup(self.p.tirar)

    def validar(self, archivo):
        destino = self.p.dir / archivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists():
            destino.write_text("algo\n")
        plan = self.p.dir / "PLAN.md"
        plan.write_text(plan.read_text().replace("| src/cosa.py |", f"| src/cosa.py, {archivo} |"))
        self.p.escribir_tarea("T01", f"src/cosa.py, {archivo}")
        self.p.git("add -A"); self.p.git('commit -qm "la tarea declara un archivo que ya está"')
        return tm.correr(f"python3 {VALIDAR}", self.p.dir, PLAN="PLAN.md",
                         PYTHONDONTWRITEBYTECODE=1).stdout

    def test_sumar_una_linea_al_gitignore_no_es_codigo_ya_hecho(self):
        salida = self.validar(".gitignore")
        self.assertNotIn("ya está commiteado", salida, salida)
        self.assertIn("tareas", salida, "el validador tiene que haber corrido")

    def test_el_par_con_codigo_ya_commiteado_sigue_rojo_y_avisa_lo_de_marcarla_hecha(self):
        salida = self.validar("src/otra.py")
        self.assertIn("T01 está pendiente pero su código ya está commiteado: src/otra.py", salida)
        self.assertIn("marcarla hecha hace que no corra nunca", salida)


class TestLosExentosSonElEsqueletoReal(unittest.TestCase):
    def test_la_lista_coincide_con_lo_que_arma_metodo(self):
        """Los archivos sueltos que `metodo` crea en un proyecto vacío son exactamente los
        exentos: si el esqueleto suma uno, este test lo pide en la lista."""
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t) / "p"; d.mkdir()
            env = {**os.environ, "METODO_CACHE": str(pathlib.Path(t) / "c"),
                   "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
                   "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}
            subprocess.run(["bash", str(RAIZ / "scripts" / "metodo"), "planificar"], cwd=d,
                           env=env, capture_output=True, text=True, timeout=120)
            sueltos = {f.name for f in d.iterdir() if f.is_file()}
            self.assertTrue(sueltos, "metodo no armó nada: el test no midió")
            self.assertEqual(exentos(), sueltos)


if __name__ == "__main__":
    unittest.main()
