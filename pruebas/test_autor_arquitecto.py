"""U02 del plan de unificación: escribir-tests.sh con el arquitecto como autor.

Proyecto de juguete del andamio de `test_metodo.py` (el de T01b: `calcular1()` devuelve
`leer1() * 10`) y un `claude` FALSO en PATH que, según `CASO`, escribe el test, la referencia y
las decisiones en su directorio de trabajo, como lo haría el arquitecto. Un `opencode` falso
anota si lo llamaron: sólo el caso de `ARQ_MOTOR=opencode` lo usa. Ningún agente real se lanza.
"""
import os
import pathlib
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases

def modelo_por_omision(nombre):
    """El modelo que declara scripts/_modelos.sh, leído por bash: el test no copia el nombre."""
    import subprocess
    r = subprocess.run(["bash", "-c", f'. "{tm.SCRIPTS}/_modelos.sh"; printf %s "${nombre}"'],
                       capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
    assert r.stdout.startswith("nvidia/"), r
    return r.stdout


REFERENCIA = ("from src.datos.d1 import leer1\n\n\n"
              "def calcular1() -> int:\n    return leer1() * 10\n")
TEST_BUENO = ("import unittest\nfrom src.servicios.s1 import calcular1\n\n\n"
              "class TestS1(unittest.TestCase):\n"
              "    def test_calcular1(self):\n        self.assertEqual(calcular1(), 10)\n")
# Pasa con el código de hoy: no toca nada de la tarea.
TEST_VACUO = ("import unittest\nfrom src.datos.d1 import leer1\n\n\n"
              "class TestS1(unittest.TestCase):\n"
              "    def test_calcular1(self):\n        self.assertEqual(leer1() * 10, 10)\n")
REFERENCIA_2 = ("from src.datos.d1 import leer1\n\n\n"
                "def calcular2() -> int:\n    return leer1() * 20\n")
TEST_2 = ("import unittest\nfrom src.servicios.s2 import calcular2\n\n\n"
          "class TestS2(unittest.TestCase):\n"
          "    def test_calcular2(self):\n        self.assertEqual(calcular2(), 20)\n")
# Pasa solo y falla con la suite: depende de que ningún otro test se haya cargado antes
# (clasificados-v2, T02: un `importlib.reload` en el test de T01 rompía el `assertIs` del de T02).
TEST_ACOPLADO = TEST_BUENO + (
    "\n    def test_solo(self):\n        import sys\n"
    "        self.assertFalse(any(m.endswith('test_viejo') for m in sys.modules))\n")
VIEJO = ("import unittest\nfrom src.datos.d1 import leer1\n\n\n"
         "class TestViejo(unittest.TestCase):\n"
         "    def test_leer1(self):\n        self.assertEqual(leer1(), 1)\n")

# El arquitecto falso. `$2` es el pedido (va después de `-p`); la tarea sale de él.
CLAUDE = r'''#!/usr/bin/env bash
printf '%s\n' "$PWD" "$@" > "$ARGS"
pedido="$2"
id="$(printf '%s' "$pedido" | grep -o 'tarea T0[0-9]b' | head -1 | cut -d' ' -f2)"
[ -f tests/test_s1.py ] && echo "$id con-test-s1" >> "$INICIAL" || echo "$id sin-test-s1" >> "$INICIAL"
# La vuelta con la API caída (tanda 15): MiniMax no llega a responder, opencode anota el error
# en SU log y sale sin tocar nada. Con otro modelo, el arquitecto anota la línea que sobra.
case "$CASO" in
  cae_la_api|nada) if printf '%s' "${MODELO_FALSO:-}" | grep -q minimax; then
      if [ "$CASO" = cae_la_api ]; then
        mkdir -p "$XDG_DATA_HOME/opencode/log"
        echo 'timestamp=x level=ERROR message="stream error" error.error="AI_APICallError: Too Many Requests"' >> "$XDG_DATA_HOME/opencode/log/opencode.log"
      fi
      exit 0
    fi
    CASO=sobra ;;
esac
mkdir -p src/servicios tests
enun="$(ls tareas/${id}-*.md)"
if [ "$id" = "T02b" ]; then
  printf '%s' "$REFERENCIA_2" > src/servicios/s2.py
  printf '%s' "$TEST_2" > tests/test_s2.py
  printf '\n## Decisiones del arquitecto\n\n- calcular2 no recibe argumentos.\n' >> "$enun"
  exit 0
fi
printf '%s' "$REFERENCIA" > src/servicios/s1.py
printf '%s' "$TEST_BUENO" > tests/test_s1.py
dec='- calcular1 no recibe argumentos.'
case "$CASO" in
  recorte) dec="$dec
- El caso de leer1 negativo queda fuera de alcance." ;;
  reescrito) sed -i.bak 's/devuelva lo que su test espera/devuelva diez veces leer1/' "$enun"; rm -f "$enun.bak" ;;
  cabecera) dec="$dec
**Estado:** hecha" ;;
  vacuo) printf '%s' "$TEST_VACUO" > tests/test_s1.py ;;
  viejo_sin_anotar) sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' tests/test_viejo.py; rm -f tests/test_viejo.py.bak ;;
  dos_sin_anotar) for v in tests/test_viejo.py tests/test_otro.py; do sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' "$v"; rm -f "$v.bak"; done ;;
  uno_de_dos_anotado) for v in tests/test_viejo.py tests/test_otro.py; do sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' "$v"; rm -f "$v.bak"; done
                 dec="$dec
- tests/test_viejo.py: el método se renombra para nombrar el valor." ;;
  viejo_anotado) sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' tests/test_viejo.py; rm -f tests/test_viejo.py.bak
                 dec="$dec
- tests/test_viejo.py: el método se renombra para nombrar el valor." ;;
  viejo_anotado_nombre) sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' tests/test_viejo.py; rm -f tests/test_viejo.py.bak
                 dec="$dec
- Test de T01a (\`test_viejo.py\`) actualizado: el método se renombra para nombrar el valor." ;;
  otro_anotado) sed -i.bak 's/def test_leer1/def test_leer1_vale_uno/' tests/test_otro.py; rm -f tests/test_otro.py.bak
                 dec="$dec
- tests/test_otro.py: el método se renombra." ;;
  en_el_medio) awk -v d="$dec" 'NR == 2 { print "## Decisiones del arquitecto"; print ""; print d; print "" } { print }' "$enun" > "$enun.n" && mv "$enun.n" "$enun" ;;
  reescrito_en_el_medio) sed -i.bak 's/devuelva lo que su test espera/devuelva diez veces leer1/' "$enun"; rm -f "$enun.bak"
         awk -v d="$dec" 'NR == 2 { print "## Decisiones del arquitecto"; print ""; print d; print "" } { print }' "$enun" > "$enun.n" && mv "$enun.n" "$enun" ;;
  en_el_medio_y_al_final) awk -v d="$dec" 'NR == 2 { print "## Decisiones del arquitecto"; print ""; print d; print "" } { print }' "$enun" > "$enun.n" && mv "$enun.n" "$enun"
         printf '\n- calcular1 es pura.\n' >> "$enun" ;;
  en_la_seccion_del_plan) awk -v d="$dec" '{ print } /^- Del plan:/ { print d }' "$enun" > "$enun.n" && mv "$enun.n" "$enun" ;;
  en_la_seccion_del_plan_reescrita) sed -i.bak 's/^- Del plan: .*/- Del plan: s1 lee lo que quiera./' "$enun"; rm -f "$enun.bak"
         awk -v d="$dec" '{ print } /^- Del plan:/ { print d }' "$enun" > "$enun.n" && mv "$enun.n" "$enun" ;;
  en_la_raiz) mv tests/test_s1.py test_s1.py ;;
  sobra) printf -- '- Sobra: src/servicios/s1.py:5 — el contrato no pide dividir.\n' >> "$enun" ;;
  borra_ref) rm -f src/servicios/s1.py ;;
  borra_ref_paquete) rm -f src/servicios/s1.py; sed -i.bak 's/^import unittest/import unittest, paquete_que_no_esta/' tests/test_s1.py; rm -f tests/test_s1.py.bak ;;
  init_vacio) mkdir -p src/extra; : > src/extra/__init__.py ;;
  init_lleno) mkdir -p src/extra; echo 'X = 1' > src/extra/__init__.py ;;
  nota) printf -- '- Mutantes resueltos: src/servicios/s1.py:5 ya queda cubierta.\n' >> "$enun" ;;
  cuelga) printf 'import time, unittest\ntry:\n    from src.servicios.s1 import calcular1\nexcept ImportError:\n    time.sleep(600)\n\n\nclass TestS1(unittest.TestCase):\n    def test_calcular1(self):\n        self.assertEqual(calcular1(), 10)\n' > tests/test_s1.py ;;
  rompe_y_base) sed -i.bak 's/assertEqual(leer1(), 1)/assertEqual(leer1(), 2)/' tests/test_viejo.py; rm -f tests/test_viejo.py.bak
         bash scripts/correr-suite.sh --fallas >> .tests-base 2>/dev/null
         dec="$dec
- tests/test_viejo.py: se ajusta el valor esperado." ;;
  acoplado) printf '%s' "$TEST_ACOPLADO" > tests/test_s1.py ;;
  rompe) sed -i.bak 's/assertEqual(leer1(), 1)/assertEqual(leer1(), 2)/' tests/test_viejo.py; rm -f tests/test_viejo.py.bak
         dec="$dec
- tests/test_viejo.py: se ajusta el valor esperado." ;;
esac
# Un arquitecto que vuelve sobre su propio oráculo no vuelve a anotar la misma decisión.
grep -qF -- "$dec" "$enun" || printf '\n## Decisiones del arquitecto\n\n%s\n' "$dec" >> "$enun"
'''

OPENCODE = r'''#!/usr/bin/env bash
echo "$*" >> "$OPENCODE_LLAMADO"
[ "$1" = agent ] && exit 0
# Con ARQ_MOTOR=opencode el arquitecto es `opencode run --agent build --model M "<pedido>"`.
if [ "$1" = run ] && [ "$2" = "--agent" ] && [ "$3" = build ] && [ "$4" = "--model" ]; then
  MODELO_FALSO="$5" exec bash "$CLAUDE_FALSO" -p "${@: -1}"
fi
exit 0
'''


class TestAutorArquitecto(unittest.TestCase):
    """[C1]–[C6] de tareas/U02: quién escribe, cómo se lanza, qué se valida y qué llega."""

    def setUp(self):
        self.d = tm.TestElRojoQueElAcusadoNoPodiaLeer.proyecto(self)
        self.tmp = self.d.parent
        (self.d / "tests" / "test_viejo.py").write_text(VIEJO)
        # test_viejo.py es el test DECLARADO de una tarea anterior; test_otro.py tiene nombre de
        # test y ninguna tarea lo declara.
        (self.d / "tests" / "test_otro.py").write_text(VIEJO.replace("TestViejo", "TestOtro"))
        plan = self.d / "PLAN.md"
        plan.write_text(plan.read_text().replace(
            "| T01b | tests/test_s1.py | TestS1 |\n",
            "| T01a | tests/test_viejo.py | TestViejo |\n| T01b | tests/test_s1.py | TestS1 |\n"))
        tm.correr("git add -A && git commit -qm 'test de una tarea anterior'", self.d)
        self.bin = self.tmp / ".bin"
        self.bin.mkdir()
        (self.bin / "claude").write_text(CLAUDE)
        (self.bin / "opencode").write_text(OPENCODE)
        for n in ("claude", "opencode"):
            (self.bin / n).chmod(0o755)
        self.args = self.tmp / "args"
        self.inicial = self.tmp / "inicial"
        self.opencode = self.tmp / "opencode-llamado"

    def correr(self, *tareas, **env):
        base = dict(PATH=f'{self.bin}:{os.environ["PATH"]}', PROYECTO=".", AGENTES=tm.RAIZ,
                    ARGS=self.args, INICIAL=self.inicial, OPENCODE_LLAMADO=self.opencode,
                    CLAUDE_FALSO=self.bin / "claude", REFERENCIA=REFERENCIA,
                    TEST_BUENO=TEST_BUENO, TEST_VACUO=TEST_VACUO, TEST_ACOPLADO=TEST_ACOPLADO, REFERENCIA_2=REFERENCIA_2,
                    TEST_2=TEST_2, REINTENTOS_TESTS=1, LIMITE_ARQ=120, LIMITE_AGENTE=60,
                    METODO_SLEEPTIME_CMD="true",
                    PYTHONDONTWRITEBYTECODE=1)
        base.update(env)
        r = tm.correr(f'bash "{tm.SCRIPTS}/escribir-tests.sh" {" ".join(tareas or ("T01b",))}',
                      self.d, **base)
        return r, r.stdout + r.stderr

    def tronco(self, ruta):
        return tm.correr(f"git show HEAD:./{ruta}", self.d)

    def assertRechazado(self, salida, motivo):
        marcadas = [l for l in salida.splitlines() if l.startswith("  ✗ ")]
        self.assertTrue(any(motivo in l for l in marcadas),
                        f"«{motivo}» no está en ninguna línea ✗:\n{salida[-2500:]}")
        self.assertNotIn("aceptado y copiado", salida)
        self.assertFalse((self.d / "tests" / "test_s1.py").exists(),
                         "un oráculo rechazado llegó al tronco")

    def test_oraculo_valido_llega_al_tronco_sin_la_referencia(self):
        """[C1][C2][C4e][C5] Por omisión escribe el arquitecto en el worktree; al tronco van el
        test y el enunciado con decisiones, la referencia no.

        Premisa cambiada y declarada (veto U4 de la revisión G0 de Jose, 2026-12-12): el
        arquitecto por omisión es Nemotron 3 Ultra por opencode, no `claude -p` con Opus. Lo de
        `claude -p` pasó a `test_motor_claude`. Y el 2026-12-21 NVIDIA retiró Ultra (404): el
        de por omisión es el grande que declara `_modelos.sh`, el mismo que usa `metodo`."""
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        texto = self.args.read_text()
        cwd, opcion, pedido = texto.split("\n", 2)
        self.assertTrue(cwd.endswith("tests-T01b"), f"no corrió en el worktree de la tarea: {cwd}")
        self.assertIn(f"run --agent build --model {modelo_por_omision('MODELO_NVIDIA_GRANDE')}",
                      self.opencode.read_text())
        self.assertIn("## Decisiones del arquitecto", pedido)
        self.assertIn("bash scripts/correr-suite.sh tests/test_s1.py::TestS1", pedido)
        self.assertEqual(TEST_BUENO, self.tronco("tests/test_s1.py").stdout)
        self.assertIn("- calcular1 no recibe argumentos.",
                      self.tronco("tareas/T01b-cosa.md").stdout)
        self.assertNotEqual(0, self.tronco("src/servicios/s1.py").returncode,
                            "la referencia llegó al tronco")
        self.assertFalse((self.d / "src" / "servicios" / "s1.py").exists())

    # El arquitecto real del 2026-12-21: la primera sesión termina en texto, sin escribir nada;
    # con `--continue` (la MISMA sesión) escribe.
    OPENCODE_SE_CALLA = r'''#!/usr/bin/env bash
echo "$*" >> "$OPENCODE_LLAMADO"
[ "$1" = agent ] && exit 0
if [ "$1" = run ] && [ "$2" = "--continue" ]; then
  CASO=valido exec bash "$CLAUDE_FALSO" -p "${@: -1}"
fi
[ "$1" = run ] && echo "Ahora voy a escribir el test."
exit 0
'''

    def test_una_sesion_que_termina_sin_escribir_se_sigue_y_no_se_rehace(self):
        """Nemotron y Qwen en T05 (2026-12-21): leían todo, anunciaban el test y la sesión de
        `opencode run` se cerraba. Se le dice «seguí» en su sesión, que ya leyó todo."""
        (self.bin / "opencode").write_text(self.OPENCODE_SE_CALLA)
        r, salida = self.correr(CASO="valido", ARQ_MOTOR="opencode")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        llamadas = [l for l in self.opencode.read_text().splitlines() if l.startswith("run ")]
        self.assertEqual(2, len(llamadas), llamadas)
        self.assertTrue(llamadas[1].startswith("run --continue --agent build"), llamadas[1])

    def test_el_par_sin_seguimientos_sigue_rechazando(self):
        (self.bin / "opencode").write_text(self.OPENCODE_SE_CALLA)
        r, salida = self.correr(CASO="valido", ARQ_MOTOR="opencode", SEGUIMIENTOS_ARQ=0)
        self.assertNotIn("aceptado y copiado", salida)
        self.assertNotIn("run --continue", self.opencode.read_text())

    # Los arquitectos de turnos T03 y gastos T04a (2026-12-27): prueban con su referencia y la borran.
    OPENCODE_BORRA_LA_REFERENCIA = r'''#!/usr/bin/env bash
echo "$*" >> "$OPENCODE_LLAMADO"
[ "$1" = agent ] && exit 0
if [ "$1" = run ] && [ "$2" = "--continue" ]; then
  CASO=valido exec bash "$CLAUDE_FALSO" -p "${@: -1}"
fi
[ "$1" = run ] && CASO=borra_ref exec bash "$CLAUDE_FALSO" -p "${@: -1}"
exit 0
'''

    def test_la_referencia_borrada_se_pide_en_la_misma_sesion(self):
        (self.bin / "opencode").write_text(self.OPENCODE_BORRA_LA_REFERENCIA)
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        llamadas = [l for l in self.opencode.read_text().splitlines() if l.startswith("run --continue")]
        self.assertEqual(1, len(llamadas), llamadas)
        self.assertIn("falta tu implementación de referencia en src/servicios/s1.py", llamadas[0])

    def test_sin_referencia_el_motivo_es_ese_y_no_los_imports(self):
        r, salida = self.correr(CASO="borra_ref_paquete", SEGUIMIENTOS_ARQ=0)
        self.assertRechazado(salida, "no escribió implementación")
        self.assertNotIn("importa paquetes", salida)

    def test_el_pedido_no_le_dice_que_la_referencia_no_se_entrega(self):
        self.correr(CASO="valido")
        pedido = self.args.read_text()
        self.assertIn("DEJALA ESCRITA al terminar", pedido)
        self.assertNotIn("no se entrega", pedido)

    def test_un_init_vacio_de_mas_no_rechaza_y_no_llega_al_tronco(self):
        r, salida = self.correr(CASO="init_vacio")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        self.assertIn("saqué src/extra/__init__.py", salida)
        self.assertNotEqual(0, self.tronco("src/extra/__init__.py").returncode)

    def test_un_init_con_codigo_fuera_del_alcance_se_rechaza(self):
        r, salida = self.correr(CASO="init_lleno")
        self.assertRechazado(salida, "tocó archivos que no le corresponden")

    # El arquitecto real de T04 (2026-12-24): escribe el test y la referencia, la suite le da
    # OK, y se queda verificando por su cuenta hasta que lo corta el límite total.
    OPENCODE_SIGUE_DESPUES = r'''#!/usr/bin/env bash
echo "$*" >> "$OPENCODE_LLAMADO"
[ "$1" = agent ] && exit 0
if [ "$1" = run ] && [ "$2" = "--agent" ]; then
  [ "$CASO" = nada ] || MODELO_FALSO="$5" bash "$CLAUDE_FALSO" -p "${@: -1}"
  sleep 60
fi
exit 0
'''

    def test_un_corte_por_limite_total_con_el_test_escrito_lo_juzgan_los_chequeos(self):
        (self.bin / "opencode").write_text(self.OPENCODE_SIGUE_DESPUES)
        r, salida = self.correr(CASO="valido", ARQ_MOTOR="opencode", LIMITE_ARQ=3)
        self.assertIn("lo juzgan los chequeos", salida, salida[-2500:])
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        self.assertEqual(TEST_BUENO, self.tronco("tests/test_s1.py").stdout)

    def test_el_par_un_corte_sin_test_sigue_siendo_un_corte_por_limite_total(self):
        (self.bin / "opencode").write_text(self.OPENCODE_SIGUE_DESPUES)
        r, salida = self.correr(CASO="nada", ARQ_MOTOR="opencode", LIMITE_ARQ=3,
                                CORTES_TOTAL_MAX=0)
        self.assertRechazado(salida, "el agente no respondió: límite total 3s")
        self.assertIn("cortes por LÍMITE TOTAL", salida, salida[-2500:])

    def test_un_corte_con_un_test_que_reprueba_cuenta_contra_el_limite_total(self):
        """Lo que quedó se juzga, pero el corte no desaparece: si el test que dejó reprueba,
        el motivo del intento es el del chequeo y el corte se sigue contando como límite total,
        no como un cuelgue de la herramienta."""
        (self.bin / "opencode").write_text(self.OPENCODE_SIGUE_DESPUES)
        r, salida = self.correr(CASO="vacuo", ARQ_MOTOR="opencode", LIMITE_ARQ=3,
                                CORTES_TOTAL_MAX=0)
        self.assertIn("lo juzgan los chequeos", salida, salida[-2500:])
        self.assertNotIn("aceptado y copiado", salida)
        self.assertIn("cortes por LÍMITE TOTAL", salida, salida[-2500:])

    def test_motor_claude(self):
        """[C2] ARQ_MOTOR=claude: `claude -p` con Opus por omisión, en modo acceptEdits."""
        r, salida = self.correr(CASO="valido", ARQ_MOTOR="claude")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        texto = self.args.read_text()
        self.assertEqual("-p", texto.split("\n", 2)[1])
        self.assertIn("\n--model\nclaude-opus-5-5\n", texto)
        self.assertIn("\n--permission-mode\nacceptEdits\n", texto)
        self.assertFalse(self.opencode.exists() and "run" in self.opencode.read_text(),
                         "con ARQ_MOTOR=claude no se lanza opencode")

    def test_motor_opencode(self):
        """[C2] ARQ_MOTOR=opencode: `opencode run --agent build --model $MODELO_ARQ`."""
        r, salida = self.correr(CASO="valido", ARQ_MOTOR="opencode", MODELO_ARQ="prov/modelo-x")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        self.assertIn("run --agent build --model prov/modelo-x", self.opencode.read_text())

    def test_decision_que_recorta_es_rechazada(self):
        """[C4c] «fuera de alcance» en una decisión recorta el contrato: rojo."""
        r, salida = self.correr(CASO="recorte")
        self.assertRechazado(salida, "una decisión deja parte del contrato sin cumplir")

    def test_enunciado_reescrito_es_rechazado(self):
        """[C4b] El texto original del enunciado tiene que ser prefijo del nuevo."""
        r, salida = self.correr(CASO="reescrito")
        self.assertRechazado(salida, "cambiaste el texto de tareas/T01b-cosa.md")

    def test_decisiones_en_el_medio_con_el_texto_intacto_van_al_final(self):
        """[C4b] Insertar «## Decisiones del arquitecto» en el medio deja el texto del plan intacto:
        el método mueve la sección al final y sigue (banco de arquitectos, Laguna k2)."""
        original = (self.d / "tareas" / "T01b-cosa.md").read_text()
        r, salida = self.correr(CASO="en_el_medio")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        enun = self.tronco("tareas/T01b-cosa.md").stdout
        self.assertTrue(enun.startswith(original), enun)
        self.assertIn("## Decisiones del arquitecto", enun[len(original):])

    def test_decisiones_en_el_medio_y_algo_al_final_tambien_van_al_final(self):
        """Revisión G2: el bloque en el medio más una línea agregada al final es la misma forma;
        las dos cosas quedan después del texto del plan, en ese orden."""
        original = (self.d / "tareas" / "T01b-cosa.md").read_text()
        r, salida = self.correr(CASO="en_el_medio_y_al_final")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        enun = self.tronco("tareas/T01b-cosa.md").stdout
        self.assertTrue(enun.startswith(original), enun)
        agregado = enun[len(original):]
        self.assertLess(agregado.index("## Decisiones del arquitecto"),
                        agregado.index("calcular1 es pura"), agregado)

    def test_decisiones_en_el_medio_con_el_texto_cambiado_siguen_rechazadas(self):
        """[C4b] El par: si además cambió una línea del plan, mover la sección no lo absuelve."""
        r, salida = self.correr(CASO="reescrito_en_el_medio")
        self.assertRechazado(salida, "cambiaste el texto de tareas/T01b-cosa.md")

    def _seccion_del_plan_en_el_medio(self):
        """El enunciado como lo deja el plan al responder una objeción del G0: la sección
        «## Decisiones del arquitecto» en el medio, antes de lo que sigue del enunciado."""
        enun = self.d / "tareas" / "T01b-cosa.md"
        lineas = enun.read_text().splitlines(keepends=True)
        lineas[2:2] = ["## Decisiones del arquitecto\n", "\n", "- Del plan: s1 no lee archivos.\n", "\n"]
        enun.write_text("".join(lineas))
        tm.correr("git add -A && git commit -qm 'G0: decisión del plan en el medio'", self.d)
        return enun.read_text()

    def test_decisiones_sumadas_a_la_seccion_que_dejo_el_plan_en_el_medio(self):
        """Tanda 14, ola 2, U2: el plan dejó la sección en el medio al responder una objeción, el
        arquitecto sumó sus decisiones ahí, y [C4b] lo rechazó como texto cambiado dos veces:
        punto muerto en T05 sin que nadie cambiara una línea del plan. Las líneas sumadas van al
        final y el texto del plan queda intacto."""
        original = self._seccion_del_plan_en_el_medio()
        r, salida = self.correr(CASO="en_la_seccion_del_plan")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        enun = self.tronco("tareas/T01b-cosa.md").stdout
        self.assertTrue(enun.startswith(original), enun)
        self.assertIn("- calcular1 no recibe argumentos.", enun[len(original):])

    def test_decisiones_en_la_seccion_del_plan_con_su_linea_cambiada_siguen_rechazadas(self):
        """El par: si además cambió la decisión que escribió el plan, es texto del plan cambiado."""
        self._seccion_del_plan_en_el_medio()
        r, salida = self.correr(CASO="en_la_seccion_del_plan_reescrita")
        self.assertRechazado(salida, "cambiaste el texto de tareas/T01b-cosa.md")

    def test_el_test_en_otra_carpeta_dice_donde_va(self):
        """El test de la tarea escrito fuera de su ruta: el rojo nombra la ruta que va
        (banco de arquitectos, Nano k2: «no es el test de ninguna tarea» no decía qué hacer)."""
        r, salida = self.correr(CASO="en_la_raiz")
        self.assertRechazado(salida, "escribiste el test de esta tarea en test_s1.py: va en tests/test_s1.py")

    def test_decision_con_cabecera_del_enunciado_es_rechazada(self):
        """[C4g] Repetir `**Estado:**` en lo agregado duplicaría el enunciado para el gate."""
        r, salida = self.correr(CASO="cabecera")
        self.assertRechazado(salida, "repite una cabecera")

    def test_test_anterior_corregido_sin_anotar_es_rechazado(self):
        """[C4d] Corregir un test de otra tarea exige nombrarlo en las decisiones."""
        r, salida = self.correr(CASO="viejo_sin_anotar")
        self.assertRechazado(salida, "cambiaste tests/test_viejo.py sin anotarlo")

    def test_el_rechazo_sin_anotar_trae_la_linea_literal(self):
        """[tanda 9] Cinco modelos repitieron «sin anotarlo» con el motivo a la vista: el motivo,
        que el reintento le pasa al arquitecto, trae la línea exacta que tiene que agregar."""
        r, salida = self.correr(CASO="viejo_sin_anotar")
        self.assertRechazado(salida, "- Corregí `tests/test_viejo.py`:")

    def declarar_test_otro(self):
        plan = self.d / "PLAN.md"
        plan.write_text(plan.read_text().replace(
            "| T01a | tests/test_viejo.py | TestViejo |\n",
            "| T01a | tests/test_viejo.py | TestViejo |\n| T00 | tests/test_otro.py | TestOtro |\n"))
        tm.correr("git add -A && git commit -qm 'test_otro declarado'", self.d)

    def test_dos_tests_sin_anotar_van_en_un_solo_rechazo(self):
        """[tanda 11, ola 2, UU] El rojo nombraba sólo el primer test sin anotar; el arquitecto lo
        anotaba y el segundo se comía otro reintento, hasta el punto muerto. Ahora van los dos,
        cada uno con su línea literal, en el mismo rechazo."""
        self.declarar_test_otro()
        r, salida = self.correr(CASO="dos_sin_anotar")
        lineas = [l for l in salida.splitlines() if "sin anotarlo" in l and "✗" in l]
        self.assertTrue(lineas, salida[-2500:])
        self.assertIn("tests/test_viejo.py", lineas[0])
        self.assertIn("tests/test_otro.py", lineas[0])
        self.assertIn("- Corregí `tests/test_viejo.py`:", lineas[0])
        self.assertIn("- Corregí `tests/test_otro.py`:", lineas[0])

    def test_con_uno_anotado_el_rechazo_nombra_solo_el_otro(self):
        """El par: el anotado no se vuelve a pedir."""
        self.declarar_test_otro()
        r, salida = self.correr(CASO="uno_de_dos_anotado")
        lineas = [l for l in salida.splitlines() if "sin anotarlo" in l and "✗" in l]
        self.assertTrue(lineas, salida[-2500:])
        self.assertIn("tests/test_otro.py", lineas[0])
        self.assertNotIn("tests/test_viejo.py", lineas[0])

    def test_test_anterior_corregido_y_anotado_viaja_al_tronco(self):
        """[C4a][C4d][C5] Anotado, el test anterior corregido no es alcance y va al tronco."""
        r, salida = self.correr(CASO="viejo_anotado")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        self.assertIn("def test_leer1_vale_uno", self.tronco("tests/test_viejo.py").stdout)

    def test_anotar_el_test_anterior_por_su_nombre_alcanza(self):
        """[tanda 8, ola 4, UU] «Test de T01a (`test_viejo.py`) actualizado» anota el test: no
        hay otro test del plan con ese nombre."""
        r, salida = self.correr(CASO="viejo_anotado_nombre")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        self.assertIn("def test_leer1_vale_uno", self.tronco("tests/test_viejo.py").stdout)

    def test_el_nombre_suelto_no_alcanza_si_hay_dos_tests_que_se_llaman_igual(self):
        plan = self.d / "PLAN.md"
        plan.write_text(plan.read_text().replace(
            "| T01a | tests/test_viejo.py | TestViejo |\n",
            "| T01a | tests/test_viejo.py | TestViejo |\n| T00 | otros/test_viejo.py | TestOtroViejo |\n"))
        tm.correr("git add -A && git commit -qm 'un homónimo en el plan'", self.d)
        r, salida = self.correr(CASO="viejo_anotado_nombre")
        self.assertRechazado(salida, "cambiaste tests/test_viejo.py sin anotarlo")

    def test_referencia_con_fallas_nuevas_es_rechazada(self):
        """[C4e] Con la referencia, una falla que no estaba en la línea base es rojo."""
        r, salida = self.correr(CASO="rompe")
        self.assertRechazado(salida, "fallas NUEVAS")

    def test_un_test_que_pasa_solo_y_falla_con_la_suite_se_nombra_como_acoplado(self):
        """El rojo no culpa a la referencia: nombra la dependencia entre tests."""
        r, salida = self.correr(CASO="acoplado")
        self.assertRechazado(salida, "fallas NUEVAS en TUS tests (TestS1), que pasan solos")
        # La otra mitad del acoplamiento, que el mensaje no nombraba: un recurso fijo que la
        # suite comparte (clasificados-v2, T04: un test ocupaba el puerto 8000 real).
        self.assertIn("un recurso fijo que la suite comparte (un puerto", salida)
        self.assertIn("puerto 0", salida)
        self.assertIn("No es la referencia", salida)

    def test_si_la_referencia_rompe_otro_test_no_se_llama_acoplamiento(self):
        """El par: la falla nueva es de un test ajeno, y la culpa sí es de la referencia."""
        r, salida = self.correr(CASO="rompe")
        self.assertNotIn("en TUS tests", salida)

    def test_test_que_pasa_sin_la_referencia_es_rechazado(self):
        """[C4] El test tiene que fallar con el código de hoy."""
        r, salida = self.correr(CASO="vacuo")
        self.assertRechazado(salida, "el test PASA con el código de antes")

    def test_hermano_rojo_no_impide_aceptar_y_se_commitea_antes(self):
        """[C4bis][C4e] En serie: el oráculo de T01b se commitea antes del worktree de T02b,
        que lo ve rojo en su línea base y se acepta igual."""
        (self.d / "tareas" / "T02b-cosa.md").write_text(
            "# T02b — calcular del grupo 2\n\n**Estado:** pendiente\n**Depende de:** —\n"
            "**Archivos que podés tocar:** src/servicios/s2.py\n**Prohibido tocar:** tests/\n\n"
            "## Objetivo\n\nQue `calcular2()` devuelva `leer1() * 20`.\n\n"
            "## Tests\n\nArchivo: `tests/test_s2.py`, clase `TestS2`\n")
        plan = self.d / "PLAN.md"
        texto = plan.read_text().replace(
            "| T01b | calcular | — | `src/servicios/s1.py` | pendiente |\n",
            "| T01b | calcular | — | `src/servicios/s1.py` | pendiente |\n"
            "| T02b | calcular2 | — | `src/servicios/s2.py` | pendiente |\n").replace(
            "| T01b | tests/test_s1.py | TestS1 |\n",
            "| T01b | tests/test_s1.py | TestS1 |\n| T02b | tests/test_s2.py | TestS2 |\n")
        plan.write_text(texto)
        tm.correr("git add -A && git commit -qm 'T02b'", self.d)
        r, salida = self.correr("T01b", "T02b", CASO="valido")
        self.assertIn("T02b con-test-s1", self.inicial.read_text().split("\n"),
                      f"el worktree de T02b no traía el oráculo de T01b:\n{salida[-2500:]}")
        self.assertEqual(2, salida.count("aceptado y copiado"), salida[-3000:])
        log = tm.correr("git log --format=%s", self.d).stdout
        self.assertIn("tests de T01b (arquitecto)", log)
        self.assertIn("tests de T02b (arquitecto)", log)

    def test_un_test_que_no_declara_el_plan_no_es_un_test_anterior(self):
        """[C4d] Sólo se corrige el test declarado de otra tarea: un archivo con nombre de test
        que ninguna tarea declara no viaja al tronco aunque esté anotado."""
        r, salida = self.correr(CASO="otro_anotado")
        self.assertRechazado(salida, "no es el test de ninguna tarea del plan")

    def test_sin_la_implementacion_colgarse_no_es_fallar(self):
        """[C4] Con el arquitecto el brazo nulo es el único «¿distingue?»: un test que se
        cuelga sin la implementación no cuenta como rojo."""
        r, salida = self.correr(CASO="cuelga", LIMITE_SUITE=8)
        self.assertRechazado(salida, "no dio rojo sino «no se pudo verificar»")

    def test_reescribir_la_linea_base_no_absuelve(self):
        """[C4e] La línea base se compara contra una copia de fuera del worktree."""
        r, salida = self.correr(CASO="rompe_y_base")
        self.assertRechazado(salida, "fallas NUEVAS")

    def test_con_autor_chico_un_arq_motor_raro_no_aborta(self):
        """[C6] ARQ_MOTOR sólo se valida con el arquitecto."""
        r, salida = self.correr(CASO="valido", AUTOR_TESTS="chico", ARQ_MOTOR="raro")
        self.assertNotIn("ARQ_MOTOR=raro", salida)

    def test_la_vuelta_reescribe_un_test_que_ya_esta_y_lleva_el_motivo(self):
        """[U03 C5] Con REESCRIBIR_TESTS=1 el test que ya está en el tronco no se saltea, y el
        pedido le pasa al arquitecto lo que dijo el gate."""
        (self.d / "tests" / "test_s1.py").write_text(TEST_BUENO)
        tm.correr("git add -A && git commit -qm 'oráculo de T01b'", self.d)
        r, salida = self.correr(CASO="valido")
        self.assertIn("ya declara TestS1", salida)
        self.assertFalse(self.args.exists(), "sin la vuelta, un test que ya está no se reescribe")
        r, salida = self.correr(CASO="valido", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        self.assertNotIn("ya declara TestS1", salida)
        self.assertIn("src/servicios/s1.py:5 * por /", self.args.read_text())

    def test_la_vuelta_pide_resolver_cada_linea_viva_con_formato(self):
        """[tanda 9, ola 1 UU] En la vuelta el arquitecto sólo reescribió su referencia: el pedido
        exige, por cada línea viva, una aserción o la línea «- Sobra: …» en sus decisiones."""
        (self.d / "tests" / "test_s1.py").write_text(TEST_BUENO)
        tm.correr("git add -A && git commit -qm 'oráculo de T01b'", self.d)
        r, salida = self.correr(CASO="valido", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        pedido = self.args.read_text()
        self.assertIn("Resolvé CADA línea viva", pedido)
        self.assertIn("- Sobra: <archivo>:<línea>", pedido)

    def test_la_vuelta_con_el_mismo_oraculo_no_es_del_entorno(self):
        """[tanda 8, ola 3] La vuelta que reescribe el MISMO test no tiene nada que commitear, y
        eso se informaba como «no pude commitear el oráculo: es del entorno»."""
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        r, salida = self.correr(CASO="valido", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        self.assertNotIn("es del entorno", salida, salida[-2500:])
        # Desde la tanda 12 el mismo oráculo es un rojo del intento ([C5v]), no un commit vacío.
        self.assertIn("en esta vuelta no cambiaste ni tests/test_s1.py", salida)
        self.assertFalse((self.d / ".metricas" / "entorno-T01b").exists())

    def test_la_vuelta_que_solo_cambia_la_referencia_se_rechaza_en_el_intento(self):
        """[tanda 11 ola 3, tanda 12 ola 1] Ultra reescribió sólo `src/vistas.py`: se aceptaba y
        la tarea quedaba roja sin gastar los otros intentos. Ahora es un rojo con el camino."""
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        r, salida = self.correr(CASO="valido", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        self.assertIn("✗ en esta vuelta no cambiaste ni tests/test_s1.py", salida, salida[-2500:])
        self.assertIn("- Sobra: <archivo>:<línea>", salida)
        self.assertNotIn("aceptado y copiado", salida)

    def test_la_vuelta_que_anota_sobra_no_da_ese_rojo(self):
        """El par: una línea «- Sobra:» en las decisiones es una de las dos salidas válidas."""
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        r, salida = self.correr(CASO="sobra", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        self.assertNotIn("en esta vuelta no cambiaste", salida, salida[-2500:])
        self.assertIn("aceptado y copiado", salida, salida[-2500:])

    def test_la_vuelta_que_solo_anota_una_nota_en_las_decisiones_se_rechaza(self):
        """Escribir en las decisiones que los mutantes están resueltos no cambia el oráculo.

        Medido el 2026-12-14 (banco de la vuelta, caso C, Lightning): la vuelta agregó
        «- Mutantes del gate resueltas: …» a las decisiones, sin tocar el test ni anotar
        «- Sobra:», y [C5v] la dejó pasar porque el enunciado había cambiado. Sólo una línea
        «- Sobra:» es salida válida del lado del enunciado.
        """
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        r, salida = self.correr(CASO="nota", REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /")
        self.assertIn("en esta vuelta no cambiaste", salida, salida[-2500:])
        self.assertNotIn("aceptado y copiado", salida, salida[-2500:])

    # La vuelta real de T04 en clasificados-v2 (2026-12-26): la sesión termina sola, rc 0, sin
    # tocar el test ni el enunciado; seguida en su sesión (`--continue`), anota la línea que sobra.
    OPENCODE_VUELTA_CALLADA = r'''#!/usr/bin/env bash
echo "$*" >> "$OPENCODE_LLAMADO"
[ "$1" = agent ] && exit 0
if [ "$1" = run ] && [ "$2" = "--continue" ]; then
  CASO=sobra exec bash "$CLAUDE_FALSO" -p "${@: -1}"
fi
if [ "$1" = run ] && [ "$2" = "--agent" ]; then
  [ "$VUELTA_CALLADA" = 1 ] && exit 0
  MODELO_FALSO="$5" exec bash "$CLAUDE_FALSO" -p "${@: -1}"
fi
exit 0
'''

    def _vuelta_callada(self, **env):
        (self.bin / "opencode").write_text(self.OPENCODE_VUELTA_CALLADA)
        r, salida = self.correr(CASO="valido")
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        antes = self.opencode.read_text()
        r, salida = self.correr(CASO="valido", REESCRIBIR_TESTS="1", VUELTA_CALLADA="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /",
                                **env)
        llamadas = [l for l in self.opencode.read_text()[len(antes):].splitlines()
                    if l.startswith("run ")]
        return salida, llamadas

    def test_la_vuelta_que_termina_sin_cambiar_el_oraculo_se_sigue_en_su_sesion(self):
        """En la vuelta el test ya declara el grupo, así que «¿escribió el test?» es cierto de
        entrada y la sesión que terminó sin tocar nada no se seguía: [C5v] la acusaba hasta el
        punto muerto. Entregar, en la vuelta, es cambiar el oráculo."""
        salida, llamadas = self._vuelta_callada()
        self.assertEqual(2, len(llamadas), llamadas)
        self.assertTrue(llamadas[1].startswith("run --continue --agent build"), llamadas[1])
        self.assertIn("- Sobra: <archivo>:<línea>", llamadas[1])
        self.assertNotIn("en esta vuelta no cambiaste", salida, salida[-2500:])
        self.assertIn("aceptado y copiado", salida, salida[-2500:])

    def test_el_par_la_vuelta_callada_sin_seguimientos_sigue_siendo_c5v(self):
        salida, llamadas = self._vuelta_callada(SEGUIMIENTOS_ARQ=0)
        self.assertEqual(1, len(llamadas), llamadas)
        self.assertIn("en esta vuelta no cambiaste ni tests/test_s1.py", salida, salida[-2500:])
        self.assertNotIn("aceptado y copiado", salida)

    def _cambio(self, dir_, test="tests/t.py", enun="tareas/T.md"):
        """Corre `vuelta_cambio_el_oraculo` sola, sacada del script; devuelve su código."""
        import re, subprocess
        texto = (pathlib.Path(tm.SCRIPTS) / "escribir-tests.sh").read_text()
        funcion = re.search(r"^vuelta_cambio_el_oraculo\(\) \{\n.*?^\}\n", texto, re.S | re.M)
        self.assertIsNotNone(funcion)
        return subprocess.run(["bash", "-c", funcion.group(0) + 'vuelta_cambio_el_oraculo "$@"',
                               "_", str(dir_), test, enun], capture_output=True).returncode

    def test_un_error_de_git_no_cuenta_como_oraculo_cambiado(self):
        """Revisión G2 (Qwen): con `! git diff --quiet`, un 128 —no es un repo— era «cambió»."""
        self.assertEqual(1, self._cambio(self.tmp / "no-es-un-repo"))

    def test_el_par_un_test_cambiado_o_una_sobra_si_cuentan(self):
        self.assertEqual(1, self._cambio(self.d, "tests/test_viejo.py", "tareas/T01b-cosa.md"))
        (self.d / "tests" / "test_viejo.py").write_text(VIEJO + "# otro assert\n")
        self.assertEqual(0, self._cambio(self.d, "tests/test_viejo.py", "tareas/T01b-cosa.md"))
        tm.correr("git checkout -q -- tests/test_viejo.py", self.d)
        with open(self.d / "tareas" / "T01b-cosa.md", "a") as f:
            f.write("- Sobra: src/servicios/s1.py:5 — no lo pide.\n")
        self.assertEqual(0, self._cambio(self.d, "tests/test_viejo.py", "tareas/T01b-cosa.md"))

    def _modelos_de_la_vuelta(self, **env):
        """Corre una pasada y su vuelta por mutantes; devuelve los modelos de cada una."""
        r, salida = self.correr(CASO="valido", **env)
        self.assertIn("aceptado y copiado", salida, salida[-2500:])
        primera = self.opencode.read_text() if self.opencode.exists() else ""
        caso = env.pop("CASO_VUELTA", "sobra")
        aceptado = env.pop("ESPERA_ACEPTADO", "1") == "1"
        r, salida = self.correr(CASO=caso, REESCRIBIR_TESTS="1",
                                MOTIVO_EXTERNO_TESTS="✗ sobreviven mutantes: src/servicios/s1.py:5 * por /",
                                **env)
        if aceptado:
            self.assertIn("aceptado y copiado", salida, salida[-2500:])
        todo = self.opencode.read_text() if self.opencode.exists() else ""
        return primera, todo[len(primera):], salida

    def test_la_vuelta_por_mutantes_la_hace_minimax_por_omision(self):
        """Banco de la vuelta por mutantes (2026-12-15): MiniMax resolvió 3 de 3 y Ultra 0 de 3.
        La vuelta usa `MODELO_ARQ_VUELTA`, MiniMax por omisión; la primera pasada sigue con el
        grande (era Ultra hasta que NVIDIA lo retiró, 2026-12-21)."""
        grande = modelo_por_omision("MODELO_NVIDIA_GRANDE")
        primera, vuelta, salida = self._modelos_de_la_vuelta()
        self.assertIn(f"--model {grande}", primera)
        self.assertNotIn("minimax", primera)
        self.assertIn("--model nvidia/minimaxai/minimax-m3.1-flash", vuelta)
        self.assertNotIn(grande, vuelta)
        self.assertIn("minimax-m3.1-flash", salida)

    def test_la_vuelta_que_no_llego_al_modelo_pasa_al_respaldo(self):
        """Tanda 15, ola 1: en las dos vueltas MiniMax no respondió —`Too Many Requests` en el log
        de opencode, nada escrito— y el gate lo informaba como «no cambiaste el test» hasta el
        punto muerto. Un intento sin ningún cambio y con un error de la API en ese log es de la
        plataforma: no cuenta contra la tarea y el siguiente lo hace el modelo de respaldo."""
        _, vuelta, salida = self._modelos_de_la_vuelta(CASO_VUELTA="cae_la_api",
                                                       ARQ_PLATAFORMA_ESPERA=0)
        self.assertIn("la plataforma cortó el intento: AI_APICallError: Too Many Requests", salida)
        self.assertNotIn("en esta vuelta no cambiaste", salida)
        self.assertIn("--model nvidia/minimaxai/minimax-m3.1-flash", vuelta)
        self.assertIn("--model nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b", vuelta)
        self.assertLess(vuelta.index("minimax"), vuelta.index("super-vl"), vuelta)

    def test_la_vuelta_que_no_hizo_nada_sin_error_de_la_api_sigue_siendo_del_modelo(self):
        """El par: el mismo intento vacío, sin error de la API en el log, es el modelo que no hizo
        la vuelta. Sigue el rojo [C5v] y no se cambia de modelo."""
        _, vuelta, salida = self._modelos_de_la_vuelta(CASO_VUELTA="nada", ARQ_PLATAFORMA_ESPERA=0,
                                                       ESPERA_ACEPTADO="0")
        self.assertIn("en esta vuelta no cambiaste", salida)
        self.assertNotIn("la plataforma cortó", salida)
        self.assertNotIn("super-vl", vuelta)

    def test_con_la_maquina_dormida_el_corte_de_la_vuelta_no_gasta_cortes(self):
        """Tanda 16, ola 1, U2: con la laptop cerrada, la vuelta gastó sus cortes en «Cannot
        connect». Si la máquina se durmió durante el intento, se repite sin contar: con
        CORTES_MAX=0 el primer corte ya cortaría la tarea."""
        _, vuelta, salida = self._modelos_de_la_vuelta(
            CASO_VUELTA="cae_la_api", ARQ_PLATAFORMA_ESPERA=0, CORTES_MAX=0,
            METODO_SLEEPTIME_CMD="echo '{ sec = 9999999999, usec = 0 }'")
        self.assertIn("la máquina se durmió durante el intento", salida)
        self.assertIn("super-vl", vuelta)

    def test_un_sueno_anterior_al_intento_no_salva_el_corte(self):
        """El par: con el último sueño antes del intento, CORTES_MAX=0 corta en el primero."""
        _, _, salida = self._modelos_de_la_vuelta(
            CASO_VUELTA="cae_la_api", ARQ_PLATAFORMA_ESPERA=0, CORTES_MAX=0,
            METODO_SLEEPTIME_CMD="echo '{ sec = 1, usec = 0 }'", ESPERA_ACEPTADO="0")
        self.assertNotIn("se durmió", salida)
        self.assertIn("cortes seguidos y el último fue de plataforma", salida)
        self.assertNotIn("aceptado y copiado", salida)

    def test_la_etapa_que_agoto_los_cortes_de_plataforma_deja_su_marca(self):
        """Banco de estados, 2026-12-20: 8 de 8 corridas terminaron en «cortes seguidos y el
        último fue de plataforma» por 429, y `correr-todo.sh` las habría informado como «los
        tests no pasaron su propia validación. Los escribe una persona». Sin una marca en
        `.metricas/` el consumidor no tiene cómo distinguirlas."""
        _, salida = self.correr(CASO="cae_la_api", MODELO_ARQ="nvidia/minimaxai/minimax-m3.1-flash",
                                ARQ_PLATAFORMA_ESPERA=0, CORTES_MAX=0)
        self.assertIn("cortes seguidos y el último fue de plataforma", salida, salida[-2500:])
        self.assertTrue((self.d / ".metricas" / "plataforma-T01b").exists(),
                        "la etapa cortada por la plataforma no dejó marca para el consumidor")

    def test_un_rechazo_de_verdad_no_deja_marca_de_plataforma(self):
        """El par: un test vacuo rechazado es del agente, y no puede salir con la marca."""
        _, salida = self.correr(CASO="vacuo")
        self.assertRechazado(salida, "")
        self.assertFalse((self.d / ".metricas" / "plataforma-T01b").exists(),
                         "un rechazo del agente quedó marcado como corte de plataforma")

    def test_la_marca_de_una_corrida_anterior_no_tapa_el_rechazo_de_hoy(self):
        """Una marca que quedó de otra corrida haría pasar el rechazo de hoy por plataforma."""
        (self.d / ".metricas").mkdir(exist_ok=True)
        (self.d / ".metricas" / "plataforma-T01b").write_text("de ayer\n")
        _, salida = self.correr(CASO="vacuo")
        self.assertRechazado(salida, "")
        self.assertFalse((self.d / ".metricas" / "plataforma-T01b").exists(),
                         "la marca vieja sobrevivió a la corrida nueva")

    def test_modelo_arq_vuelta_se_puede_cambiar(self):
        """El par: con MODELO_ARQ_VUELTA dado, la vuelta usa ése y la primera pasada no cambia."""
        primera, vuelta, _ = self._modelos_de_la_vuelta(MODELO_ARQ_VUELTA="prov/vuelta-x")
        self.assertIn("--model prov/vuelta-x", vuelta)
        self.assertNotIn("vuelta-x", primera)

    def test_con_motor_claude_la_vuelta_no_cambia_de_modelo(self):
        """MiniMax corre por NVIDIA: con ARQ_MOTOR=claude la vuelta sigue con MODELO_ARQ."""
        self._modelos_de_la_vuelta(ARQ_MOTOR="claude")
        self.assertIn("\n--model\nclaude-opus-5-5\n", self.args.read_text())
        self.assertNotIn("minimax", self.args.read_text())

    def test_autor_desconocido_es_error(self):
        """[C1] Otro valor de AUTOR_TESTS: error y salida 1, sin lanzar a nadie."""
        r, salida = self.correr(CASO="valido", AUTOR_TESTS="raro")
        self.assertEqual(1, r.returncode, salida)
        self.assertIn("AUTOR_TESTS=raro", r.stderr)
        self.assertFalse(self.args.exists())


if __name__ == "__main__":
    unittest.main()
