"""U04 del plan de unificación: lo que quedó abierto el 2026-12-11.

Una clase por ítem del contrato (C1–C6). Usa el andamio de la suite del método (`Proyecto` y
`correr` de test_metodo.py), que copia la plantilla del gate en un repo de juguete.
"""
import os
import pathlib
import re
import shutil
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
