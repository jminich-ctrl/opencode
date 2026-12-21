"""`cuota_agotada` (scripts/_comun.sh): una cuota agotada del proveedor no es un corte pasajero.

Entraba por `corte_de_plataforma` como cualquier `api_error` y `correr-plan.sh` la reintentaba con
espera hasta CORTES_MAX. Tomado de trellis (`provider_budget.py`, leído el 2026-12-21): se separa
del 429 suelto y para sin gastar intentos.
"""
import pathlib
import subprocess
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"


def es_cuota(texto):
    r = subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; cuota_agotada "$1"', "_", texto],
                       capture_output=True, text=True)
    return r.returncode == 0


class TestLaCuotaAgotadaNoEsUnCortePasajero(unittest.TestCase):
    def test_los_mensajes_de_saldo_y_limite_de_uso_son_cuota(self):
        for msg in ('{"message":"insufficient_quota: You exceeded your current quota","type":"api_error"}',
                    "Your credit balance is too low to access the API",
                    '{"error":{"type":"usage_limit_reached"}}'):
            with self.subTest(msg=msg):
                self.assertTrue(es_cuota(msg))

    def test_un_429_o_un_5xx_suelto_sigue_siendo_pasajero(self):
        """Par discriminante: si esto diera cuota, cada rate limit pararía la corrida."""
        for msg in ("Too Many Requests", "rate limit exceeded, retry in 20s",
                    # Gemini al tocar el límite por minuto (revisión G2 de Qwen):
                    "You exceeded your current quota, please check your plan. Quota exceeded for "
                    "metric: requests per minute. Please try again in 31s.",
                    "insufficient_quota: tokens per minute, try again in 2s",
                    '{"message":"Service Unavailable","type":"api_error"}', "ECONNRESET"):
            with self.subTest(msg=msg):
                self.assertFalse(es_cuota(msg))

    def test_el_runner_la_mira_antes_de_contar_el_corte(self):
        s = (RAIZ / "scripts" / "correr-plan.sh").read_text()
        i = s.index('cuota_agotada "$err"')
        self.assertLess(i, s.index("cortes=$((cortes+1))"), "antes de gastar un corte")
        self.assertIn('CAIDAS+=("$t")', s[i:i + 500], "y para la tarea como caída, no como suya")

    def test_el_autor_de_tests_tampoco_la_reintenta(self):
        """Auditoría del juez (2026-12-21): la regla vivía en correr-plan.sh y no en su hermano.
        escribir-tests.sh reintentaba la cuota hasta CORTES_MAX con 60 s de espera cada vez."""
        s = (RAIZ / "scripts" / "escribir-tests.sh").read_text()
        self.assertIn('if cuota_agotada "$ERROR_PLAT"; then CUOTA_AGOTADA=1; fi', s)
        i = s.index('[ "${CUOTA_AGOTADA:-0}" = 1 ] && { por_cuota; break; }')
        self.assertLess(i, s.index("cortes=$((cortes+1))", i), "antes de gastar un corte, y corta")
        j = s.index("por_cuota() {")
        bloque = s[j:s.index("\n}\n", j)]
        self.assertIn("plataforma-$id", bloque, "con la marca: correr-todo no culpa a los tests")
        # Y se apaga al leerla: prendida, la tarea siguiente heredaba «cuota agotada» (G2 de Qwen).
        self.assertIn("CUOTA_AGOTADA=0", bloque)
        self.assertIn("{ por_cuota; break; }", s[i:i + 60], "y corta la tarea")


if __name__ == "__main__":
    unittest.main()
