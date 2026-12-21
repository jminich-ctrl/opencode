"""El cierre de `planificar.sh` LEE la línea de firma de G0 en vez de decir siempre «NO está
aprobado».

Medido el 2026-12-21: con el plan firmado, el cierre seguía diciendo «NO está aprobado» y pidiendo
«Firmá la línea». Un estado informado sin mirarlo es el veredicto más barato de un juez: se
corre el bloque real del script, extraído, contra un PLAN firmado y uno en borrador.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PLANIFICAR = RAIZ / "scripts" / "planificar.sh"


def bloque_de_la_firma():
    s = PLANIFICAR.read_text()
    m = re.search(r"^# Lo que dice la línea de firma, LEÍDA.*?^esac\n", s, re.S | re.M)
    assert m, "no encontré el bloque de la firma en planificar.sh"
    return m.group(0)


class TestElCierreLeeLaFirma(unittest.TestCase):
    def correr(self, linea):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "PLAN.md").write_text(f"# Plan\n\n{linea}\n")
            guion = f'BASE="{d}"; duracion=3; vuelta=0\n{bloque_de_la_firma()}echo SIGUE\n'
            return subprocess.run(["bash", "-c", guion], capture_output=True, text=True).stdout

    def test_firmado_lo_dice_y_no_pide_firmar(self):
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-21")
        self.assertIn("✓ G0:", sal)
        self.assertIn("aprobado por Jose el 2026-12-21", sal)
        self.assertNotIn("NO está aprobado", sal)
        self.assertNotIn("SIGUE", sal, "y no sigue con el pedido de firmar")

    def test_el_par_en_borrador_sigue_diciendo_que_no(self):
        sal = self.correr("**Estado del gate G0:** borrador | aprobado por <quién> el <fecha>")
        self.assertIn("NO está aprobado", sal)
        self.assertIn("SIGUE", sal)

    def test_sin_linea_de_firma_tampoco_esta_aprobado(self):
        sal = self.correr("sin firma")
        self.assertIn("NO está aprobado", sal)


if __name__ == "__main__":
    unittest.main()
