"""El cierre de `correr-plan.sh` no dice «Todas las etapas en verde» cuando se le pidió UNA.

Medido el 2026-12-21: `correr-todo.sh` llama a `correr-plan.sh` con SOLO_UNA=1 por etapa, el
bucle cortaba y el cierre igual decía «Todas las etapas en verde»; el aviso llegó a la
conversación después de T01, con cuatro etapas por delante. Se corre el cierre real, extraído.
"""
import pathlib
import re
import subprocess
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CORRER_PLAN = RAIZ / "scripts" / "correr-plan.sh"


def cierre():
    s = CORRER_PLAN.read_text()
    m = re.search(r"^# Con SOLO_UNA el bucle cortó.*", s, re.S | re.M)
    assert m, "no encontré el cierre en correr-plan.sh"
    return m.group(0)


class TestElCierreDeUnaEtapa(unittest.TestCase):
    def correr(self, solo_una):
        guion = f'AQUI=/x; n=1; SOLO_UNA={solo_una}\n{cierre()}'
        return subprocess.run(["bash", "-c", guion], capture_output=True, text=True).stdout

    def test_con_una_sola_no_dice_todas(self):
        sal = self.correr(1)
        self.assertIn("Etapa 1 en verde", sal)
        self.assertNotIn("Todas las etapas en verde", sal)

    def test_el_par_sin_solo_una_sigue_diciendo_todas(self):
        self.assertIn("Todas las etapas en verde", self.correr(0))


if __name__ == "__main__":
    unittest.main()
