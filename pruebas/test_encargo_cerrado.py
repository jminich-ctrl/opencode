"""T05 del plan de ajuste: G0 rechaza un OBJETIVO con decisiones sin cerrar.

El caso real: el OBJETIVO de la fase 2 del sitio de clasificados pasó G0 con «Decisiones
cerradas: Pendientes de la revisión de G0» (experimentos/preregistro-tanda3-ta.md).
"""
import os
import subprocess
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(RAIZ, "scripts", "decisiones_abiertas.py")

PLAN = """# Plan

## Decisiones abiertas

Ninguna.

## Tareas

| # | Tarea | Depende de | Archivos | Estado |
|---|---|---|---|---|
| T05 | algo | — | src/a.py | pendiente |
"""

FASE2 = """# Clasificados

## Requisitos

- `publicar` — publicar un aviso.

## Decisiones cerradas

Pendientes de la revisión de G0.

## Catálogo navegable

Quiero un sitio fácil de usar.
"""

FASE3 = """# Clasificados

## Decisiones cerradas

Cerradas por la persona dueña del producto el 2026-12-10, antes de la fase 3.

- **Precio en pesos.** Se muestra como `$ 15.000,50`.
- **El formulario conserva lo escrito.** El 400 vuelve a mostrar lo escrito; nada queda pendiente.
"""


class TestEncargoCerrado(unittest.TestCase):
    def correr(self, objetivo):
        """Corre el chequeo sobre un plan con una tarea pendiente y el OBJETIVO dado (o ninguno)."""
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "PLAN.md"), "w", encoding="utf-8") as f:
                f.write(PLAN)
            if objetivo is not None:
                with open(os.path.join(d, "OBJETIVO.md"), "w", encoding="utf-8") as f:
                    f.write(objetivo)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "PLAN.md")],
                               capture_output=True, text=True, timeout=30)
            return r.returncode, r.stdout

    def test_el_objetivo_de_la_fase_2_no_pasa(self):
        """[C2] «Pendientes de la revisión de G0» es un encargo sin cerrar."""
        rc, sal = self.correr(FASE2)
        self.assertEqual(rc, 1)
        self.assertIn("decisiones sin cerrar", sal)
        self.assertIn("Pendientes de la revisión de G0", sal)

    def test_el_objetivo_de_la_fase_3_pasa(self):
        """[C2] Viñetas cerradas pasan, aunque una viñeta diga «pendiente» en su texto."""
        rc, sal = self.correr(FASE3)
        self.assertEqual(rc, 0, sal)

    def test_sin_seccion_no_pasa(self):
        """[C3] Un encargo sin «## Decisiones cerradas» es un encargo sin cerrar."""
        rc, sal = self.correr("# X\n\n## Requisitos\n\n- `a` — b\n")
        self.assertEqual(rc, 1)
        self.assertIn("no tiene «## Decisiones cerradas»", sal)

    def test_seccion_vacia_no_pasa(self):
        """[C2] La sección vacía no cierra nada."""
        rc, sal = self.correr("# X\n\n## Decisiones cerradas\n\n## Otra\n\ntexto\n")
        self.assertEqual(rc, 1)
        self.assertIn("vacía", sal)

    def test_pendiente_en_una_vineta_partida_no_dispara(self):
        """[C2] La continuación sangrada de una viñeta es parte de la decisión, no prosa."""
        rc, sal = self.correr("# X\n\n## Decisiones cerradas\n\n- **Pagos.** Fuera del alcance; queda\n"
                              "  pendiente para la fase 4.\n")
        self.assertEqual(rc, 0, sal)

    def test_una_palabra_que_contiene_pendiente_no_dispara(self):
        """[C2] «independiente» no es «pendiente»."""
        rc, sal = self.correr("# X\n\n## Decisiones cerradas\n\nCada decisión es independiente.\n\n"
                              "- **A.** Sí.\n")
        self.assertEqual(rc, 0, sal)

    def test_un_encargo_explicito_que_no_existe_no_pasa(self):
        """[C1] Si se nombra un OBJETIVO y no está, no se mira «nada» en silencio."""
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "PLAN.md"), "w", encoding="utf-8") as f:
                f.write(PLAN)
            r = subprocess.run([sys.executable, SCRIPT, os.path.join(d, "PLAN.md"),
                                os.path.join(d, "NO-ESTA.md")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("no existe el encargo", r.stdout)

    def test_sin_objetivo_se_comporta_como_antes(self):
        """[C1][C4] Sin OBJETIVO.md junto al plan, sólo mira el plan: sin decisiones abiertas, 0."""
        rc, sal = self.correr(None)
        self.assertEqual(rc, 0, sal)


if __name__ == "__main__":
    unittest.main()
