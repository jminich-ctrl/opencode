"""T06 del plan de ajuste: el brazo TA portado a scripts/ta-tarea.sh.

Escenario de juguete: un proyecto con una tarea (T02, contrato en dos viñetas), un `claude`
falso que hace de arquitecto y un `opencode` falso que hace de ejecutor, los dos en PATH.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import textwrap
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TA = os.path.join(RAIZ, "scripts", "ta-tarea.sh")

TAREA = textwrap.dedent("""\
    # T02 — tarjetas

    **Estado:** pendiente

    Cambiar la lista a tarjetas.

    ## Contrato

    - La lista usa tarjetas `<article>`.
    - Cada tarjeta enlaza a su ficha con `<a href="/f">`.

    ## Tests

    Archivo: `tests/test_b.py`.
    """)

PLAN = textwrap.dedent("""\
    # Plan

    | T02 | tarjetas | - | src/a.py | pendiente |

    | T02 | tests/test_b.py | TestB |
    """)

# El arquitecto falso: escribe el test (citando lo que ESC diga), la referencia y sus decisiones.
CLAUDE = textwrap.dedent(r'''#!/bin/bash
    printf 'def lista():\n    """Devuelve el html."""\n    return "<article><a href=\\"/f\\">x</a></article>"\n' > src/a.py
    T1='import unittest\nfrom src import a\nclass TestB(unittest.TestCase):\n    def test_article(self):\n        """[C1]"""\n        self.assertIn("<article>", a.lista())\n'
    T2='    def test_enlace(self):\n        """[C2]"""\n        self.assertIn("<a href=\\"/f\\">", a.lista())\n'
    if [ "$ESC" = calla ]; then printf "$T1" > tests/test_b.py; else printf "$T1$T2" > tests/test_b.py; fi
    printf '\n## Decisiones del arquitecto\n- ninguna ambigüedad\n' >> tareas/T02-tarjetas.md
    ''')

# El ejecutor falso: implementa bien, o dice IMPOSIBLE y lleva la cuenta de cuántas veces lo llamaron.
OPENCODE = textwrap.dedent(r'''#!/bin/bash
    echo x >> "$CUENTA"
    if [ "$EJ" = imposible ]; then echo "IMPOSIBLE: el test pide un enlace que la vista no arma"; exit 0; fi
    printf 'def lista():\n    """Devuelve el html."""\n    return "<article><a href=\\"/f\\">x</a></article>"\n' > src/a.py
    echo listo
    ''')


class TestTaTarea(unittest.TestCase):
    def correr(self, esc="ok", ej="bien", plan=PLAN):
        """Arma el proyecto de juguete, corre ta-tarea.sh y devuelve (salida, llamadas al ejecutor)."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "p")
        for sub in ("src", "tests", "tareas", "bin"):
            os.makedirs(os.path.join(p if sub != "bin" else d, sub), exist_ok=True)
        archivos = {
            "PLAN.md": plan, "tareas/T02-tarjetas.md": TAREA, "src/__init__.py": "",
            "src/a.py": 'def lista():\n    """Devuelve el html."""\n    return "<li>x</li>"\n',
            "tests/__init__.py": "",
            "tests/test_a.py": "import unittest\nfrom src import a\nclass TestA(unittest.TestCase):\n"
                               "    def test_x(self):\n        self.assertIn('x', a.lista())\n",
        }
        for ruta, texto in archivos.items():
            with open(os.path.join(p, ruta), "w", encoding="utf-8") as f:
                f.write(texto)
        for nombre, texto in (("claude", CLAUDE), ("opencode", OPENCODE)):
            ruta = os.path.join(d, "bin", nombre)
            with open(ruta, "w") as f:
                f.write(texto)
            os.chmod(ruta, os.stat(ruta).st_mode | stat.S_IEXEC)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "init", "-q"], cwd=p, check=True)
        subprocess.run(git + ["add", "-A"], cwd=p, check=True)
        subprocess.run(git + ["commit", "-qm", "base"], cwd=p, check=True)
        cuenta = os.path.join(d, "cuenta")
        env = dict(os.environ, PATH=os.path.join(d, "bin") + os.pathsep + os.environ["PATH"],
                   ESC=esc, EJ=ej, CUENTA=cuenta, REINTENTOS_ARQ="0", PLATAFORMA_CALENTAR="0",
                   GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t", PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run(["bash", TA, p], capture_output=True, text=True, env=env, timeout=300)
        llamadas = open(cuenta).read().count("x") if os.path.exists(cuenta) else 0
        return r.stdout + r.stderr, llamadas

    def test_oraculo_valido_y_ejecutor_verde_integra(self):
        """[C1] Mismo flujo que el brazo experimental: oráculo válido, verde, integrada."""
        sal, _ = self.correr()
        self.assertIn("✓ oráculo válido (intento 1)", sal)
        self.assertIn("✓ T02 integrada", sal)
        self.assertIn("brazo TA: 1 integrada(s)", sal)

    def test_un_test_que_calla_una_clausula_no_es_oraculo(self):
        """[C1] La trazabilidad del brazo v6 viaja con el porte."""
        sal, llamadas = self.correr(esc="calla")
        self.assertIn("tu test no se hace cargo de todo el contrato", sal)
        self.assertEqual(llamadas, 0, "sin oráculo válido no se llama al ejecutor")

    def test_la_ruta_del_test_entre_comillas_invertidas_se_lee(self):
        """[C1] Como la acepta validar-plan.py: `tests/x.py` en la tabla no saltea la tarea."""
        sal, _ = self.correr(plan=PLAN.replace("| tests/test_b.py |", "| `tests/test_b.py` |"))
        self.assertIn("✓ T02 integrada", sal)

    def test_imposible_para_y_no_reintenta(self):
        """[C2] IMPOSIBLE: se informa con ⚑, se cuenta aparte, y el ejecutor corre una sola vez."""
        sal, llamadas = self.correr(ej="imposible")
        self.assertIn("⚑ T02: el ejecutor dice IMPOSIBLE: el test pide un enlace", sal)
        self.assertIn("brazo TA: 0 integrada(s), 0 sin integrar, 1 IMPOSIBLE", sal,
                      "un IMPOSIBLE no se cuenta también como falla")
        self.assertEqual(llamadas, 1)


if __name__ == "__main__":
    unittest.main()
