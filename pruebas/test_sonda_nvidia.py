"""La sonda de los modelos de NVIDIA antes de lanzar.

Inventario del 2026-12-22: con NVIDIA no había ninguna sonda. `metodo` pone SONDA_PLATAFORMA=0
(no hay nada que calentar) y eso apagaba también la pregunta «¿responde el modelo?», así que un
modelo caído aparecía a mitad de la corrida como falla de una tarea, o en la planificación como
tres intentos fallidos del arquitecto.
"""
import http.server
import json
import os
import pathlib
import subprocess
import tempfile
import threading
import time
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
COMUN = RAIZ / "scripts" / "_comun.sh"
CLAVE = "nvapi-PRUEBA-no-es-una-clave-real-1234"


class _Servidor(http.server.BaseHTTPRequestHandler):
    codigos = {}
    pedidos = []
    demora = 0
    a_la_vez = 0
    maximo = 0
    candado = threading.Lock()

    def do_POST(self):
        cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).pedidos.append((cuerpo["model"], self.headers.get("Authorization", "")))
        with type(self).candado:
            type(self).a_la_vez += 1
            type(self).maximo = max(type(self).maximo, type(self).a_la_vez)
        time.sleep(type(self).demora)
        with type(self).candado:
            type(self).a_la_vez -= 1
        codigo = type(self).codigos.get(cuerpo["model"], 200)
        if isinstance(codigo, list):  # una secuencia: un código por pedido, el último se repite
            codigo = codigo.pop(0) if len(codigo) > 1 else codigo[0]
        self.send_response(codigo)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


class TestLaSondaDeNvidia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="prueba-sonda-nvidia-")
        t = pathlib.Path(self.tmp.name)
        self.clave = t / "api_key"
        self.clave.write_text(CLAVE + "\n")
        (t / "tmp").mkdir()
        self.config = t / "opencode.json"
        self.config.write_text(json.dumps({"agent": {
            "build": {"model": "nvidia/vendedor/chico"},
            "metodo": {"model": "nvidia/vendedor/grande"}}}))
        _Servidor.codigos = {}
        _Servidor.pedidos = []
        _Servidor.demora = 0
        _Servidor.a_la_vez = 0
        _Servidor.maximo = 0
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Servidor)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.env = {**os.environ, "NVIDIA_CLAVE": str(self.clave), "CONFIG_OC": str(self.config),
                    "NVIDIA_BASE_URL": f"http://127.0.0.1:{self.srv.server_port}/v1",
                    "SONDA_NVIDIA": "1", "SONDA_PLATAFORMA": "0", "PAUSA_SONDA_NVIDIA": "0",
                    "TMPDIR": str(pathlib.Path(self.tmp.name) / "tmp"),
                    "MODELO": "nvidia/otro/planificador", "MODELO_ARQ": "nvidia/otro/planificador"}

    def tearDown(self):
        self.srv.shutdown()
        self.tmp.cleanup()

    def sondear(self, **env):
        return subprocess.run(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; plataforma_responde_la_corrida'],
                              env={**self.env, **env}, capture_output=True, text=True, timeout=120)

    def test_con_todos_arriba_da_verde_y_mide_tambien_los_del_entorno(self):
        r = self.sondear()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        modelos = sorted({m for m, _ in _Servidor.pedidos})
        self.assertEqual(["otro/planificador", "vendedor/chico", "vendedor/grande"], modelos,
                         "los del entorno (planificador, arquitecto) también, y cada uno una vez")
        self.assertIn("planificador, arquitecto", r.stdout)

    def test_un_modelo_caido_frena_y_lo_nombra(self):
        _Servidor.codigos = {"otro/planificador": 503}
        r = self.sondear()
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("NO responde el modelo de planificador, arquitecto (otro/planificador): HTTP 503", r.stderr)

    def test_un_modelo_limitado_esta_vivo(self):
        """429 es «vivo y con límite»: frenar por eso sería peor que el límite."""
        _Servidor.codigos = {"vendedor/chico": 429}
        self.assertEqual(0, self.sondear().returncode)

    def test_lento_no_es_caido(self):
        """Medido el 2026-12-22: Qwen tardó 92 y 119 s en un pedido de un token, con HTTP 200.
        Se informa el tiempo y no se frena."""
        _Servidor.demora = 2
        r = self.sondear(LENTO_SONDA_NVIDIA="1")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("pero tarda", r.stdout)

    def test_sin_respuesta_dentro_del_tope_es_caido(self):
        """El par: pasado el tope no hay código, y eso sí frena."""
        _Servidor.demora = 3
        r = self.sondear(TOPE_SONDA_NVIDIA="1")
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("HTTP sin respuesta", r.stderr)

    def test_los_modelos_se_sondean_en_paralelo(self):
        """Los pedidos están abiertos A LA VEZ: el total es el del más lento, no la suma. Se
        cuenta en el servidor y no con un reloj, que con la máquina cargada no prueba nada."""
        _Servidor.demora = 2
        self.assertEqual(0, self.sondear().returncode)
        self.assertGreaterEqual(_Servidor.maximo, 2)

    def test_la_clave_viaja_en_la_cabecera_y_no_se_muestra(self):
        r = self.sondear()
        self.assertTrue(_Servidor.pedidos)
        self.assertTrue(all(a == f"Bearer {CLAVE}" for _, a in _Servidor.pedidos))
        self.assertNotIn(CLAVE, r.stdout + r.stderr)

    def test_una_clave_rechazada_se_dice_como_clave_y_no_como_modelo_caido(self):
        _Servidor.codigos = {"vendedor/chico": 401}
        r = self.sondear()
        self.assertEqual(1, r.returncode)
        self.assertIn("NVIDIA rechaza la clave para vendedor/chico (HTTP 401): no es el modelo", r.stderr)

    def test_un_tropiezo_de_la_api_se_reintenta_una_vez(self):
        """G2 de Qwen: un 503 suelto frenaba la corrida entera."""
        _Servidor.codigos = {"vendedor/chico": [503, 200]}
        r = self.sondear()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual(2, [m for m, _ in _Servidor.pedidos].count("vendedor/chico"))

    def test_un_modelo_que_sigue_caido_despues_del_reintento_frena(self):
        """El par: el reintento es uno, no hasta que dé verde."""
        _Servidor.codigos = {"vendedor/chico": [503, 503, 200]}
        r = self.sondear()
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("HTTP 503", r.stderr)

    def test_la_clave_no_queda_en_disco_si_se_corta_la_sonda(self):
        """G2 de Qwen: con un Ctrl-C durante la espera, el archivo de cabecera con la clave
        quedaba en TMPDIR. Ahora la clave no pasa por ningún archivo."""
        _Servidor.demora = 4
        p = subprocess.Popen(["bash", "-c", f'. "{COMUN}" >/dev/null 2>&1; plataforma_responde_la_corrida'],
                             env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        p.kill(); p.wait()
        restos = [f for f in pathlib.Path(self.env["TMPDIR"]).rglob("*")
                  if f.is_file() and CLAVE in f.read_text(errors="ignore")]
        self.assertEqual([], restos)

    def test_sin_la_sonda_prendida_no_se_pregunta_nada(self):
        """El par: sin SONDA_NVIDIA (ensayos, tests, otros proveedores) no sale ningún pedido."""
        r = self.sondear(SONDA_NVIDIA="0")
        self.assertEqual(0, r.returncode)
        self.assertEqual([], _Servidor.pedidos)

    def test_el_declarador_no_gasta_intentos_con_un_modelo_caido(self):
        """Antes de lanzar al arquitecto: con el modelo caído sale 2 («no pude») sin llamarlo."""
        _Servidor.codigos = {"otro/planificador": 500}
        p = pathlib.Path(self.tmp.name) / "proyecto"
        (p / "scripts").mkdir(parents=True)
        (p / "tareas").mkdir()
        (p / "OBJETIVO.md").write_text("# x\n\n## Decisiones cerradas\n\n- Lenguaje: el que sea\n")
        # Un corredor sin declarar, para que el declarador llegue a querer lanzar al arquitecto.
        (p / "scripts" / "correr-suite.sh").write_text("#!/bin/bash\nexit 3\n")
        subprocess.run(["git", "init", "-q"], cwd=p)
        subprocess.run(["git", "add", "-A"], cwd=p)
        subprocess.run(["git", "-c", "user.name=p", "-c", "user.email=p@l", "commit", "-qm", "x"], cwd=p)
        binario = pathlib.Path(self.tmp.name) / "bin"
        binario.mkdir()
        llamado = pathlib.Path(self.tmp.name) / "llamado"
        (binario / "opencode").write_text(f"#!/bin/bash\ntouch {llamado}\n")
        (binario / "opencode").chmod(0o755)
        r = subprocess.run(["bash", str(RAIZ / "scripts" / "declarar-corredor.sh")], cwd=p,
                           env={**self.env, "AGENTES": str(RAIZ),
                                "PATH": f"{binario}:{os.environ['PATH']}"},
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(2, r.returncode, r.stdout + r.stderr)
        self.assertIn("no lanzo al arquitecto: un modelo de esta corrida no responde", r.stdout)
        self.assertFalse(llamado.exists(), "no se llamó al arquitecto")


if __name__ == "__main__":
    unittest.main()
