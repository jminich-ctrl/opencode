"""El cierre de `planificar.sh` LEE la línea de firma de G0 en vez de decir siempre «NO está
aprobado».

Medido el 2026-12-21: con el plan firmado, el cierre seguía diciendo «NO está aprobado» y pidiendo
«Firmá la línea». Un estado informado sin mirarlo es el veredicto más barato de un juez: se
corre el bloque real del script, extraído, contra un PLAN firmado y uno en borrador.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PLANIFICAR = RAIZ / "scripts" / "planificar.sh"


def bloque_de_la_firma():
    s = PLANIFICAR.read_text()
    m = re.search(r"^# Lo que dice la línea de firma, LEÍDA.*?^esac\n", s, re.S | re.M)
    assert m, "no encontré el bloque de la firma en planificar.sh"
    return m.group(0)


class TestElCierreLeeLaFirma(unittest.TestCase):
    def correr(self, linea, cambiar_despues=False, sin_git=False, firmar_sin_commit=None,
               muchas=0):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "PLAN.md").write_text(f"# Plan\n\n{linea}\n")
            (pathlib.Path(d) / "tareas").mkdir()
            if sin_git:
                guion = f'BASE="{d}"; duracion=3; vuelta=0\n{bloque_de_la_firma()}echo SIGUE\n'
                return subprocess.run(["bash", "-c", guion], capture_output=True, text=True,
                                      env={"PATH": "/usr/bin:/bin", "GIT_CEILING_DIRECTORIES": "/",
                                           "HOME": d}).stdout
            git = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True,
                                            env={"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@l",
                                                 "GIT_COMMITTER_NAME": "p",
                                                 "GIT_COMMITTER_EMAIL": "p@l", "PATH": "/usr/bin:/bin"})
            git("init", "-q"); git("add", "-A"); git("commit", "-qm", "plan")
            if cambiar_despues:
                (pathlib.Path(d) / "tareas" / "T06-nueva.md").write_text("# T06\n")
            if firmar_sin_commit:
                (pathlib.Path(d) / "PLAN.md").write_text(f"# Plan\n\n{firmar_sin_commit}\n")
            for i in range(muchas):
                (pathlib.Path(d) / "tareas" / f"T{i:02d}-x.md").write_text("# x\n")
            guion = f'BASE="{d}"; duracion=3; vuelta=0\n{bloque_de_la_firma()}echo SIGUE\n'
            return subprocess.run(["bash", "-c", guion], capture_output=True, text=True).stdout

    def test_una_firma_de_un_plan_que_cambio_despues_no_aprueba(self):
        """2026-12-21: el planificador agregó T06 con una INSTRUCCION y el cierre dijo «✓ G0 …
        aprobado» con la firma del plan anterior. Una aprobación cae si se toca lo aprobado."""
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-21",
                          cambiar_despues=True)
        self.assertIn("NO está aprobado", sal)
        self.assertIn("la línea de firma es de un plan anterior", sal)
        self.assertIn("T06-nueva.md", sal)
        self.assertNotIn("✓ G0:", sal)

    def test_si_git_no_contesta_no_aprueba_y_dice_por_que(self):
        """G2 (Qwen, 2026-12-21): el `2>/dev/null` sin mirar el código de salida aprobaba con la
        firma vieja cuando git fallaba. Falla cerrado, con el motivo."""
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-21", sin_git=True)
        self.assertIn("no pude ver si el plan cambió", sal)
        self.assertIn("NO está aprobado", sal)
        self.assertNotIn("✓ G0:", sal)

    def test_dos_lineas_de_firma_no_aprueban(self):
        """G2 (Qwen): con dos líneas, la primera ganaba; una vieja «aprobado» tapaba un borrador."""
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-20\n"
                          "**Estado del gate G0:** borrador")
        self.assertIn("líneas «Estado del gate G0»", sal)
        self.assertNotIn("✓ G0:", sal)

    def test_una_firma_sin_commitear_dice_que_hacer(self):
        """La firma recién puesta y sin commitear no se da por firmada: el cierre dice cómo."""
        sal = self.correr("**Estado del gate G0:** borrador",
                          firmar_sin_commit="**Estado del gate G0:** aprobado por Jose hoy")
        self.assertNotIn("✓ G0:", sal)
        self.assertIn("commiteala junto con él", sal)

    def test_muchos_cambios_dicen_cuantos_faltan(self):
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-21", muchas=13)
        self.assertIn("… y 3 más", sal)

    def test_firmado_lo_dice_y_no_pide_firmar(self):
        sal = self.correr("**Estado del gate G0:** aprobado por Jose el 2026-12-21")
        self.assertIn("✓ G0:", sal)
        self.assertIn("aprobado por Jose el 2026-12-21", sal)
        self.assertNotIn("NO está aprobado", sal)
        self.assertNotIn("SIGUE", sal, "y no sigue con el pedido de firmar")

    def test_el_par_en_borrador_sigue_diciendo_que_no(self):
        sal = self.correr("**Estado del gate G0:** borrador | aprobado por <quién> el <fecha>")
        self.assertIn("NO está aprobado", sal)
        self.assertIn("SIGUE", sal)

    def test_un_borrador_con_el_plan_cambiado_no_se_llama_firma_anterior(self):
        """2026-12-22: con la línea en «borrador» y el plan recién escrito, el cierre decía «la
        línea de firma es de un plan anterior». No había firma: decía algo falso."""
        sal = self.correr("**Estado del gate G0:** borrador | aprobado por <quién> el <fecha>",
                          cambiar_despues=True)
        self.assertNotIn("plan anterior", sal)
        self.assertIn("NO está aprobado", sal)

    def test_sin_linea_de_firma_tampoco_esta_aprobado(self):
        sal = self.correr("sin firma")
        self.assertIn("NO está aprobado", sal)


if __name__ == "__main__":
    unittest.main()
