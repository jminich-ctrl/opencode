"""T07 del plan de ajuste: correr-todo.sh corre por omisión el camino TA (METODO.md §P2).

Copia scripts/ a un directorio temporal y reemplaza los dos caminos —ta-tarea.sh y
escribir-tests.sh— por falsos que dejan una marca; también correr-plan.sh y
preparar-entorno.sh, para que ninguna corrida lance agentes. Un `claude` y un `opencode`
falsos en el PATH fallan fuerte si algo los llama igual.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_metodo as tm  # noqa: E402  — el andamio compartido, no sus clases

FALSOS = {
    "ta-tarea.sh": 'echo "$1" > "$MARCAS/ta"\n'
                   # Con dígitos en la ruta de logs, como cualquier ruta real (revisión G2).
                   'echo "brazo TA: 1 integrada(s), 0 sin integrar, 0 IMPOSIBLE, 0 sin medir por la plataforma. '
                   'Logs: /tmp/Proyecto 7/ta-logs"\n',
    "escribir-tests.sh": 'echo "$@" > "$MARCAS/autor-chico"\n',
    # El cálculo de etapas (SOLO_ETAPAS=1) lo sigue haciendo el real; lanzar tareas, no.
    "correr-plan.sh": '[ "${SOLO_ETAPAS:-}" = 1 ] && exec bash "$(dirname "$0")/correr-plan.real.sh" "$@"\n'
                      "exit 0\n",
    "preparar-entorno.sh": "exit 0\n",
}


class TestCaminoPorOmision(unittest.TestCase):
    def setUp(self):
        self.p = tm.Proyecto()
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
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
        r = tm.correr(f'bash "{self.scripts}/correr-todo.sh"', self.p.dir, AUTONOMO_LOCAL=1,
                      MARCAS=self.marcas, PATH=self.bin + os.pathsep + os.environ["PATH"],
                      COLABHIVE_BASE_URL=base, COLABHIVE_API_KEY="x", CONFIG_OC=str(cfg),
                      ARRANQUE_FRIO=5, **env)
        self.assertEqual(sorted(os.listdir(self.marcas)) and
                         [m for m in os.listdir(self.marcas) if m in ("claude", "opencode")], [],
                         f"se llamó a un agente real:\n{r.stdout[-1500:]}{r.stderr[-800:]}")
        return r

    def test_sin_variable_corre_el_arquitecto(self):
        """[C1][C4] Por omisión: ta-tarea.sh sobre el proyecto, y la primera línea lo dice."""
        r = self.correr()
        self.assertTrue(r.stdout.startswith("tests: arquitecto (TA)"), r.stdout[:300])
        self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-800:])
        self.assertIn("Todas las etapas en verde", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.marcas, "ta")),
                        f"no corrió ta-tarea.sh:\n{r.stdout[-1500:]}{r.stderr[-800:]}")
        self.assertFalse(os.path.exists(os.path.join(self.marcas, "autor-chico")))
        with open(os.path.join(self.marcas, "ta")) as f:
            self.assertEqual(os.path.realpath(f.read().strip()), os.path.realpath(self.p.dir))

    def test_autor_chico_vuelve_al_camino_viejo(self):
        """[C2][C4] METODO_TESTS=autor-chico: escribir-tests.sh con las tareas de la etapa."""
        r = self.correr(METODO_TESTS="autor-chico")
        self.assertTrue(r.stdout.startswith("tests: autor chico"), r.stdout[:300])
        self.assertTrue(os.path.exists(os.path.join(self.marcas, "autor-chico")),
                        f"no corrió escribir-tests.sh:\n{r.stdout[-1500:]}{r.stderr[-800:]}")
        self.assertFalse(os.path.exists(os.path.join(self.marcas, "ta")))
        with open(os.path.join(self.marcas, "autor-chico")) as f:
            self.assertEqual(f.read().split(), ["T01"])

    def test_cero_integradas_de_una_pendiente_no_es_verde(self):
        """[C1] Si ta-tarea.sh no vio la tarea (0/0/0/0) correr-todo no dice que terminó."""
        with open(os.path.join(self.scripts, "ta-tarea.sh"), "w") as f:
            f.write('#!/usr/bin/env bash\necho "brazo TA: 0 integrada(s), 0 sin integrar, '
                    '0 IMPOSIBLE, 0 sin medir por la plataforma. Logs: /tmp/x"\n')
        r = self.correr()
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("integró 0 de 1 tarea(s) pendientes", r.stdout)
        self.assertNotIn("Todas las etapas en verde", r.stdout)

    def test_ta_tarea_que_sale_con_error_detiene(self):
        """[C1] Un ta-tarea.sh que muere no se lee como corrida terminada."""
        with open(os.path.join(self.scripts, "ta-tarea.sh"), "w") as f:
            f.write('#!/usr/bin/env bash\necho "brazo TA: 1 integrada(s), 0 sin integrar, '
                    '0 IMPOSIBLE, 0 sin medir por la plataforma. Logs: /tmp/x"\nexit 3\n')
        r = self.correr()
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("ta-tarea.sh salió con 3", r.stderr)

    def test_un_valor_desconocido_no_corre_nada(self):
        """[C4] Un camino mal escrito no cae en silencio a ninguno de los dos."""
        r = self.correr(METODO_TESTS="ta2")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("vale «ta» o «autor-chico»", r.stderr)
        self.assertEqual(os.listdir(self.marcas), [])

    def test_el_resumen_con_una_falla_detiene_la_corrida(self):
        """[C1] Si ta-tarea.sh deja algo sin integrar, correr-todo no dice «todas en verde»."""
        with open(os.path.join(self.scripts, "ta-tarea.sh"), "w") as f:
            f.write('#!/usr/bin/env bash\necho "brazo TA: 0 integrada(s), 1 sin integrar, '
                    '0 IMPOSIBLE, 0 sin medir por la plataforma."\n')
        r = self.correr()
        self.assertNotEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertIn("Se detuvo: brazo TA: 0 integrada(s), 1 sin integrar", r.stdout)
        self.assertNotIn("Todas las etapas en verde", r.stdout)


if __name__ == "__main__":
    unittest.main()
