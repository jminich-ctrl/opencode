"""La ficha de cierre de una tarea integrada (bitácora de Adolfo, 21/12): por qué, qué se hizo,
a qué afecta, la salida real de la verificación y cómo revertirla."""
import os
import pathlib
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
       "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l", "PROYECTO": "."}


class TestLaFichaDeCierre(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-ficha-")
        self.dir = pathlib.Path(self.tmp.name).resolve() / "proyecto"
        (self.dir / "tareas").mkdir(parents=True)
        (self.dir / "src").mkdir()
        (self.dir / "tareas" / "T01-contar.md").write_text(
            "# T01 — Contar palabras\n\n## Objetivo\n\nQue el usuario sepa cuántas palabras tiene su texto.\n\n"
            "## Alcance\n\nNada de idiomas.\n")
        (self.dir / "src" / "viejo.py").write_text("x = 1\n")
        self.git("init", "-q", "-b", "main"); self.git("add", "-A"); self.git("commit", "-qm", "base")
        # Un cambio del tronco anterior a la tarea: no es de la tarea y no la afecta.
        (self.dir / "src" / "viejo.py").write_text("x = 2\n")
        self.git("commit", "-qam", "Otro cambio del tronco")
        self.git("checkout", "-qb", "tarea/T01")
        (self.dir / "src" / "contar.py").write_text("def contar(t):\n    return len(t.split())\n")
        self.git("add", "-A"); self.git("commit", "-qm", "Contar palabras con split")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "Integrar T01", "tarea/T01")
        self.log = pathlib.Path(self.tmp.name) / "tarea.log"
        self.log.write_text("=== T01\nel agente dice GATE VERDE\n=== gate ===\n\033[92m✓ 3 tests pasan\033[0m\n"
                            "GATE VERDE\n=== rc=0\n=== fin T01 · hoy\n")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.dir, capture_output=True, text=True, env=ENV, check=True).stdout

    def ficha(self):
        r = subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; ubicar_proyecto; '
                            f'escribir_ficha T01 HEAD "{self.log}" "tronco verde después de T01"'],
                           cwd=self.dir, capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn(".metodo/fichas/T01.md", r.stdout)
        return (self.dir / ".metodo" / "fichas" / "T01.md").read_text()

    def seccion(self, texto, titulo):
        return texto.split(f"## {titulo}\n", 1)[1].split("\n## ", 1)[0]

    def test_trae_el_porque_de_la_tarea(self):
        f = self.ficha()
        self.assertIn("# Ficha de cierre — T01 — Contar palabras", f)
        porque = self.seccion(f, "Por qué")
        self.assertIn("cuántas palabras tiene su texto", porque)
        self.assertNotIn("Nada de idiomas", f, "sólo el objetivo, no el resto de la tarea")

    def test_dice_que_se_hizo_y_a_que_afecta(self):
        f = self.ficha()
        hizo = self.seccion(f, "Qué se hizo")
        self.assertIn("- Contar palabras con split", hizo)
        self.assertNotIn("Otro cambio del tronco", hizo, "los commits del tronco no son de la tarea")
        afecta = self.seccion(f, "Afecta a")
        self.assertIn("- A\tsrc/contar.py", afecta)
        self.assertNotIn("viejo.py", afecta, "lo que la tarea no tocó no la afecta")

    def test_la_verificacion_es_la_del_gate_y_no_la_del_agente(self):
        v = self.seccion(self.ficha(), "Verificación (salida real)")
        self.assertIn("Gate de la tarea: VERDE.", v)
        self.assertIn("✓ 3 tests pasan", v)
        self.assertNotIn("\033[", v, "sin los colores")
        self.assertNotIn("el agente dice", v, "lo que dijo el agente no es verificación")
        self.assertIn("Tronco después del merge: tronco verde después de T01", v)

    def test_trae_el_comando_para_revertir_el_merge(self):
        sha = self.git("rev-parse", "HEAD").strip()
        self.assertIn(f"git revert -m 1 {sha}", self.seccion(self.ficha(), "Cómo revertir"))

    def test_el_comando_de_revertir_deshace_la_tarea(self):
        """No basta con que esté escrito: corrido, se lleva lo que la tarea agregó."""
        cmd = self.seccion(self.ficha(), "Cómo revertir").split("```\n")[1].strip()
        subprocess.run(cmd.split(), cwd=self.dir, env=ENV, check=True, capture_output=True,
                       input="", text=True)
        self.assertFalse((self.dir / "src" / "contar.py").exists())
        self.assertTrue((self.dir / "src" / "viejo.py").exists())

    def test_un_commit_suelto_se_revierte_sin_m(self):
        """G2 de Qwen: con un fast-forward no hay merge, y `revert -m 1` fallaría."""
        (self.dir / "src" / "suelto.py").write_text("y = 1\n")
        self.git("add", "-A"); self.git("commit", "-qm", "Un commit suelto")
        f = self.ficha()
        sha = self.git("rev-parse", "HEAD").strip()
        self.assertIn(f"git revert {sha}", f)
        self.assertNotIn("revert -m 1", f)
        self.assertIn("- Un commit suelto", self.seccion(f, "Qué se hizo"))
        self.assertIn("src/suelto.py", self.seccion(f, "Afecta a"))

    def test_sin_veredicto_se_dice_y_no_queda_en_blanco(self):
        self.log.write_text("el agente trabajó y el gate nunca cerró\n")
        self.assertIn("Gate de la tarea: ⊘ sin veredicto", self.ficha())

    def test_sin_archivo_de_tarea_no_culpa_a_la_seccion(self):
        (self.dir / "tareas" / "T01-contar.md").unlink()
        f = self.ficha()
        self.assertIn("⊘ no encontré tareas/T01-*.md.", f)
        self.assertNotIn("no tiene sección", f)

    def test_integrar_la_escribe_antes_de_limpiar_el_worktree(self):
        """Forma: marcar_hecha_y_limpiar se lleva el worktree y con él el log del gate."""
        s = (RAIZ / "scripts" / "integrar.sh").read_text()
        self.assertIn('escribir_ficha "$id" HEAD "$log"', s)
        tramo = s[s.index('escribir_ficha "$id" HEAD'):]
        self.assertLess(tramo.index("marcar_hecha_y_limpiar"), tramo.index("integradas+="))


if __name__ == "__main__":
    unittest.main()
