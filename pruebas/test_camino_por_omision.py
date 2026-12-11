"""U03 del plan de unificación: correr-todo.sh corre UN pipeline (METODO.md §P2).

Etapa por etapa: (1) escribir-tests.sh (2) correr-plan.sh (3) integrar.sh. `METODO_TESTS` sólo
elige quién escribe los tests, y llega a escribir-tests.sh como `AUTOR_TESTS`.

Copia scripts/ a un directorio temporal y reemplaza escribir-tests.sh, correr-plan.sh,
integrar.sh y preparar-entorno.sh por falsos que dejan una marca, para que ninguna corrida
lance agentes. También deja un ta-tarea.sh falso: el camino viejo, que ya no se llama. Un
`claude` y un `opencode` falsos en el PATH fallan fuerte si algo los llama igual.
"""
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases

FALSOS = {
    # El camino retirado: si correr-todo.sh lo llamara, quedaría la marca.
    "ta-tarea.sh": 'echo "$1" > "$MARCAS/ta"\n'
                   'echo "brazo TA: 1 integrada(s), 0 sin integrar, 0 IMPOSIBLE, 0 sin medir por la plataforma."\n',
    # Registra QUIÉN escribe (lo que llega en AUTOR_TESTS) y para qué tareas.
    "escribir-tests.sh": 'echo "${AUTOR_TESTS:-<sin AUTOR_TESTS>} $*" > "$MARCAS/escribir-tests"\n',
    # El cálculo de etapas (SOLO_ETAPAS=1) lo sigue haciendo el real. Lanzar tareas, no: deja el
    # log del gate de cada tarea con el código que pida VEREDICTO_FALSO (0 = verde).
    "correr-plan.sh": '[ "${SOLO_ETAPAS:-}" = 1 ] && exec bash "$(dirname "$0")/correr-plan.real.sh" "$@"\n'
                      'echo "$*" > "$MARCAS/correr-plan"\n'
                      'raiz="$(git rev-parse --show-toplevel)"\n'
                      'for t in "$@"; do mkdir -p "$raiz/../trabajo-$t"\n'
                      '  printf "=== rc=%s\\n=== fin x\\n" "${VEREDICTO_FALSO:-0}" > "$raiz/../trabajo-$t/.tarea.log"; done\n'
                      "exit 0\n",
    "integrar.sh": 'echo "$*" > "$MARCAS/integrar"\n',
    "preparar-entorno.sh": "exit 0\n",
}


class TestCaminoPorOmision(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        # Los logs que deja el correr-plan.sh falso, al lado del repo de juguete.
        self.addCleanup(shutil.rmtree, str(self.p.repo.parent / "trabajo-T01"), True)
        self.scripts = os.path.join(self.d, "scripts")
        shutil.copytree(tm.SCRIPTS, self.scripts)
        shutil.copy(os.path.join(self.scripts, "correr-plan.sh"),
                    os.path.join(self.scripts, "correr-plan.real.sh"))
        for nombre, cuerpo in FALSOS.items():
            with open(os.path.join(self.scripts, nombre), "w") as f:
                f.write("#!/usr/bin/env bash\n" + cuerpo)
        self.marcas = os.path.join(self.d, "marcas")
        os.mkdir(self.marcas)
        self.bin = os.path.join(self.d, "bin")
        os.mkdir(self.bin)
        for nombre in ("claude", "opencode"):
            ruta = os.path.join(self.bin, nombre)
            with open(ruta, "w") as f:
                f.write(f'#!/bin/sh\necho "{nombre} REAL LLAMADO" > "$MARCAS/{nombre}"\nexit 99\n')
            os.chmod(ruta, 0o755)
        # El encargo cerrado y una prueba de uso: el modo autónomo pasa G0 y llega a las tareas.
        (self.p.dir / "OBJETIVO.md").write_text(
            "# Encargo\n\n## Requisitos\n\n- `cosa` — que funcione\n\n"
            "## Decisiones cerradas\n\n- **Nada que decidir.** Sí.\n")
        guion = self.p.dir / "pruebas-de-uso" / "cosa.sh"
        guion.parent.mkdir()
        guion.write_text("exit 0\n")
        self.assertEqual(0, self.p.git("add -A && git commit -qm encargo").returncode)

    def tearDown(self):
        self.p.tirar()

    # La sonda de plataforma de correr-todo.sh corre antes de las tareas: servidor local, el
    # mismo andamio que usa la suite (TestElRegistroDeCoberturaNoFrenaLaIntegracion).
    PAPELES = tm.TestElRegistroDeCoberturaNoFrenaLaIntegracion.PAPELES
    plataforma_falsa = tm.TestElRegistroDeCoberturaNoFrenaLaIntegracion.plataforma_falsa

    def correr(self, **env):
        cfg, base = self.plataforma_falsa()
        env.setdefault("AUTOR_TESTS", "")      # lo que traiga quien corre la suite no cuenta
        r = tm.correr(f'bash "{self.scripts}/correr-todo.sh"', self.p.dir, AUTONOMO_LOCAL=1,
                      MARCAS=self.marcas, PATH=self.bin + os.pathsep + os.environ["PATH"],
                      COLABHIVE_BASE_URL=base, COLABHIVE_API_KEY="x", CONFIG_OC=str(cfg),
                      ARRANQUE_FRIO=5, **env)
        self.assertEqual([m for m in os.listdir(self.marcas) if m in ("claude", "opencode")], [],
                         f"se llamó a un agente real:\n{r.stdout[-1500:]}{r.stderr[-800:]}")
        return r

    def marca(self, nombre):
        ruta = os.path.join(self.marcas, nombre)
        return pathlib.Path(ruta).read_text().strip() if os.path.exists(ruta) else None

    def test_por_omision_escribir_tests_recibe_al_arquitecto(self):
        """[C1][C4] Sin variable: escribir-tests.sh con AUTOR_TESTS=arquitecto, después
        correr-plan.sh e integrar.sh con la etapa, y la primera línea dice el autor. El commit
        «tests de la etapa» queda vacío (el autor no cambió nada) y eso no frena."""
        r = self.correr()
        salida = r.stdout[-1500:] + r.stderr[-800:]
        self.assertTrue(r.stdout.startswith("tests: arquitecto — scripts/escribir-tests.sh"),
                        r.stdout[:300])
        self.assertEqual(self.marca("escribir-tests"), "arquitecto T01", salida)
        self.assertEqual(self.marca("correr-plan"), "T01", salida)
        self.assertEqual(self.marca("integrar"), "T01", salida)
        self.assertIsNone(self.marca("ta"), "el camino TA salió: no se llama más")
        self.assertEqual(r.returncode, 0, salida)
        self.assertIn("Todas las etapas en verde", r.stdout)

    def test_autor_chico_cambia_solo_el_autor(self):
        """[C1][C4] METODO_TESTS=autor-chico: escribir-tests.sh recibe AUTOR_TESTS=chico y el
        resto del pipeline es el mismo."""
        r = self.correr(METODO_TESTS="autor-chico")
        salida = r.stdout[-1500:] + r.stderr[-800:]
        self.assertTrue(r.stdout.startswith("tests: autor chico"), r.stdout[:300])
        self.assertEqual(self.marca("escribir-tests"), "chico T01", salida)
        self.assertEqual(self.marca("correr-plan"), "T01", salida)
        self.assertEqual(self.marca("integrar"), "T01", salida)
        self.assertIsNone(self.marca("ta"))
        self.assertEqual(r.returncode, 0, salida)

    def test_metodo_tests_manda_sobre_un_autor_tests_heredado(self):
        """[C1] METODO_TESTS se traduce a AUTOR_TESTS: un AUTOR_TESTS del entorno no lo pisa."""
        r = self.correr(METODO_TESTS="autor-chico", AUTOR_TESTS="arquitecto")
        self.assertEqual(self.marca("escribir-tests"), "chico T01",
                         r.stdout[-1500:] + r.stderr[-800:])

    def test_una_tarea_roja_detiene_la_etapa_con_el_arquitecto(self):
        """[C1] Con el arquitecto, el juez del ejecutor es el del pipeline: rojo, no integra."""
        r = self.correr(VEREDICTO_FALSO="1")
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertEqual(self.marca("escribir-tests"), "arquitecto T01")
        self.assertIn("quedaron en rojo: T01", r.stdout)
        self.assertIsNone(self.marca("integrar"))
        self.assertNotIn("Todas las etapas en verde", r.stdout)

    def test_un_valor_desconocido_no_corre_nada(self):
        """[C1] Un autor mal escrito no cae en silencio a ninguno de los dos."""
        r = self.correr(METODO_TESTS="ta2")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("vale «ta» o «autor-chico»", r.stderr)
        self.assertEqual(os.listdir(self.marcas), [])

    def test_el_camino_ta_ya_no_esta_en_scripts(self):
        """[C2] ta-tarea.sh y _ta_implementar.sh salieron, y correr-todo.sh no los nombra."""
        for nombre in ("ta-tarea.sh", "_ta_implementar.sh", "_ta_extraer_fallas.py", "_plataforma.sh"):
            self.assertFalse((tm.SCRIPTS / nombre).exists(), f"scripts/{nombre} sigue")
        self.assertNotIn("ta-tarea", (tm.SCRIPTS / "correr-todo.sh").read_text())


if __name__ == "__main__":
    unittest.main()
