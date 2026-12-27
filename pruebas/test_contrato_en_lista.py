"""El cruce de imports de `coherencia.py` lee el `def` del contrato también cuando va en una
lista, entre comillas invertidas.

Medido el 2026-12-22 (clasificados, desde cero): el planificador escribió los contratos así

    - `def guardar(aviso)` — guarda el aviso en disco …

y el cruce sólo aceptaba `def` al principio de la línea. Los imports de esas funciones salían
como «no lo declara el contrato de ninguna tarea» —un rojo que acusa al sujeto equivocado— y el
plan quedó en punto muerto después de 5 vueltas. Se corre el script real contra un proyecto
armado; el par es el mismo proyecto sin el `def`, que tiene que seguir siendo rojo.
"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COHERENCIA = RAIZ / "scripts" / "coherencia.py"

PROVEE = ("# T01 — Datos\n\n**Estado:** pendiente\n**Depende de:** —\n"
          "**Archivos que podés tocar:** src/datos/avisos.py\n**Prohibido tocar:** Ninguno\n\n"
          "## Objetivo\n\nGuardar.\n\n## Contrato\n\n`from src.datos.avisos import guardar`\n\n"
          "{linea}\n\n## Terminado cuando\n\n- [ ] anda\n")
CONSUME = ("# T02 — Servicio\n\n**Estado:** pendiente\n**Depende de:** T01\n"
           "**Archivos que podés tocar:** src/servicios/avisos.py\n**Prohibido tocar:** Ninguno\n\n"
           "## Objetivo\n\nPublicar.\n\n## Contrato\n\n`from src.datos.avisos import guardar`\n\n"
           "- `def publicar(aviso)` — valida y guarda.\n\n## Terminado cuando\n\n- [ ] anda\n")


class TestElDefEnUnaListaEsUnaDeclaracion(unittest.TestCase):
    def coherencia(self, linea):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            subprocess.run(["git", "init", "-q", str(d)], check=True)
            (d / "tareas").mkdir()
            (d / "tareas" / "T01-datos.md").write_text(PROVEE.format(linea=linea))
            (d / "tareas" / "T02-servicio.md").write_text(CONSUME)
            (d / "PLAN.md").write_text(
                "# Plan\n\n| # | Tarea | Depende de | Archivos | Estado |\n|---|---|---|---|---|\n"
                "| T01 | Datos | — | `src/datos/avisos.py` | pendiente |\n"
                "| T02 | Servicio | T01 | `src/servicios/avisos.py` | pendiente |\n")
            r = subprocess.run([sys.executable, "-I", str(COHERENCIA)], cwd=d, capture_output=True,
                               text=True, env={"PATH": "/usr/bin:/bin", "PROYECTO": "."},
                               timeout=60)
            sal = r.stdout + r.stderr
            # Que el juez haya corrido: un «no se verificó» no dice nada de ningún lado del par.
            self.assertNotIn("NO se verificó", sal, sal)
            return sal

    def test_un_def_en_lista_entre_comillas_invertidas_provee_el_simbolo(self):
        sal = self.coherencia("- `def guardar(aviso)` — guarda el aviso en disco.")
        self.assertNotIn("importa `guardar`", sal, sal)
        self.assertIn("✓", sal, sal)

    def test_el_bloque_sangrado_de_la_plantilla_sigue_valiendo(self):
        sal = self.coherencia("    def guardar(aviso):\n        \"\"\"Guarda.\"\"\"")
        self.assertNotIn("importa `guardar`", sal, sal)

    def test_el_par_sin_el_def_sigue_siendo_rojo(self):
        sal = self.coherencia("- guarda el aviso en disco, sin decir con qué función.")
        self.assertIn("importa `guardar` de `src.datos.avisos`", sal, sal)

    def test_la_palabra_def_en_prosa_no_declara_nada(self):
        """Con el paréntesis: «la def guardar es…» no es una firma."""
        sal = self.coherencia("- la def guardar es la que persiste.")
        self.assertIn("importa `guardar` de `src.datos.avisos`", sal, sal)

    def test_lo_que_no_es_una_funcion_se_entrega_con_su_import_explicado(self):
        """Medido el 2026-12-27: «- `from src.rutas.avisos import app` — la aplicación WSGI» en la
        tarea que escribe ese archivo era «no lo declara el contrato de ninguna tarea», siete
        vueltas. Una aplicación o una constante no tienen `def` que escribir."""
        for explica in ("el almacén de avisos.", "`python3 -m src.datos` lo arranca."):
            with self.subTest(explica=explica):
                sal = self.coherencia(f"- `from src.datos.avisos import guardar` — {explica}")
                self.assertNotIn("importa `guardar`", sal, sal)
                self.assertIn("✓", sal, sal)
        # La raya sola no explica nada, ni aunque abajo venga otro ítem.
        self.assertIn("importa `guardar`",
                      self.coherencia("- `from src.datos.avisos import guardar` —\n- otra cosa"))

    def test_el_import_explicado_de_un_modulo_AJENO_no_entrega_nada(self):
        """El que consume también explica para qué: eso no lo vuelve el proveedor."""
        sal = self.coherencia("- `from src.otro.lado import guardar` — el almacén de avisos.")
        self.assertIn("importa `guardar` de `src.datos.avisos`", sal, sal)

    def test_una_clase_en_lista_provee_el_simbolo(self):
        sal = self.coherencia("- `class guardar:` — `def __init__(self, ruta: str)`.")
        self.assertNotIn("importa `guardar`", sal, sal)
        self.assertIn("✓", sal, sal)
        self.assertIn("importa `guardar`", self.coherencia("- es de la class guardar que persiste."),
                      "la palabra en prosa no declara nada")

    def test_lo_que_una_tarea_entrega_no_lo_espera_de_la_que_viene_despues(self):
        """Medido el 2026-12-27 (gastos): T04 vuelve sobre el archivo de T02 y depende de ella; el
        rojo le pedía a T02 depender de T04. El par: si T02 NO lo declara, lo entrega sólo la otra."""
        def orden(linea):
            with tempfile.TemporaryDirectory() as d:
                d = pathlib.Path(d)
                subprocess.run(["git", "init", "-q", str(d)], check=True)
                (d / "tareas").mkdir()
                primera = PROVEE.format(linea=linea)
                despues = (PROVEE.format(linea="- `def guardar(aviso)` — rechaza los repetidos.")
                           .replace("# T01", "# T02").replace("**Depende de:** —", "**Depende de:** T01"))
                (d / "tareas" / "T01-datos.md").write_text(primera)
                (d / "tareas" / "T02-errores.md").write_text(despues)
                (d / "PLAN.md").write_text(
                    "# Plan\n\n| # | Tarea | Depende de | Archivos | Estado |\n|---|---|---|---|---|\n"
                    "| T01 | Datos | — | `src/datos/avisos.py` | pendiente |\n"
                    "| T02 | Errores | T01 | `src/datos/avisos.py` | pendiente |\n")
                r = subprocess.run([sys.executable, "-I", str(COHERENCIA)], cwd=d, capture_output=True, text=True,
                                   env={"PATH": "/usr/bin:/bin", "PROYECTO": "."}, timeout=60)
                return r.stdout + r.stderr
        self.assertNotIn("orden:", orden("- `def guardar(aviso)` — guarda el aviso."))
        self.assertIn("orden: T01 importa `guardar`", orden("- guarda, sin decir con qué función."))

    def test_el_rojo_dice_quien_lo_escribe_y_como_declararlo(self):
        sal = self.coherencia("- guarda el aviso en disco, sin decir con qué función.")
        self.assertIn("Ese archivo lo escribe T01: declaralo en su `## Contrato`", sal, sal)
        self.assertIn("`def guardar(…)`", sal, sal)
        self.assertIn("«- `from src.datos.avisos import guardar` — qué es»", sal, sal)


SERVICIO = ("# T02 — Servicio\n\n**Estado:** pendiente\n**Depende de:** —\n"
            "**Archivos que podés tocar:** src/servicios/avisos.py\n**Prohibido tocar:** Ninguno\n\n"
            "## Objetivo\n\nListar.\n\n## Contrato\n\n"
            "`from {modulo} import listar_avisos`\n\n"
            "- `def listar_avisos() -> list` — los avisos.\n\n## Terminado cuando\n\n- [ ] anda\n")
RUTA = ("# T03 — Ruta\n\n**Estado:** pendiente\n**Depende de:** T02\n"
        "**Archivos que podés tocar:** src/rutas/avisos.py\n**Prohibido tocar:** Ninguno\n\n"
        "## Objetivo\n\nExponer.\n\n## Contrato\n\n`from src.rutas.avisos import listar_avisos`\n\n"
        "- `def listar_avisos()` — el endpoint.\n\n## Terminado cuando\n\n- [ ] anda\n")


class TestDosFuncionesConElMismoNombreEnModulosDistintos(unittest.TestCase):
    """2026-12-22 (clasificados): T02 escribe `listar_avisos` en servicios y T03 otra
    `listar_avisos` en rutas. El cruce de orden las tomaba por la misma y acusaba a T02 de
    importar algo «que entrega T03»: era su propia función."""

    def coherencia(self, modulo):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            subprocess.run(["git", "init", "-q", str(d)], check=True)
            (d / "tareas").mkdir()
            (d / "tareas" / "T02-servicio.md").write_text(SERVICIO.format(modulo=modulo))
            (d / "tareas" / "T03-ruta.md").write_text(RUTA)
            (d / "PLAN.md").write_text("# Plan\n")
            r = subprocess.run([sys.executable, "-I", str(COHERENCIA)], cwd=d, capture_output=True,
                               text=True, env={"PATH": "/usr/bin:/bin", "PROYECTO": "."},
                               timeout=60)
            sal = r.stdout + r.stderr
            self.assertNotIn("NO se verificó", sal, sal)
            return sal

    def test_importar_la_propia_no_es_depender_de_la_otra(self):
        sal = self.coherencia("src.servicios.avisos")
        self.assertNotIn("orden: T02", sal, sal)

    def test_el_par_que_importa_la_de_la_otra_sigue_siendo_rojo(self):
        sal = self.coherencia("src.rutas.avisos")
        self.assertIn("orden: T02 importa `listar_avisos` de `src.rutas.avisos`, que entrega T03", sal, sal)


if __name__ == "__main__":
    unittest.main()
