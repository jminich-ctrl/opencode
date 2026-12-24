"""`modelo_del_agente` resuelve el modelo como lo resuelve OpenCode al fundir las configs.

OpenCode funde OPENCODE_CONFIG (la del método) con la global. Un lector que mira un solo
archivo deja la columna `modelo` de las métricas vacía para un agente que la del método no
declara, aunque ese agente corrió con un modelo concreto. Medido el 2026-12-22 en
clasificados-v2: el ejecutor corrió con el modelo de ColabHive de la global y la fila quedó
sin modelo.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def resolver(home, config_oc, agente, formato="id"):
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
    if config_oc is not None:
        env["CONFIG_OC"] = str(config_oc)
    r = subprocess.run(["bash", "-c", f'. "{SCRIPTS}/_comun.sh"; modelo_del_agente "$1" "$2"',
                        "_", agente, formato],
                       capture_output=True, text=True, env=env)
    return r.returncode, r.stdout


class TestModeloDelAgenteFundeComoOpenCode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / ".config/opencode").mkdir(parents=True)
        self.glob = self.home / ".config/opencode/opencode.json"
        self.metodo = self.home / "metodo.json"

    def tearDown(self):
        self.tmp.cleanup()

    def escribir(self, ruta, datos):
        ruta.write_text(json.dumps(datos))

    def test_el_agente_de_la_config_del_metodo_manda(self):
        self.escribir(self.glob, {"agent": {"ejecutor": {"model": "colab/global-x"}}})
        self.escribir(self.metodo, {"agent": {"ejecutor": {"model": "nvidia/org/metodo-y"}}})
        self.assertEqual(resolver(self.home, self.metodo, "ejecutor", "completo"),
                         (0, "nvidia/org/metodo-y"))

    def test_un_agente_que_el_metodo_no_declara_sale_de_la_global(self):
        """El caso medido: antes daba vacío."""
        self.escribir(self.glob, {"agent": {"ejecutor": {"model": "colab/f5d76140"}}})
        self.escribir(self.metodo, {"agent": {"arquitecto": {"model": "nvidia/q/grande"}}})
        self.assertEqual(resolver(self.home, self.metodo, "ejecutor"), (0, "f5d76140"))

    def test_sin_model_propio_vale_el_model_de_arriba_del_metodo_antes_que_la_global(self):
        self.escribir(self.glob, {"model": "colab/de-la-global", "agent": {}})
        self.escribir(self.metodo, {"model": "nvidia/q/de-arriba", "agent": {"tester": {}}})
        self.assertEqual(resolver(self.home, self.metodo, "tester", "completo"),
                         (0, "nvidia/q/de-arriba"))

    def test_y_sin_nada_en_el_metodo_vale_el_model_de_arriba_de_la_global(self):
        self.escribir(self.glob, {"model": "colab/de-la-global"})
        self.escribir(self.metodo, {})
        self.assertEqual(resolver(self.home, self.metodo, "tester"), (0, "de-la-global"))

    def test_el_agente_de_la_global_le_gana_al_model_de_arriba_del_metodo(self):
        """Es el orden de la fusión: el campo del agente es más específico que el de arriba."""
        self.escribir(self.glob, {"agent": {"ejecutor": {"model": "colab/del-agente"}}})
        self.escribir(self.metodo, {"model": "nvidia/q/de-arriba"})
        self.assertEqual(resolver(self.home, self.metodo, "ejecutor"), (0, "del-agente"))

    def test_sin_config_del_metodo_lee_la_global(self):
        self.escribir(self.glob, {"agent": {"ejecutor": {"model": "colab/solo-global"}}})
        self.assertEqual(resolver(self.home, None, "ejecutor"), (0, "solo-global"))

    def test_si_la_del_metodo_no_existe_todavia_vale_la_global(self):
        """OpenCode con un OPENCODE_CONFIG ausente corre con la global: el lector también."""
        self.escribir(self.glob, {"agent": {"ejecutor": {"model": "colab/la-que-corre"}}})
        self.assertEqual(resolver(self.home, self.metodo, "ejecutor"), (0, "la-que-corre"))

    def test_sin_ninguna_config_falla_en_vez_de_inventar(self):
        self.glob.unlink(missing_ok=True)
        rc, out = resolver(self.home, self.metodo, "ejecutor")
        self.assertEqual((rc, out), (1, ""))

    def test_una_config_rota_no_tapa_a_la_otra(self):
        self.glob.write_text("{ esto no es json")
        self.escribir(self.metodo, {"agent": {"ejecutor": {"model": "nvidia/q/sano"}}})
        self.assertEqual(resolver(self.home, self.metodo, "ejecutor"), (0, "sano"))


if __name__ == "__main__":
    unittest.main()
