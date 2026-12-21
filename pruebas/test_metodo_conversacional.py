"""`scripts/metodo`: la puerta conversacional del método.

Jose, el 2026-12-21: «es demasiado complicado, yo necesito abrir opencode y hacer esto en forma
conversacional». `metodo` arma el proyecto, genera la config de OpenCode y abre el agente
«metodo», que llama a `metodo planificar|correr|estado`. Estos tests cubren lo que se puede
verificar sin un modelo: la config que se genera, el esqueleto y los rechazos de cada paso.
"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
METODO = RAIZ / "scripts" / "metodo"


def correr(args, cwd, **env):
    e = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **env}
    return subprocess.run(["bash", str(METODO), *args], cwd=cwd, env=e, capture_output=True,
                          text=True, timeout=120)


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

    def test_el_prompt_generado_nombra_el_comando_con_su_ruta_real(self):
        ruta, texto = self.config()
        prompt = json.loads(texto)["agent"]["metodo"]["prompt"]
        archivo = pathlib.Path(prompt[len("{file:"):-1])
        cuerpo = archivo.read_text()
        self.assertNotIn("__AGENTES__", cuerpo, "OpenCode no reemplaza nada adentro del prompt")
        self.assertIn(f"bash {RAIZ}/scripts/metodo planificar", cuerpo)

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
        self.assertIn(f"CONFIG_OC={self.cache}/opencode-colabhive.json", r.stdout,
                      "sync_limits --activa escribe CONFIG_OC: tiene que ser la copia")
        self.assertIn("warm.sh", r.stdout); self.assertIn(" aaa", r.stdout, "calienta el grande")
        self.assertIn("sync_limits.py", r.stdout)
        self.assertIn("MODELO_ARQ=colabhive/aaa", r.stdout)
        self.assertNotIn(self.CLAVE, r.stdout + r.stderr, "la clave no se muestra")
        self.assertFalse((self.dir / ".metodo" / "planificar.pid").exists(), "en seco no se lanza")

    def test_el_par_nvidia_no_calienta_ni_prende_la_sonda(self):
        (self.dir / "OBJETIVO.md").write_text("# x\n")
        clave = pathlib.Path(self.tmp.name) / "nv"; clave.write_text("x")
        env = {**self.env, "METODO_PROVEEDOR": "nvidia", "METODO_CLAVE": str(clave)}
        r = correr(["planificar"], self.dir, METODO_SECO="1", **env)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("SONDA_PLATAFORMA=0", r.stdout)
        self.assertNotIn("warm.sh", r.stdout)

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



class TestLosAvisosDeLaCorrida(unittest.TestCase):
    """OpenCode no tiene cron: la corrida deja sus hitos en `.metodo/avisos.log` y el plugin
    `plantillas/opencode-avisos.js` se los pasa al agente. Se prueba el camino real de
    `en_fondo` con un método falso cuyo `planificar.sh` imprime hitos y sale con 3."""

    def setUp(self):
        import shutil
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-metodo-avisos-")
        t = pathlib.Path(self.tmp.name)
        self.agentes = t / "metodo-falso"
        (self.agentes / "scripts").mkdir(parents=True)
        shutil.copytree(RAIZ / "plantillas", self.agentes / "plantillas")
        shutil.copy(METODO, self.agentes / "scripts" / "metodo")
        shutil.copy(RAIZ / "AGENTS.md", self.agentes / "AGENTS.md")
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

    def test_cada_hito_un_aviso_el_primer_rojo_solo_y_el_fin_con_su_codigo(self):
        avisos = self.planificar_y_esperar()
        lineas = [l.split("  ", 1)[1] for l in avisos.splitlines()]
        self.assertEqual(["planificar: ETAPA 1/2: T01", "planificar: ✗ gate rojo en T01",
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

if __name__ == "__main__":
    unittest.main()
