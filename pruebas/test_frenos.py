"""scripts/frenos.py: dónde se detuvo cada intento, en una lista cerrada, por la ESTRUCTURA de
la fila (veredicto y etapa) antes que por el texto; y lo que la acompaña en el registro."""
import csv
import io
import os
import pathlib
import shlex
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402

sys.path.insert(0, str(tm.SCRIPTS))
import _atribucion  # noqa: E402
import frenos  # noqa: E402

ENCABEZADO = "fecha,proyecto,tarea,veredicto,segundos,modelo,motivo,concurrencia,instrumento,contextos,etapa"


class TestLaClaseSaleDeLaEstructura(unittest.TestCase):
    def clase(self, veredicto, etapa, motivo):
        return frenos.clasificar(veredicto, etapa, motivo)[0]

    def test_el_mismo_rojo_es_oraculo_en_los_tests_y_del_ejecutor_en_la_implementacion(self):
        motivo = "el test obliga un contrato que el enunciado no declara"
        self.assertEqual("oráculo", self.clase("ROJO", "escribir-tests", motivo))
        self.assertEqual("ejecutor-rojo", self.clase("ROJO", "implementacion", motivo))

    def test_un_rojo_por_nuestro_reloj_es_tiempo_y_no_oraculo(self):
        self.assertEqual("tiempo", self.clase(
            "ROJO", "escribir-tests", "el agente no respondió: cortado por tiempo"))
        # La otra mitad del par: un rojo del oráculo sigue siendo del oráculo.
        self.assertEqual("oráculo", self.clase(
            "ROJO", "escribir-tests", "el test PASA con el código de antes: no prueba nada"))

    def test_un_motivo_que_es_texto_del_agente_no_cambia_una_clase_estructural(self):
        self.assertEqual("oráculo", self.clase("ROJO", "escribir-tests", "print(f ✗ {msg} )"))
        self.assertEqual("ejecutor-rojo", self.clase("ROJO", "implementacion", "✗ mv src/x.py /tmp"))

    def test_los_mutantes_vivos_son_mutacion_en_cualquier_etapa(self):
        for etapa in ("escribir-tests", "implementacion"):
            with self.subTest(etapa=etapa):
                self.assertEqual("mutación", self.clase(
                    "ROJO", etapa, "✗ sobreviven mutantes: TestX cubre esas líneas"))

    def test_negar_los_mutantes_no_es_mutacion(self):
        self.assertEqual("ejecutor-rojo", self.clase(
            "ROJO", "implementacion", "0 mutantes: no sobreviven mutantes"))

    def test_verde_no_es_freno_aunque_traiga_motivo(self):
        self.assertEqual("sin-freno", self.clase("VERDE", "implementacion", "✗ algo"))

    def test_imposible_es_su_propia_clase(self):
        self.assertEqual("imposible", self.clase("IMPOSIBLE", "implementacion", ""))

    def test_el_error_lo_atribuye_atribucion(self):
        self.assertEqual("plataforma", self.clase("ERROR", "implementacion",
                                                  "agente: memory_delivery_unavailable"))
        self.assertEqual("tiempo", self.clase("ERROR", "escribir-tests",
                                              "agente: el agente no respondió: límite total 1200s"))

    def test_un_error_que_atribucion_no_sabe_no_se_adivina(self):
        self.assertEqual("sin-clasificar", self.clase("ERROR", "implementacion", ""))
        self.assertEqual("sin-clasificar", self.clase("ERROR", "implementacion", "agente: 500"))

    def test_toda_categoria_de_atribucion_esta_traducida_o_declarada(self):
        # Si `_atribucion` suma una categoría, frenos.py la tiene que traducir o declarar que
        # no se traduce: si no, cae en sin-clasificar en silencio.
        no_se_traducen = {"codigo_http_ambiguo", "linea_de_herramienta"}
        categorias = {c for c, _ in _atribucion.REGLAS}
        self.assertEqual(set(), categorias - set(frenos.DE_ATRIBUCION) - no_se_traducen)
        self.assertTrue(set(frenos.DE_ATRIBUCION.values()) <= set(frenos.CLASES))


class TestElGuardianSinCifraEsNuestroTecho(unittest.TestCase):
    def test_cortado_por_tiempo_es_nuestro_techo(self):
        self.assertEqual("nuestro_techo",
                         _atribucion.de_quien_es("agente: el agente no respondió: cortado por tiempo"))

    def test_un_corte_que_no_es_del_reloj_no_entra(self):
        self.assertNotEqual("nuestro_techo",
                            _atribucion.de_quien_es("agente: memory_delivery_unavailable"))


class TestElComandoSobreUnProyecto(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="frenos-")).resolve()
        self.addCleanup(tm.tirar_dir, self.d)

    def correr(self, *args):
        return subprocess.run([sys.executable, "-I", str(tm.SCRIPTS / "frenos.py"), str(self.d), *args],
                              capture_output=True, text=True, timeout=60)

    def test_sin_registro_da_2_y_lo_dice(self):
        r = self.correr()
        self.assertEqual(2, r.returncode)
        self.assertIn("⊘", r.stderr)

    def test_el_ultimo_intento_decide_el_freno_de_la_tarea(self):
        (self.d / ".metricas").mkdir()
        (self.d / ".metricas" / "intentos.csv").write_text(
            ENCABEZADO + "\n"
            "t1,.,T01,ERROR,1,m,agente: upstream stream ended,0,i,c,implementacion\n"
            "t2,.,T01,ROJO,1,m,✗ sobreviven mutantes: TestT cubre,0,i,c,implementacion\n"
            "t3,.,T02,ROJO,1,m,✗ sobreviven mutantes: TestT cubre,0,i,c,implementacion\n"
            "t4,.,T02,ERROR,1,m,agente: upstream stream ended,0,i,c,implementacion\n")
        r = self.correr("--json")
        self.assertEqual(0, r.returncode, r.stderr)
        import json
        d = json.loads(r.stdout)
        self.assertEqual("mutación", d["ultimo_por_tarea"]["T01"]["clase"])
        self.assertEqual("plataforma", d["ultimo_por_tarea"]["T02"]["clase"])
        self.assertEqual(4, d["fallidas"])
        self.assertEqual(0, d["sin_clasificar"])

    def test_el_ultimo_es_por_fecha_y_no_por_posicion(self):
        (self.d / ".metricas").mkdir()
        (self.d / ".metricas" / "intentos.csv").write_text(
            ENCABEZADO + "\n"
            "2026-01-02T00:00:00Z,.,T01,VERDE,1,m,,0,i,c,implementacion\n"
            "2026-01-01T00:00:00Z,.,T01,ROJO,1,m,✗ x,0,i,c,implementacion\n")
        import json
        d = json.loads(self.correr("--json").stdout)
        self.assertEqual("sin-freno", d["ultimo_por_tarea"]["T01"]["clase"])

    def test_la_etapa_se_busca_por_nombre_de_columna(self):
        (self.d / ".metricas").mkdir()
        (self.d / ".metricas" / "intentos.csv").write_text(
            "etapa,tarea,motivo,veredicto\nescribir-tests,T01,x,ROJO\n")
        r = self.correr("--json")
        import json
        self.assertEqual("oráculo", json.loads(r.stdout)["intentos"][0]["clase"])


class TestUnFalloSinMotivoLoDice(unittest.TestCase):
    def anotar(self, veredicto):
        d = pathlib.Path(tempfile.mkdtemp(prefix="sin-motivo-")).resolve()
        self.addCleanup(tm.tirar_dir, d)
        tm.correr(f'. {tm.SCRIPTS}/_comun.sh >/dev/null 2>&1; RAIZ={shlex.quote(str(d))}; '
                  f'PROYECTO=p; anotar_intento T01 {veredicto} 5 m "" escribir-tests', d)
        return list(csv.DictReader((d / ".metricas" / "intentos.csv").open()))[0]["motivo"]

    def test_un_error_sin_causa_queda_marcado(self):
        self.assertIn("sin causa registrada", self.anotar("ERROR"))

    def test_la_marca_no_se_atribuye_a_nadie(self):
        # La marca pasa por `de_quien_es` como cualquier motivo: no puede casar una regla.
        self.assertEqual("sin_clasificar", _atribucion.de_quien_es(self.anotar("ERROR")))

    def test_un_verde_sigue_sin_motivo(self):
        self.assertEqual("", self.anotar("VERDE"))


if __name__ == "__main__":
    unittest.main()
