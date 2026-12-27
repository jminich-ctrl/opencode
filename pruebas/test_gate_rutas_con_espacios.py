"""El gate no juzga bien rutas con espacios: tiene que decirlo en rojo, no juzgar mal callado.

Revisión G2 de Codex (2026-12-12): declarar `src/mi modulo.py` daba los permisos `src/` y
`modulo.py`, y eso habilitaba cambiar cualquier archivo de `src/`.
"""
import unittest

import test_metodo as tm


class TestGateRutasConEspacios(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()
        self.addCleanup(self.p.tirar)

    def test_declarar_una_ruta_con_espacios_es_rojo_y_no_un_alcance_ancho(self):
        self.p.declarar("src/mi modulo.py")     # commiteado, como lo deja el plan
        (self.p.dir / "src" / "ajeno.py").write_text("X = 1\n")
        r = self.p.gate("T01")
        self.assertNotEqual(0, r.returncode, r.stdout)
        self.assertIn("hay rutas con espacios", r.stdout)
        self.assertIn("src/mi modulo.py", r.stdout)

    def test_cambiar_un_archivo_con_espacios_es_rojo(self):
        (self.p.dir / "src" / "otro modulo.py").write_text("X = 1\n")
        r = self.p.gate("T01")
        self.assertNotEqual(0, r.returncode, r.stdout)
        self.assertIn("→ src/otro modulo.py", r.stdout)

    def test_sin_espacios_no_dice_nada(self):
        self.p.implementar()
        r = self.p.gate("T01")
        self.assertNotIn("rutas con espacios", r.stdout)


if __name__ == "__main__":
    unittest.main()
