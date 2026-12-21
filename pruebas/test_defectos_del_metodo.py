"""`registrar_defectos` (scripts/_comun.sh) y la regla 17 de AGENTS.md: el canal del agente para
decir que lo que lo traba es del MÉTODO y no de su tarea.

Tomado de trellis (`system_feedback`, leído el 2026-12-21): cada reporte va a un registro con una
huella normalizada, el mismo defecto contado con otros números es el mismo, y una huella conocida
se registra sin volver a avisar. Hasta ahora, un agente que lo decía en prosa se perdía en el log.
"""
import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"


class TestLosDefectosDelMetodoSeRegistran(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def registrar(self, lineas, rol="arquitecto", tarea="T01"):
        log = self.dir / "agente.log"
        log.write_text("\n".join(lineas) + "\n")
        r = subprocess.run(
            ["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; registrar_defectos "$1" "$2" "$3"',
             "_", str(log), rol, tarea],
            capture_output=True, text=True, env={"PATH": "/usr/bin:/bin:/usr/local/bin",
                                                 "BASE": str(self.dir), "HOME": str(self.dir)})
        self.assertEqual(r.returncode, 0, "registrar no es juzgar: sale 0 siempre")
        return r.stdout

    def registro(self):
        f = self.dir / ".metodo" / "defectos.jsonl"
        return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []

    def test_un_defecto_queda_registrado_y_avisado(self):
        salida = self.registrar(["pensando…",
                                 "DEFECTO-DEL-METODO: el gate pide `class X` en un .js"])
        self.assertIn("⊘ el arquitecto reportó un defecto del método (T01)", salida)
        filas = self.registro()
        self.assertEqual(len(filas), 1, filas)
        self.assertEqual((filas[0]["rol"], filas[0]["tarea"]), ("arquitecto", "T01"))
        self.assertEqual(filas[0]["texto"], "el gate pide `class X` en un .js")

    def test_sin_marca_no_registra_nada(self):
        """Par discriminante del anterior: la misma queja en prosa no es un reporte."""
        salida = self.registrar(["el gate pide class X en un .js, creo que es un defecto"])
        self.assertEqual(salida, "")
        self.assertEqual(self.registro(), [])

    def test_el_mismo_defecto_con_otros_numeros_e_ids_es_el_mismo(self):
        self.registrar(["DEFECTO-DEL-METODO: el gate pide `class X` en la línea 1168"])
        self.registrar(["  DEFECTO-DEL-METODO: el gate pide `class Y` en la línea 990"])
        self.registrar(["DEFECTO-DEL-METODO: el corredor no corre los .js"])
        h = [f["huella"] for f in self.registro()]
        self.assertEqual(len(h), 3)
        self.assertEqual(h[0], h[1], "backticks y números no cambian la huella")
        self.assertNotEqual(h[0], h[2], "un defecto distinto tiene otra huella")

    def test_una_huella_conocida_se_registra_pero_no_se_avisa(self):
        self.registrar(["DEFECTO-DEL-METODO: el corredor no corre los .js"])
        huella = self.registro()[0]["huella"]
        (self.dir / ".metodo" / "defectos-ack").write_text(huella + "  # conocido\n")
        salida = self.registrar(["DEFECTO-DEL-METODO: el corredor no corre los .js"])
        self.assertEqual(salida, "", "conocida: sin aviso")
        self.assertEqual(len(self.registro()), 2, "pero queda en el registro")

    def test_lo_que_imprime_el_gate_y_la_linea_de_ejemplo_no_cuentan(self):
        """El ejecutor puede hacer `cat AGENTS.md` (la línea de ejemplo de la regla) y el gate
        corre después de `=== gate ===`: ninguno de los dos es un reporte del agente."""
        salida = self.registrar(["DEFECTO-DEL-METODO: <qué y dónde, en una línea>",
                                 "=== gate ===",
                                 "DEFECTO-DEL-METODO: esto lo imprimió el gate"])
        self.assertEqual(salida, "")
        self.assertEqual(self.registro(), [])


    def test_un_reporte_que_empieza_con_corchete_angular_es_real(self):
        """Revisión G2 de Qwen: descartar por «empieza con <» tiraba reportes como
        `<correr-plan.sh:88> usa $log sin comillas`."""
        salida = self.registrar(["DEFECTO-DEL-METODO: <correr-plan.sh:88> usa $log sin comillas"])
        self.assertIn("reportó un defecto", salida)

    def test_si_no_puede_registrar_lo_dice(self):
        """Revisión G2 de Qwen: con el error de python a /dev/null, un registro roto era silencio."""
        (self.dir / ".metodo").write_text("no soy un directorio")
        salida = self.registrar(["DEFECTO-DEL-METODO: el corredor no corre los .js"])
        self.assertIn("no pude registrar los defectos", salida)


class TestElCanalEstaCableado(unittest.TestCase):
    def test_los_que_lanzan_agentes_registran_lo_que_reportaron(self):
        for script, rol in (("correr-tarea.sh", "ejecutor"), ("escribir-tests.sh", "arquitecto")):
            with self.subTest(script=script):
                s = (RAIZ / "scripts" / script).read_text()
                self.assertIn(f'registrar_defectos "$log" {rol}', s)
                self.assertLess(s.index("opencode run --agent"), s.index("registrar_defectos"),
                                "después de que el agente terminó")

    def test_la_regla_dice_la_misma_marca_que_se_busca(self):
        agents = (RAIZ / "AGENTS.md").read_text()
        self.assertIn("`DEFECTO-DEL-METODO: ", agents)
        self.assertIn("DEFECTO-DEL-METODO:", COMUN.read_text())

    def test_el_aviso_llega_a_la_conversacion(self):
        """`metodo` pasa a avisos los hitos que reconoce; el defecto tiene que ser uno."""
        s = (RAIZ / "scripts" / "metodo").read_text()
        self.assertIn('"  ⊘ el "*"defecto del método"*)', s)


if __name__ == "__main__":
    unittest.main()
