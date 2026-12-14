"""T04 del plan de ajuste: un chequeo que no pudo correr da rojo (METODO.md §0).

Sólo queda en ⊘ lo que está en VACIOS_LEGITIMOS de plantillas/gate.sh. Usa el proyecto de
juguete de la suite del método (`Proyecto` de test_metodo.py), que copia la plantilla.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases


class TestVacioEsRojo(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()

    def tearDown(self):
        self.p.tirar()

    def test_un_chequeo_que_no_pudo_correr_da_rojo(self):
        """[C1] Sin «Archivo: …, clase …» el gate no sabe qué suite correr: antes ⊘ y verde."""
        self.p.escribir_tarea("T01", "src/cosa.py")
        t = self.p.dir / "tareas" / "T01-cosa.md"
        t.write_text(t.read_text().split("## Tests")[0])
        # Ni en la tabla de tests del plan: desde la genericidad m5 el gate también la lee ahí.
        plan = self.p.dir / "PLAN.md"
        if plan.exists():
            plan.write_text(plan.read_text().replace("| T01 | tests/test_cosa.py | TestCosa |\n", ""))
        self.p.git("add -A"); self.p.git('commit -qm "sin test declarado"')
        self.p.implementar()
        r = self.p.gate("T01")
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("✗ ⊘ no declarado como legítimo: la tarea no declara", r.stdout)

    def test_un_vacio_legitimo_sigue_verde_y_nombrado(self):
        """[C2][C4] Un archivo nuevo no se puede revertir: ⊘ de la lista, verde, con su nombre."""
        self.p.implementar()
        r = self.p.gate("T01")
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("  ⊘ archivos nuevos (no existían en HEAD): nada que revertir", r.stdout)
        self.assertIn("GATE VERDE — con ", r.stdout)
        self.assertNotIn("no declarado como legítimo", r.stdout)

    def test_un_tope_de_mutante_invalido_no_sale_verde(self):
        """[C1] mutar.py sale 2 con TOPE_MUTANTE bajo el piso: es configuración, no «nada que
        mutar» (revisión G2 de Codex: antes salía ⊘ legítimo y verde)."""
        self.p.implementar()
        r = tm.correr("bash scripts/gate.sh", self.p.dir, TAREA="T01", TOPE_MUTANTE="0.01")
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("✗ ⊘ no declarado como legítimo: mutar.py no pudo decidir", r.stdout)

    def test_una_tarea_sin_py_no_da_rojo_por_imports(self):
        """[C2] Sin .py en la tarea, los imports no tienen qué cruzar: ⊘ legítimo, no rojo."""
        self.p.declarar("docs/nota.md")
        (self.p.dir / "docs").mkdir()
        (self.p.dir / "docs" / "nota.md").write_text("una nota\n")
        r = self.p.gate("T01")
        self.assertNotIn("no declarado como legítimo: los imports", r.stdout, r.stdout[-1500:])
        self.assertIn("\n  ⊘ no hay archivos .py que cruzar", r.stdout, r.stdout[-1500:])

    def test_un_vacio_inventado_no_se_cuela_en_verde(self):
        """[C3] Un `vacuo` con un motivo fuera de la lista es rojo con ese mensaje."""
        g = self.p.dir / "scripts" / "gate.sh"
        texto = g.read_text()
        ancla = "testigo() {"
        self.assertIn(ancla, texto)
        i = texto.index("\n", texto.index(ancla)) + 1
        g.write_text(texto[:i] + 'vacuo "un motivo inventado para la prueba"\n' + texto[i:])
        self.p.implementar()
        r = self.p.gate("T01")
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("  ✗ ⊘ no declarado como legítimo: un motivo inventado para la prueba",
                      r.stdout)
        self.assertNotIn("  ⊘ un motivo inventado", r.stdout,
                         "si se imprime como ⊘ y se cuenta como ✗, el veredicto no cuadra")


if __name__ == "__main__":
    unittest.main()
