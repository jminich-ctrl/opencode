"""`scripts/metodo`: la puerta conversacional del método.

Jose, el 2026-12-21: «es demasiado complicado, yo necesito abrir opencode y hacer esto en forma
conversacional». `metodo` arma el proyecto, genera la config de OpenCode y abre el agente
«metodo», que llama a `metodo planificar|correr|estado`. Estos tests cubren lo que se puede
verificar sin un modelo: la config que se genera, el esqueleto y los rechazos de cada paso.
"""
import json
import re
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
METODO = RAIZ / "scripts" / "metodo"


def correr(args, cwd, **env):
    e = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **env}
    return subprocess.run(["bash", str(METODO), *args], cwd=cwd, env=e, capture_output=True,
                          text=True, timeout=120)


def agentes_lanzados():
    """Los agentes que algún script lanza por nombre: `--agent "${VAR:-nombre}"` o
    `AGENTE="${X:-${AGENTE:-nombre}}"`."""
    lanzados = set()
    for f in (RAIZ / "scripts").glob("*.sh"):
        texto = f.read_text()
        for m in re.finditer(r'opencode run[^\n]*--agent "\$\{?([A-Z_]+)(?::-([a-z]+))?\}?"', texto):
            lanzados.add(m.group(2))
        for m in re.finditer(r'^AGENTE="\$\{[A-Z_]+:-(?:\$\{AGENTE:-)?([a-z]+)\}', texto, re.M):
            lanzados.add(m.group(1))
    lanzados.discard(None)
    return lanzados


class TestLaPuertaConversacional(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-metodo-conv-")
        self.dir = pathlib.Path(self.tmp.name) / "proyecto"
        self.dir.mkdir()
        self.cache = pathlib.Path(self.tmp.name) / "cache"
        self.env = {"METODO_CACHE": str(self.cache), "GIT_AUTHOR_NAME": "prueba",
                    "GIT_AUTHOR_EMAIL": "prueba@local", "GIT_COMMITTER_NAME": "prueba",
                    "GIT_COMMITTER_EMAIL": "prueba@local"}

    def tearDown(self):
        self.tmp.cleanup()

    def config(self):
        r = correr(["config", "grande"], self.dir, **self.env)
        self.assertEqual(0, r.returncode, r.stderr)
        ruta = pathlib.Path(r.stdout.strip())
        return ruta, ruta.read_text()

    def test_la_config_trae_el_agente_y_la_clave_sólo_por_referencia(self):
        ruta, texto = self.config()
        self.assertTrue(str(ruta).startswith(str(self.cache)), "la config vive fuera del proyecto")
        d = json.loads(texto)
        clave = d["provider"]["nvidia"]["options"]["apiKey"]
        self.assertTrue(clave.startswith("{file:"), "la clave va por referencia, nunca escrita")
        self.assertNotIn("nvapi-", texto)
        self.assertEqual("primary", d["agent"]["metodo"]["mode"])
        self.assertEqual({"planificar", "correr", "estado"}, set(d["command"]))
        self.assertNotIn("__", texto, "quedó un marcador sin reemplazar en la config")

    def test_un_modelo_pedido_que_la_plantilla_no_lista_se_declara_en_el_proveedor(self):
        """OpenCode no corre un modelo que su proveedor no declara: METODO_MODELO_GRANDE servía
        sólo para los dos modelos de la plantilla (2026-12-21, al cambiar el arquitecto)."""
        r = correr(["config", "grande"], self.dir, **self.env,
                   METODO_MODELO_GRANDE="nvidia/minimaxai/minimax-m3.1-flash")
        self.assertEqual(0, r.returncode, r.stderr)
        d = json.loads(pathlib.Path(r.stdout.strip()).read_text())
        self.assertIn("minimaxai/minimax-m3.1-flash", d["provider"]["nvidia"]["models"])
        self.assertIn("nvidia/nemotron-3.5-lightning-30b-a3b", d["provider"]["nvidia"]["models"])

    def test_los_agentes_que_el_metodo_lanza_por_nombre_quedan_en_nvidia(self):
        """clasificados-v2, T02 (2026-12-23): la config de NVIDIA no declaraba `ejecutor`, OpenCode
        lo completó con el de la global —ColabHive— y el ejecutor no respondió en dos intentos
        con la sonda en verde. Todo agente lanzado con `--agent <nombre>` tiene modelo acá."""
        ruta, texto = self.config()
        d = json.loads(texto)
        lanzados = agentes_lanzados()
        self.assertIn("ejecutor", lanzados, "el barrido no encontró al ejecutor: cambió la forma")
        self.assertIn("arquitecto", lanzados)
        for nombre in sorted(lanzados):
            with self.subTest(nombre):
                modelo = (d["agent"].get(nombre) or {}).get("model", "")
                self.assertTrue(modelo.startswith("nvidia/"), f"{nombre}: «{modelo}»")
        self.assertEqual(d["model"], d["agent"]["arquitecto"]["model"])
        self.assertEqual(d["small_model"], d["agent"]["ejecutor"]["model"])

    def test_los_modelos_por_omision_salen_del_mismo_lugar_que_los_del_arquitecto(self):
        """2026-12-21: `metodo` y `escribir-tests.sh` tenían cada uno su modelo por omisión, y el del
        arquitecto quedó en uno que NVIDIA retiró. Los dos leen `scripts/_modelos.sh`: cambiar el
        de ahí cambia el de `metodo` (par: sin el cambio, el de siempre)."""
        r = correr(["config", "grande"], self.dir, **self.env,
                   MODELO_NVIDIA_GRANDE="nvidia/vendedor/modelo-de-prueba")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn('"model": "nvidia/vendedor/modelo-de-prueba"',
                      pathlib.Path(r.stdout.strip()).read_text())
        r = correr(["config", "grande"], self.dir, **self.env)
        self.assertNotIn("modelo-de-prueba", pathlib.Path(r.stdout.strip()).read_text())
        self.assertIn("_modelos.sh", (RAIZ / "scripts" / "escribir-tests.sh").read_text())

    def test_el_prompt_generado_nombra_el_comando_con_su_ruta_real(self):
        ruta, texto = self.config()
        prompt = json.loads(texto)["agent"]["metodo"]["prompt"]
        archivo = pathlib.Path(prompt[len("{file:"):-1])
        cuerpo = archivo.read_text()
        self.assertNotIn("__AGENTES__", cuerpo, "OpenCode no reemplaza nada adentro del prompt")
        self.assertIn(f"bash {RAIZ}/scripts/metodo planificar", cuerpo)

    def test_el_prompt_dice_que_un_rojo_de_la_planificacion_es_del_metodo(self):
        """Arkanoid, 2026-12-22: el corredor no se declaró y el agente le dijo al usuario que
        «para HTML/JS no hay» corredor y le preguntó si tenía «un entorno de tests listo». El
        rojo era del método: lo que corresponde es contar el chequeo y ofrecer relanzar."""
        cuerpo = (RAIZ / "plantillas" / "agente-metodo.md").read_text()
        self.assertIn("Si la planificación terminó con error", cuerpo)
        self.assertIn("Ese rojo es del método, no del encargo ni del usuario", cuerpo)
        self.assertIn("ofrecé\nrelanzar `metodo planificar`", cuerpo)

    def test_planificar_sin_encargo_arma_el_esqueleto_y_pide_el_encargo(self):
        r = correr(["planificar"], self.dir, **self.env)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("falta OBJETIVO.md", r.stderr)
        for f in ("tareas", "pruebas-de-uso", "scripts/gate.sh", "scripts/correr-suite.sh",
                  "PLAN.md", "FORMA.md", "AGENTS.md", ".gitignore"):
            self.assertTrue((self.dir / f).exists(), f"el esqueleto no trae {f}")
        self.assertIn(".metodo/", (self.dir / ".gitignore").read_text(),
                      "los logs del método no se versionan")
        limpio = subprocess.run(["git", "status", "--porcelain"], cwd=self.dir,
                                capture_output=True, text=True).stdout
        self.assertEqual("", limpio, f"el esqueleto queda commiteado:\n{limpio}")
        self.assertFalse((self.dir / ".metodo" / "planificar.pid").exists(),
                         "sin encargo no se lanza nada")

    def test_correr_sin_tareas_no_lanza_nada(self):
        r = correr(["correr"], self.dir, **self.env)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("primero metodo planificar", r.stderr)

    def test_estado_sin_nada_lo_dice(self):
        r = correr(["estado"], self.dir, **self.env)
        self.assertIn("todavía no se lanzó nada", r.stdout)

    def test_por_un_enlace_simbolico_encuentra_el_metodo(self):
        """El atajo de uso es `~/bin/metodo -> scripts/metodo`; desde el enlace, `dirname`
        daba `~/bin` y el prompt nombraba un comando que no existe."""
        enlace = pathlib.Path(self.tmp.name) / "bin" / "metodo"
        enlace.parent.mkdir(); enlace.symlink_to(METODO)
        e = {**os.environ, **self.env}
        r = subprocess.run(["bash", str(enlace), "config", "grande"], cwd=self.dir, env=e,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn(f"bash {RAIZ}/scripts/metodo planificar",
                      (self.cache / "agente-metodo.md").read_text())

    def copia_del_metodo(self, git_es_archivo):
        """Lo mínimo del método para `metodo config`, en otra carpeta, con su `.git`."""
        copia = pathlib.Path(self.tmp.name) / "copia"
        for f in ("scripts/metodo", "scripts/_modelos.sh", "plantillas/opencode-metodo.json",
                  "plantillas/agente-metodo.md"):
            (copia / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(RAIZ / f, copia / f)
        if git_es_archivo:
            (copia / ".git").write_text("gitdir: /en/otro/lado\n")
        else:
            (copia / ".git").mkdir()
        home = pathlib.Path(self.tmp.name) / "home"
        env = {k: v for k, v in os.environ.items() if k != "METODO_CACHE"}
        r = subprocess.run(["bash", str(copia / "scripts" / "metodo"), "config", "grande"],
                           cwd=self.dir, env={**env, "HOME": str(home)}, capture_output=True,
                           text=True, timeout=120)
        self.assertEqual(0, r.returncode, r.stderr)
        return home, pathlib.Path(r.stdout.strip())

    def test_una_copia_del_metodo_no_pisa_el_cache_del_metodo_instalado(self):
        """2026-12-22: una planificación lanzada desde un worktree congelado reescribió
        ~/.cache/metodo/ con sus rutas y el OpenCode del usuario quedó usando la copia."""
        home, config = self.copia_del_metodo(git_es_archivo=True)
        self.assertIn(str(home / ".cache" / "metodo" / "copias"), str(config))
        self.assertFalse((home / ".cache" / "metodo" / "agente-metodo.md").exists())

    def test_el_metodo_instalado_sigue_usando_su_cache_de_siempre(self):
        """El par: con `.git` carpeta (el repo principal) la ruta no cambia."""
        home, config = self.copia_del_metodo(git_es_archivo=False)
        self.assertEqual(home / ".cache" / "metodo" / "opencode-nvidia.json", config)

    def test_el_esqueleto_no_pisa_lo_que_ya_existe(self):
        (self.dir / "AGENTS.md").write_text("mías\n")
        correr(["planificar"], self.dir, **self.env)
        self.assertEqual("mías\n", (self.dir / "AGENTS.md").read_text())


class TestLaPuertaConColabHive(unittest.TestCase):
    """ColabHive tiene período de calentamiento (un modelo frío tarda 3 a 7 min sin imprimir
    nada) y su config global trae la clave literal. Lo que se verifica sin red: la copia que se
    genera, que la global no se toque, y que cada paso lleve el calentamiento y la sonda."""

    CLAVE = "ch-clave-de-prueba-0123456789"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-metodo-ch-")
        t = pathlib.Path(self.tmp.name)
        self.dir = t / "proyecto"; self.dir.mkdir()
        self.cache = t / "cache"
        self.global_oc = t / "opencode.json"
        self.global_oc.write_text(json.dumps({
            "provider": {"colabhive": {"options": {"baseURL": "https://x/v1", "apiKey": self.CLAVE},
                                       "models": {"aaa": {"name": "Grande"}, "bbb": {"name": "Chico"}}}},
            "model": "colabhive/bbb",
            "agent": {"arquitecto": {"model": "colabhive/aaa"}, "ejecutor": {"model": "colabhive/bbb"},
                      "build": {"model": "colabhive/bbb", "prompt": "{file:./prompts/build.md}"}}}))
        (t / "prompts").mkdir(); (t / "prompts" / "build.md").write_text("hola\n")
        self.env_file = t / "env"
        self.env_file.write_text(f"export COLABHIVE_API_KEY={self.CLAVE}\n")
        self.env = {"METODO_PROVEEDOR": "colabhive", "METODO_CACHE": str(self.cache),
                    "METODO_OC_GLOBAL": str(self.global_oc), "METODO_ENV_COLABHIVE": str(self.env_file),
                    "COLABHIVE_API_KEY": "", "GIT_AUTHOR_NAME": "prueba", "GIT_AUTHOR_EMAIL": "prueba@local",
                    "GIT_COMMITTER_NAME": "prueba", "GIT_COMMITTER_EMAIL": "prueba@local"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_la_copia_no_lleva_la_clave_y_la_global_no_se_toca(self):
        antes = self.global_oc.read_bytes()
        r = correr(["config"], self.dir, **self.env)
        self.assertEqual(0, r.returncode, r.stderr)
        copia = pathlib.Path(r.stdout.strip())
        self.assertEqual(antes, self.global_oc.read_bytes(), "la config global no se toca")
        for f in self.cache.iterdir():
            self.assertNotIn(self.CLAVE, f.read_text(), f"la clave quedó escrita en {f.name}")
        d = json.loads(copia.read_text())
        self.assertEqual("{env:COLABHIVE_API_KEY}", d["provider"]["colabhive"]["options"]["apiKey"])
        self.assertEqual("colabhive/aaa", d["agent"]["metodo"]["model"], "conversa con el del arquitecto")
        self.assertEqual("colabhive/bbb", d["agent"]["ejecutor"]["model"], "los demás agentes quedan")
        self.assertEqual(0o600, copia.stat().st_mode & 0o777)

    def test_todo_agente_que_el_metodo_lanza_tiene_modelo_en_la_copia(self):
        """La global de este fixture no declara `tester`: OpenCode lo correría con su modelo
        por omisión, que ni la sonda ni la métrica ven. Se completa con el chico. Y lo que la
        global sí declara no se pisa (el par: `ejecutor` sigue con el suyo)."""
        r = correr(["config"], self.dir, **self.env)
        self.assertEqual(0, r.returncode, r.stderr)
        d = json.loads(pathlib.Path(r.stdout.strip()).read_text())
        lanzados = agentes_lanzados()
        self.assertIn("tester", lanzados, "el barrido no encontró al tester: cambió la forma")
        for nombre in sorted(lanzados):
            with self.subTest(nombre):
                self.assertTrue((d["agent"].get(nombre) or {}).get("model"), nombre)
        self.assertEqual("colabhive/bbb", d["agent"]["tester"]["model"], "el que falta va al chico")
        self.assertEqual("colabhive/aaa", d["agent"]["arquitecto"]["model"])

    def test_lo_que_la_global_declara_no_se_pisa(self):
        g = json.loads(self.global_oc.read_text())
        g["agent"]["ejecutor"]["model"] = "colabhive/otro"
        g["agent"]["tester"] = {"model": "colabhive/del-tester"}
        self.global_oc.write_text(json.dumps(g))
        r = correr(["config"], self.dir, **self.env)
        d = json.loads(pathlib.Path(r.stdout.strip()).read_text())
        self.assertEqual("colabhive/otro", d["agent"]["ejecutor"]["model"])
        self.assertEqual("colabhive/del-tester", d["agent"]["tester"]["model"])

    def test_las_referencias_relativas_de_la_global_siguen_apuntando_a_su_archivo(self):
        """Con la config real: `{file:./prompts/plan.md}` es relativa a la carpeta de la
        global, y la copia vive en otra. OpenCode no arrancaba: «bad file reference»."""
        r = correr(["config"], self.dir, **self.env)
        d = json.loads(pathlib.Path(r.stdout.strip()).read_text())
        ref = d["agent"]["build"]["prompt"]
        self.assertTrue(ref.startswith("{file:/"), ref)
        self.assertEqual("hola\n", pathlib.Path(ref[len("{file:"):-1]).read_text())

    def test_planificar_calienta_y_prende_la_sonda_sobre_la_copia(self):
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        r = correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("SONDA_PLATAFORMA=1", r.stdout)
        self.assertIn("SONDA_NVIDIA=0", r.stdout, "con ColabHive no se sondea NVIDIA")
        self.assertIn(f"CONFIG_OC={self.cache}/opencode-colabhive.json", r.stdout,
                      "sync_limits --activa escribe CONFIG_OC: tiene que ser la copia")
        self.assertIn("warm.sh", r.stdout); self.assertIn(" aaa", r.stdout, "calienta el grande")
        self.assertIn("sync_limits.py", r.stdout)
        self.assertIn("MODELO_ARQ=colabhive/aaa", r.stdout)
        self.assertNotIn(self.CLAVE, r.stdout + r.stderr, "la clave no se muestra")
        self.assertFalse((self.dir / ".metodo" / "planificar.pid").exists(), "en seco no se lanza")

    def test_una_corrida_niega_lo_de_afuera_sin_cortar_la_sesion(self):
        """Medido el 2026-12-27: con «ask», una ruta mal tipeada mataba la sesión del arquitecto y el
        plan quedaba en punto muerto; con «deny» el modelo recibe el error y sigue. Lo que la persona
        haya fijado en su entorno manda."""
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        r = correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        self.assertIn('OPENCODE_PERMISSION={"external_directory":"deny"}\n', r.stdout)
        r = correr(["planificar"], self.dir, METODO_SECO="1", **{**self.env, "OPENCODE_PERMISSION": '{"bash":"deny"}'})
        self.assertIn('OPENCODE_PERMISSION={"bash":"deny"}\n', r.stdout)

    def test_el_par_nvidia_no_calienta_ni_prende_la_sonda(self):
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        clave = pathlib.Path(self.tmp.name) / "nv"; clave.write_text("x")
        env = {**self.env, "METODO_PROVEEDOR": "nvidia", "METODO_CLAVE": str(clave)}
        r = correr(["planificar"], self.dir, METODO_SECO="1", **env)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("SONDA_PLATAFORMA=0", r.stdout)
        self.assertNotIn("warm.sh", r.stdout)

    def test_con_nvidia_se_prende_la_sonda_de_sus_modelos_con_la_clave_de_metodo(self):
        """Inventario del 2026-12-22: con NVIDIA no había sonda de modelos."""
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        clave = pathlib.Path(self.tmp.name) / "nv"; clave.write_text("x")
        env = {**self.env, "METODO_PROVEEDOR": "nvidia", "METODO_CLAVE": str(clave)}
        r = correr(["planificar"], self.dir, METODO_SECO="1", **env)
        self.assertIn("SONDA_NVIDIA=1", r.stdout)
        self.assertIn(f"NVIDIA_CLAVE={clave}", r.stdout)

    def test_sin_clave_de_colabhive_lo_dice_y_no_sigue(self):
        self.env_file.write_text("")
        r = correr(["config"], self.dir, **self.env)
        r2 = correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        self.assertNotEqual(0, r2.returncode)
        self.assertIn("falta COLABHIVE_API_KEY", r2.stderr)

    def test_un_proveedor_desconocido_es_error_y_no_silencio(self):
        r = correr(["estado"], self.dir, **{**self.env, "METODO_PROVEEDOR": "colabhiv"})
        self.assertEqual(2, r.returncode)
        self.assertIn("no es un proveedor conocido", r.stderr)



class _ConMetodoFalso(unittest.TestCase):
    """Un árbol del método con `scripts/metodo` de verdad y un `planificar.sh` falso: así se
    prueba el camino real de `en_fondo` sin lanzar al planificador."""

    def setUp(self):
        import shutil
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-metodo-avisos-")
        t = pathlib.Path(self.tmp.name)
        self.agentes = t / "metodo-falso"
        (self.agentes / "scripts").mkdir(parents=True)
        shutil.copytree(RAIZ / "plantillas", self.agentes / "plantillas")
        shutil.copy(METODO, self.agentes / "scripts" / "metodo")
        shutil.copy(RAIZ / "scripts" / "_modelos.sh", self.agentes / "scripts" / "_modelos.sh")
        shutil.copy(RAIZ / "AGENTS.md", self.agentes / "AGENTS.md")
        # El corredor se declara antes de planificar; en estos tests ya está declarado.
        (self.agentes / "scripts" / "declarar-corredor.sh").write_text(
            "echo '  ✓ corredor verificado: 13 chequeos'\n")
        (self.agentes / "scripts" / "planificar.sh").write_text(
            "env | grep -E '^OPENCODE_ENABLE_EXA=' \n"
            "printf '%s\\n' '══════ ETAPA 1/2: T01' ruido '✗ gate rojo en T01' '✗ el mismo rojo' "
            "'✓ etapa 1 completa'\nprintf 'sin salto final'\nexit 3\n")
        self.dir = t / "proyecto"; self.dir.mkdir()
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        clave = t / "nv"; clave.write_text("x")
        self.env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "METODO_CACHE": str(t / "c"),
                    "METODO_CLAVE": str(clave), "METODO_AVISAR": "0", "OPENCODE_ENABLE_EXA": "1",
                    "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
                    "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}

    def tearDown(self):
        self.tmp.cleanup()

    def planificar_y_esperar(self):
        import time
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "planificar"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(0, r.returncode, r.stderr)
        avisos = self.dir / ".metodo" / "avisos.log"
        for _ in range(100):
            if avisos.exists() and "terminó" in avisos.read_text():
                return avisos.read_text()
            time.sleep(0.2)
        self.fail("la corrida no dejó el aviso de fin")


class TestElEstadoDiceQueSigueCorriendo(_ConMetodoFalso):
    """El 2026-12-26 el guía leyó el rojo de una vuelta intermedia del plan, con el plan todavía
    corriendo, y dijo «la planificación terminó, pero está en rojo». «corriendo» a secas no
    alcanzaba: el encabezado dice que lo de abajo es avance y no resultado."""

    def metodo(self, *args):
        return subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), *args],
                              cwd=self.dir, env=self.env, capture_output=True, text=True,
                              timeout=120)

    def test_mientras_corre_lo_de_abajo_no_es_el_resultado(self):
        (self.agentes / "scripts" / "planificar.sh").write_text("echo '✗ vuelta 1 en rojo'\nsleep 30\n")
        self.assertEqual(0, self.metodo("planificar").returncode)
        import time
        time.sleep(1)
        r = self.metodo("estado")
        self.assertIn("planificar: SIGUE CORRIENDO", r.stdout, r.stdout)
        self.assertIn("todavía no hay resultado", r.stdout)
        pid = (self.dir / ".metodo" / "planificar.pid").read_text().strip()
        subprocess.run(["kill", pid], capture_output=True)

    def test_el_guia_lee_si_terminó_del_estado_y_no_lo_improvisa(self):
        """El guía corrió `ps -p PID -o pid,stat,cmd`: en macOS `cmd` no existe, `ps` imprimió el
        proceso vivo y salió con error, y el `|| echo "ya no existe"` le hizo decir «terminó»."""
        guia = (RAIZ / "plantillas" / "agente-metodo.md").read_text()
        self.assertIn("SIGUE CORRIENDO", guia)
        self.assertIn("no lo averigües por tu cuenta", guia)

    def test_el_par_cuando_termino_lo_dice(self):
        self.planificar_y_esperar()
        r = self.metodo("estado")
        self.assertIn("planificar: terminó", r.stdout, r.stdout)
        self.assertNotIn("SIGUE CORRIENDO", r.stdout)


class TestLosAvisosDeLaCorrida(_ConMetodoFalso):
    """OpenCode no tiene cron: la corrida deja sus hitos en `.metodo/avisos.log` y el plugin
    `plantillas/opencode-avisos.js` se los pasa al agente. El `planificar.sh` falso imprime
    hitos y sale con 3."""

    def test_cada_hito_un_aviso_el_primer_rojo_solo_y_el_fin_con_su_codigo(self):
        avisos = self.planificar_y_esperar()
        lineas = [l.split("  ", 1)[1] for l in avisos.splitlines()]
        self.assertEqual(["planificar: ✓ corredor verificado: 13 chequeos",
                          "planificar: ETAPA 1/2: T01", "planificar: ✗ gate rojo en T01",
                          "planificar: ✓ etapa 1 completa",
                          "planificar: terminó con error (código 3): metodo estado"], lineas)

    def test_el_log_queda_entero_aunque_la_ultima_linea_no_tenga_salto(self):
        self.planificar_y_esperar()
        log = (self.dir / ".metodo" / "planificar.log").read_text()
        self.assertIn("ruido\n", log)
        self.assertTrue(log.rstrip("\n").endswith("sin salto final"), log[-80:])

    def test_la_corrida_no_hereda_la_busqueda_web(self):
        self.planificar_y_esperar()
        self.assertIn("OPENCODE_ENABLE_EXA=0", (self.dir / ".metodo" / "planificar.log").read_text())

    def test_la_config_carga_el_plugin_de_avisos(self):
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "config"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        d = json.loads(pathlib.Path(r.stdout.strip()).read_text())
        self.assertEqual([f"file://{self.agentes.resolve()}/plantillas/opencode-avisos.js"], d["plugin"])

    @unittest.skipUnless(__import__("shutil").which("node"), "sin node")
    def test_el_plugin_pasa_las_lineas_nuevas_al_agente_solo_con_la_sesion_quieta(self):
        """Con un cliente falso: lo que ya estaba al abrir no se avisa; una línea nueva va al
        cartel enseguida y al agente recién cuando la sesión queda quieta."""
        (self.dir / ".metodo").mkdir()
        (self.dir / ".metodo" / "avisos.log").write_text("vieja: ya estaba\n")
        # Node toma un `.js` suelto como CommonJS; OpenCode (Bun) lo carga como módulo. Se copian
        # los mismos bytes a un `.mjs` para que node lea lo que lee OpenCode.
        plugin = self.dir / "avisos.mjs"
        plugin.write_bytes((RAIZ / "plantillas" / "opencode-avisos.js").read_bytes())
        js = self.dir / "prueba.mjs"
        js.write_text(f"""
import fs from "node:fs"
import {{ AvisosDelMetodo }} from "{plugin}"
const toasts = [], prompts = []
const client = {{ tui: {{ showToast: async (o) => toasts.push(o.body.message) }},
                 session: {{ promptAsync: async (o) => prompts.push([o.path.id, o.body.agent, o.body.parts[0].text]) }} }}
const h = await AvisosDelMetodo({{ client, directory: "{self.dir}" }})
await h["chat.message"]({{ sessionID: "s1" }})
fs.appendFileSync("{self.dir}/.metodo/avisos.log", "nueva: ✗ rojo en T02\\n")
await new Promise(r => setTimeout(r, 6500))
const antes = prompts.length
await h.event({{ event: {{ type: "session.idle", properties: {{ sessionID: "s1" }} }} }})
console.log(JSON.stringify({{ toasts, antes, prompts }}))
await h.dispose()
""")
        r = subprocess.run(["node", str(js)], env={**os.environ, "METODO_AVISOS_SEG": "5"},
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(0, r.returncode, r.stderr)
        d = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(["nueva: ✗ rojo en T02"], d["toasts"], "lo viejo no se avisa")
        self.assertEqual(0, d["antes"], "con la sesión ocupada no se le habla al agente")
        self.assertEqual(1, len(d["prompts"]))
        sid, agente, texto = d["prompts"][0]
        self.assertEqual(("s1", "metodo"), (sid, agente))
        self.assertIn("nueva: ✗ rojo en T02", texto)
        self.assertIn("no lo escribió el usuario", texto)


class TestLoQueLaRevisionG2Encontro(unittest.TestCase):
    """Los defectos que encontró la revisión de otra familia (Qwen, 2026-12-21), uno por test."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-metodo-g2-")
        t = pathlib.Path(self.tmp.name)
        self.dir = t / "proyecto"; self.dir.mkdir()
        clave = t / "nv"; clave.write_text("nvapi-clave-de-prueba-12345\n")
        self.env = {"METODO_CACHE": str(t / "c"), "METODO_CLAVE": str(clave), "METODO_AVISAR": "0",
                    "GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
                    "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@l"}

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.dir, capture_output=True, text=True).stdout

    def test_el_esqueleto_no_se_lleva_el_trabajo_sin_commitear_ni_el_env(self):
        subprocess.run(["git", "init", "-q"], cwd=self.dir)
        (self.dir / ".env").write_text("CLAVE=secreta\n")
        (self.dir / "mio.py").write_text("x = 1\n")
        r = correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        commiteados = self.git("show", "--name-only", "--format=", "HEAD").split()
        self.assertIn("AGENTS.md", commiteados)
        self.assertNotIn("mio.py", commiteados, "el trabajo del usuario no entra al esqueleto")
        self.assertNotIn(".env", commiteados)
        self.assertIn("?? mio.py", self.git("status", "--porcelain"))
        self.assertIn(".env", (self.dir / ".gitignore").read_text().split())

    def test_un_gitignore_sin_salto_final_no_se_rompe(self):
        (self.dir / ".gitignore").write_text("node_modules")
        correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        lineas = (self.dir / ".gitignore").read_text().splitlines()
        self.assertEqual("node_modules", lineas[0])
        self.assertIn(".metodo/", lineas)
        self.assertIn(".opencode-data/", lineas, "se completa la lista entera, no sólo .metodo/")

    def test_la_segunda_vez_no_se_commitea_nada(self):
        correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        antes = self.git("rev-list", "--count", "HEAD")
        correr(["planificar"], self.dir, METODO_SECO="1", **self.env)
        self.assertEqual(antes, self.git("rev-list", "--count", "HEAD"))

    def test_una_config_de_colabhive_con_la_clave_en_otro_campo_no_se_copia(self):
        t = pathlib.Path(self.tmp.name)
        clave = "ch-otra-clave-0123456789"
        g = t / "global.json"
        g.write_text(json.dumps({"provider": {"colabhive": {"options": {
            "apiKey": clave, "headers": {"Authorization": f"Bearer {clave}"}}}},
            "agent": {"arquitecto": {"model": "colabhive/a"}, "ejecutor": {"model": "colabhive/b"}}}))
        envf = t / "env"; envf.write_text(f"export COLABHIVE_API_KEY={clave}\n")
        r = correr(["config"], self.dir, **{**self.env, "METODO_PROVEEDOR": "colabhive",
                   "METODO_OC_GLOBAL": str(g), "METODO_ENV_COLABHIVE": str(envf), "COLABHIVE_API_KEY": ""})
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no la copio", r.stderr)
        for f in (t / "c").glob("*"):
            self.assertNotIn(clave, f.read_text())


class TestLaCorridaSeLimpiaYTapaLasClaves(_ConMetodoFalso):
    """Con el método falso: un `planificar.sh` que imprime la clave y sale con 1."""

    def setUp(self):
        super().setUp()
        clave = pathlib.Path(self.env["METODO_CLAVE"]); clave.write_text("nvapi-clave-de-prueba-12345\n")
        (self.agentes / "scripts" / "planificar.sh").write_text(
            "echo 'HTTP 401 Authorization: Bearer nvapi-clave-de-prueba-12345'\n"
            "echo '✗ falló con nvapi-clave-de-prueba-12345'\nexit 1\n")

    def test_la_clave_no_llega_ni_al_log_ni_a_los_avisos(self):
        avisos = self.planificar_y_esperar()
        log = (self.dir / ".metodo" / "planificar.log").read_text()
        for texto in (avisos, log):
            self.assertNotIn("nvapi-clave-de-prueba-12345", texto)
        self.assertIn("Bearer [clave]", log)
        self.assertIn("✗ falló con [clave]", avisos)

    def test_al_terminar_no_queda_el_pid(self):
        self.planificar_y_esperar()
        import time
        for _ in range(50):
            if not (self.dir / ".metodo" / "planificar.pid").exists():
                return
            time.sleep(0.1)
        self.fail("el .pid quedó: con el número reusado, «ya está corriendo» para siempre")


@unittest.skipUnless(__import__("shutil").which("node"), "sin node")
class TestElPluginDeAvisosConLoQueEncontroLaRevision(unittest.TestCase):
    """Los defectos del plugin que encontró la revisión G2 (Qwen, 2026-12-21). Cliente falso;
    `revisar()` se dispara con el reloj del plugin a 5 s."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-avisos-g2-")
        self.dir = pathlib.Path(self.tmp.name)
        (self.dir / ".metodo").mkdir()
        (self.dir / ".metodo" / "avisos.log").write_bytes(b"")
        (self.dir / "avisos.mjs").write_bytes((RAIZ / "plantillas" / "opencode-avisos.js").read_bytes())

    def tearDown(self):
        self.tmp.cleanup()

    def correr_js(self, cuerpo, falla_prompt=0):
        js = self.dir / "prueba.mjs"
        js.write_text(f"""
import fs from "node:fs"
import {{ AvisosDelMetodo }} from "{self.dir}/avisos.mjs"
const LOG = "{self.dir}/.metodo/avisos.log"
const espera = (ms) => new Promise(r => setTimeout(r, ms))
const toasts = [], prompts = []
let fallas = {falla_prompt}
const client = {{ tui: {{ showToast: async (o) => toasts.push(o.body.message) }},
  session: {{ promptAsync: async (o) => {{
    if (fallas-- > 0) throw new Error("ocupada")
    prompts.push([o.path.id, o.body.parts[0].text]) }} }} }}
const h = await AvisosDelMetodo({{ client, directory: "{self.dir}" }})
const idle = (id) => h.event({{ event: {{ type: "session.idle", properties: {{ sessionID: id }} }} }})
{cuerpo}
console.log(JSON.stringify({{ toasts, prompts }}))
await h.dispose()
""")
        r = subprocess.run(["node", str(js)], env={**os.environ, "METODO_AVISOS_SEG": "5"},
                           capture_output=True, text=True, timeout=90)
        self.assertEqual(0, r.returncode, r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_el_idle_de_un_subagente_no_se_lleva_el_aviso(self):
        d = self.correr_js("""
await h["chat.message"]({ sessionID: "usuario", agent: "metodo" })
await h["chat.message"]({ sessionID: "hija", agent: "explore" })
fs.appendFileSync(LOG, "✗ rojo\\n")
await espera(6000)
await idle("hija")
const antes = prompts.length
await idle("usuario")
prompts.push(["antes", String(antes)])
""")
        self.assertEqual([["usuario"], ["antes"]], [[x[0]] for x in d["prompts"]])
        self.assertEqual("0", d["prompts"][1][1], "el idle de la hija no dispara nada")
        self.assertIn("✗ rojo", d["prompts"][0][1])

    def test_si_el_envio_falla_no_se_reintenta_con_el_reloj_sino_con_el_proximo_idle(self):
        d = self.correr_js("""
await h["chat.message"]({ sessionID: "s", agent: "metodo" })
await idle("s")
fs.appendFileSync(LOG, "✗ rojo\\n")
await espera(11500)
const tras_reloj = prompts.length
await idle("s")
prompts.push(["tras_reloj", String(tras_reloj)])
""", falla_prompt=1)
        self.assertEqual("0", d["prompts"][-1][1], "después de fallar, el reloj no vuelve a hablarle")
        self.assertEqual(2, len(d["prompts"]))
        self.assertIn("✗ rojo", d["prompts"][0][1], "el aviso no se pierde: sale con el idle")

    def test_un_byte_que_no_es_utf8_no_corre_el_offset(self):
        d = self.correr_js("""
fs.appendFileSync(LOG, Buffer.from([0x61, 0xff, 0x62, 0x0a]))
await espera(6000)
fs.appendFileSync(LOG, "segunda línea entera\\n")
await espera(5500)
""")
        self.assertEqual("segunda línea entera", d["toasts"][-1])
        self.assertEqual(2, len(d["toasts"]))

    def test_muchos_avisos_salen_con_tope(self):
        d = self.correr_js("""
await h["chat.message"]({ sessionID: "s", agent: "metodo" })
fs.appendFileSync(LOG, Array.from({ length: 50 }, (_, i) => `aviso ${i}`).join("\\n") + "\\n")
await espera(6000)
await idle("s")
""")
        texto = d["prompts"][0][1]
        self.assertIn("…y 30 aviso(s) anteriores", texto)
        self.assertIn("aviso 49", texto)
        self.assertNotIn("aviso 29\n", texto)


class TestSinCorredorNoSePlanifica(_ConMetodoFalso):
    """El plan nombra sus tests con la forma del corredor: si el corredor no se pudo declarar,
    el planificador no se lanza (2026-12-21)."""

    def setUp(self):
        super().setUp()
        (self.agentes / "scripts" / "declarar-corredor.sh").write_text(
            "echo '  ✗ el corredor no quedó declarado'\nexit 1\n")
        (self.agentes / "scripts" / "planificar.sh").write_text("echo PLANIFIQUE\n")

    def test_un_corredor_rojo_frena_antes_del_planificador(self):
        avisos = self.planificar_y_esperar()
        self.assertIn("✗ el corredor no quedó declarado", avisos)
        self.assertIn("terminó con error (código 1)", avisos)
        self.assertNotIn("PLANIFIQUE", (self.dir / ".metodo" / "planificar.log").read_text())

    def test_el_esqueleto_es_neutro_y_el_corredor_arranca_sin_declarar(self):
        self.planificar_y_esperar()
        self.assertFalse((self.dir / "src" / "__init__.py").exists(), "nada de Python por omisión")
        self.assertFalse((self.dir / "tests" / "__init__.py").exists())
        r = subprocess.run(["bash", "scripts/correr-suite.sh", "--forma"], cwd=self.dir,
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(3, r.returncode, "sin declarar, el corredor dice «falta el corredor»")
        self.assertIn(".plan-vuelta.log", (self.dir / ".gitignore").read_text().split())


class TestLosHitosConLaFormaReal(_ConMetodoFalso):
    """Las líneas como las imprime correr-todo, con sangría. Con sólo el `✗` al margen, la primera
    corrida real (2026-12-21) avisó «ETAPA 1/5» y calló el punto muerto y el «Se detuvo»."""

    def setUp(self):
        super().setUp()
        (self.agentes / "scripts" / "planificar.sh").write_text(
            "printf '%s\\n' '══════ ETAPA 1/5: T01' "
            "'  ✗ no escribió tests/x declarando X' "
            "'     En .py se espera «class X»' "
            "'  ✗ T01: punto muerto — falló dos veces por lo mismo' "
            "'⏸  Se detuvo en la etapa 1'\nexit 1\n")

    def test_el_punto_muerto_y_el_se_detuvo_se_avisan(self):
        lineas = [l.split("  ", 1)[1] for l in self.planificar_y_esperar().splitlines()]
        self.assertIn("planificar: ✗ T01: punto muerto — falló dos veces por lo mismo", lineas)
        self.assertIn("planificar: ⏸  Se detuvo en la etapa 1", lineas)
        self.assertIn("planificar: ✗ no escribió tests/x declarando X", lineas)
        self.assertFalse(any("En .py se espera" in l for l in lineas), "el detalle no se avisa")


class TestLoQueNoSePudoVerificarNoTerminaBien(_ConMetodoFalso):
    """Medido el 2026-12-21: el objetor de otra familia no corrió, el planificador lo dijo con ⊘ y
    «NO está aprobado», y a la conversación llegó «planificar: terminó bien» (auditoría del juez)."""

    def con(self, *lineas):
        (self.agentes / "scripts" / "planificar.sh").write_text(
            "printf '%s\\n' " + " ".join(f"'{l}'" for l in lineas) + "\nexit 0\n")
        return [l.split("  ", 1)[1] for l in self.planificar_y_esperar().splitlines()]

    def test_el_g0_sin_objetor_se_avisa_y_no_termina_bien(self):
        lineas = self.con("⊘ el objetor no corrió (código 2): el plan sigue sin objeciones",
                          "      ↻ objetor: minimax no devolvió nada",
                          "G0: el plan está escrito y valida, en 1s. NO está aprobado.")
        self.assertIn("planificar: ⊘ el objetor no corrió (código 2): el plan sigue sin objeciones", lineas)
        self.assertIn("planificar: G0: el plan está escrito y valida, en 1s. NO está aprobado.", lineas)
        self.assertFalse(any("minimax" in l for l in lineas), "el detalle no se avisa")
        self.assertEqual("planificar: terminó, con 2 cosa(s) sin verificar o sin aprobar (⊘): metodo estado",
                         lineas[-1])

    def test_el_auditor_sin_veredicto_tambien_se_avisa(self):
        """Auditoría del juez: el veredicto del auditor llegaba a la conversación y su «sin
        veredicto» no, así que el auditor podía fallar sin que nadie se enterara."""
        lineas = self.con("  ✗ T01: punto muerto — falló dos veces por lo mismo",
                          "      ⊘ auditoría de T01: sin veredicto válido (x). Log: y")
        self.assertIn("planificar: ⊘ auditoría de T01: sin veredicto válido (x). Log: y", lineas)

    def test_el_par_sin_nada_pendiente_termina_bien(self):
        lineas = self.con("✓ plan validado")
        self.assertEqual("planificar: terminó bien", lineas[-1])

    def test_lo_pendiente_de_la_corrida_anterior_no_se_arrastra(self):
        import time
        self.con("⊘ el objetor no corrió (código 2)")
        (self.agentes / "scripts" / "planificar.sh").write_text("printf '%s\\n' '✓ plan validado'\nexit 0\n")
        subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "planificar"],
                       cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        avisos = self.dir / ".metodo" / "avisos.log"
        for _ in range(100):   # el «terminó» de la SEGUNDA corrida
            if avisos.read_text().count("terminó") >= 2:
                break
            time.sleep(0.2)
        self.assertEqual("planificar: terminó bien",
                         avisos.read_text().splitlines()[-1].split("  ", 1)[1])

if __name__ == "__main__":
    unittest.main()
