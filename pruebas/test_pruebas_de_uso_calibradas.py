"""Las pruebas de uso, calibradas antes de planificar (`verificar-encargo.py --calibrar`).

Medido el 2026-12-26 manejando al agente `metodo` de OpenCode desde afuera, como lo usaría una
persona: el guía escribió las pruebas de uso con `python gastos.py …` en una máquina que tiene
`python3` y no `python`, dijo «ahora fallan todas» sin correrlas, y lanzó la planificación. Esas
pruebas recién se ejecutaban al final (`verificar-encargo.py`), donde iban a dar rojo con el
producto bien hecho: el rojo que acusa al sujeto equivocado, horas después.

La calibración es el brazo nulo de cada prueba: sin el producto tiene que fallar, y no por una
herramienta que la máquina no tiene.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo_conversacional as tc  # noqa: E402  — el andamio de `metodo`

RAIZ = pathlib.Path(__file__).resolve().parent.parent
VERIFICAR = RAIZ / "scripts" / "verificar-encargo.py"
CABEZA = "#!/bin/bash\nset -u\nfalla() { echo \"✗ $*\"; exit 1; }\n"
NO_EXISTE = "herramienta-que-esta-maquina-no-tiene"


def proyecto(pruebas, claves=None):
    d = pathlib.Path(tempfile.mkdtemp(prefix="prueba-calibrar-"))
    claves = claves or list(pruebas)
    lista = "\n".join(f"- `{c}` — lo que sea" for c in claves)
    (d / "OBJETIVO.md").write_text(f"# x\n\n## Requisitos\n\n{lista}\n")
    (d / "pruebas-de-uso").mkdir()
    for nombre, cuerpo in pruebas.items():
        (d / "pruebas-de-uso" / f"{nombre}.sh").write_text(CABEZA + cuerpo)
    return d


def calibrar(d, *extra):
    return subprocess.run([sys.executable, "-I", str(VERIFICAR), "--calibrar", *extra], cwd=d,
                          env={**os.environ, "BASE": str(d)}, capture_output=True, text=True,
                          timeout=120)


class TestCalibrarLasPruebasDeUso(unittest.TestCase):
    def tearDown(self):
        for d in getattr(self, "_dirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def p(self, pruebas, **kw):
        d = proyecto(pruebas, **kw)
        self._dirs = getattr(self, "_dirs", []) + [d]
        return d

    def test_una_herramienta_que_la_maquina_no_tiene_es_rojo_y_la_nombra(self):
        d = self.p({"anotar": f'{NO_EXISTE} prog.py anotar 10 || falla "anotar"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn(f"usa `{NO_EXISTE}`, que no está en esta máquina", r.stdout)

    def test_el_programa_llamado_sin_ruta_tambien_es_rojo(self):
        """Un `prog` suelto no lo encuentra nadie, ni antes ni después: el método no instala."""
        d = self.p({"anotar": 'prog anotar 10 || falla "anotar"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("llamalo por su ruta en el proyecto", r.stdout)

    def test_el_rojo_dice_que_hay_instalado_en_su_lugar(self):
        """Sin adivinar el lenguaje: lo que hay en el PATH que empieza como el que falta."""
        bin_ = pathlib.Path(tempfile.mkdtemp(prefix="prueba-bin-"))
        self._dirs = getattr(self, "_dirs", []) + [bin_]
        (bin_ / f"{NO_EXISTE}9").write_text("#!/bin/sh\n"); (bin_ / f"{NO_EXISTE}9").chmod(0o755)
        d = self.p({"anotar": f'{NO_EXISTE} prog anotar || falla "anotar"\n'})
        r = subprocess.run([sys.executable, "-I", str(VERIFICAR), "--calibrar"], cwd=d,
                           env={**os.environ, "BASE": str(d), "PATH": f"{bin_}:{os.environ['PATH']}"},
                           capture_output=True, text=True, timeout=120)
        self.assertIn(f"en lugar de `{NO_EXISTE}`, hay: {NO_EXISTE}9", r.stdout)

    def test_el_par_el_producto_que_falta_es_la_falla_esperada(self):
        """Un `./prog` o un `python3 prog.py` que todavía no existen son el producto, no la
        prueba: sin el producto, ésa es justo la falla que tiene que dar."""
        d = self.p({"anotar": './prog anotar 10 || falla "anotar"\n',
                    "ver": 'python3 prog.py ver || falla "ver"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertIn("2 de 2 prueba(s) de uso sanas", r.stdout)
        self.assertIn("falla sin el producto", r.stdout)

    def test_el_par_un_archivo_del_producto_que_falta_tampoco_es_la_herramienta(self):
        """`cat` sí está; lo que falta es el archivo que el producto todavía no escribió."""
        d = self.p({"ver": 'cat datos-del-producto.json || falla "ver"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(0, r.returncode, r.stdout)

    def test_un_interprete_de_shebang_que_falta_tambien_se_nombra(self):
        d = self.p({"ver": f'printf "#!/usr/bin/env {NO_EXISTE}\\n" > /tmp/x-$$; chmod +x /tmp/x-$$; '
                           f'/tmp/x-$$; rc=$?; rm -f /tmp/x-$$; [ $rc = 0 ] || falla "ver"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn(f"usa `{NO_EXISTE}`", r.stdout)

    def test_una_herramienta_opcional_ausente_en_una_prueba_que_pasa_no_es_rota(self):
        d = self.p({"ver": f'{NO_EXISTE} --version 2>&1 || echo "sin la opcional"\nexit 0\n'})
        r = calibrar(d)
        self.assertEqual(0, r.returncode, r.stdout)

    def test_el_mensaje_de_dash_tambien_nombra_la_herramienta(self):
        d = self.p({"ver": f'echo "sh: 1: {NO_EXISTE}: not found" >&2; exit 127\n'})
        r = calibrar(d, "--sin-producto")
        self.assertIn(f"usa `{NO_EXISTE}`", r.stdout)

    def test_una_prueba_que_pregunta_no_se_cuelga(self):
        """Con una entrada abierta, como la terminal de quien corre `metodo planificar`."""
        d = self.p({"ver": 'read -r x || falla "sin entrada"\n'})
        p = subprocess.Popen([sys.executable, "-I", str(VERIFICAR), "--calibrar", "--sin-producto"],
                             cwd=d, env={**os.environ, "BASE": str(d), "TOPE_PRUEBA_S": "5"},
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            salida = p.stdout.read()
        finally:
            p.stdin.close(); p.wait(timeout=60)
        self.assertEqual(0, p.returncode, salida)
        self.assertIn("falla sin el producto", salida)

    def test_bytes_que_no_son_utf8_no_tumban_al_calibrador(self):
        d = self.p({"ver": 'printf "\\377\\376 basura\\n"; exit 1\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_una_prueba_que_pasa_sin_el_producto_no_distingue(self):
        d = self.p({"anotar": 'echo "✓ anotar ok"\n'})
        r = calibrar(d, "--sin-producto")
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("pasa sin el producto", r.stdout)

    def test_el_par_con_tareas_ya_hechas_una_que_pasa_puede_ser_legitima(self):
        d = self.p({"anotar": 'echo "✓ anotar ok"\n'})
        r = calibrar(d)
        self.assertEqual(0, r.returncode, r.stdout)

    def test_una_clave_sin_prueba_es_un_aviso_y_no_frena(self):
        d = self.p({"anotar": './prog anotar || falla "anotar"\n'}, claves=["anotar", "ver"])
        r = calibrar(d, "--sin-producto")
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertIn("⊘ ver", r.stdout)


class TestPlanificarCalibraAntes(tc._ConMetodoFalso):
    """`metodo planificar` corre la calibración antes de lanzar: media hora de plan sobre pruebas
    que no pueden juzgar es media hora perdida, y el rojo llega recién al final."""

    def setUp(self):
        super().setUp()
        for f in ("verificar-encargo.py", "_encargo.py"):
            shutil.copy(RAIZ / "scripts" / f, self.agentes / "scripts" / f)
        (self.dir / "OBJETIVO.md").write_text("# x\n\n## Requisitos\n\n- `anotar` — anota\n")
        (self.dir / "pruebas-de-uso").mkdir()

    def prueba(self, cuerpo):
        (self.dir / "pruebas-de-uso" / "anotar.sh").write_text(CABEZA + cuerpo)

    def test_una_prueba_rota_no_deja_planificar(self):
        self.prueba(f'{NO_EXISTE} prog.py anotar || falla "anotar"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "planificar"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertNotEqual(0, r.returncode, r.stdout)
        self.assertIn("que no está en esta máquina", r.stdout)
        self.assertFalse((self.dir / ".metodo" / "planificar.log").exists(), "lanzó igual")

    def test_el_par_una_prueba_sana_planifica(self):
        self.prueba('./prog anotar || falla "anotar"\n')
        self.planificar_y_esperar()

    def test_con_tareas_planificadas_y_ninguna_integrada_tienen_que_fallar(self):
        """Un replan (INSTRUCCION=…) ya tiene tareas/, pero todavía no hay producto."""
        (self.dir / "tareas").mkdir(exist_ok=True)
        (self.dir / "tareas" / "T01-x.md").write_text("# T01\n\n**Estado:** pendiente\n")
        self.prueba('echo "✓ ok"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "pruebas"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(1, r.returncode, r.stdout)

    def test_el_par_con_una_tarea_integrada_una_que_pasa_vale(self):
        (self.dir / "tareas").mkdir(exist_ok=True)
        (self.dir / "tareas" / "T01-x.md").write_text("# T01\n\n**Estado:** ✅ hecha\n")
        self.prueba('echo "✓ ok"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "pruebas"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(0, r.returncode, r.stdout)

    def test_la_forma_de_carpeta_tambien_se_calibra(self):
        (self.dir / "pruebas-de-uso" / "anotar").mkdir()
        (self.dir / "pruebas-de-uso" / "anotar" / "prueba.sh").write_text(CABEZA + 'echo "✓"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "pruebas"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("pasa sin el producto", r.stdout)

    def test_correr_tambien_calibra(self):
        """Un proyecto ya planificado con pruebas rotas (usuario-1, 2026-12-26) no lanza horas de
        corrida hacia un rojo seguro."""
        (self.dir / "tareas").mkdir(exist_ok=True)
        (self.dir / "tareas" / "T01-x.md").write_text("# T01\n\n**Estado:** pendiente\n")
        self.prueba(f'{NO_EXISTE} prog.py anotar || falla "anotar"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "correr"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertNotEqual(0, r.returncode, r.stdout)
        self.assertIn("que no está en esta máquina", r.stdout)
        self.assertFalse((self.dir / ".metodo" / "correr.log").exists(), "lanzó igual")

    def con_tarea_pendiente(self, claves):
        (self.dir / "OBJETIVO.md").write_text(
            "# x\n\n## Requisitos\n\n" + "".join(f"- `{c}` — algo\n" for c in claves))
        (self.dir / "tareas").mkdir(exist_ok=True)
        (self.dir / "tareas" / "T01-x.md").write_text("# T01\n\n**Estado:** pendiente\n")
        (self.agentes / "scripts" / "correr-todo.sh").write_text("echo listo\n")
        self.prueba('./prog anotar || falla "anotar"\n')

    def metodo(self, paso):
        return subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), paso],
                              cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)

    def test_correr_dice_en_el_momento_que_falta_la_prueba_de_una_clave(self):
        """Antes lo contaba el log de una corrida en segundo plano que moría a los segundos."""
        self.con_tarea_pendiente(["anotar", "ver"])
        r = self.metodo("correr")
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("⊘ ver", r.stderr)
        self.assertIn("no arranco", r.stderr)
        self.assertFalse((self.dir / ".metodo" / "correr.log").exists(), "lanzó igual")

    def test_el_par_con_todas_las_pruebas_correr_arranca_sin_avisar(self):
        self.con_tarea_pendiente(["anotar"])
        r = self.metodo("correr")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertNotIn("no arranco", r.stderr)
        self.assertIn("lanzado", r.stdout)

    def test_planificar_avisa_la_falta_antes_del_plan_y_no_frena(self):
        self.con_tarea_pendiente(["anotar", "ver"])
        r = self.metodo("planificar")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("⊘ ver", r.stdout)
        self.assertIn("«metodo correr» no arranca", r.stdout)
        self.assertIn("lanzado", r.stdout)

    def test_el_par_con_todas_las_pruebas_planificar_no_avisa(self):
        self.con_tarea_pendiente(["anotar"])
        self.assertNotIn("«metodo correr» no arranca", self.metodo("planificar").stdout)

    def test_metodo_pruebas_es_la_misma_calibracion(self):
        self.prueba('echo "✓ ok"\n')
        r = subprocess.run(["bash", str(self.agentes / "scripts" / "metodo"), "pruebas"],
                           cwd=self.dir, env=self.env, capture_output=True, text=True, timeout=120)
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("pasa sin el producto", r.stdout)

    def test_el_guia_corre_la_calibracion_en_vez_de_afirmar(self):
        guia = (RAIZ / "plantillas" / "agente-metodo.md").read_text()
        self.assertIn("scripts/metodo pruebas", guia)
        self.assertNotIn("Ahora fallan todas, porque el programa todavía no existe: está bien.", guia)

    def test_el_guia_sabe_que_se_corren_dos_veces_y_relee_lo_que_toca(self):
        guia = " ".join((RAIZ / "plantillas" / "agente-metodo.md").read_text().split())
        self.assertIn("se puede correr dos veces seguidas y da lo mismo", guia)
        self.assertIn("el contrato de uso dice cómo elegir dónde", guia)
        self.assertIn("releela entera contra todo este paso", guia)


def verificar(d):
    return subprocess.run([sys.executable, "-I", str(VERIFICAR)], cwd=d,
                          env={**os.environ, "BASE": str(d)}, capture_output=True, text=True,
                          timeout=120)


# El producto de juguete: anota una línea en su archivo de datos, que por omisión vive en el
# proyecto (como pedía el contrato de usuario-1) y se puede mover con DATOS=. La primera vez que
# corre deja además un caché, como el bytecode de cualquier intérprete.
PROG = ('#!/bin/bash\nP="$(cd "$(dirname "$0")" && pwd)"\n'
        '[ -e "$P/cache/listo" ] || { mkdir -p "$P/cache"; : > "$P/cache/listo"; }\n'
        'echo "$1" >> "${DATOS:-$P/datos.txt}"\n'
        'wc -l < "${DATOS:-$P/datos.txt}" | tr -d " "\n')


class TestLasPruebasDeUsoSonRepetibles(unittest.TestCase):
    """Una prueba de uso tiene que dar lo mismo si se corre dos veces seguidas: si no, su verde
    vale sólo sobre un proyecto limpio, y su rojo puede acusar a un producto que está bien."""

    def tearDown(self):
        for d in getattr(self, "_dirs", []):
            shutil.rmtree(d, ignore_errors=True)

    def p(self, pruebas):
        d = proyecto(pruebas)
        self._dirs = getattr(self, "_dirs", []) + [d]
        (d / "prog.sh").write_text(PROG)
        return d

    SUCIA = ('P="$(cd "$(dirname "$0")/.." && pwd)"; D="$(mktemp -d)"; cd "$D"\n'
             '[ "$(bash "$P/prog.sh" uno)" = 1 ] || falla "esperaba un solo gasto"\n')

    def test_la_que_guarda_en_el_proyecto_no_es_repetible_y_nombra_el_archivo(self):
        d = self.p({"anotar": self.SUCIA})
        r = verificar(d)
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertIn("no es repetible", r.stdout)
        self.assertIn("datos.txt", r.stdout)
        self.assertNotIn("cache/listo", r.stdout, "lo generado en la primera vuelta no es estado")

    def test_el_par_la_que_guarda_en_su_temporal_pasa(self):
        d = self.p({"anotar": 'P="$(cd "$(dirname "$0")/.." && pwd)"; D="$(mktemp -d)"\n'
                              '[ "$(DATOS="$D/d" bash "$P/prog.sh" uno)" = 1 ] || falla "uno"\n'})
        r = verificar(d)
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertNotIn("no es repetible", r.stdout)

    def test_la_que_ensucia_a_la_siguiente_tambien_se_ve(self):
        """Cada una sola es repetible a su modo; juntas, la segunda vuelta de `a` ve lo de `b`."""
        d = self.p({"a": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                         '[ ! -s "$P/datos.txt" ] || falla "ya había datos"\n',
                    "b": 'P="$(cd "$(dirname "$0")/.." && pwd)"\nbash "$P/prog.sh" x >/dev/null\n'})
        r = verificar(d)
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertRegex(r.stdout, r"✗ a +no es repetible")

    def test_la_que_ya_fallo_no_se_acusa_dos_veces(self):
        d = self.p({"anotar": 'falla "no anda"\n'})
        r = verificar(d)
        self.assertEqual(1, r.returncode, r.stdout)
        self.assertNotIn("no es repetible", r.stdout)
        self.assertIn("no anda", r.stdout)
        self.assertIn("requisito(s) del encargo se ejercitaron", r.stdout, "terminó entero")

    def test_tambien_vuelve_a_correr_la_que_fallo_porque_puede_ensuciar_a_otra(self):
        d = self.p({"a": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                         'bash "$P/prog.sh" x >/dev/null; falla "a"\n',
                    "b": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                         '[ "$(wc -l < "$P/datos.txt" | tr -d " ")" = 1 ] || falla "b"\n'})
        r = verificar(d)
        self.assertRegex(r.stdout, r"✗ b +no es repetible")

    def test_el_motivo_es_la_linea_de_la_falla_y_no_la_primera(self):
        d = self.p({"anotar": 'echo "== anotar =="\n' + self.SUCIA.replace(
            'falla "esperaba un solo gasto"', 'falla "esperaba un solo gasto"')})
        r = verificar(d)
        self.assertIn("falló: ✗ esperaba un solo gasto", r.stdout)

    def test_si_todas_pasan_igual_pero_el_proyecto_cambia_se_avisa_sin_rojo(self):
        d = self.p({"anotar": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                              'bash "$P/prog.sh" x >/dev/null\n'})
        r = verificar(d)
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertIn("⚠ cambiaron en el proyecto", r.stdout)
        self.assertIn("datos.txt", r.stdout)

    def test_el_par_un_archivo_reescrito_igual_no_es_estado(self):
        d = self.p({"anotar": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                              'sleep 0.01; printf "hola\\n" > "$P/config.txt"\n'})
        r = verificar(d)
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertNotIn("cambiaron en el proyecto", r.stdout)

    def test_la_lista_dice_cuantos_quedaron_afuera(self):
        d = self.p({"anotar": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                              'for i in 1 2 3 4 5 6 7; do echo x >> "$P/d$i.txt"; done\n'})
        r = verificar(d)
        self.assertIn("(y 2 más)", r.stdout)

    def test_un_archivo_grande_que_nadie_toca_no_aparece(self):
        """Los de más de 1 MiB no se guardan con su contenido: valen tamaño y fecha."""
        d = self.p({"anotar": 'P="$(cd "$(dirname "$0")/.." && pwd)"\n'
                              'bash "$P/prog.sh" x >/dev/null\n'})
        (d / "grande.bin").write_bytes(b"x" * (1 << 21))
        r = verificar(d)
        self.assertIn("datos.txt", r.stdout)
        self.assertNotIn("grande.bin", r.stdout)


if __name__ == "__main__":
    unittest.main()
