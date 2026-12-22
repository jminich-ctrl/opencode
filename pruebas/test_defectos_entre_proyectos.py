"""Un defecto del método sube sólo si apareció en dos proyectos o más (regla tomada de ECC).

`scripts/defectos.sh` junta los `.metodo/defectos.jsonl` de todos los proyectos por huella.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DEFECTOS = RAIZ / "scripts" / "defectos.sh"


class TestLosDefectosSeCuentanPorProyecto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-defectos-")
        self.casa = pathlib.Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def defecto(self, proyecto, huella, texto, veces=1):
        d = self.casa / proyecto / ".metodo"
        d.mkdir(parents=True, exist_ok=True)
        with open(d / "defectos.jsonl", "a") as f:
            for _ in range(veces):
                f.write(json.dumps({"huella": huella, "texto": texto, "rol": "ejecutor"}) + "\n")

    def correr(self, *args):
        r = subprocess.run(["bash", str(DEFECTOS), *args], capture_output=True, text=True, timeout=60,
                           env={**os.environ, "METODO_PROYECTOS": str(self.casa)})
        self.assertEqual(0, r.returncode, r.stderr)
        return r.stdout

    def test_el_de_dos_proyectos_sube_y_el_de_uno_pide_un_test(self):
        self.defecto("uno", "aaa", "la plantilla pide X")
        self.defecto("dos", "aaa", "la plantilla pide X")
        self.defecto("uno", "bbb", "algo sólo de uno", veces=5)
        sal = self.correr()
        sube, pide = sal.split("⊘ en un solo proyecto")
        self.assertIn("[aaa] 2 proyecto(s)", sube.split("✓ en 2 proyectos o más")[1])
        self.assertIn("[bbb] 1 proyecto(s), 5 vez/veces", pide)

    def test_cinco_veces_en_un_proyecto_no_son_dos_proyectos(self):
        """El par: contar veces en vez de proyectos subiría lo que un solo proyecto repite."""
        self.defecto("uno", "bbb", "repetido", veces=5)
        self.assertNotIn("✓ en 2 proyectos o más", self.correr())

    def test_el_conocido_se_cuenta_y_se_marca(self):
        self.defecto("uno", "aaa", "x")
        (self.casa / "uno" / ".metodo" / "defectos-ack").write_text("aaa\n")
        self.assertIn("ejecutor (conocido)", self.correr())

    def test_con_carpetas_nombradas_mira_sólo_esas(self):
        self.defecto("uno", "aaa", "x")
        self.defecto("dos", "aaa", "x")
        sal = self.correr(str(self.casa / "uno"))
        self.assertIn("[aaa] 1 proyecto(s)", sal)
        self.assertNotIn("✓ en 2 proyectos o más", sal)

    def test_sin_registros_lo_dice(self):
        self.assertIn("ningún agente reportó un defecto del método", self.correr())

    def test_una_linea_rota_se_dice_y_no_tumba_el_resto(self):
        self.defecto("uno", "aaa", "x")
        with open(self.casa / "uno" / ".metodo" / "defectos.jsonl", "a") as f:
            f.write("esto no es json\n")
        sal = self.correr()
        self.assertIn("no es un registro de defecto", sal)
        self.assertIn("[aaa]", sal)


if __name__ == "__main__":
    unittest.main()
