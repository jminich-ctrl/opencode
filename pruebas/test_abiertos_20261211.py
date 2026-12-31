"""U04 del plan de unificación: lo que quedó abierto el 2026-12-11.

Una clase por ítem del contrato (C1–C6). Usa el andamio de la suite del método (`Proyecto` y
`correr` de test_metodo.py), que copia la plantilla del gate en un repo de juguete.
"""
import os
import pathlib
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases

RAIZ = tm.RAIZ
SCRIPTS = tm.SCRIPTS


class TestConLimiteCortaALosNSegundos(unittest.TestCase):
    """[C1] El guardián dormía en tramos fijos de 15 s: `con_limite 4` cortaba a los 15."""

    # El comando anota cuántos segundos pasaron cuando le llega el TERM: eso es el corte, y no
    # lo que tarda `con_limite` en volver, que suma los 5 s de gracia antes del KILL.
    PY = ("import signal,sys,time;t0=time.time();"
          "signal.signal(signal.SIGTERM,lambda *a:(open(sys.argv[1],'w').write("
          "str(time.time()-t0)),sys.exit(0)));time.sleep(120)")

    def corte(self, segundos):
        """Corre `con_limite segundos` sobre el comando y devuelve (código, segundos al TERM)."""
        d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-u04-limite-"))
        self.addCleanup(shutil.rmtree, d, True)
        marca = d / "corte"
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; '
                      f'con_limite {segundos} python3 -c "{self.PY}" "{marca}"; echo "rc=$?"',
                      RAIZ)
        self.assertTrue(marca.exists(), f"el comando no recibió el TERM\n{r.stdout}{r.stderr}")
        return r.stdout, float(marca.read_text())

    def test_corta_a_los_n_segundos_y_no_al_tramo_siguiente(self):
        for n in (4, 17):   # 4: antes del primer tramo; 17: un tramo entero y 2 s más
            with self.subTest(segundos=n):
                salida, t = self.corte(n)
                self.assertIn("rc=142", salida, "un corte por tiempo sale 142")
                self.assertLessEqual(abs(t - n), 2,
                                     f"con_limite {n} cortó a los {t:.1f}s")


    def test_un_limite_con_cero_adelante_no_es_octal(self):
        """[C1] `con_limite 08` corta a los 8 s: en bash, «08» es un octal inválido."""
        salida, t = self.corte("08")
        self.assertIn("rc=142", salida, salida)
        self.assertLessEqual(abs(t - 8), 2, f"con_limite 08 cortó a los {t:.1f}s")

    # Un agente que lanza un comando en su propia sesión, como el shell de OpenCode.
    AGENTE = ("import subprocess,sys,time;"
              "subprocess.Popen(sys.argv[1:],start_new_session=True);time.sleep(120)")

    def test_el_corte_alcanza_a_lo_que_el_agente_lanzo_en_otro_grupo(self):
        """El huérfano seguía escribiendo en el árbol mientras el runner lo juzgaba. Recibe el
        TERM (tiene que poder restaurar) y, si lo ignora, el KILL."""
        for ignora in (False, True):
            with self.subTest(ignora_term=ignora):
                d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-huerfano-"))
                self.addCleanup(shutil.rmtree, d, True)
                late = d / "late"
                hijo = d / "hijo.sh"
                hijo.write_text(
                    f"trap '{'' if ignora else f'echo si > {d}/restauro; exit 0'}' TERM\n"
                    f"for i in $(seq 60); do echo $i > {late}; sleep 0.5; done\n")
                r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; con_limite 3 '
                              f'python3 -c "{self.AGENTE}" bash {hijo} >/dev/null 2>&1; echo "rc=$?"', RAIZ)
                self.assertIn("rc=142", r.stdout)
                antes = late.read_text()
                time.sleep(1.5)
                self.assertEqual(antes, late.read_text(), "el comando del agente sigue vivo")
                self.assertEqual(not ignora, (d / "restauro").exists())

    def test_el_corte_no_toca_lo_que_no_lanzo_el_agente(self):
        """Un proceso del runner, en el grupo del runner o en otro, sobrevive al corte."""
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; sleep 40 & a=$!; '
                      f'python3 -c "import os,time;os.setsid();time.sleep(40)" & b=$!; '
                      f'con_limite 2 sleep 30; echo "rc=$?"; '
                      f'kill -0 $a && kill -0 $b && echo vivos; kill $a $b', RAIZ)
        self.assertIn("rc=142", r.stdout)
        self.assertIn("vivos", r.stdout, r.stderr)

    def test_el_grupo_del_runner_no_entra_en_los_que_se_cortan(self):
        """Un hijo que comparte grupo con el runner no lo arrastra; uno en grupo propio, sí va."""
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; sleep 5 & a=$!; '
                      f'python3 -c "import os,time;os.setsid();time.sleep(5)" & b=$!; sleep 1; '
                      f'echo "$b=[$(grupos_del_arbol $$ | xargs)]"; kill $a $b', RAIZ)
        b, grupos = r.stdout.strip().split("=")
        self.assertEqual(f"[{b}]", grupos, r.stderr)

    def test_un_142_del_propio_comando_no_es_un_corte(self):
        """[C1] 142 es «lo cortamos nosotros»: si el comando sale 142 solo, no es eso."""
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; '
                      f'con_limite 30 bash -c "exit 142"; echo "rc=$?"', RAIZ)
        self.assertIn("rc=1", r.stdout.split(), r.stdout + r.stderr)


class TestCoherenciaCuentaCadaViolacion(unittest.TestCase):
    """[C2] El paso 5 sumaba 1 al contador aunque el chequeo imprimiera k ✗."""

    def setUp(self):
        self.p = tm.Proyecto()

    def tearDown(self):
        self.p.tirar()

    def gate_con_arquitectura(self, cuerpo):
        """Pone un `_arquitectura.py` falso con ese cuerpo y corre el gate de integración."""
        (self.p.dir / "scripts" / "_arquitectura.py").write_text(cuerpo)
        self.p.implementar()
        self.p.git("add -A"); self.p.git('commit -qm "arquitectura falsa"')
        r = self.p.gate()
        paso5 = r.stdout.split("── 5. Coherencia")[1].split("── 6.")[0]
        rojas = len([l for l in r.stdout.splitlines() if l.startswith("  ✗ ")])
        m = re.search(r"GATE ROJO \((\d+) fallo", r.stdout)
        return r, paso5, rojas, (int(m.group(1)) if m else 0)

    def test_k_violaciones_suben_k_el_contador(self):
        r, paso5, rojas, dicho = self.gate_con_arquitectura(
            "import sys\n"
            "for i in range(3):\n"
            "    print(f'  ✗ divergencia {i}: datos importa rutas')\n"
            "sys.exit(1)\n")
        self.assertEqual(paso5.count("  ✗ "), 3, r.stdout)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(dicho, rojas,
                         f"imprimió {rojas} ✗ y el veredicto dice {dicho}\n{r.stdout}")

    def test_un_error_sin_marca_cuenta_uno(self):
        """La rama de respaldo: sale con error sin imprimir ✗ y sigue siendo un fallo."""
        r, paso5, rojas, dicho = self.gate_con_arquitectura("import sys\nsys.exit(1)\n")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertEqual(dicho, rojas + 1, r.stdout)


class TestSuiteReservadaSinTestsEsRoja(unittest.TestCase):
    """[C3] Una suite reservada que existe y no corre ni un test es rojo, con su motivo."""

    MOTIVO = ("  ✗ ⊘ no declarado como legítimo: la suite reservada existe (1 archivo/s) y "
              "este corredor no ejecutó ni un test")

    def setUp(self):
        self.p = tm.Proyecto()
        self.res = pathlib.Path(tempfile.mkdtemp(prefix="prueba-u04-reservados-"))

    def tearDown(self):
        self.p.tirar()
        shutil.rmtree(self.res, True)

    def gate(self, cuerpo):
        """Escribe la suite reservada con ese cuerpo y corre el gate de integración."""
        (self.res / "test_reservado.py").write_text(cuerpo)
        self.p.implementar()
        return tm.correr("bash scripts/gate.sh", self.p.dir, TAREA="", RESERVADOS=self.res)

    def test_cero_tests_corridos_da_rojo_con_su_motivo(self):
        # Estilo pytest corrido por `unittest discover`: no colecta nada, y el assert es falso.
        r = self.gate("def test_compone():\n    assert 1 == 2\n")
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn(self.MOTIVO, r.stdout, r.stdout[-1500:])
        self.assertNotIn("GATE VERDE", r.stdout)

    def test_una_suite_toda_salteada_tampoco_corrio(self):
        """Revisión G2 de Codex, 2026-12-25: «Ran 1 test … OK (skipped=1)» daba verde."""
        r = self.gate("import unittest\n\nclass TestC(unittest.TestCase):\n"
                      "    def test_c(self):\n        self.skipTest('después')\n")
        self.assertIn(self.MOTIVO, r.stdout, r.stdout[-1500:])
        self.assertNotIn("de composición", r.stdout, r.stdout[-1500:])

    def test_un_salteado_entre_otros_que_corren_no_la_vacia(self):
        """El par: con un caso que corre, el salteado no convierte la suite en vacía."""
        r = self.gate("import unittest\n\nclass TestC(unittest.TestCase):\n"
                      "    def test_c(self):\n        self.assertTrue(True)\n"
                      "    def test_d(self):\n        self.skipTest('después')\n")
        self.assertNotIn("no ejecutó ni un test", r.stdout, r.stdout[-1500:])
        self.assertIn("de composición", r.stdout, r.stdout[-1500:])

    def test_una_suite_que_corre_no_cae_en_ese_motivo(self):
        """El control: el rojo de arriba es por los cero tests, no por tener suite."""
        r = self.gate("import unittest\n\nclass TestC(unittest.TestCase):\n"
                      "    def test_c(self):\n        self.assertTrue(True)\n")
        self.assertNotIn("no ejecutó ni un test", r.stdout, r.stdout[-1500:])
        self.assertIn("de composición", r.stdout, r.stdout[-1500:])


class TestValidarPlanNoAcusaLoCitado(unittest.TestCase):
    """[C4] Un archivo que el enunciado cita y existe en el repo no es un pedido de escribirlo.

    Reproducido con `experimentos/plan-ajuste-20261210/PLAN.md`: T01 y T07 citaban
    `experimentos/ta_brazo.sh` y `escribir-tests.sh`, que existen desde la raíz del repo, y el
    validador sólo miraba junto al PLAN.md.
    """

    def setUp(self):
        self.p = tm.Proyecto()

    def tearDown(self):
        self.p.tirar()

    def test_lo_citado_no_es_rojo_y_lo_pedido_sigue_siendolo(self):
        (self.p.repo / "experimentos").mkdir()
        (self.p.repo / "experimentos" / "brazo.sh").write_text("echo brazo\n")
        (self.p.repo / "docs").mkdir()
        (self.p.repo / "docs" / "nota-citada.md").write_text("una nota\n")
        t = self.p.dir / "tareas" / "T01-cosa.md"
        t.write_text(t.read_text().replace(
            "## Tests", "## Contrato\n\n"
            "- [C1] `src/cosa.py` hace lo que hace `experimentos/brazo.sh`, como cuenta "
            "`nota-citada.md`, y deja el resultado en `src/inventado.py`.\n\n## Tests"))
        self.p.git("add -A"); self.p.git('commit -qm "cita"')
        r = tm.correr(f"python3 {SCRIPTS}/validar-plan.py", self.p.dir, PLAN="PLAN.md",
                      PYTHONDONTWRITEBYTECODE=1)
        self.assertNotIn("«experimentos/brazo.sh»", r.stdout, r.stdout)
        self.assertNotIn("«nota-citada.md»", r.stdout, r.stdout)
        self.assertIn("le pide escribir «src/inventado.py»", r.stdout,
                      f"un archivo que no existe y nadie escribe sigue siendo rojo\n{r.stdout}")


    def test_crear_un_homonimo_de_un_archivo_del_repo_sigue_siendo_rojo(self):
        """[C4] «Creá `brazo.sh`» con un `brazo.sh` trackeado en otro lado no es una cita."""
        (self.p.repo / "experimentos").mkdir()
        (self.p.repo / "experimentos" / "brazo.sh").write_text("echo brazo\n")
        t = self.p.dir / "tareas" / "T01-cosa.md"
        t.write_text(t.read_text().replace(
            "## Tests", "## Contrato\n\n- [C1] Creá `brazo.sh` en la raíz de este proyecto.\n\n## Tests"))
        self.p.git("add -A"); self.p.git('commit -qm "pide crear"')
        r = tm.correr(f"python3 {SCRIPTS}/validar-plan.py", self.p.dir, PLAN="PLAN.md",
                      PYTHONDONTWRITEBYTECODE=1)
        self.assertIn("le pide escribir «brazo.sh»", r.stdout, r.stdout)


class TestPacmanTieneDecisionesCerradas(unittest.TestCase):
    """[C5] El OBJETIVO de pacman cierra las decisiones que su plan ya tomó."""

    def test_decisiones_abiertas_lo_acepta(self):
        r = tm.correr(f"python3 {SCRIPTS}/decisiones_abiertas.py ejemplo-pacman/PLAN.md",
                      RAIZ, PYTHONDONTWRITEBYTECODE=1)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("✗", r.stdout)

    def test_las_decisiones_citan_de_donde_salen(self):
        texto = (RAIZ / "ejemplo-pacman" / "OBJETIVO.md").read_text()
        self.assertIn("\n## Decisiones cerradas\n", texto)
        seccion = texto.split("\n## Decisiones cerradas\n")[1].split("\n## ")[0]
        self.assertIn("PLAN.md", seccion)
        self.assertIn("Manhattan", seccion, "la decisión de cómo persiguen los fantasmas")
        self.assertIn("(fila, columna)", seccion)


class TestLasCopiasCuentanComoLaPlantilla(unittest.TestCase):
    """[C6] El conteo del paso 5 llegó a la plantilla y a las dos copias."""

    def test_las_tres_cuentan_cada_violacion(self):
        for g in ("plantillas/gate.sh", "ejemplo-clasificados/scripts/gate.sh",
                  "ejemplo-pacman/scripts/gate.sh"):
            with self.subTest(gate=g):
                texto = (RAIZ / g).read_text()
                self.assertIn("FALLOS=$((FALLOS+${N_ARQ:-0}))", texto)
                self.assertNotIn('else echo "$OUT"; FALLOS=$((FALLOS+1)); fi', texto)


if __name__ == "__main__":
    unittest.main()


class TestElCommitDelGateNoLlevaLaInfraestructura(unittest.TestCase):
    """Hallado en la corrida real de U05 (2026-12-11): con un `.gitignore` corto, el commit
    «gate verde» de `cerrar_con_gate` metió `.pedido.txt` —el prompt del ejecutor— en la rama
    de la tarea, y de ahí al tronco. El commit no lleva lo que escribe el runner, diga lo que
    diga el `.gitignore`."""

    def test_pedido_y_log_quedan_fuera_y_el_trabajo_entra(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        tm.correr("git init -q && git commit -q --allow-empty -m base", d)
        os.makedirs(os.path.join(d, "scripts"))
        os.makedirs(os.path.join(d, "src"))
        with open(os.path.join(d, "scripts", "gate.sh"), "w") as f:
            f.write("exit 0\n")
        for nombre, texto in ((".gitignore", "__pycache__/\n"), (".pedido.txt", "el prompt"),
                              (".tests.log", "x"), ("src/x.py", "X = 1\n")):
            with open(os.path.join(d, nombre), "w") as f:
                f.write(texto)
        tm.correr("git add scripts .gitignore && git commit -qm andamio", d)
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; '
                      f'cerrar_con_gate "{d}/.tarea.log" T01; echo "rc=$?"', d)
        self.assertIn("rc=0", r.stdout, r.stdout + r.stderr)
        r = tm.correr("git show --name-only --format=%s HEAD", d)
        archivos = r.stdout.split()
        self.assertIn("src/x.py", archivos, r.stdout)
        self.assertNotIn(".pedido.txt", archivos, r.stdout)
        self.assertNotIn(".tests.log", archivos, r.stdout)
        self.assertNotIn(".tarea.log", archivos, r.stdout)

    def armar(self, d, sub=""):
        """Un repo con el gate falso que da verde, en `sub` si el proyecto es anidado."""
        tm.correr("git init -q && git commit -q --allow-empty -m base", d)
        proy = os.path.join(d, sub) if sub else d
        os.makedirs(os.path.join(proy, "scripts"))
        os.makedirs(os.path.join(proy, "src"))
        with open(os.path.join(proy, "scripts", "gate.sh"), "w") as f:
            f.write("exit 0\n")
        return proy

    def test_un_artefacto_versionado_no_se_toca(self):
        """Un `.artefactos/` versionado (Pacman tiene uno) no sale del commit ni del tronco, y un
        cambio legítimo a él entra."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        self.armar(d)
        os.makedirs(os.path.join(d, ".artefactos"))
        with open(os.path.join(d, ".artefactos", "a.txt"), "w") as f:
            f.write("v1")
        tm.correr("git add -A && git commit -qm andamio", d)
        with open(os.path.join(d, ".artefactos", "a.txt"), "w") as f:
            f.write("v2")
        tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; cerrar_con_gate "{d}/.tarea.log" T01', d)
        r = tm.correr("git show --name-status --format=%s HEAD", d)
        self.assertIn("M\t.artefactos/a.txt", r.stdout, r.stdout)
        self.assertEqual(tm.correr("git ls-files .artefactos", d).stdout.strip(), ".artefactos/a.txt")

    def test_con_el_proyecto_anidado_el_pedido_de_la_raiz_queda_afuera(self):
        """El runner deja `.pedido.txt` en la raíz del worktree y el gate corre en el proyecto."""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        proy = self.armar(d, "app")
        tm.correr("git add -A && git commit -qm andamio", d)
        with open(os.path.join(d, ".pedido.txt"), "w") as f:
            f.write("el prompt")
        with open(os.path.join(proy, "src", "x.py"), "w") as f:
            f.write("X = 1\n")
        tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; cerrar_con_gate "{d}/.tarea.log" T01', proy)
        archivos = tm.correr("git show --name-only --format=%s HEAD", d).stdout.split()
        self.assertIn("app/src/x.py", archivos)
        self.assertNotIn(".pedido.txt", archivos)


class TestValidarPlanYLosArchivosDeLaCorrida(unittest.TestCase):
    """Cierre del 2026-12-11: «escribe `imposible: <motivo>` en `veredicto.txt`» (plan de
    ajuste, T06) describe una salida del código, no un archivo que el agente commitea. El par
    discriminante: el imperativo y el código fuente siguen siendo rojo."""

    def setUp(self):
        self.p = tm.Proyecto()

    def tearDown(self):
        self.p.tirar()

    def validar(self, contrato):
        t = self.p.dir / "tareas" / "T01-cosa.md"
        t.write_text(t.read_text().replace("## Tests", f"## Contrato\n\n- [C1] {contrato}\n\n## Tests"))
        self.p.git("add -A"); self.p.git('commit -qm "contrato"')
        return tm.correr(f"python3 {SCRIPTS}/validar-plan.py", self.p.dir, PLAN="PLAN.md",
                         PYTHONDONTWRITEBYTECODE=1).stdout

    def test_una_salida_de_datos_descrita_en_tercera_persona_no_es_rojo(self):
        salida = self.validar("Si falla, `src/cosa.py` escribe `fallo: <motivo>` en `veredicto.txt`.")
        self.assertNotIn("«veredicto.txt»", salida, salida)

    def test_el_imperativo_sigue_siendo_rojo(self):
        salida = self.validar("Escribí el resumen en `veredicto.txt`.")
        self.assertIn("le pide escribir «veredicto.txt»", salida, salida)

    def test_un_dato_que_se_entrega_sigue_siendo_rojo(self):
        """[G2] El contraejemplo de Codex: sin marca de ejecución, y versionado, es un pedido."""
        salida = self.validar("Como parte de la entrega, la tarea escribe `config/catalogo.json` y lo versiona.")
        self.assertIn("le pide escribir «config/catalogo.json»", salida, salida)

    def test_un_salto_de_linea_no_corta_la_oracion(self):
        """[G2, 2ª vuelta] «Cuando falla,⏎ escribe `veredicto.txt`» es una sola oración."""
        salida = self.validar("Cuando la corrida falla,\nel programa escribe `veredicto.txt` con el motivo.")
        self.assertNotIn("«veredicto.txt»", salida, salida)

    def test_una_negrita_al_principio_de_linea_no_corta_la_oracion(self):
        salida = self.validar("Cuando la corrida falla,\n**el programa** escribe `veredicto.txt` con el motivo.")
        self.assertNotIn("«veredicto.txt»", salida, salida)

    def test_el_codigo_fuente_en_tercera_persona_sigue_siendo_rojo(self):
        salida = self.validar("El arnés genera `src/inventado.py` con la tabla.")
        self.assertIn("le pide escribir «src/inventado.py»", salida, salida)


class TestValidarPlanDiceQueLosIdsNoSonTNN(unittest.TestCase):
    """Un plan con ids `UNN` tiene tabla: el rojo tiene que decir que el método lee `TNN`, no que
    falta la tabla (plan de unificación, 2026-12-11)."""

    def test_ids_ajenos_se_nombran(self):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "PLAN.md").write_text("# Plan\n\n| # | Tarea | Depende de | Archivos | Estado |\n"
                                   "|---|---|---|---|---|\n| U01 | algo | — | x.py | pendiente |\n")
        r = tm.correr(f"python3 {SCRIPTS}/validar-plan.py", d, PLAN="PLAN.md")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("usa ids que el método no lee (U01)", r.stdout, r.stdout)

    def tabla(self, filas, extra=""):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "PLAN.md").write_text("# Plan\n\n| # | Tarea | Depende de | Archivos | Estado |\n"
                                   "|---|---|---|---|---|\n" + filas + extra)
        return tm.correr(f"python3 {SCRIPTS}/validar-plan.py", d, PLAN="PLAN.md").stdout

    def test_una_tabla_mezclada_es_roja(self):
        """[G2] Una fila U01 entre las T01 se perdía en silencio."""
        salida = self.tabla("| T01 | a | — | a.py | pendiente |\n| U02 | b | T01 | b.py | pendiente |\n")
        self.assertIn("ids que el método no lee (U02)", salida, salida)

    def test_una_fila_sin_barra_final_tambien_cuenta(self):
        salida = self.tabla("| T01 | a | — | a.py | pendiente |\n| U02 | b | T01 | b.py | pendiente\n")
        self.assertIn("ids que el método no lee (U02)", salida, salida)

    def test_otra_tabla_con_otros_ids_no_cuenta(self):
        salida = self.tabla("| T01 | a | — | a.py | pendiente |\n",
                            "\n## Gates\n\n| gate | qué | quién | cuándo | estado |\n|---|---|---|---|---|\n"
                            "| G3 | usar | persona | al final | pendiente |\n")
        self.assertNotIn("ids que el método no lee", salida, salida)


class TestElGateInterrumpidoDevuelveElCodigo(unittest.TestCase):
    """El paso 4 pone el código viejo para ver si los tests lo notan. Interrumpido ahí —el shell
    del agente tiene su propio tope— dejaba al ejecutor con su implementación revertida."""

    VIEJO, NUEVO = "def f():\n    return 1\n", "def f():\n    return 42\n"

    @staticmethod
    def leer(ruta):
        """git borra y recrea el archivo al revertirlo: leerlo justo ahí no es una falla."""
        try:
            return ruta.read_text()
        except FileNotFoundError:
            return ""

    def test_cortado_con_el_codigo_viejo_puesto_repone_el_nuevo(self):
        """Dos cortes: la señal a todo el grupo, y sólo al gate. En el segundo la suite no se
        entera, y el gate la esperaba entera antes de reponer (19,7 s el 2026-12-31) mientras
        quien corta al agente mata a los 5: se perdía la implementación."""
        for senal, mandar in ((signal.SIGTERM, os.killpg), (signal.SIGHUP, os.killpg),
                              (signal.SIGTERM, os.kill)):
            with self.subTest(senal=senal, a=mandar.__name__):
                p = tm.Proyecto()
                self.addCleanup(p.tirar)
                p.declarar("src/cosa.py")
                p.implementar(self.VIEJO)
                (p.dir / "tests" / "test_cosa.py").write_text(
                    "import time, unittest\nfrom src.cosa import f\n\n"
                    "class TestCosa(unittest.TestCase):\n    def test_f(self):\n"
                    "        if f() == 1:\n            time.sleep(20)\n"
                    "        self.assertEqual(f(), 42)\n")
                p.git("add -A"); p.git('commit -qm "código viejo"')
                p.implementar(self.NUEVO)
                ruta = p.dir / "src" / "cosa.py"
                proc = subprocess.Popen(["bash", "scripts/gate.sh"], cwd=p.dir,
                                        env=dict(os.environ, TAREA="T01"), start_new_session=True,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    limite = time.monotonic() + 30
                    while self.leer(ruta) != self.VIEJO and time.monotonic() < limite:
                        time.sleep(0.02)
                    self.assertEqual(self.VIEJO, self.leer(ruta), "el paso 4 no llegó a revertir")
                    time.sleep(0.3)
                    mandar(proc.pid, senal)
                    proc.wait(timeout=10)
                finally:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
                self.assertEqual(self.NUEVO, ruta.read_text())


class TestElRelojDelAgenteCuentaSinAvance(unittest.TestCase):
    """Un tope de tiempo total cortaba a quien venía escribiendo. Con `AVANCE_EN` el reloj vuelve a
    cero con cada versión nueva de los archivos; el que no deja ninguna se corta igual."""

    def correr(self, guion, avance="AVANCE_EN=.", limite=5, commit=True):
        d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-avance-")).resolve()
        self.addCleanup(tm.tirar_dir, d)
        subprocess.run("git init -q ." + (" && git -c user.name=a -c user.email=a@b commit -q "
                       "--allow-empty -m base" if commit else ""), shell=True, cwd=d, check=True)
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; unset LOG_VIGILADO; '
                      f'ARCHIVO_CORTE={d}/x.log.corte; export ARCHIVO_CORTE; '
                      f"{avance} con_limite {limite} bash -c {shlex.quote(guion)}; "
                      f'echo "rc=$?"; motivo_del_corte {d}/x.log', d)
        return r.stdout

    ESCRIBE = "for i in 1 2 3 4 5; do echo $i >> hecho.txt; sleep 2; done"

    def test_el_que_deja_versiones_nuevas_sigue_pasado_el_limite(self):
        self.assertIn("rc=0", self.correr(self.ESCRIBE))

    def test_un_nombre_con_acentos_y_un_repo_sin_commits_tambien_cuentan(self):
        guion = self.ESCRIBE.replace("hecho.txt", "'año 1.txt'")
        for commit in (True, False):
            with self.subTest(commit=commit):
                self.assertIn("rc=0", self.correr(guion, commit=commit))

    def test_no_poder_mirar_no_es_avanzar(self):
        """git que deja de contestar a mitad de camino no le regala tiempo a nadie."""
        self.assertIn("rc=142", self.correr("sleep 2; mv .git otro; sleep 30", limite=5))

    def test_la_llamada_siguiente_no_lo_hereda(self):
        d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-fuga-")).resolve()
        self.addCleanup(tm.tirar_dir, d)
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; unset LOG_VIGILADO; '
                      'AVANCE_EN=. con_limite 9 true; echo "queda=[$AVANCE_EN]"', d)
        self.assertIn("queda=[]", r.stdout)

    def test_sin_avance_en_el_limite_sigue_siendo_total(self):
        """El par: el mismo comando, sin la variable, se corta."""
        self.assertIn("rc=142", self.correr(self.ESCRIBE, avance=""))

    def test_el_que_va_y_vuelve_entre_dos_versiones_se_corta(self):
        s = self.correr("while :; do echo a > x.txt; sleep 1; echo b > x.txt; sleep 1; done")
        self.assertIn("rc=142", s)
        self.assertIn("límite total 5s sin avance", s)

    def test_escribir_solo_el_registro_no_es_avanzar(self):
        self.assertIn("rc=142", self.correr("while :; do date >> x.log; sleep 1; done"))

    def test_lo_que_lanza_el_agente_no_hereda_el_avance(self):
        self.assertIn("avance=[]", self.correr('echo "avance=[$AVANCE_EN]"'))


class TestElMuroDelGatewayEsPorPedido(unittest.TestCase):
    """El muro es el tope de UN pedido y se contaba desde que arrancó el agente: a los 20 minutos
    de trabajo, cualquier pausa con la conexión abierta era un corte."""

    CONECTA = ("import socket,sys,time\ns=socket.socket();s.bind(('127.0.0.1',0));s.listen(1)\n"
               "c=socket.create_connection(s.getsockname());v=s.accept()\n"
               "for i in range(4):\n  open(sys.argv[1],'a').write('x'*2000);time.sleep(8)\n"
               "time.sleep(24)\n")

    def correr(self, comando, muro, inactividad=15, limite=90):
        d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-muro-pedido-")).resolve()
        self.addCleanup(tm.tirar_dir, d)
        log = d / "a.log"
        log.write_text("x" * 2000)
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; con_limite {limite} '
                      f'{comando.format(log=log)}; echo "rc=$?"', RAIZ, LOG_VIGILADO=str(log),
                      INACTIVIDAD=inactividad, ARRANQUE=inactividad, GATEWAY_TOPE_S=muro)
        return r.stdout

    def test_pasado_el_muro_desde_el_arranque_una_pausa_no_lo_corta(self):
        """Escribe hasta los 24 s y espera hasta los 56: pasó el muro de 40 desde que arrancó, pero
        no desde su última letra."""
        self.assertIn("rc=0", self.correr(f"python3 -c {shlex.quote(self.CONECTA)} {{log}}", 40))

    def test_sin_conexion_y_trabajando_no_esta_colgado(self):
        """Una suite larga y muda: ni una letra ni un socket, y consume CPU."""
        gasta = "import time\nf=time.time()+40\nwhile time.time()<f: pass"
        self.assertIn("rc=0", self.correr(f"python3 -c {shlex.quote(gasta)}", 600))


class TestElGateCortadoNoDejaLaSuiteCorriendo(unittest.TestCase):
    def test_un_test_que_ignora_la_senal_tambien_se_apaga(self):
        """La suite va al fondo: si el gate se va sin matarla, queda huérfana."""
        p = tm.Proyecto()
        self.addCleanup(p.tirar)
        p.declarar("src/cosa.py")
        p.implementar("def f():\n    return 1\n")
        (p.dir / "tests" / "test_cosa.py").write_text(
            "import os, signal, time, unittest\nfrom src.cosa import f\n\n"
            "class TestCosa(unittest.TestCase):\n    def test_f(self):\n"
            "        if f() == 1:\n            signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "            open('/tmp/pid-%s' % os.path.basename(os.getcwd()), 'w').write(str(os.getpid()))\n"
            "            time.sleep(60)\n        self.assertEqual(f(), 42)\n")
        p.git("add -A"); p.git('commit -qm viejo')
        p.implementar("def f():\n    return 42\n")
        marca = pathlib.Path("/tmp") / f"pid-{p.dir.resolve().name}"
        self.addCleanup(lambda: marca.unlink(missing_ok=True))
        proc = subprocess.Popen(["bash", "scripts/gate.sh"], cwd=p.dir,
                                env=dict(os.environ, TAREA="T01"), start_new_session=True,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        limite = time.monotonic() + 40
        while not (marca.exists() and marca.read_text()) and time.monotonic() < limite:
            time.sleep(0.05)
        pid = int(marca.read_text())
        os.kill(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
        time.sleep(0.5)
        with self.assertRaises(ProcessLookupError, msg="el test quedó corriendo"):
            os.kill(pid, 0)


class TestMutarBajoNohup(unittest.TestCase):
    def test_con_la_senal_ignorada_cerrar_la_terminal_no_lo_corta(self):
        """`metodo correr` sigue con la terminal cerrada: el HUP que venía ignorado, sigue ignorado."""
        p = tm.Proyecto()
        self.addCleanup(p.tirar)
        p.implementar("def f():\n    return 42\n")
        p.git("add -A"); p.git('commit -qm candidata')
        listo = p.dir / "listo"
        suite = f"touch {listo}; sleep 0.4; grep -q 'return 42' src/cosa.py"
        proc = subprocess.Popen([sys.executable, str(SCRIPTS / "mutar.py")], cwd=p.dir,
                                env=dict(os.environ, BASE="HEAD~1", CODIGO="src", SUITE=suite),
                                preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        limite = time.monotonic() + 10
        while not listo.exists() and time.monotonic() < limite:
            time.sleep(0.02)
        proc.send_signal(signal.SIGHUP)
        salida, _ = proc.communicate(timeout=30)
        self.assertNotEqual(128 + signal.SIGHUP, proc.returncode, salida)
        self.assertNotIn("interrumpida", salida)


class TestLaClaveQueEscribioElTestNoEsContrato(unittest.TestCase):
    """Un ayudante que guarda la respuesta bajo claves suyas no le inventa nada al contrato."""

    WSGI = ("from src.web import app\n"
            "def _llamar(ruta):\n"
            "    capturado = {}\n"
            "    def start_response(status, headers, exc_info=None):\n"
            "        capturado['status'] = status\n"
            "        capturado['headers'] = headers\n"
            "    cuerpo = b''.join(app({'PATH_INFO': ruta}, start_response))\n")

    def obliga(self, texto):
        sys.path.insert(0, str(SCRIPTS))
        import _contrato
        return _contrato.claves_que_obliga(texto)

    def test_lo_que_el_ayudante_guarda_con_sus_claves_no_obliga(self):
        casos = {
            "clausura": self.WSGI + "    return capturado.get('status'), capturado['headers'], cuerpo\n",
            "devuelve el dict": self.WSGI + "    return capturado\n"
                                "def test_a():\n    r = _llamar('/')\n    assert r['status'] == '200'\n",
            "dict literal": "from src.web import pedir\n"
                            "def _g(u):\n    r = pedir(u)\n    return {'estado': r.code, 'texto': r.read()}\n"
                            "def test_a():\n    assert _g('/')['estado'] == 200\n",
        }
        for nombre, texto in casos.items():
            with self.subTest(nombre):
                self.assertEqual(set(), self.obliga(texto) - {"path_info"})

    def test_lo_que_viene_del_producto_sigue_obligando(self):
        casos = {
            "lo que devuelve": ("from src.d import leer\ndef test_a():\n    r = leer()\n"
                                "    r['otro'] = 1\n    assert r['otro'] == 1\n", {"otro"}),
            "reenviado": ("from src.d import leer\ndef test_a():\n    d = {}\n"
                          "    d['dato'] = leer()['fila_id']\n    assert d['dato']\n", {"fila_id"}),
            "clave que nadie escribió": ("from src.d import leer\ndef test_a():\n    d = {}\n"
                                         "    d['dato'] = leer()\n    assert d['otra_mas']\n", {"otra_mas"}),
            "se lo llena el producto": ("from src.d import llenar, leer\ndef test_a():\n    d = {}\n"
                                        "    d['total'] = leer()\n    llenar(d)\n"
                                        "    assert d['total'] == 3\n", {"total"}),
            "a veces del producto": ("from src.d import leer\ndef test_a():\n    d = {}\n"
                                     "    d['total'] = leer()\n    d = leer()\n"
                                     "    assert d['total'] == 3\n", {"total"}),
            "un `for` también lo liga": ("from src.d import leer\ndef test_a():\n    d = {}\n"
                                        "    d['total'] = 1\n    for d in leer():\n        pass\n"
                                        "    assert d['total'] == 3\n", {"total"}),
            "una rama devuelve lo del producto": (
                "from src.d import leer\ndef _g(x):\n    if x:\n        return {'total': leer()}\n"
                "    return leer()\ndef test_a():\n    assert _g(1)['total'] == 3\n", {"total"}),
            "un alias que se entrega": ("from src.d import llenar, leer\ndef test_a():\n    d = {}\n"
                                        "    d['total'] = leer()\n    e = d\n    llenar(e)\n"
                                        "    assert d['total'] == 3\n", {"total"}),
        }
        for nombre, (texto, esperado) in casos.items():
            with self.subTest(nombre):
                self.assertEqual(esperado, self.obliga(texto))


class TestElAlcanceNoLoEscribeElQueSeJuzga(unittest.TestCase):
    """El gate leía «Archivos que podés tocar» del árbol, que el ejecutor puede editar."""

    def setUp(self):
        self.p = tm.Proyecto()
        self.addCleanup(self.p.tirar)
        self.p.declarar("src/cosa.py")
        self.p.git("add -A"); self.p.git('commit -qm plan')
        self.p.implementar()
        self.md = next((self.p.dir / "tareas").glob("T01-*.md"))

    def paso2(self):
        salida = self.p.gate("T01").stdout
        return salida.split("── 2. Alcance")[1].split("── 3.")[0]

    def test_la_tarea_sin_tocar_el_enunciado_queda_dentro(self):
        self.assertIn("✓ todo dentro del alcance declarado", self.paso2())

    def test_agregarse_un_archivo_no_lo_habilita(self):
        texto = self.md.read_text()
        self.assertIn("src/cosa.py", texto)
        self.md.write_text(texto.replace("tocar:** ", f"tocar:** {self.md.relative_to(self.p.dir)}, src/otra.py, "))
        self.assertNotEqual(texto, self.md.read_text())
        (self.p.dir / "src" / "otra.py").write_text("X = 1\n")
        s = self.paso2()
        self.assertIn("fuera del alcance", s)
        self.assertIn("src/otra.py", s.split("fuera del alcance")[1].splitlines()[0])
        self.assertIn(self.md.name, s.split("fuera del alcance")[1].splitlines()[0])

    def test_agregar_el_campo_que_el_plan_no_puso_no_habilita(self):
        t = self.p.dir / "tareas" / "T01-cosa.md"
        con_campo = t.read_text()
        t.write_text(con_campo.replace("**Archivos que podés tocar:** src/cosa.py", ""))
        self.p.git("add -A"); self.p.git('commit -qm "sin alcance"')
        t.write_text(con_campo)
        r = self.p.gate("T01")
        self.assertIn('✗ la tarea T01 no declara "Archivos que podés tocar"', r.stdout, r.stdout[-1500:])

    def test_un_enunciado_con_acentos_en_el_nombre_tambien_sale_de_la_base(self):
        viejo = self.p.dir / "tareas" / "T01-cosa.md"
        t = viejo.rename(viejo.with_name("T01-año.md"))
        self.p.git("add -A"); self.p.git('commit -qm "nombre con acento"')
        t.write_text(t.read_text().replace("src/cosa.py", "src/cosa.py, src/otra.py"))
        (self.p.dir / "src" / "otra.py").write_text("X = 1\n")
        r = self.p.gate("T01")
        self.assertIn("src/otra.py", r.stdout.split("✗ archivos fuera del alcance")[1].splitlines()[0], r.stdout)

    def test_un_enunciado_que_la_base_no_tiene_se_lee_del_arbol(self):
        """Quien arma una tarea a mano y corre el gate antes de commitearla."""
        self.p.git(f"rm -q --cached {self.md.relative_to(self.p.dir)}")
        self.p.git('commit -qm "sin enunciado"')
        s = self.paso2()
        self.assertNotIn("no declara", s)
        self.assertNotIn("src/cosa.py", s.split("fuera del alcance")[-1].splitlines()[0])


class TestElRotuloAdentroDeLasComillas(unittest.TestCase):
    def test_el_gate_lee_la_ruta_y_no_el_rotulo(self):
        for decl in ("Archivo: `tests/test_cosa.py`, clase `TestCosa`.",
                     "- `Archivo: tests/test_cosa.py`, clase `TestCosa`."):
            with self.subTest(decl):
                p = tm.Proyecto()
                self.addCleanup(p.tirar)
                p.declarar("src/cosa.py")
                md = next((p.dir / "tareas").glob("T01-*.md"))
                texto = re.sub(r"(?m)^.*`[^`]*`, *clase `[^`]*`.*$", "", md.read_text())
                md.write_text(texto + f"\n{decl}\n")
                p.git("add -A"); p.git('commit -qm plan')
                p.implementar()
                salida = p.gate("T01").stdout
                self.assertNotIn("no está en el árbol", salida)
                self.assertNotIn("no declara su test", salida)

    def test_nadie_mas_lee_esa_declaracion_sin_quitar_el_rotulo(self):
        """Cinco lectores de la misma línea: se arreglan todos o el que falta miente."""
        for f in list(SCRIPTS.glob("*.sh")) + [RAIZ / "plantillas" / "gate.sh"]:
            for n, l in enumerate(f.read_text().splitlines(), 1):
                if "sed" in l and r"`\([^`]*\)`, *clase" in l:
                    self.assertIn("`Archivo: */`/", l, f"{f.name}:{n}")


class TestLaMutacionDelAgenteTienePresupuesto(unittest.TestCase):
    """El shell del agente corta a los 2 minutos; el gate de turnos T03 tardaba 11 (2026-12-27)."""

    CODIGO = "def f():\n    return 42\n\n\ndef g():\n    return 7\n\n\ndef h():\n    return 9\n"
    MATA = "grep -q 42 src/cosa.py && grep -q 7 src/cosa.py && grep -q 9 src/cosa.py"

    def setUp(self):
        self.p = tm.Proyecto()
        self.addCleanup(self.p.tirar)
        self.p.git("add -A"); self.p.git('commit -qm antes')
        self.p.implementar(self.CODIGO)

    def mutar(self, presupuesto, rapidas=99, suite=MATA):
        """Las primeras `rapidas` pasadas (la 1 es la de calibrar) vuelven ya; las demás cuelgan.
        Así el corte no depende de qué tan cargada esté la máquina."""
        cuenta = self.p.dir.parent / f"cuenta-{self.p.dir.name}"
        cuenta.unlink(missing_ok=True)
        self.addCleanup(cuenta.unlink, True)
        r = tm.correr(f"python3 {SCRIPTS}/mutar.py", self.p.dir, BASE="HEAD", CODIGO="src",
                      ARCHIVOS="src/cosa.py\n", PRESUPUESTO_MUTACION=presupuesto,
                      SUITE=f"echo x >> {cuenta}; [ $(wc -l < {cuenta}) -gt {rapidas} ] && sleep 60; {suite}")
        self.assertEqual(self.CODIGO, (self.p.dir / "src" / "cosa.py").read_text())
        return r

    def test_sin_presupuesto_prueba_todo(self):
        r = self.mutar("")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^  3 mutante\(s\) probados")
        self.assertNotIn("sin probar", r.stdout)

    def test_agotado_sin_vivos_no_es_un_pase(self):
        r = self.mutar("6", rapidas=2)
        self.assertEqual(6, r.returncode, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^  1 mutante\(s\) probados")
        self.assertIn("quedaron 2 mutante(s) sin probar", r.stdout)
        self.assertNotIn("todos los mutantes murieron", r.stdout)

    def test_agotado_con_vivos_los_muestra(self):
        r = self.mutar("6", rapidas=2, suite="true")
        self.assertIn(r.returncode, (1, 3), r.stdout + r.stderr)
        self.assertIn("→ src/cosa.py:2", r.stdout)
        self.assertIn("quedaron 2 mutante(s) sin probar", r.stdout)

    def test_la_pasada_que_corta_el_reloj_no_cuenta_como_muerte(self):
        r = self.mutar("6", rapidas=1)
        self.assertEqual(6, r.returncode, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^  0 mutante\(s\) probados")

    def test_el_ejecutor_lo_recibe_y_el_veredicto_no(self):
        tarea = (SCRIPTS / "correr-tarea.sh").read_text()
        lanza = [m.start() for m in re.finditer(r"(?m)^\s+opencode run ", tarea)]
        self.assertEqual(2, len(lanza))
        for i in lanza:
            self.assertIn("env PRESUPUESTO_MUTACION=", tarea[tarea.rfind("con_limite", 0, i):i])
        d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-presupuesto-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "scripts").mkdir()
        (d / "scripts" / "gate.sh").write_text('echo "PRES=[$PRESUPUESTO_MUTACION]"\n')
        r = tm.correr(f'. {SCRIPTS}/_comun.sh >/dev/null 2>&1; cerrar_con_gate {d}/x.log T01; cat {d}/x.log',
                      d, PRESUPUESTO_MUTACION="45")
        self.assertIn("PRES=[]", r.stdout, r.stdout + r.stderr)

    def test_el_gate_lo_informa_como_no_juzgado(self):
        (self.p.dir / "src" / "cosa.py").write_text("def f():\n    return 1\n")
        self.p.declarar("src/cosa.py")
        self.p.git("add -A"); self.p.git('commit -qm tarea')
        self.p.implementar("def f():\n    return 42\n")
        r = tm.correr("bash scripts/gate.sh", self.p.dir, TAREA="T01", PRESUPUESTO_MUTACION="0.01")
        self.assertIn("  ⊘ la mutación quedó a medias por tiempo", r.stdout, r.stdout[-1500:])
        self.assertIn("GATE VERDE", r.stdout, r.stdout[-1500:])
