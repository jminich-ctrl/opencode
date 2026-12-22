"""Un archivo sin extensión también es un archivo del alcance.

Medido el 2026-12-22 en clasificados-v2: T01 declaraba
`**Archivos que podés tocar:** src/datos/avisos.py, .gitignore`, el arquitecto agregó `/datos/`
al `.gitignore` y el chequeo de alcance lo rechazó —«tocó archivos que no le corresponden a esta
etapa: .gitignore»— dos intentos seguidos. El lector de la lista pedía `.ext` o `/` al final, y
`.gitignore`, `Makefile` o `Dockerfile` no tienen ninguna de las dos: el veredicto acusaba al
sujeto de tocar justo lo que su tarea le daba.

El lector vivía en cuatro lugares (la plantilla del gate, sus dos copias y `escribir-tests.sh`).
Ahora el gate tiene `archivos_de_la_tarea` y el resto del método `rutas_de_la_lista` en
`_comun.sh`; este archivo cruza la CONDUCTA de los cuatro sobre el mismo corpus."""
import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"
GATES = [RAIZ / "plantillas" / "gate.sh"] + sorted(RAIZ.glob("ejemplo-*/scripts/gate.sh"))

# (campo declarado, rutas que tiene que dar)
CORPUS = [
    ("src/datos/avisos.py, .gitignore", ["src/datos/avisos.py", ".gitignore"]),
    ("`Makefile`, `src/a.py` (nuevo)", ["Makefile", "src/a.py"]),
    ("Dockerfile, frontend/src/", ["Dockerfile", "frontend/src/"]),
    ("src/a.py y src/b.py", ["src/a.py", "src/b.py"]),
    ("src/a.py (nuevo, vacío al principio)", ["src/a.py"]),
    ("`backend/app/main.py`.", ["backend/app/main.py"]),
    # El envoltorio se recorta, como hacía el `grep -o` viejo (G2 de Qwen, 2026-12-22): sin
    # eso la ruta pegada a un paréntesis o entre comillas latinas se perdía.
    ("(src/foo.py), «Makefile», 'src/b.py'", ["src/foo.py", "Makefile", "src/b.py"]),
]


def correr(cmd, cwd, **env):
    return subprocess.run(["bash", "-c", cmd], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **env})


def funcion(fuente, nombre):
    i = fuente.index(f"{nombre}() {{")
    return fuente[i:fuente.index("\n}", i) + 2]


class TestLasRutasSinExtension(unittest.TestCase):

    def del_gate(self, gate, campo):
        fuente = gate.read_text()
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "tareas").mkdir()
            (Path(d) / "tareas" / "T01-cosa.md").write_text(
                f"# T01\n\n**Archivos que podés tocar:** {campo}\n")
            script = (funcion(fuente, "campo_archivos") + "\n"
                      + funcion(fuente, "archivos_de_la_tarea") + "\narchivos_de_la_tarea\n")
            r = correr(script, d, TAREA="T01")
        self.assertEqual(r.returncode, 0, r.stderr)
        return sorted(r.stdout.split())

    def del_comun(self, campo):
        r = correr(f". {shlex.quote(str(SCRIPTS / '_comun.sh'))} >/dev/null 2>&1; "
                   f"printf '%s\\n' {shlex.quote(campo)} | rutas_de_la_lista", RAIZ)
        self.assertEqual(r.returncode, 0, r.stderr)
        return sorted(r.stdout.split())

    def test_los_gates_leen_los_archivos_sin_extension(self):
        self.assertGreaterEqual(len(GATES), 3, "esperaba la plantilla y dos copias")
        for gate in GATES:
            for campo, esperado in CORPUS:
                with self.subTest(gate=str(gate.relative_to(RAIZ)), campo=campo):
                    self.assertEqual(sorted(esperado), self.del_gate(gate, campo))

    def test_el_lector_del_arquitecto_es_el_mismo(self):
        for campo, esperado in CORPUS:
            with self.subTest(campo=campo):
                self.assertEqual(sorted(esperado), self.del_comun(campo))

    def test_la_nota_entre_parentesis_no_es_una_ruta(self):
        """El par: el primer-token-del-elemento acepta `Makefile`, pero no puede volver
        rutas las palabras de una nota ni las de la prosa del medio."""
        rutas = self.del_comun("src/a.py (nuevo), src/b.py y también algo")
        self.assertEqual(["src/a.py", "src/b.py"], rutas)

    def test_el_alcance_del_arquitecto_permite_lo_declarado_y_nada_parecido(self):
        """Las líneas de `escribir-tests.sh` que arman el patrón, ejecutadas: `.gitignore`
        declarado entra; `xgitignore` (el punto sin escapar era «cualquier carácter») y un
        `.gitignore` en otra carpeta no."""
        fuente = (SCRIPTS / "escribir-tests.sh").read_text()
        i = fuente.index('  RUTAS_OK="$(sed -n')
        j = fuente.index("\n", fuente.index('  PERMITIDOS="$(echo "$RUTAS_OK"', i))
        lineas = fuente[i:j]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "tareas").mkdir()
            (Path(d) / "tareas" / "T01-cosa.md").write_text(
                "**Archivos que podés tocar:** src/datos/avisos.py, .gitignore\n")
            script = (f". {shlex.quote(str(SCRIPTS / '_comun.sh'))} >/dev/null 2>&1\n"
                      "archivo=tareas/T01-cosa.md\n" + lineas + "\n"
                      'for f in .gitignore src/datos/avisos.py xgitignore src/.gitignore '
                      'src/datos/avisosXpy; do echo "$f" | grep -qE "^($PERMITIDOS)$" '
                      '&& echo "SI $f" || echo "NO $f"; done\n')
            r = correr(script, d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(["SI .gitignore", "SI src/datos/avisos.py", "NO xgitignore",
                          "NO src/.gitignore", "NO src/datos/avisosXpy"],
                         r.stdout.strip().splitlines())


if __name__ == "__main__":
    unittest.main()
