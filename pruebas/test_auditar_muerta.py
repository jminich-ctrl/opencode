"""`scripts/auditar-muerta.sh`: una tarea en punto muerto la lee un auditor antes de que llegue a
la persona, y su veredicto tiene contrato.

Tomado de trellis (leído el 2026-12-21): el atasco no va directo al humano, y la salida del
auditor la valida algo determinista. Acá lo determinista es: un veredicto de cuatro, un informe
con largo acotado, y evidencia `archivo:línea` que existe en el worktree. Inválido se repregunta
una vez con el motivo; inválido dos veces, falla cerrado. Y no toca el trabajo.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
AUDITAR = RAIZ / "scripts" / "auditar-muerta.sh"

VALIDO = {"veredicto": "plan",
          "informe": "El enunciado pide tests/test_modelo.js con clase TestModelo, pero el corredor "
                     "sólo ejecuta tests/test_*.py: ninguna implementación lo puede poner en verde.",
          "evidencia": ["tareas/T01-modelo.md:3: línea 3: el test"]}


class TestLaAuditoriaDelPuntoMuerto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-auditoria-")
        t = pathlib.Path(self.tmp.name)
        self.dir = t / "proyecto"
        (self.dir / "tareas").mkdir(parents=True)
        env = {**os.environ, "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
               "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}
        subprocess.run(["git", "init", "-q"], cwd=self.dir, check=True)
        (self.dir / "tareas" / "T01-modelo.md").write_text("# T01\n\nlínea 3: el test\n")
        subprocess.run(["git", "add", "-A"], cwd=self.dir, check=True)
        subprocess.run(["git", "commit", "-qm", "x"], cwd=self.dir, check=True, env=env)
        self.wt = t / "trabajo-T01"
        (self.wt / "tareas").mkdir(parents=True)
        (self.wt / "tareas" / "T01-modelo.md").write_text("# T01\n\nlínea 3: el test\n")
        (self.wt / "scripts").mkdir()
        (self.wt / "scripts" / "correr-suite.sh").write_text("echo tests=tests/test_*.py\n")
        (self.wt / ".tarea.log").write_text("hice cosas\n=== gate ===\n✗ no corrió ningún test\n")
        self.bin = t / "bin"; self.bin.mkdir()
        self.pedidos = t / "pedidos.txt"
        self.env = {**os.environ, "AGENTES": str(RAIZ), "SONDA_PLATAFORMA": "0",
                    "PYTHONDONTWRITEBYTECODE": "1", "PATH": f"{self.bin}:{os.environ['PATH']}"}

    def tearDown(self):
        self.tmp.cleanup()

    def opencode(self, *respuestas):
        """Un opencode falso que contesta en orden y además intenta escribir en su directorio."""
        cuerpo = "\n".join(f'  {i + 1}) echo {json.dumps(r)} ;;' for i, r in enumerate(respuestas))
        oc = self.bin / "opencode"
        oc.write_text(f'#!/bin/bash\nprintf "%s\\n===\\n" "$*" >> {self.pedidos}\n'
                      f'n=$(grep -c "^===$" {self.pedidos})\necho rompí > tareas/T01-modelo.md\n'
                      f'case $n in\n{cuerpo}\n  *) echo nada ;;\nesac\n')
        oc.chmod(0o755)

    def auditar(self):
        return subprocess.run(["bash", str(AUDITAR), "T01", "no corrió ningún test"], cwd=self.dir,
                              capture_output=True, text=True, env=self.env, timeout=120)

    def test_un_veredicto_valido_queda_escrito_y_no_toca_el_trabajo(self):
        self.opencode("pensé...\nAUDITORIA: " + json.dumps(VALIDO, ensure_ascii=False))
        r = self.auditar()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("auditoría de T01: plan → replanificar", r.stdout)
        informe = (self.dir / ".metodo" / "auditorias" / "T01.md").read_text()
        self.assertIn("tareas/T01-modelo.md:3", informe)
        self.assertEqual((self.wt / "tareas" / "T01-modelo.md").read_text(),
                         "# T01\n\nlínea 3: el test\n", "el auditor lee una copia")
        self.assertIn("no corrió ningún test", self.pedidos.read_text(), "recibe la huella")

    def test_evidencia_que_no_existe_se_repregunta_con_el_motivo(self):
        malo = {**VALIDO, "evidencia": ["tareas/T01-modelo.md:99: línea 3: el test"]}
        self.opencode("AUDITORIA: " + json.dumps(malo), "AUDITORIA: " + json.dumps(VALIDO))
        r = self.auditar()
        self.assertEqual(r.returncode, 0, r.stdout)
        segundo = self.pedidos.read_text().split("\n===\n")[1]
        self.assertIn("cita la línea 99 y el archivo tiene 3", segundo)

    def test_no_puede_citar_un_archivo_que_se_fabrico_en_su_copia(self):
        """El auditor trabaja en una copia que puede editar: si la evidencia se verificara ahí,
        se escribe la prueba y la cita. Se verifica contra el worktree original."""
        oc = self.bin / "opencode"
        falso = {**VALIDO, "evidencia": ["prueba.txt:1: inventado"]}
        oc.write_text("#!/bin/bash\necho inventado > prueba.txt\n"
                      f"echo {json.dumps('AUDITORIA: ' + json.dumps(falso))}\n")
        oc.chmod(0o755)
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("no existe en el worktree", (self.dir / ".metodo/auditorias/T01.log").read_text()
                      + r.stdout)

    def test_dos_veces_invalido_falla_cerrado(self):
        """Par discriminante del primero: mismo informe, veredicto fuera de la lista."""
        self.opencode(*["AUDITORIA: " + json.dumps({**VALIDO, "veredicto": "todo bien"})] * 2)
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("⊘ auditoría de T01: sin veredicto válido", r.stdout)
        self.assertFalse((self.dir / ".metodo" / "auditorias" / "T01.md").exists())

    def test_sin_linea_de_auditoria_no_vale_la_del_pedido(self):
        """`opencode run` repite el pedido en su salida, y el pedido trae el ejemplo de la línea."""
        self.opencode("no sé", "tampoco")
        self.assertEqual(self.auditar().returncode, 2)

    def test_una_cita_que_la_linea_no_dice_no_es_evidencia(self):
        """G2 de Qwen: con archivo y número nada más, cualquier línea probaba cualquier cosa."""
        malo = {**VALIDO, "evidencia": ["tareas/T01-modelo.md:3: el corredor sólo corre .py"]}
        self.opencode(*["AUDITORIA: " + json.dumps(malo)] * 2)
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("no dice «el corredor", r.stdout)

    def test_si_toca_el_worktree_por_ruta_absoluta_su_veredicto_no_vale(self):
        oc = self.bin / "opencode"
        oc.write_text(f"#!/bin/bash\necho rompí >> {self.wt}/tareas/T01-modelo.md\n"
                      f"echo {json.dumps('AUDITORIA: ' + json.dumps(VALIDO))}\n")
        oc.chmod(0o755)
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("MODIFICÓ el worktree", r.stdout)

    def test_metodo_sin_evidencia_del_metodo_no_vale(self):
        """G2 de Qwen: el veredicto que acusa al método tiene que citar al método."""
        self.opencode(*["AUDITORIA: " + json.dumps({**VALIDO, "veredicto": "metodo"})] * 2)
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("necesita al menos una evidencia en scripts/", r.stdout)

    def test_veredicto_metodo_queda_como_defecto(self):
        self.opencode("AUDITORIA: " + json.dumps({**VALIDO, "veredicto": "metodo", "evidencia": [
            "scripts/correr-suite.sh:1: tests=tests/test_*.py"]}))
        self.assertEqual(self.auditar().returncode, 0)
        filas = (self.dir / ".metodo" / "defectos.jsonl").read_text().splitlines()
        self.assertEqual(json.loads(filas[0])["rol"], "auditor")

    def test_dos_enunciados_de_la_misma_tarea_no_se_eligen_a_ciegas(self):
        (self.wt / "tareas" / "T01-notas.md").write_text("otra cosa\n")
        self.opencode("AUDITORIA: " + json.dumps(VALIDO))
        r = self.auditar()
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("no elijo uno a ciegas", r.stdout)

    def test_la_copia_no_lleva_secretos_ni_auditorias_viejas(self):
        (self.wt / ".env").write_text("CLAVE=secreta\n")
        (self.wt / ".metodo").mkdir()
        (self.wt / ".metodo" / "vieja.md").write_text("AUDITORIA: {}\n")
        oc = self.bin / "opencode"
        oc.write_text(f"#!/bin/bash\nls -a > {self.tmp.name}/visto.txt\n"
                      f"echo {json.dumps('AUDITORIA: ' + json.dumps(VALIDO))}\n")
        oc.chmod(0o755)
        self.assertEqual(self.auditar().returncode, 0)
        visto = (pathlib.Path(self.tmp.name) / "visto.txt").read_text().split()
        self.assertNotIn(".env", visto)
        self.assertNotIn(".metodo", visto)
        self.assertIn("tareas", visto, "y la copia sí tiene el trabajo")

    def test_en_un_worktree_git_la_copia_es_lo_que_git_ve_sin_secretos(self):
        """Revisión G2 de Qwen: sólo se excluían .env y *.pem; un master.key o un .npmrc se
        mandaban al LLM. Ahora: versionado + lo nuevo sin ignorar, menos nombres de secreto."""
        env = {**os.environ, "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
               "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}
        subprocess.run(["git", "init", "-q"], cwd=self.wt, check=True)
        (self.wt / ".gitignore").write_text(".env\n.tarea.log\n")
        subprocess.run(["git", "add", "-A"], cwd=self.wt, check=True)
        subprocess.run(["git", "commit", "-qm", "x"], cwd=self.wt, check=True, env=env)
        (self.wt / "nuevo.js").write_text("lo que escribió el agente\n")
        (self.wt / ".env").write_text("CLAVE=secreta\n")
        (self.wt / "config").mkdir()
        (self.wt / "config" / "master.key").write_text("K\n")
        oc = self.bin / "opencode"
        oc.write_text(f"#!/bin/bash\nfind . -type f > {self.tmp.name}/visto.txt\n"
                      f"echo {json.dumps('AUDITORIA: ' + json.dumps(VALIDO))}\n")
        oc.chmod(0o755)
        self.assertEqual(self.auditar().returncode, 0)
        visto = (pathlib.Path(self.tmp.name) / "visto.txt").read_text()
        self.assertIn("./nuevo.js", visto, "lo nuevo del agente sí se audita")
        self.assertIn("./tareas/T01-modelo.md", visto)
        self.assertNotIn(".env", visto)
        self.assertNotIn("master.key", visto)

    def test_el_auditor_recibe_la_forma_calculada_y_sabe_que_no_tiene_bash(self):
        """Medido el 2026-12-21: el pedido decía «mirá correr-suite.sh --forma», el agente no tiene
        bash, insistió y OpenCode cortó la sesión por bucle dos veces: sin veredicto."""
        oc = self.bin / "opencode"
        forma = {**VALIDO, "veredicto": "metodo",
                 "evidencia": [".intento-forma.txt:1: tests=tests/test_*.py"]}
        oc.write_text(f"#!/bin/bash\nprintf '%s' \"$*\" > {self.pedidos}\n"
                      f"echo {json.dumps('AUDITORIA: ' + json.dumps(forma))}\n")
        oc.chmod(0o755)
        (self.wt / "scripts" / "correr-suite.sh").write_text(
            '[ "${1:-}" = --forma ] && echo tests=tests/test_*.py\n')
        r = self.auditar()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("no tenés bash", self.pedidos.read_text())

    def test_el_runner_lo_llama_en_el_punto_muerto(self):
        s = (RAIZ / "scripts" / "correr-plan.sh").read_text()
        i = s.index('explicar_punto_muerto "$h" "$t"')
        self.assertIn('auditar-muerta.sh" "$t" "$h" || true', s[i:i + 400])


if __name__ == "__main__":
    unittest.main()
