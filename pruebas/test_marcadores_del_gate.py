"""Los marcadores del gate se leen en la salida del gate, no en lo que el agente leyó.

Tanda 9, ola 1, brazo UU, T06a (2026-12-13): el ejecutor hizo `cat scripts/gate.sh`, el código
fuente quedó en su parte del log con el literal ENTORNO_MOVIDO, y `correr-plan.sh` diagnosticó
«el entorno se movió» sobre un rojo de mutantes. Así la tarea se quedaba sin reintento.
"""
import os
import subprocess
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMUN = os.path.join(RAIZ, "scripts", "_comun.sh")

FUENTE = ('      echo "     ENTORNO_MOVIDO — la base de datos del proyecto no está en el estado que la"\n'
          "        | head -2 | sed 's/^/     causa: /'\n")


def marcador(log, nombre):
    """Corre `parte_del_gate` sobre `log` y dice si aparece `nombre`."""
    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False, encoding="utf-8") as f:
        f.write(log)
    try:
        r = subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; '
                            f'parte_del_gate "$1" | grep -q "{nombre}"', "_", f.name])
        return r.returncode == 0
    finally:
        os.unlink(f.name)


class TestMarcadoresDelGate(unittest.TestCase):
    def test_el_codigo_fuente_que_leyo_el_agente_no_es_un_veredicto(self):
        log = ("=== T06a\n$ cat scripts/gate.sh\n" + FUENTE + "=== gate ===\n"
               "  ✗ sobreviven mutantes: TestX cubre esas líneas\nGATE ROJO (1 fallo/s)\n"
               "=== rc=1\n=== fin T06a\n")
        self.assertFalse(marcador(log, "ENTORNO_MOVIDO"))

    def test_el_marcador_que_emite_el_gate_si_cuenta(self):
        log = ("=== T05\n=== gate ===\n  ✗ rompiste tests que andaban\n"
               "     ENTORNO_MOVIDO — la base de datos del proyecto no está en el estado\n"
               "GATE ROJO (1 fallo/s)\n=== rc=1\n=== fin T05\n")
        self.assertTrue(marcador(log, "ENTORNO_MOVIDO"))

    def test_sin_gate_no_hay_marcador(self):
        self.assertFalse(marcador("=== T05\n" + FUENTE + "=== fin T05\n", "ENTORNO_MOVIDO"))


if __name__ == "__main__":
    unittest.main()
