"""Lo que imprime el agente no es un corte de la plataforma, y lo que imprime el arnés no es
trabajo del agente (`error_del_agente`, `corte_de_plataforma`, `parte_del_agente` en _comun.sh).

Medido el 2026-12-25 en clasificados-v2 (T04): un script del agente imprimía «Cuerpo (primeros
500 chars)», la enumeración de errores sin sobre casó `50[0234] ` en cualquier parte del texto,
el intento se registró como «agente: 500» con el gate ROJO por tres motivos reales, y el
reintento recibió «500» como motivo.
"""
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido

ESC = "\033"
CANAL = f"{ESC}[91m{ESC}[1mError: {ESC}[0m"
ENTORNO = ("· sin manifiesto ni scripts/entorno.sh: no preparé nada. El corredor está declarado\n"
           "  (tests=tests/test_*.py); si le falta algo, lo dice la calibración del gate (paso 1).\n")
GATE = "=== gate ===\nGATE ROJO (1 fallo/s)\n=== rc=1\n=== fin x\n"


class TestLoQueImprimeElAgenteNoEsUnCorte(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="falso-corte-"))
        self.addCleanup(tm.tirar_dir, self.d)

    def funcion(self, nombre, texto):
        log = self.d / ".tarea.log"
        log.write_text(texto)
        r = tm.correr(f'. {tm.SCRIPTS}/_comun.sh >/dev/null 2>&1; {nombre} "{log}"; echo "rc=$?"',
                      tm.RAIZ)
        return r.stdout

    def test_un_codigo_en_el_texto_del_agente_que_siguio_trabajando_no_es_corte(self):
        salida = self.funcion("error_del_agente",
                              "=== T04\nprint('Cuerpo (primeros 500 chars):', cuerpo)\n"
                              "Cuerpo (primeros 500 chars): <!DOCTYPE html>\n"
                              "Write src/servidor.py\nLa implementación quedó lista.\n" + GATE)
        self.assertEqual("rc=1", salida.strip(),
                         "el agente siguió trabajando después del «500»: no murió ahí")

    def test_el_mismo_error_como_ultima_linea_del_agente_si_es_corte(self):
        salida = self.funcion("error_del_agente",
                              "=== T04\nWrite src/servidor.py\n502 Bad Gateway\n" + GATE)
        self.assertIn("Bad Gateway", salida)
        self.assertIn("rc=0", salida)

    def test_un_sobre_impreso_por_un_comando_que_el_agente_sobrevivio_no_es_corte(self):
        salida = self.funcion("error_del_agente",
                              '=== T04\nError: {"message":"Service Unavailable","type":"api_error"}\n'
                              "Write src/servidor.py\nListo.\n" + GATE)
        self.assertEqual("rc=1", salida.strip())

    def test_el_sobre_como_ultima_linea_del_agente_si_es_corte(self):
        salida = self.funcion("error_del_agente",
                              '=== T04\nWrite src/x.py\n'
                              'Error: {"message":"memory_delivery_unavailable","type":"api_error"}\n'
                              + GATE)
        self.assertIn("memory_delivery_unavailable", salida)

    def test_las_lineas_de_preparar_entorno_no_son_trabajo_del_agente(self):
        salida = self.funcion("corte_de_plataforma",
                              f"=== T04\nWrite src/x.py\n{CANAL}SSE read timed out\n"
                              f"=== entorno ===\n{ENTORNO}" + GATE)
        self.assertIn("SSE read timed out", salida,
                      "el agente murió en el error; lo que sigue lo imprimió el arnés")

    def test_sin_la_marca_la_linea_sangrada_del_arnes_tapaba_el_corte(self):
        # La otra mitad del par: el mismo log sin `=== entorno ===` es el de antes del arreglo,
        # y ahí la continuación sangrada cuenta como trabajo. Si este test pasa a dar el corte,
        # la marca dejó de ser necesaria y hay que revisar por qué.
        salida = self.funcion("corte_de_plataforma",
                              f"=== T04\nWrite src/x.py\n{CANAL}SSE read timed out\n{ENTORNO}" + GATE)
        self.assertNotIn("SSE read timed out", salida)

    def test_la_marca_del_agente_no_corta_antes_que_la_del_arnes(self):
        # El agente puede imprimir la marca (un `cat scripts/correr-tarea.sh`); vale la última.
        salida = self.funcion("parte_del_agente",
                              "=== T04\n=== entorno ===\ntrabajo del agente\n"
                              f"=== entorno ===\n{ENTORNO}" + GATE)
        self.assertIn("trabajo del agente", salida)
        self.assertNotIn("sin manifiesto", salida)

    def test_correr_tarea_marca_el_entorno_antes_de_prepararlo(self):
        s = (tm.SCRIPTS / "correr-tarea.sh").read_text()
        marca = s.find('echo "=== entorno ===" >> "$log"')
        prepara = s.find('bash "$AQUI/preparar-entorno.sh" "$dir" >> "$log"')
        self.assertGreater(marca, 0, "correr-tarea.sh no escribe la marca del entorno")
        self.assertLess(marca, prepara, "la marca tiene que ir antes de preparar el entorno")


if __name__ == "__main__":
    unittest.main()
