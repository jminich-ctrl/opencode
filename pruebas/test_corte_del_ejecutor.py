"""El corte de plataforma del EJECUTOR no es un rojo de la tarea (correr-plan.sh).

Medido el 2026-12-11 en la tanda 8 (ola 1, brazo US): el ejecutor murió dos veces en `Cannot
connect to API` durante un corte de red, el gate dijo «no hay ningún cambio: la tarea no se
hizo» y la etapa se detuvo con «T05: falló por otra cosa». `escribir-tests.sh` ya separaba los
cortes de plataforma; `correr-plan.sh` no.

Copia scripts/ a un directorio temporal y reemplaza correr-tarea.sh por un falso que deja el
log que pida la lista CORTES (una línea por llamada: «corte», «permiso», «rojo» o «verde»).
"""
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido

ERR = "\\033[91m\\033[1mError: \\033[0m"
CORRER_TAREA = (
    '#!/usr/bin/env bash\n'
    'raiz="$(git rev-parse --show-toplevel)"\n'
    'n=$(( $(cat "$MARCAS/n" 2>/dev/null || echo 0) + 1 )); echo $n > "$MARCAS/n"\n'
    'caso="$(sed -n "${n}p" "$MARCAS/casos")"\n'
    'for t in "$@"; do log="$raiz/../trabajo-$t/.tarea.log"; mkdir -p "$(dirname "$log")"\n'
    '  case "$caso" in\n'
    f'    corte) printf "=== $t\\n{ERR}Cannot connect to API: Unable to connect.\\n=== gate ===\\nGATE ROJO (2 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    f'    permiso) printf "=== $t\\n{ERR}The user rejected permission to use this specific tool call\\n=== gate ===\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    sse) printf "=== $t\\n' + ERR + 'SSE read timed out\\n=== gate ===\\nGATE ROJO (2 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    sobre) printf "=== $t\\n' + ERR + '{\\"message\\":\\"memory_delivery_unavailable\\",\\"type\\":\\"api_error\\"}\\n=== gate ===\\nGATE ROJO (2 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    sigue) printf "=== $t\\n' + ERR + '{\\"message\\":\\"x\\",\\"type\\":\\"api_error\\"}\\nWrite src/x.py\\nlisto, escribí el archivo\\n=== gate ===\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    medio) printf "=== $t\\nstdout del comando: ' + ERR + 'rate limit\\n=== gate ===\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    arnes) printf "=== $t\\n' + ERR + 'SSE read timed out\\n  · línea del arnés\\n=== gate ===\\nGATE ROJO (2 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    aviso) printf "=== $t\\n' + ERR + 'SSE read timed out\\n  ⊘ Corrí los tests y fallaron\\n=== gate ===\\nGATE ROJO (2 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    texto) printf "=== $t\\ncurl devolvió: 500 Internal Server Error\\n=== gate ===\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    rojo) printf "=== $t\\nhice algo\\n=== gate ===\\n  ✗ los tests de $t siguen fallando:\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    rojo2) printf "=== $t\\nhice otra cosa\\n=== gate ===\\n  ✗ creaste directorios vacíos:\\nGATE ROJO (1 fallo/s)\\n=== rc=1\\n=== fin x\\n" > "$log" ;;\n'
    '    *) printf "=== $t\\nlisto\\n=== gate ===\\nGATE VERDE\\n=== rc=0\\n=== fin x\\n" > "$log" ;;\n'
    '  esac; done\n')


class TestElCorteDelEjecutorNoEsDeLaTarea(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()
        self.addCleanup(self.p.tirar)
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.addCleanup(shutil.rmtree, str(self.p.repo.parent / "trabajo-T01"), True)
        self.scripts = self.d / "scripts"
        shutil.copytree(tm.SCRIPTS, self.scripts)
        (self.scripts / "correr-tarea.sh").write_text(CORRER_TAREA)
        self.marcas = self.d / "marcas"
        self.marcas.mkdir()

    def correr(self, *casos, **env):
        (self.marcas / "casos").write_text("\n".join(casos) + "\n")
        r = tm.correr(f'bash "{self.scripts}/correr-plan.sh"', self.p.dir,
                      MARCAS=str(self.marcas), SONDA_PLATAFORMA="0", MANUAL="0",
                      ESPERA_PLATAFORMA="0", PATH=f"/nonexistent:{os.environ['PATH']}", **env)
        return r, int((self.marcas / "n").read_text())

    def test_un_corte_se_reintenta_sin_contarle_a_la_tarea(self):
        """Dos cortes y después verde: la etapa cierra, con los cortes nombrados como ⊘."""
        r, n = self.correr("corte", "corte", "verde", REINTENTOS="2")
        salida = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, salida[-2500:])
        self.assertEqual(n, 3)
        self.assertIn("la plataforma cortó el intento", salida)
        self.assertIn("corte de plataforma 2 de", salida)
        self.assertNotIn("falló por otra cosa", salida)

    def test_el_timeout_y_el_sobre_de_la_plataforma_tambien_son_cortes(self):
        r, n = self.correr("sse", "sobre", "verde", REINTENTOS="1")
        salida = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, salida[-2500:])
        self.assertEqual(n, 3)

    def test_un_error_que_el_agente_sobrevivio_no_es_un_corte(self):
        """[G2, 4ª vuelta] Si después del error el agente siguió trabajando, el intento no murió ahí."""
        r, n = self.correr("sigue", "sigue", "verde", REINTENTOS="2")
        self.assertNotIn("la plataforma cortó el intento", r.stdout + r.stderr)
        self.assertEqual(n, 2)

    def test_un_error_impreso_por_un_comando_no_es_un_corte(self):
        """[G2, 4ª vuelta] Sólo cuenta el error con el prefijo de opencode, no el texto del log."""
        r, n = self.correr("texto", "texto", "verde", REINTENTOS="2")
        self.assertNotIn("la plataforma cortó el intento", r.stdout + r.stderr)
        self.assertEqual(n, 2)

    def test_el_prefijo_a_mitad_de_linea_no_es_opencode(self):
        """[G2, 5ª vuelta] Un comando que imprime el prefijo de color después de otro texto."""
        r, n = self.correr("medio", "medio", "verde", REINTENTOS="2")
        self.assertNotIn("la plataforma cortó el intento", r.stdout + r.stderr)
        self.assertEqual(n, 2)

    def test_las_lineas_del_arnes_despues_del_error_no_son_trabajo(self):
        r, n = self.correr("arnes", "verde", REINTENTOS="1")
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-2000:])
        self.assertEqual(n, 2)

    def test_un_aviso_despues_del_error_cobra_el_intento(self):
        """[G2, 6ª vuelta] `⊘` lo puede escribir el agente: no se ignora (límite declarado)."""
        r, n = self.correr("aviso", "aviso", "verde", REINTENTOS="2")
        self.assertNotIn("la plataforma cortó el intento", r.stdout + r.stderr)
        self.assertEqual(n, 2)

    def test_los_cortes_tienen_tope(self):
        r, n = self.correr(*["corte"] * 5, REINTENTOS="2", CORTES_MAX="3")
        salida = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0, salida[-2500:])
        self.assertEqual(n, 4)
        self.assertIn("Cortadas por la plataforma", salida)

    def test_con_la_maquina_dormida_el_corte_no_gasta_el_tope(self):
        """Tandas 15 y 16: la laptop viajó cerrada y los cortes de la noche agotaron el tope sin
        que nada fallara despierto. Si la máquina se durmió durante la ronda, el corte se repite
        sin contar."""
        r, n = self.correr(*["corte"] * 5, "verde", REINTENTOS="2", CORTES_MAX="3",
                           METODO_SLEEPTIME_CMD="echo '{ sec = 9999999999, usec = 0 }'")
        salida = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, salida[-2500:])
        self.assertEqual(n, 6)
        self.assertIn("con la máquina dormida en el medio", salida)
        self.assertNotIn("Cortadas por la plataforma", salida)

    def test_un_sueno_anterior_a_la_ronda_no_cuenta(self):
        """El par: el último sueño es de antes de la ronda, así que el tope corta como siempre."""
        r, n = self.correr(*["corte"] * 5, REINTENTOS="2", CORTES_MAX="3",
                           METODO_SLEEPTIME_CMD="echo '{ sec = 1, usec = 0 }'")
        salida = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0, salida[-2500:])
        self.assertEqual(n, 4)
        self.assertNotIn("dormida", salida)

    def test_un_permiso_denegado_no_es_un_corte(self):
        """El permiso no cambia solo: cuenta como intento, no como corte de un tercero."""
        r, n = self.correr("permiso", "permiso", "verde", REINTENTOS="2")
        salida = r.stdout + r.stderr
        self.assertNotIn("la plataforma cortó el intento", salida)
        self.assertEqual(n, 2)

    def test_un_rojo_de_la_tarea_sigue_gastando_intentos(self):
        r, n = self.correr("rojo", "rojo", "verde", REINTENTOS="2")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(n, 2)


if __name__ == "__main__":
    unittest.main()


class TestElReintentandoSoloSiQuedaUnaVuelta(unittest.TestCase):
    """En la última vuelta decía «falló por otra cosa, reintentando» y la etapa se detenía en la
    línea siguiente (clasificados-v2, T04, 2026-12-25): el log prometía un intento que no venía."""

    setUp = TestElCorteDelEjecutorNoEsDeLaTarea.setUp
    correr = TestElCorteDelEjecutorNoEsDeLaTarea.correr

    def test_en_la_ultima_vuelta_no_promete_otro_intento(self):
        r, n = self.correr("rojo", "rojo2", REINTENTOS="2")
        salida = r.stdout + r.stderr
        self.assertEqual(n, 2, salida[-2500:])
        self.assertNotIn("reintentando", salida)
        self.assertIn("no quedan reintentos", salida)

    def test_si_queda_una_vuelta_lo_dice(self):
        r, n = self.correr("rojo", "rojo2", "verde", REINTENTOS="3")
        salida = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, salida[-2500:])
        self.assertIn("falló por otra cosa, reintentando", salida)
        self.assertNotIn("no quedan reintentos", salida)
