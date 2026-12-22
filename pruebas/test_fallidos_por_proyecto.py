"""La evidencia de una tarea es de SU proyecto, aunque dos proyectos vivan en la misma carpeta.

Medido el 2026-12-22: arkanoid, clasificados-piloto, clasificados-v2 y mi-proyecto, los cuatro
en ~, escribían en el mismo ~/fallidos-T01, y `replanificar.sh` le pasa al arquitecto «el último
transcript» de esa carpeta, que podía ser el de otro proyecto.
"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"


def _repo(ruta):
    ruta.mkdir(parents=True)
    (ruta / "tareas").mkdir()
    (ruta / "tareas" / "T01-x.md").write_text("# T01\n")
    subprocess.run(["git", "init", "-q"], cwd=ruta, check=True)
    return ruta


def _bash(cwd, codigo):
    r = subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; ubicar_proyecto; {codigo}'],
                       cwd=cwd, capture_output=True, text=True, timeout=60,
                       env={**os.environ, "PROYECTO": "."})
    return r


class TestLaEvidenciaEsDeSuProyecto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-fallidos-")
        self.casa = pathlib.Path(self.tmp.name).resolve()
        self.a = _repo(self.casa / "uno")
        self.b = _repo(self.casa / "dos")

    def tearDown(self):
        self.tmp.cleanup()

    def veredicto(self, proyecto, texto):
        r = _bash(proyecto, f'conservar_veredicto T01 "{texto}"; carpeta_fallidos T01')
        self.assertEqual(0, r.returncode, r.stderr)
        return pathlib.Path(r.stdout.strip()).resolve()

    @staticmethod
    def textos(carpeta):
        return sorted(f.read_text().strip() for f in carpeta.glob("veredicto-*.txt"))

    def test_dos_proyectos_vecinos_no_mezclan_su_evidencia(self):
        da = self.veredicto(self.a, "falla de uno")
        db = self.veredicto(self.b, "falla de dos")
        self.assertNotEqual(da, db)
        self.assertEqual(["falla de uno"], self.textos(da))
        self.assertEqual(["falla de dos"], self.textos(db))
        self.assertEqual(str(self.a), (da / ".proyecto").read_text().strip())

    def test_cada_uno_vuelve_a_encontrar_la_suya(self):
        """La que lee `replanificar.sh` es la que escribió el mismo proyecto, no la última."""
        self.veredicto(self.a, "falla de uno")
        db = self.veredicto(self.b, "falla de dos")
        self.veredicto(self.a, "otra de uno")
        self.assertEqual(db, pathlib.Path(_bash(self.b, "carpeta_fallidos T01").stdout.strip()).resolve())
        self.assertEqual(["falla de dos"], self.textos(db))

    def test_la_lista_del_proyecto_trae_sus_carpetas_con_el_id_limpio(self):
        da = self.veredicto(self.a, "uno")
        db = self.veredicto(self.b, "dos")
        for proyecto, carpeta in ((self.a, da), (self.b, db)):
            filas = [l.split(" ", 1) for l in _bash(proyecto, "fallidos_del_proyecto").stdout.splitlines()]
            self.assertEqual([("T01", carpeta)], [(i, pathlib.Path(d).resolve()) for i, d in filas])

    def test_una_carpeta_vieja_sin_marca_no_recibe_mas_escrituras_de_nadie(self):
        """Las de ~/fallidos-T01 de hoy: mezcladas, sin dueño. Seguir escribiéndoles era seguir
        chocando (G2 de Qwen). Cada proyecto escribe en la suya; la vieja queda intacta."""
        vieja = self.casa / "fallidos-T01"
        vieja.mkdir()
        (vieja / "intento-20261201T000000Z.log").write_text("de antes\n")
        da = self.veredicto(self.a, "uno")
        db = self.veredicto(self.b, "dos")
        self.assertNotIn(vieja, (da, db))
        self.assertNotEqual(da, db)
        self.assertEqual(["intento-20261201T000000Z.log"], sorted(f.name for f in vieja.iterdir()))
        self.assertEqual(["uno"], self.textos(da))

    def test_un_ds_store_no_deja_la_carpeta_sin_dueño(self):
        """Finder deja `.DS_Store` en una carpeta vacía: ya no está vacía y no se marcaba."""
        nueva = self.casa / "fallidos-T01"
        nueva.mkdir()
        (nueva / ".DS_Store").write_text("x")
        da = self.veredicto(self.a, "uno")
        self.assertTrue((da / ".proyecto").exists())
        self.assertEqual(str(self.a), (da / ".proyecto").read_text().strip())

    def test_la_lista_historica_sigue_viendo_la_vieja(self):
        """El par: no escribirle no es esconderla. estado y cosechar la siguen contando."""
        vieja = self.casa / "fallidos-T01"
        vieja.mkdir()
        (vieja / "intento-20261201T000000Z.log").write_text("de antes\n")
        ids = [l.split(" ", 1) for l in _bash(self.a, "fallidos_del_proyecto").stdout.splitlines()]
        self.assertIn(("T01", vieja), [(i, pathlib.Path(d).resolve()) for i, d in ids])

    def leer(self, proyecto):
        return pathlib.Path(_bash(proyecto, "carpeta_fallidos_para_leer T01").stdout.strip()).resolve()

    def test_para_leer_sin_carpeta_propia_se_usa_la_vieja(self):
        """La transición: un proyecto de antes de las marcas tiene su evidencia en la vieja."""
        vieja = self.casa / "fallidos-T01"
        vieja.mkdir()
        (vieja / "intento-20261201T000000Z.log").write_text("de antes\n")
        self.assertEqual(vieja, self.leer(self.a))

    def test_para_leer_con_carpeta_propia_se_usa_la_propia(self):
        """El par: en cuanto el proyecto escribió la suya, la vieja (de dueño incierto) no se lee."""
        vieja = self.casa / "fallidos-T01"
        vieja.mkdir()
        (vieja / "intento-20261201T000000Z.log").write_text("de antes\n")
        da = self.veredicto(self.a, "uno")
        self.assertNotEqual(vieja, da)
        self.assertEqual(da, self.leer(self.a))

    def test_para_leer_la_de_otro_nunca(self):
        self.veredicto(self.a, "uno")
        self.assertNotEqual((self.casa / "fallidos-T01").resolve(), self.leer(self.b))

    def test_la_cosecha_del_metodo_no_se_lleva_la_de_un_proyecto_vecino(self):
        metodo = self.casa / "metodo"
        (metodo / "scripts").mkdir(parents=True)
        shutil.copy(RAIZ / "scripts" / "cosechar.sh", metodo / "scripts")
        vecino = self.casa / "fallidos-T01"; vecino.mkdir()
        (vecino / ".proyecto").write_text(str(self.a) + "\n")
        (vecino / "intento-20261222T000000Z.log").write_text("de uno\n")
        propia = self.casa / "fallidos-T02"; propia.mkdir()
        (propia / ".proyecto").write_text(str(metodo) + "\n")
        (propia / "intento-20261222T000000Z.log").write_text("del método\n")
        vieja = self.casa / "fallidos-T03"; vieja.mkdir()
        (vieja / "intento-20261201T000000Z.log").write_text("sin marca\n")
        r = subprocess.run(["bash", str(metodo / "scripts" / "cosechar.sh"), "--seco"],
                           capture_output=True, text=True, timeout=60)
        self.assertNotIn("fallidos/T01/", r.stdout)
        self.assertIn("fallidos/T02/intento-20261222T000000Z.log", r.stdout)
        self.assertIn("fallidos/T03/intento-20261201T000000Z.log", r.stdout)

    def test_el_dataset_tampoco(self):
        metodo = self.casa / "metodo"
        (metodo / "scripts").mkdir(parents=True)
        shutil.copy(RAIZ / "scripts" / "dataset.py", metodo / "scripts")
        vecino = self.casa / "fallidos-T01"; vecino.mkdir()
        (vecino / ".proyecto").write_text(str(self.a) + "\n")
        (vecino / "intento-20261222T000000Z.log").write_text("de uno\n")
        r = subprocess.run(["python3", "-I", "-c",
                            "import sys, pathlib; sys.path.insert(0, sys.argv[1]); import dataset;"
                            " print(sorted(dataset.piezas_en_disco(pathlib.Path(sys.argv[2]))))",
                            str(metodo / "scripts"), str(metodo)],
                           capture_output=True, text=True, timeout=60,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual("[]", r.stdout.strip())


if __name__ == "__main__":
    unittest.main()
