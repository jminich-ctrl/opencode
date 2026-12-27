"""`scripts/declarar-corredor.sh`: el corredor de tests lo declara el arquitecto para el stack del
encargo, y el método lo verifica con un par discriminante.

Medido el 2026-12-21: un juego en JavaScript murió en su primera tarea porque el esqueleto traía
el corredor de unittest. Agregar un corredor por lenguaje es otra lista que se queda vieja; lo
genérico es el contrato. Estos tests fijan que el MISMO verificador acepta corredores correctos
de stacks distintos y rechaza los incorrectos por el motivo que corresponde, sin saber de ninguno.
"""
import json
import os
import pathlib
import re
import shutil
import time
import signal
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DECLARAR = RAIZ / "scripts" / "declarar-corredor.sh"
SIN_DECLARAR = RAIZ / "plantillas" / "correr-suite-sin-declarar.sh"

# Un corredor de `node --test` como el que se espera que escriba el arquitecto: las tres funciones
# DECLARAR de la plantilla neutra, y nada más.
NODE_FUNCIONES = r'''correr_suite() {
  local sel="${1:-}" salida rc f g pass fail
  command -v node >/dev/null 2>&1 || return 8
  if [ -z "$sel" ]; then
    ls tests/*.test.js >/dev/null 2>&1 || return 9
    salida="$(node --test tests/*.test.js 2>&1)"; rc=$?
  else
    f="${sel%%::*}"; g="${sel#*::}"; [ "$g" = "$sel" ] && g=""
    [ -f "$f" ] || return 9
    salida="$(node --test ${g:+--test-name-pattern="^$g\$"} "$f" 2>&1)"; rc=$?
  fi
  echo "$salida"
  pass="$(printf '%s\n' "$salida" | sed -n 's/^# pass //p' | tail -1)"
  fail="$(printf '%s\n' "$salida" | sed -n 's/^# fail //p' | tail -1)"
  [ "${pass:-0}" = 0 ] && [ "${fail:-0}" = 0 ] && return 9
  [ "$rc" = 0 ] && [ "${fail:-0}" = 0 ] && return 0
  return 1
}
fallas() {
  correr_suite 2>&1 | sed -nE 's/^ *not ok [0-9]+ - (.*)$/\1/p' | sort -u
  return 0
}
forma() {
  echo 'tests=tests/*.test.js'
  echo "agrupador=describe\\(['\"]{GRUPO}['\"]"
  echo 'nota=los tests cargan el producto con require'
}
'''
NODE_PASA = ("const { describe, it } = require('node:test'); const assert = require('node:assert');\n"
             "describe('MuestraQuePasa', () => { it('uno es uno', () => { assert.strictEqual(1, 1) }) })\n")
NODE_FALLA = ("const { describe, it } = require('node:test'); const assert = require('node:assert');\n"
              "describe('MuestraQueFalla', () => { it('uno es dos', () => { assert.strictEqual(1, 2) }) })\n")
# La tercera muestra: carga un módulo del producto que no existe (el método reemplaza el nombre).
NODE_SIN = ("const { describe, it } = require('node:test'); const assert = require('node:assert');\n"
            "const m = require('../src/__MODULO_AUSENTE__');\n"
            "describe('MuestraSinCodigo', () => { it('usa el modulo', () => { assert.ok(m) }) })\n")
PY_SIN = ("import unittest\n\nfrom __MODULO_AUSENTE__ import algo\n\n\nclass MuestraSinCodigo(unittest.TestCase):\n"
          "    def test_uno(self):\n        self.assertTrue(algo)\n")
PY_PASA = ("import unittest\n\n\nclass MuestraQuePasa(unittest.TestCase):\n"
           "    def test_uno(self):\n        self.assertEqual(1, 1)\n")
PY_FALLA = ("import unittest\n\n\nclass MuestraQueFalla(unittest.TestCase):\n"
            "    def test_uno(self):\n        self.assertEqual(1, 2)\n")


def corredor_desde_la_plantilla(funciones):
    """La plantilla neutra con sus tres funciones DECLARAR reemplazadas por `funciones`."""
    s = SIN_DECLARAR.read_text()
    for nombre in ("correr_suite", "fallas", "forma"):
        s, n = re.subn(r"^%s\(\) \{\n  return 8\n\}\n" % nombre, "", s, flags=re.M)
        assert n == 1, nombre
    return s.replace("# Traduce los sentinelas", funciones + "\n# Traduce los sentinelas", 1)


class _Proyecto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-corredor-")
        self.dir = pathlib.Path(self.tmp.name) / "proyecto"
        for d in ("scripts/corredor", "tests", "tareas"):
            (self.dir / d).mkdir(parents=True)
        (self.dir / "OBJETIVO.md").write_text("# x\n\n## Decisiones cerradas\n\n- Lenguaje y pruebas: el que sea\n")
        self.env = {**os.environ, "AGENTES": str(RAIZ), "SONDA_PLATAFORMA": "0",
                    "CORREDORES_DIR": "",   # el camino de escribirlo; el de elegir, en su clase
                    "PYTHONDONTWRITEBYTECODE": "1", "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
                    "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.dir, capture_output=True, text=True).stdout

    def commitear(self):
        subprocess.run(["git", "init", "-q"], cwd=self.dir)
        subprocess.run(["git", "add", "-A"], cwd=self.dir)
        subprocess.run(["git", "commit", "-qm", "x"], cwd=self.dir, env=self.env)

    def node(self, funciones=NODE_FUNCIONES):
        (self.dir / "scripts" / "correr-suite.sh").write_text(corredor_desde_la_plantilla(funciones))
        (self.dir / "scripts" / "corredor" / "muestra-pasa.js").write_text(NODE_PASA)
        (self.dir / "scripts" / "corredor" / "muestra-falla.js").write_text(NODE_FALLA)
        (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js").write_text(NODE_SIN)

    def verificar(self, **env):
        return subprocess.run(["bash", str(DECLARAR)], cwd=self.dir, capture_output=True, text=True,
                              env={**self.env, "SOLO_VERIFICAR": "1", **env}, timeout=600)


@unittest.skipUnless(shutil.which("node"), "sin node")
class TestElMismoVerificadorParaStacksDistintos(_Proyecto):

    def test_un_corredor_de_node_correcto_se_acepta_con_su_testigo(self):
        self.node(); self.commitear()
        r = self.verificar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"✓ corredor verificado: 16 chequeos.*el mismo veredicto 3 veces")
        self.assertIn("tests=tests/*.test.js", r.stdout)

    def test_la_evidencia_muestra_el_error_y_no_solo_la_cola(self):
        """Arkanoid, 2026-12-22: las muestras de Node usaban `import` sin «type: module». Cada
        corrida decía «SyntaxError: Cannot use import statement» en la línea 7 de 35 y la
        evidencia eran las 4 últimas (contadores en cero). El arquitecto, sin bash, no lo vio."""
        self.node()
        (self.dir / "scripts" / "corredor" / "muestra-pasa.js").write_text(
            "import { describe, it } from 'node:test';\nimport assert from 'node:assert';\n"
            "describe('MuestraQuePasa', () => { it('uno', () => { assert.strictEqual(1, 1) }) })\n")
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("Cannot use import statement", r.stdout)

    def test_la_evidencia_tiene_tope_de_ancho(self):
        """G2 de Qwen: un error de una sola línea enorme no va entero al pedido."""
        self.node()
        (self.dir / "scripts" / "corredor" / "muestra-pasa.js").write_text(
            "throw new Error('x'.repeat(5000));\n" + NODE_PASA)
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("Error: xxx", r.stdout)
        self.assertLess(max(len(l) for l in r.stdout.splitlines()), 600)

    def test_un_patron_de_tests_que_casa_con_las_muestras_no_se_acepta(self):
        """Arkanoid: «tests=tests/test_*.js scripts/corredor/*.js». La suite del proyecto
        correría muestra-falla para siempre; el verificador sólo avisaba con un ⊘."""
        self.node(NODE_FUNCIONES.replace("echo 'tests=tests/*.test.js'",
                                         "echo 'tests=tests/*.test.js scripts/corredor/*.js'"))
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("casa con la muestra scripts/corredor/muestra-", r.stdout)

    def test_el_patron_con_punto_barra_tambien_casa_con_las_muestras(self):
        """G2 de Qwen: «./scripts/corredor/*.js» expande con `./` y la comparación cruda no
        casaba."""
        self.node(NODE_FUNCIONES.replace("echo 'tests=tests/*.test.js'",
                                         "echo 'tests=tests/*.test.js ./scripts//corredor/*.js'"))
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("casa con la muestra", r.stdout)

    def test_el_patron_que_casa_con_las_muestras_se_dice_aunque_falle_otra_cosa(self):
        """G2 de Qwen: con otro rojo antes, el del patrón se callaba y costaba un intento."""
        self.node(NODE_FUNCIONES.replace("echo 'tests=tests/*.test.js'",
                                         "echo 'tests=tests/*.test.js scripts/corredor/*.js'"))
        (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js").unlink()
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("falta scripts/corredor/muestra-sin-codigo", r.stdout)
        self.assertIn("casa con la muestra", r.stdout)

    def test_un_segundo_patron_que_no_casa_con_las_muestras_sigue_aceptandose(self):
        """El par: un segundo patrón que no toca scripts/corredor/ es sólo el ⊘ de siempre."""
        self.node(NODE_FUNCIONES.replace("echo 'tests=tests/*.test.js'",
                                         "echo 'tests=tests/*.test.js otros/*.test.js'"))
        self.commitear()
        r = self.verificar()
        self.assertEqual(0, r.returncode, r.stdout)

    def test_la_plantilla_de_python_tambien_se_acepta(self):
        shutil.copy(RAIZ / "plantillas" / "correr-suite.sh", self.dir / "scripts" / "correr-suite.sh")
        (self.dir / "tests" / "__init__.py").write_text("")
        (self.dir / "scripts" / "corredor" / "muestra-pasa.py").write_text(PY_PASA)
        (self.dir / "scripts" / "corredor" / "muestra-falla.py").write_text(PY_FALLA)
        (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.py").write_text(PY_SIN)
        self.commitear()
        r = self.verificar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("tests=tests/test_*.py", r.stdout)

    def test_la_verificacion_no_toca_el_proyecto(self):
        self.node(); self.commitear()
        self.verificar()
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_sin_declarar_no_se_acepta(self):
        shutil.copy(SIN_DECLARAR, self.dir / "scripts" / "correr-suite.sh")
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode)
        self.assertIn("no está declarado", r.stdout)


@unittest.skipUnless(shutil.which("node"), "sin node")
class TestUnCorredorRotoSeRechazaPorSuMotivo(_Proyecto):
    """Cada rotura es una que ya nos pasó con un corredor escrito a mano (PIPELINE.md,
    2026-10-26) o la que el contrato existe para atrapar."""

    def roto(self, viejo, nuevo):
        assert viejo in NODE_FUNCIONES, viejo
        self.node(NODE_FUNCIONES.replace(viejo, nuevo)); self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        return r.stdout

    def test_un_filtro_que_no_casa_nada_no_puede_dar_verde(self):
        sal = self.roto('  [ "${pass:-0}" = 0 ] && [ "${fail:-0}" = 0 ] && return 9\n', "")
        self.assertIn("un grupo que no existe no corrió nada", sal)

    def test_fallas_tiene_que_leer_la_salida_real(self):
        sal = self.roto("sed -nE 's/^ *not ok [0-9]+ - (.*)$/\\1/p'", "grep -E '^FAIL:'")
        self.assertIn("`--fallas` no nombra la falla de MuestraQueFalla", sal)

    def test_un_corredor_que_pasa_todo(self):
        sal = self.roto('  local sel="${1:-}"', '  return 0\n  local sel="${1:-}"')
        self.assertIn("con la suite vacía no corrió nada", sal)
        self.assertIn("con la muestra que falla, la suite es roja", sal)

    def test_un_corredor_inestable_no_se_acepta(self):
        """pass^k: verde las dos primeras veces y rojo la tercera, con el mismo test. Mirado una
        sola vez pasa el contrato; repetido, no."""
        cont = pathlib.Path(self.tmp.name) / "veces"
        sal = self.roto('  echo "$salida"\n',
                        '  echo "$salida"\n'
                        f'  if [ "$g" = MuestraQuePasa ]; then n=$(( $(cat {cont} 2>/dev/null || echo 0) + 1 )); '
                        f'echo $n > {cont}; [ $n -ge 3 ] && return 1; fi\n')
        self.assertIn("repetición 2 de 3: el grupo que pasa sigue verde", sal)
        self.assertIn("el corredor no repite su veredicto", sal)

    def test_un_archivo_inexistente_no_es_rojo(self):
        sal = self.roto('[ -f "$f" ] || return 9', '[ -f "$f" ] || return 1')
        self.assertIn("un selector que no existe no es verde ni rojo", sal)

    def test_un_agrupador_que_no_encuentra_el_grupo(self):
        sal = self.roto("describe\\\\(['\\\"]{GRUPO}['\\\"]", "it\\\\(['\\\"]{GRUPO}['\\\"]")
        self.assertIn("no encuentra MuestraQuePasa", sal)

    def test_un_corredor_que_adivina_por_el_nombre_del_archivo(self):
        """Uno que no corre nada y contesta por el NOMBRE de la muestra: rojo para la que se
        llama «falla», verde para el resto. Con las muestras con su nombre pasaría casi todo;
        con los nombres al azar que elige el método, el rojo esperado no aparece."""
        sal = self.roto('  local sel="${1:-}"',
                        '  case "${1:-}" in *muestra-falla*) return 1 ;; esac\n  [ -n "${1:-}" ] && return 0\n'
                        '  local sel="${1:-}"')
        self.assertIn("el grupo que falla es rojo", sal)

    def test_el_selector_imposible_se_pregunta_tambien_con_tests_en_la_suite(self):
        """Medido el 2026-12-21 en un proyecto JS real: el corredor del arquitecto cortaba con
        «no hay tests» antes de mirar el selector, así que con la suite VACÍA el selector
        imposible daba 2 y pasaba; con tests en la suite le pasaba el archivo inexistente a
        `node --test`, que da 1. El gate lo calibra con tests: punto muerto de T01 dos veces
        por un defecto del corredor que la declaración había dado por bueno."""
        # Las dos cosas del corredor real: corta con «no hay tests» ANTES de mirar el selector, y
        # su «no corrió nada» exige que el runner haya impreso el resumen —un archivo inexistente
        # no lo imprime («Could not find …»), así que cae en «rojo».
        roto = (NODE_FUNCIONES
                .replace('    [ -f "$f" ] || return 9\n', '')
                .replace('  if [ -z "$sel" ]; then\n',
                         '  ls tests/*.test.js >/dev/null 2>&1 || return 9\n  if [ -z "$sel" ]; then\n', 1)
                .replace('  [ "${pass:-0}" = 0 ] && [ "${fail:-0}" = 0 ] && return 9\n',
                         '  [ -n "$pass" ] && [ "$pass" = 0 ] && [ "${fail:-0}" = 0 ] && return 9\n'))
        self.assertNotEqual(roto, NODE_FUNCIONES)
        self.node(roto); self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("un selector que no existe tampoco es rojo con tests en la suite", r.stdout)
        # Y dice qué pide el contrato: el arquitecto real repitió tres veces el rojo sin saberlo.
        self.assertIn("→ «no corrió ningún test»", r.stdout)

    def test_un_corredor_que_confunde_la_carga_fallida_con_un_grupo_inexistente(self):
        """Medido el 2026-12-22 en clasificados-v2: para saber si el grupo existía, el corredor
        cargaba el archivo de test, y si la carga fallaba —el módulo del producto todavía no
        existe, que es el estado de todo test antes de su tarea— contestaba «no se encontró el
        grupo». El gate leía «no se pudo verificar» y T01 cayó dos veces con un test correcto."""
        sal = self.roto('    [ -f "$f" ] || return 9\n',
                        '    [ -f "$f" ] || return 9\n'
                        '    [ -n "$g" ] && { node -e "require(\'./$f\')" >/dev/null 2>&1 || return 9; }\n')
        self.assertIn("y su grupo también es rojo, no «un grupo que no existe»", sal)
        self.assertNotIn("un archivo de test que no puede cargar el código que prueba es rojo", sal,
                         "por archivo anda: el rojo tiene que nombrar sólo al grupo")

    def test_un_corredor_que_reconoce_el_nombre_del_modulo_ausente_no_pasa(self):
        """El par del reemplazo: éste tiene el defecto de clasificados, pero contesta rojo si ve
        el nombre literal de la muestra. Con el nombre al azar que pone el método, no lo ve."""
        sal = self.roto('    [ -f "$f" ] || return 9\n',
                        '    [ -f "$f" ] || return 9\n'
                        '    grep -q __MODULO_AUSENTE__ "$f" && return 1\n'
                        '    [ -n "$g" ] && { node -e "require(\'./$f\')" >/dev/null 2>&1 || return 9; }\n')
        self.assertIn("y su grupo también es rojo, no «un grupo que no existe»", sal)

    def test_la_carga_del_modulo_ausente_adentro_del_grupo_no_vale(self):
        """Medido el 2026-12-22: el arquitecto real esquivó la muestra poniendo la carga adentro
        del test; el archivo cargaba y el corredor roto pasaba. Con el corredor roto de
        clasificados reproducido, esa muestra tiene que rechazarse por su forma."""
        self.node(NODE_FUNCIONES.replace('    [ -f "$f" ] || return 9\n',
                  '    [ -f "$f" ] || return 9\n'
                  '    [ -n "$g" ] && { node -e "require(\'./$f\')" >/dev/null 2>&1 || return 9; }\n'))
        (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js").write_text(
            "const { describe, it } = require('node:test'); const assert = require('node:assert');\n"
            "describe('MuestraSinCodigo', () => { it('usa el modulo', () => {\n"
            "  const m = require('../src/__MODULO_AUSENTE__'); assert.ok(m) }) })\n")
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("DESPUÉS de declarar el grupo", r.stdout)

    def test_sin_la_tercera_muestra_no_se_acepta(self):
        self.node(); (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js").unlink()
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("falta scripts/corredor/muestra-sin-codigo", r.stdout)

    def test_una_muestra_sin_codigo_que_no_nombra_el_modulo_ausente_no_vale(self):
        """Si no carga __MODULO_AUSENTE__, el método no puede ponerle un nombre que no exista, y
        una muestra que sólo falla no prueba la carga."""
        self.node()
        (self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js").write_text(NODE_FALLA.replace("MuestraQueFalla", "MuestraSinCodigo"))
        self.commitear()
        r = self.verificar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("no nombra __MODULO_AUSENTE__", r.stdout)

    def test_un_corredor_que_adivina_por_la_letra_final_del_nombre(self):
        """Auditoría del juez (2026-12-21): los nombres al azar compartían prefijo y terminaban en
        «p» o «f», así que el nombre todavía decía cuál muestra era cuál. Éste contesta rojo para
        lo que termina en «f.test.js» y verde para el resto, sin correr nada."""
        # Tramposo en UNA sola cosa: corre de verdad (estructura, «no corrió nada», salida para
        # --fallas) y sólo el veredicto verde/rojo de un archivo lo saca de la letra final.
        trampa = ('correr_suite() {\n'
                  '  correr_suite_real "$@"; local rc=$?\n'
                  '  case "$rc" in 0|1) local f0="${1%%::*}"\n'
                  '    case "$f0" in *f.test.js) return 1 ;; ?*) return 0 ;; esac ;; esac\n'
                  '  return $rc\n}\ncorredor_suite_real_marca=1\ncorrer_suite_real() {')
        sal = self.roto('correr_suite() {', trampa)
        self.assertNotIn("✓ corredor verificado", sal)
        self.assertIn("el grupo que falla es rojo", sal, "y cae por el motivo que corresponde")


@unittest.skipUnless(shutil.which("node"), "sin node")
class TestLaEvidenciaMuestraLaCausa(unittest.TestCase):
    """La función `evidencia` contra salidas REALES (recortadas) de cinco corredores, medidas el
    2026-12-22. El arquitecto no tiene bash: lo que no está en la evidencia no lo ve."""

    SALIDAS = {
        "node:test, assert": ("TAP version 13\n# Subtest: a\nnot ok 1 - a\n  ---\n  duration_ms: 2.8\n"
                              "  failureType: 'testCodeFailure'\n  error: |-\n"
                              "    Expected values to be strictly equal:\n    \n    1 !== 2\n    \n"
                              "  code: 'ERR_ASSERTION'\n" + "# x 0\n" * 12, "1 !== 2"),
        "node:test, ESM sin type module": ("TAP version 13\n# Subtest: t.js\n# t.js:1\n# import x from 'y';\n"
                                           "# ^^^^^^\n# SyntaxError: Cannot use import statement outside a module\n"
                                           + "# x 0\n" * 20, "Cannot use import statement"),
        "minitest, assert": ("Run options: --seed 1\n\n# Running:\n\nF\n\nFinished in 0.0s.\n\n"
                             "  1) Failure:\nT#test_a [m.rb:3]:\nExpected: 1\n  Actual: 2\n\n"
                             "1 runs, 1 assertions, 1 failures, 0 errors, 0 skips\n", "Expected: 1"),
        "cargo test, assert": ("running 1 test\ntest t::a ... FAILED\n\nfailures:\n\n---- t::a stdout ----\n"
                               "thread 't::a' panicked at src/lib.rs:2:25:\nassertion `left == right` failed\n"
                               "  left: 1\n right: 2\n" + "x\n" * 10, "left: 1"),
        "unittest, import": ("E\n======\nERROR: test_imp (unittest.loader._FailedTest.test_imp)\n------\n"
                             "ImportError: Failed to import test module: test_imp\nTraceback (most recent call last):\n"
                             "  File \"x.py\", line 1, in <module>\nModuleNotFoundError: No module named 'm'\n\n"
                             "------\nRan 1 test in 0.000s\n\nFAILED (errors=1)\n", "No module named 'm'"),
    }

    def evidencia(self, salida):
        prog = ('eval "$(sed -n \'/^EXPLICA=/,/^}/p\' "$1")"; evidencia')
        return subprocess.run(["bash", "-c", prog, "x", str(DECLARAR)], input=salida,
                              capture_output=True, text=True, timeout=30).stdout

    def test_la_causa_aparece_en_cada_corredor(self):
        for nombre, (salida, causa) in self.SALIDAS.items():
            with self.subTest(nombre):
                self.assertIn(causa, self.evidencia(salida))

    def test_sin_marcadores_queda_la_cola(self):
        """El par: una salida sin errores no inventa líneas, muestra la cola."""
        ev = self.evidencia("uno\ndos\ntres\ncuatro\n")
        self.assertEqual("tres\ncuatro\n", ev)


class TestElArquitectoDeclaraYElMetodoJuzga(_Proyecto):
    """El circuito completo, con un `opencode` falso que hace de arquitecto: escribe el corredor
    y sus muestras, y además toca un archivo fuera de su alcance."""

    def setUp(self):
        super().setUp()
        shutil.copy(SIN_DECLARAR, self.dir / "scripts" / "correr-suite.sh")
        (self.dir / "LEEME.md").write_text("del usuario\n")
        self.commitear()
        self.bin = pathlib.Path(self.tmp.name) / "bin"; self.bin.mkdir()
        fix = pathlib.Path(self.tmp.name) / "fix"; fix.mkdir()
        (fix / "correr-suite.sh").write_text(corredor_desde_la_plantilla(NODE_FUNCIONES))
        (fix / "pasa.js").write_text(NODE_PASA); (fix / "falla.js").write_text(NODE_FALLA); (fix / "sin.js").write_text(NODE_SIN)
        self.fix = fix
        self.contador = pathlib.Path(self.tmp.name) / "llamadas"

    def opencode_falso(self, cuerpo):
        oc = self.bin / "opencode"
        oc.write_text(f"#!/bin/bash\necho x >> {self.contador}\n{cuerpo}\n")
        oc.chmod(0o755)

    def declarar(self):
        return subprocess.run(["bash", str(DECLARAR)], cwd=self.dir, capture_output=True, text=True,
                              env={**self.env, "PATH": f"{self.bin}:{os.environ['PATH']}"}, timeout=600)

    def test_lo_declarado_se_verifica_y_se_commitea_y_lo_de_fuera_se_deshace(self):
        self.opencode_falso(f"cp {self.fix}/correr-suite.sh scripts/correr-suite.sh\n"
                            f"cp {self.fix}/pasa.js scripts/corredor/muestra-pasa.js\n"
                            f"cp {self.fix}/falla.js scripts/corredor/muestra-falla.js\n"
                            f"cp {self.fix}/sin.js scripts/corredor/muestra-sin-codigo.js\n"
                            "echo tocado > LEEME.md\necho nuevo > suelto.txt\n")
        r = self.declarar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("deshice lo que tocó fuera de su alcance", r.stdout)
        self.assertEqual("del usuario\n", (self.dir / "LEEME.md").read_text())
        self.assertFalse((self.dir / "suelto.txt").exists())
        self.assertIn("Corredor de tests declarado (arquitecto)", self.git("log", "-1", "--format=%s"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_si_no_lo_logra_reintenta_con_el_motivo_y_deja_el_arbol_como_estaba(self):
        """El arquitecto deja un corredor roto, muestras y un cargador en cada intento: nada de
        eso sobrevive. Antes la foto de «lo que ya estaba» se tomaba por intento, y lo del
        intento 1 quedaba suelto (con el arquitecto real, 2026-12-21)."""
        self.opencode_falso('printf "%s" "$*" >> pedidos.txt\n'
                            "echo 'forma() { echo tests=tests/*.x; }' >> scripts/correr-suite.sh\n"
                            "echo x > scripts/corredor/muestra-pasa.x\necho y > tests/cargador.js\n")
        r = self.declarar()
        self.assertEqual(1, r.returncode)
        self.assertEqual(3, len(self.contador.read_text().splitlines()), "3 intentos")
        self.assertIn("✗ el corredor no quedó declarado en 3 intentos", r.stdout)
        self.assertEqual("", self.git("status", "--porcelain"), "nada a medias")

    def test_un_corte_de_la_plataforma_no_se_cuenta_como_corredor_mal_declarado(self):
        """Medido el 2026-12-22 en clasificados-v2: NVIDIA rechazó los tres intentos con «input
        rejected by content safety screening» y el declarador informó tres veces «falta
        muestra-sin-codigo» y se lo pasó al arquitecto como lo que tenía que arreglar."""
        pedidos = pathlib.Path(self.tmp.name) / "pedidos.txt"
        self.opencode_falso(f'printf "%s" "$*" >> {pedidos}\n'
                            "printf '\\033[91m\\033[1mError: \\033[0minput rejected by content safety screening\\n'\n"
                            "exit 1\n")
        r = self.declarar()
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertEqual(3, r.stdout.count("⊘ la plataforma cortó el intento"), r.stdout)
        self.assertIn("input rejected by content safety screening", r.stdout)
        self.assertIn("no pude declarar el corredor: la plataforma cortó los 3 intentos", r.stdout)
        # Lo que la verificación diga después de un corte no se imprime como veredicto del
        # intento: el arquitecto no trabajó. Sin el arreglo salía tres veces «no está declarado».
        self.assertNotIn("no está declarado", r.stdout, "no se acusa al arquitecto")

    def test_un_corte_pasajero_no_gasta_un_intento(self):
        """Medido el 2026-12-27: tres 429 seguidos eran tres intentos, en un minuto. El par: pasado
        el tope de cortes seguidos se rinde, y dice que fue la plataforma."""
        cuenta = pathlib.Path(self.tmp.name) / "llamadas.txt"
        self.opencode_falso(f"echo x >> {cuenta}\n"
                            "printf '\\033[91m\\033[1mError: \\033[0mToo Many Requests: {\"status\":429,\"title\":\"Too Many Requests\"}\\n'\n"
                            "exit 1\n")
        self.env.update(PLAN_PLATAFORMA_ESPERA="0", PLAN_CORTES_MAX="4", INTENTOS_CORREDOR="1")
        r = self.declarar()
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertEqual(4, r.stdout.count("No cuenta como intento"), r.stdout)
        self.assertEqual(5, len(cuenta.read_text().split()), "los cuatro que no cuentan y el intento")
        self.assertIn("la plataforma cortó los 1 intentos", r.stdout)

    def test_un_permiso_que_el_arnes_rechaza_es_del_agente_y_se_le_dice(self):
        """Arkanoid, 2026-12-22: el agente pidió leer /…/metodo-agentes, opencode lo rechazó y
        terminó la sesión, y el declarador informó «la plataforma cortó el intento 1 … el agente
        no llegó a trabajar». Lo pidió el agente: el siguiente intento tiene que saberlo."""
        pedidos = pathlib.Path(self.tmp.name) / "pedidos.txt"
        self.opencode_falso(f'printf "%s\\n---\\n" "$*" >> {pedidos}\n'
                            "printf '\\033[93m\\033[1m! \\033[0mpermission requested: external_directory (/otro/lado/*); auto-rejecting\\n'\n"
                            "printf '\\033[91m\\033[1mError: \\033[0mThe user rejected permission to use this specific tool call.\\n'\n"
                            "exit 1\n")
        r = self.declarar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertNotIn("la plataforma cortó", r.stdout)
        self.assertIn("el arnés rechazó un permiso que pidió el agente (external_directory /otro/lado/*)", r.stdout)
        self.assertIn("pediste un permiso que el arnés rechaza", pedidos.read_text().split("---")[1])

    def test_un_permiso_que_no_es_de_otro_directorio_no_recibe_el_consejo_de_no_salir(self):
        """G2 de Qwen: si el permiso rechazado fue para correr algo, «no leas fuera del
        proyecto» es el consejo equivocado."""
        pedidos = pathlib.Path(self.tmp.name) / "pedidos.txt"
        self.opencode_falso(f'printf "%s\\n---\\n" "$*" >> {pedidos}\n'
                            "printf '! permission requested: bash (npm install); auto-rejecting\\n'\n"
                            "printf '\\033[91m\\033[1mError: \\033[0mThe user rejected permission to use this specific tool call.\\n'\n"
                            "exit 1\n")
        r = self.declarar()
        self.assertIn("(bash npm install)", r.stdout)
        segundo = pedidos.read_text().split("---")[1]
        self.assertIn("no vuelvas a pedirlo", segundo)
        self.assertNotIn("no leas ni escribas fuera de este proyecto; lo que", segundo)

    def test_un_bucle_del_agente_recibe_el_consejo_del_bucle(self):
        """mi-proyecto, 2026-12-22: el arquitecto llamó a `bash`, que no tiene, hasta que opencode
        cortó por bucle. «No vuelvas a pedirlo» no le dice qué pidió; el bucle sí."""
        pedidos = pathlib.Path(self.tmp.name) / "pedidos.txt"
        self.opencode_falso(f'printf "%s\\n---\\n" "$*" >> {pedidos}\n'
                            "printf \"Model tried to call unavailable tool 'bash'. Available tools: edit, read.\\n\"\n"
                            "printf '! permission requested: doom_loop (invalid); auto-rejecting\\n'\n"
                            "printf '\\033[91m\\033[1mError: \\033[0mThe user rejected permission to use this specific tool call.\\n'\n"
                            "exit 1\n")
        r = self.declarar()
        self.assertNotIn("la plataforma cortó", r.stdout)
        segundo = pedidos.read_text().split("---")[1]
        self.assertIn("llamó una y otra vez a «bash», una herramienta que no tiene", segundo)
        self.assertIn("No repitas una llamada que ya falló igual", segundo)

    def marca(self, pid, head=None):
        (self.dir / ".metodo").mkdir(exist_ok=True)
        head = head or self.git("rev-parse", "HEAD").strip()
        (self.dir / ".metodo" / "corredor.en-curso").write_text(f"pid={pid}\nhead={head}\n")
        (self.dir / ".metodo" / "corredor.antes").write_text("")

    def a_medio_escribir(self):
        with (self.dir / "scripts" / "correr-suite.sh").open("a") as f:
            f.write("# a medio escribir por el arquitecto\n")
        (self.dir / "scripts" / "corredor" / "muestra-pasa.js").write_text(NODE_PASA)

    def test_un_declarador_cortado_deshace_lo_del_arquitecto(self):
        """arkanoid, 2026-12-22: el declarador murió a mitad de un intento y dejó el corredor a
        medio escribir; desde ahí cada planificación se negaba por «cambios sin commitear»."""
        listo = pathlib.Path(self.tmp.name) / "listo"
        self.opencode_falso("echo '# a medio escribir' >> scripts/correr-suite.sh\n"
                            f"echo x > scripts/corredor/muestra-pasa.js\ntouch {listo}\nsleep 60\n")
        p = subprocess.Popen(["bash", str(DECLARAR)], cwd=self.dir, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True,
                             env={**self.env, "PATH": f"{self.bin}:{os.environ['PATH']}"})
        for _ in range(300):
            if listo.exists():
                break
            time.sleep(0.2)
        self.assertTrue(listo.exists(), "el arquitecto falso no llegó a escribir")
        os.killpg(p.pid, signal.SIGTERM)
        p.wait(timeout=60)
        self.assertEqual("", self.git("status", "--porcelain", "--", "scripts", "tests"))
        self.assertFalse((self.dir / ".metodo" / "corredor.en-curso").exists())

    def test_un_sigkill_a_mitad_de_intento_lo_resuelve_la_corrida_siguiente(self):
        """De punta a punta: sin trap posible, la marca que dejó el propio declarador basta."""
        listo = pathlib.Path(self.tmp.name) / "listo"
        # En el SEGUNDO intento: entre el primero y el segundo corre la limpieza de lo que el
        # agente tocó fuera de su alcance, y la marca tiene que sobrevivirla.
        self.opencode_falso(f"if [ \"$(wc -l < {self.contador})\" -ge 2 ] && [ ! -e {listo} ]; then "
                            f"echo '# a medio' >> scripts/correr-suite.sh; touch {listo}; sleep 60; fi\n")
        p = subprocess.Popen(["bash", str(DECLARAR)], cwd=self.dir, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True,
                             env={**self.env, "PATH": f"{self.bin}:{os.environ['PATH']}",
                                  "SEGUIMIENTOS_CORREDOR": "0"})
        for _ in range(300):
            if listo.exists():
                break
            time.sleep(0.2)
        os.killpg(p.pid, signal.SIGKILL)
        p.wait(timeout=30)
        self.assertIn("scripts/correr-suite.sh", self.git("status", "--porcelain"), "el SIGKILL deja el resto")
        r = self.declarar()
        self.assertIn("deshice lo que dejó un intento anterior del arquitecto", r.stdout)
        self.assertNotIn("hay cambios sin commitear", r.stdout)

    def test_lo_que_dejo_un_intento_muerto_se_deshace_la_vez_siguiente(self):
        """Un SIGKILL o la Mac apagada no pasan por el trap: queda la marca, y con el mismo commit
        los cambios de scripts/ y tests/ son del arquitecto, no de la persona."""
        self.opencode_falso("exit 0\n")
        self.marca(999999)
        self.a_medio_escribir()
        r = self.declarar()
        self.assertIn("deshice lo que dejó un intento anterior del arquitecto que se cortó", r.stdout)
        self.assertNotIn("hay cambios sin commitear", r.stdout)
        self.assertTrue(self.contador.exists(), "siguió y lanzó al arquitecto")
        self.assertEqual("", self.git("status", "--porcelain", "--", "scripts", "tests"))

    def test_con_commits_desde_el_corte_no_se_deshace_nada(self):
        """El par: si hubo commits después, los cambios pueden ser de la persona."""
        self.opencode_falso("exit 0\n")
        self.marca(999999, head="0" * 40)
        self.a_medio_escribir()
        r = self.declarar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("no deshago nada a ciegas", r.stdout)
        self.assertIn("hay cambios sin commitear", r.stdout)
        self.assertIn("scripts/correr-suite.sh", self.git("status", "--porcelain"))

    def test_sin_marca_no_toca_nada_y_dice_que_archivos_y_como_descartarlos(self):
        self.opencode_falso("exit 0\n")
        self.a_medio_escribir()
        r = self.declarar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("M scripts/correr-suite.sh", r.stdout)
        self.assertIn("git checkout -- scripts/correr-suite.sh", r.stdout)
        self.assertIn("rm -- scripts/corredor/muestra-pasa.js", r.stdout)
        self.assertFalse(self.contador.exists(), "no lanzó al arquitecto")
        self.assertIn("scripts/correr-suite.sh", self.git("status", "--porcelain"))

    def test_con_otro_declarador_vivo_no_se_pisa(self):
        self.opencode_falso("exit 0\n")
        vivo = subprocess.Popen(["bash", "-c", "exec -a declarar-corredor.sh sleep 30"])
        self.addCleanup(vivo.kill)
        time.sleep(0.3)
        self.marca(vivo.pid)
        r = self.declarar()
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertIn(f"hay otro declarador del corredor corriendo en este proyecto (pid {vivo.pid})", r.stdout)

    def test_el_primer_intento_sin_log_no_ensucia_la_salida(self):
        """El `wc -l < log` del primer intento, con el log todavía inexistente, imprimía la ruta
        del script del método; el arquitecto la leyó en planificar.log y salió a buscarla."""
        self.opencode_falso("exit 0\n")
        self.env["SEGUIMIENTOS_CORREDOR"] = "0"
        r = self.declarar()
        self.assertNotIn("No such file", r.stdout + r.stderr)
        self.assertNotIn(str(DECLARAR), r.stdout + r.stderr)

    def callado_hasta_que_lo_siguen(self):
        """Un arquitecto que, como Super VL el 2026-12-22, termina la primera sesión sin escribir
        y escribe cuando se le sigue la MISMA sesión."""
        self.opencode_falso('case " $* " in *" --continue "*) ;; *) exit 0 ;; esac\n'
                            f"cp {self.fix}/correr-suite.sh scripts/correr-suite.sh\n"
                            f"cp {self.fix}/pasa.js scripts/corredor/muestra-pasa.js\n"
                            f"cp {self.fix}/falla.js scripts/corredor/muestra-falla.js\n"
                            f"cp {self.fix}/sin.js scripts/corredor/muestra-sin-codigo.js\n")

    def test_una_sesion_que_termina_sin_escribir_se_sigue_y_no_gasta_un_intento(self):
        self.callado_hasta_que_lo_siguen()
        r = self.declarar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("↻ seguimiento 1", r.stdout)
        self.assertNotIn("intento 2/", r.stdout)
        self.assertEqual(2, len(self.contador.read_text().splitlines()), "una sesión y un seguimiento")
        self.assertIn("Corredor de tests declarado (arquitecto)", self.git("log", "-1", "--format=%s"))

    def test_el_par_sin_seguimientos_gasta_los_tres_intentos(self):
        self.callado_hasta_que_lo_siguen()
        self.env["SEGUIMIENTOS_CORREDOR"] = "0"
        r = self.declarar()
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertNotIn("↻ seguimiento", r.stdout)
        self.assertEqual(3, len(self.contador.read_text().splitlines()))

    def test_el_pedido_permite_el_soporte_que_el_metodo_acepta(self):
        """Medido el 2026-12-27: el corredor necesitaba un archivo de soporte en tests/, el método lo
        aceptaba y el pedido decía «no toques ningún otro archivo». El arquitecto no se animó en tres
        intentos. Acá el corredor sólo anda con su soporte: tiene que quedar commiteado, y el pedido
        que recibió el agente tiene que nombrar los tres lugares donde puede escribir."""
        (self.fix / "con-soporte.sh").write_text(
            (self.fix / "correr-suite.sh").read_text().replace(
                "correr_suite() {\n", "correr_suite() {\n  [ -f tests/soporte.cfg ] || return 1\n", 1))
        self.assertIn("soporte.cfg", (self.fix / "con-soporte.sh").read_text())
        pedido = pathlib.Path(self.tmp.name) / "pedido"
        self.opencode_falso(f'printf "%s" "$*" > {pedido}\n'
                            f"cp {self.fix}/con-soporte.sh scripts/correr-suite.sh\n"
                            f"cp {self.fix}/pasa.js scripts/corredor/muestra-pasa.js\n"
                            f"cp {self.fix}/falla.js scripts/corredor/muestra-falla.js\n"
                            f"cp {self.fix}/sin.js scripts/corredor/muestra-sin-codigo.js\n"
                            "echo x > tests/soporte.cfg\n")
        r = self.declarar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("tests/soporte.cfg", self.git("show", "--name-only", "--format=", "HEAD"))
        texto = pedido.read_text()
        self.assertIn("Podés escribir en scripts/correr-suite.sh, en scripts/corredor/ y en tests/", texto)
        self.assertNotIn("No toques ningún otro archivo", texto)

    def test_el_pedido_no_da_por_hecho_que_el_agente_tiene_bash(self):
        """Medido el 2026-12-21: el agente arquitecto no tiene bash y el pedido le decía
        «comprobalo con bash» y «corré vos mismo»: 16 llamadas inválidas en tres intentos y
        ningún cambio al corredor. La verificación la corre el método."""
        s = DECLARAR.read_text()
        self.assertNotIn("comprobalo con bash", s)
        self.assertNotIn("Antes de terminar, corré vos mismo", s)
        self.assertIn("si no lo tenés, no lo busques ni lo intentes", s)

    def test_un_corredor_ya_verificado_no_llama_a_nadie(self):
        shutil.copy(self.fix / "correr-suite.sh", self.dir / "scripts" / "correr-suite.sh")
        shutil.copy(self.fix / "pasa.js", self.dir / "scripts" / "corredor" / "muestra-pasa.js")
        shutil.copy(self.fix / "falla.js", self.dir / "scripts" / "corredor" / "muestra-falla.js")
        shutil.copy(self.fix / "sin.js", self.dir / "scripts" / "corredor" / "muestra-sin-codigo.js")
        subprocess.run(["git", "add", "-A"], cwd=self.dir)
        subprocess.run(["git", "commit", "-qm", "corredor"], cwd=self.dir, env=self.env)
        self.opencode_falso("exit 1")
        r = self.declarar()
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertFalse(self.contador.exists(), "no se llamó al arquitecto")


BIBLIOTECA = RAIZ / "plantillas" / "corredores"


class TestLaBibliotecaDeCorredores(_Proyecto):
    """Los corredores ya resueltos: el arquitecto elige, el método copia y el MISMO verificador
    juzga. Medido el 2026-12-27: escribir de cero el de Python salió 4 de 7 veces."""

    def setUp(self):
        super().setUp()
        self.env.pop("CORREDORES_DIR")
        shutil.rmtree(self.dir / "tests")   # como en un proyecto recién armado
        shutil.copy(SIN_DECLARAR, self.dir / "scripts" / "correr-suite.sh")
        self.commitear()
        self.bin = pathlib.Path(self.tmp.name) / "bin"; self.bin.mkdir()
        self.pedidos = pathlib.Path(self.tmp.name) / "pedidos"; self.pedidos.mkdir()

    def declarar(self, elige, mas="", **env):
        """Con un arquitecto falso que contesta `elige`; después no logra escribir ninguno."""
        oc = self.bin / "opencode"
        oc.write_text(f"#!/bin/bash\nn=$(ls {self.pedidos} | wc -l | tr -d ' ')\n"
                      f'printf "%s" "$*" > {self.pedidos}/$n\n[ "$n" = 0 ] || exit 0\n'
                      f"mkdir -p scripts/corredor; printf '%s\\n' '{elige}' > scripts/corredor/elegido.txt\n{mas}\n")
        oc.chmod(0o755)
        return subprocess.run(["bash", str(DECLARAR)], cwd=self.dir, capture_output=True, text=True, timeout=600,
                              env={**self.env, "PATH": f"{self.bin}:{os.environ['PATH']}", "INTENTOS_CORREDOR": "1",
                                   "SEGUIMIENTOS_CORREDOR": "0", **env})

    def test_cada_corredor_de_la_biblioteca_pasa_el_verificador(self):
        """Recorre las carpetas: uno nuevo queda cubierto sin tocar este test."""
        herramienta = {"node-test": "node"}
        nombres = sorted(d.name for d in BIBLIOTECA.iterdir() if d.is_dir())
        self.assertTrue(nombres)
        for n in nombres:
            with self.subTest(corredor=n):
                if n in herramienta and not shutil.which(herramienta[n]):
                    continue
                self.assertEqual(1, len((BIBLIOTECA / n / "cuando.txt").read_text().strip().splitlines()))
                for f in self.pedidos.iterdir():
                    f.unlink()
                antes = self.git("rev-parse", "HEAD").strip()
                r = self.declarar(n)
                self.assertEqual(0, r.returncode, r.stdout + r.stderr)
                self.assertIn("✓ corredor verificado", r.stdout)
                self.assertIn(f"✓ corredor elegido: {n}", r.stdout)
                self.assertEqual(1, len(list(self.pedidos.iterdir())), "una sola llamada: la de elegir")
                self.assertEqual("", self.git("status", "--porcelain"))
                self.assertNotIn("elegido.txt", self.git("show", "--name-only", "--format=", "HEAD"))
                self.assertFalse((self.dir / "scripts" / "correr-suite.sh").is_symlink())
                self.git("reset", "-q", "--hard", antes)

    def test_el_pedido_muestra_cada_opcion_y_que_ninguno_es_valido(self):
        self.declarar("ninguno")
        t = (self.pedidos / "0").read_text()
        for d in BIBLIOTECA.iterdir():
            if d.is_dir():
                self.assertIn(f"- {d.name}: " + (d / "cuando.txt").read_text().strip(), t)
        self.assertIn("- ninguno:", t)

    def test_un_corte_de_la_plataforma_al_elegir_no_es_un_ninguno(self):
        """Medido el 2026-12-27: un 429 se leyó «contestó nada» y se fue a escribir el corredor."""
        cuenta = pathlib.Path(self.tmp.name) / "llamadas.txt"
        oc = self.bin / "opencode"
        oc.write_text(f'#!/bin/bash\necho x >> {cuenta}\nif [ "$(wc -l < {cuenta})" -le 2 ]; then\n'
                      "  printf '\\033[91m\\033[1mError: \\033[0mBad Gateway: {\"status\":502}\\n'; exit 1\nfi\n"
                      "mkdir -p scripts/corredor; echo python-unittest > scripts/corredor/elegido.txt\n")
        oc.chmod(0o755)
        for tope, sale in (("2", "✓ corredor elegido: python-unittest"), ("1", "contestó «nada»")):
            with self.subTest(tope=tope):
                cuenta.write_text("")
                antes = self.git("rev-parse", "HEAD").strip()
                r = subprocess.run(["bash", str(DECLARAR)], cwd=self.dir, capture_output=True, text=True, timeout=600,
                                   env={**self.env, "PATH": f"{self.bin}:{os.environ['PATH']}",
                                        "INTENTOS_CORREDOR": "1", "SEGUIMIENTOS_CORREDOR": "0",
                                        "PLAN_PLATAFORMA_ESPERA": "0", "PLAN_CORTES_MAX": tope})
                self.assertIn(sale, r.stdout, r.stdout + r.stderr)
                self.git("reset", "-q", "--hard", antes)

    def test_ninguno_sigue_por_el_camino_de_escribirlo(self):
        r = self.declarar("ninguno")
        self.assertIn("ninguno de los ya resueltos (contestó «ninguno»)", r.stdout)
        self.assertIn("▶ intento 1/1", r.stdout)
        self.assertNotIn("corredor elegido", r.stdout)
        self.assertEqual("", self.git("status", "--porcelain"), "la respuesta no queda suelta")

    def test_un_nombre_que_no_esta_en_la_lista_no_se_usa_como_ruta(self):
        for elige in ("../corredores/python-unittest", "pytest", "", "."):
            with self.subTest(elige=elige):
                for f in self.pedidos.iterdir():
                    f.unlink()
                r = self.declarar(elige)
                self.assertIn("ninguno de los ya resueltos", r.stdout)
                self.assertIn("▶ intento 1/1", r.stdout)
                self.assertEqual("", self.git("status", "--porcelain"))

    def test_uno_elegido_que_no_pasa_no_queda_y_se_dice(self):
        """La elección no saltea al juez: un corredor de la biblioteca que acá no anda se descarta."""
        roto = pathlib.Path(self.tmp.name) / "bib"
        shutil.copytree(BIBLIOTECA / "python-unittest", roto / "roto")
        c = roto / "roto" / "arbol" / "scripts" / "correr-suite.sh"
        c.write_text(c.read_text().replace("  return 1\n}", "  return 0\n}", 1))
        r = self.declarar("roto", CORREDORES_DIR=str(roto))
        self.assertIn("⊘ el corredor «roto» no pasa la verificación", r.stdout, r.stdout + r.stderr)
        self.assertIn("▶ intento 1/1", r.stdout)
        self.assertNotIn("corredor elegido", r.stdout)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_lo_que_la_persona_tenia_sin_commitear_no_se_pierde(self):
        """Encontrado por la G2 de Qwen (2026-12-27): «deshacer lo de afuera» volvía a HEAD, y el
        encargo recién editado y sin commitear se perdía sin que el agente lo tocara. Se vuelve a
        como estaba ANTES del agente, también si el agente lo editó encima."""
        for camino in ("python-unittest", "ninguno"):
            for encima in ("", "echo del agente >> OBJETIVO.md"):
                with self.subTest(camino=camino, encima=encima):
                    for f in self.pedidos.iterdir():
                        f.unlink()
                    antes = self.git("rev-parse", "HEAD").strip()
                    mio = (self.dir / "OBJETIVO.md").read_text() + "- lo que acabo de escribir\n"
                    (self.dir / "OBJETIVO.md").write_text(mio)
                    (self.dir / "borrador.txt").write_text("mio\n")
                    r = self.declarar(camino, encima)
                    self.assertEqual(mio, (self.dir / "OBJETIVO.md").read_text(), r.stdout)
                    self.assertEqual("mio\n", (self.dir / "borrador.txt").read_text())
                    self.assertEqual(bool(encima), "deshice lo que tocó fuera de su alcance" in r.stdout,
                                     "sólo se dice si el agente tocó algo:\n" + r.stdout)
                    self.assertNotIn("OBJETIVO.md", self.git("diff", "--name-only", antes, "HEAD"))
                    self.git("reset", "-q", "--hard", antes)
                    (self.dir / "borrador.txt").unlink()

    def test_con_el_proyecto_en_un_subdirectorio_tambien_se_deshace(self):
        """`git diff --name-only` nombra desde la raíz del repo y el resto desde el proyecto."""
        (self.dir / "sub" / "scripts").mkdir(parents=True)
        for x in ("tareas", "tests"):
            (self.dir / "sub" / x).mkdir()
            (self.dir / "sub" / x / ".gitkeep").write_text("")
        shutil.copy(SIN_DECLARAR, self.dir / "sub" / "scripts" / "correr-suite.sh")
        (self.dir / "sub" / "OBJETIVO.md").write_text("# sub\n")
        shutil.rmtree(self.dir / "tareas", ignore_errors=True)
        self.commitear()
        self.dir = self.dir / "sub"
        r = self.declarar("python-unittest", "echo tocado >> OBJETIVO.md; echo x >> scripts/correr-suite.sh")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual("# sub\n", (self.dir / "OBJETIVO.md").read_text())
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_los_arboles_solo_traen_lo_que_se_puede_deshacer(self):
        """Lo elegido que no pasa se deshace en scripts/ y tests/: un corredor no puede traer más."""
        for d in BIBLIOTECA.iterdir():
            if d.is_dir():
                self.assertLessEqual({x.name for x in (d / "arbol").iterdir()}, {"scripts", "tests"}, d.name)
                for f in (d / "arbol").rglob("*"):
                    self.assertTrue(f.exists(), f"enlace roto: {f}")

    def test_no_pisa_lo_que_el_proyecto_ya_tenia_y_deshace_lo_de_fuera(self):
        (self.dir / "tests").mkdir()
        (self.dir / "tests" / "__init__.py").write_text("# del usuario\n")
        self.commitear()
        r = self.declarar("python-unittest", "echo tocado >> OBJETIVO.md; echo x > suelto.txt")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual("# del usuario\n", (self.dir / "tests" / "__init__.py").read_text())
        self.assertNotIn("tocado", (self.dir / "OBJETIVO.md").read_text())
        self.assertFalse((self.dir / "suelto.txt").exists())
        self.assertEqual("", self.git("status", "--porcelain"))


@unittest.skipUnless(shutil.which("node"), "sin node")
class TestElPlanSigueLaFormaDelCorredor(_Proyecto):
    """`validar-plan.py` cruza la ruta de cada test del plan contra el patrón «tests=»."""

    PLAN = """# Plan

## Tareas

| Tarea | Qué | Depende de | Archivos | Estado |
|---|---|---|---|---|
| T01 | modelo | — | index.html | pendiente |

## Tests

| Tarea | Archivo de test | Clase |
|---|---|---|
| T01 | `{ruta}` | `TestModelo` |
"""

    def validar(self, ruta):
        self.node()
        (self.dir / "PLAN.md").write_text(self.PLAN.format(ruta=ruta))
        return subprocess.run(["python3", str(RAIZ / "scripts" / "validar-plan.py")], cwd=self.dir,
                              capture_output=True, text=True, env={**self.env, "PLAN": "PLAN.md"},
                              timeout=120)

    def test_un_test_que_el_corredor_no_ejecuta_es_rojo(self):
        r = self.validar("tests/test_modelo.js")
        self.assertIn("no siguen el patrón «tests/*.test.js»", r.stdout + r.stderr)

    def test_el_par_con_el_patron_no_da_ese_rojo(self):
        r = self.validar("tests/modelo.test.js")
        self.assertNotIn("no siguen el patrón", r.stdout + r.stderr)

    def test_el_archivo_que_propone_para_separar_dos_tareas_lo_ejecuta_el_corredor(self):
        """Medido el 2026-12-27 (encargo en Node): para `test_recetas.test.js` proponía
        `test_recetas.test_t02.js`; el arquitecto obedeció y la vuelta siguiente fue un rojo por eso.
        Con el sello adelante cuando atrás rompe el patrón (`*_test.go`)."""
        for patron, ruta, propone in (("tests/*.test.js", "tests/recetas.test.js", "tests/recetas_t02.test.js"),
                                      ("tests/test_*.py", "tests/test_cosa.py", "tests/test_cosa_t02.py"),
                                      ("tests/*_test.go", "tests/cosa_test.go", "tests/t02_cosa_test.go")):
            with self.subTest(patron=patron):
                (self.dir / "scripts" / "correr-suite.sh").write_text(
                    f'#!/bin/bash\n[ "${{1:-}}" = --forma ] && printf "%s\\n" "tests={patron}" "agrupador=x"\n')
                fila = "| T01 | modelo | — | index.html | pendiente |\n"
                test = "| T01 | `{ruta}` | `TestModelo` |\n"
                (self.dir / "PLAN.md").write_text(
                    self.PLAN.replace(fila, fila + fila.replace("T01", "T02").replace("index", "otra"))
                    .replace(test, test + test.replace("T01", "T02")).format(ruta=ruta))
                r = subprocess.run(["python3", str(RAIZ / "scripts" / "validar-plan.py")], cwd=self.dir, timeout=120,
                                   capture_output=True, text=True, env={**self.env, "PLAN": "PLAN.md"})
                self.assertIn(f"«{propone}» para T02", r.stdout + r.stderr)
                self.assertNotIn("no siguen el patrón", r.stdout + r.stderr)

    def test_un_corredor_cuya_forma_se_rompe_no_se_saltea(self):
        """Auditoría del juez (2026-12-21): `--forma` que sale 1 se trataba igual que un corredor
        viejo sin forma —se salteaba el chequeo—, y el plan validaba sin que nada mirara rutas."""
        self.node()
        cs = self.dir / "scripts" / "correr-suite.sh"
        cs.write_text(cs.read_text().replace("forma() {", "forma() {\n  return 1", 1))
        (self.dir / "PLAN.md").write_text(self.PLAN.format(ruta="tests/test_modelo.js"))
        r = subprocess.run(["python3", str(RAIZ / "scripts" / "validar-plan.py")], cwd=self.dir,
                           capture_output=True, text=True, env={**self.env, "PLAN": "PLAN.md"}, timeout=120)
        self.assertIn("--forma", r.stdout + r.stderr)
        self.assertIn("falló", r.stdout + r.stderr)

    def test_un_test_en_un_patron_sin_muestra_es_rojo(self):
        """Revisión G2 de Qwen: con «tests=a b», declarar-corredor verifica sólo «a», y el plan
        aceptaba tests en «b», que nadie probó que corran."""
        self.node()
        cs = self.dir / "scripts" / "correr-suite.sh"
        cs.write_text(cs.read_text().replace("echo 'tests=tests/*.test.js'",
                                             "echo 'tests=tests/*.test.js tests/*.spec.js'", 1))
        (self.dir / "PLAN.md").write_text(self.PLAN.format(ruta="tests/modelo.spec.js"))
        r = subprocess.run(["python3", str(RAIZ / "scripts" / "validar-plan.py")], cwd=self.dir,
                           capture_output=True, text=True, env={**self.env, "PLAN": "PLAN.md"}, timeout=120)
        self.assertIn("no siguen el patrón", r.stdout + r.stderr)

    def test_con_el_corredor_sin_declarar_tambien_es_rojo(self):
        self.node()
        shutil.copy(SIN_DECLARAR, self.dir / "scripts" / "correr-suite.sh")
        (self.dir / "PLAN.md").write_text(self.PLAN.format(ruta="tests/modelo.test.js"))
        r = subprocess.run(["python3", str(RAIZ / "scripts" / "validar-plan.py")], cwd=self.dir,
                           capture_output=True, text=True, env={**self.env, "PLAN": "PLAN.md"}, timeout=120)
        self.assertIn("el corredor de tests no está declarado", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
