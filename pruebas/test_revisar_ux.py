"""Capa 1 del experto de UX (scripts/revisar-ux.py): un par discriminante por chequeo.

Cada caso parte de una página limpia y le saca UNA cosa: tiene que dispararse ese chequeo y sólo
ése. Pre-registro: experimentos/preregistro-experto-ux.md.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "revisar-ux.py"

LIMPIA = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clasificados</title><style>body{font-family:sans-serif}</style></head>
<body><nav><a href="/">Inicio</a> <a href="#publicar"><img src="mas.png" alt="Publicar"></a></nav>
<img src="foto.png" alt="Bicicleta">
<form><label for="t">Título</label><input id="t" name="titulo">
<label>Precio <input name="precio" type="number"></label>
<select name="categoria" aria-label="Categoría"><option>a</option></select>
<input type="hidden" name="token" value="x">
<button type="submit">Publicar</button></form></body></html>
"""

# (nombre, reemplazo sobre LIMPIA, texto que tiene que aparecer en el hallazgo)
CASOS = [
    ("estilos", ("<style>body{font-family:sans-serif}</style>", ""), "sin estilos"),
    ("viewport", ('<meta name="viewport" content="width=device-width, initial-scale=1">', ""),
     "sin <meta name=viewport>"),
    ("label", ('<label for="t">Título</label>', "Título"), "control sin nombre accesible: <input name=titulo>"),
    ("alt", ('alt="Bicicleta"', ""), "imagen sin alt"),
    ("lang", ('<html lang="es">', "<html>"), "<html> sin lang"),
    ("accion", ('<button type="submit">Publicar</button>', '<button type="submit"></button>'),
     "acción sin texto: <button>"),
    ("enlace", ('alt="Publicar"', 'alt=""'), "acción sin texto: <a href=#publicar>"),
    ("titulo", ("<title>Clasificados</title>", "<title> </title>"), "sin <title>"),
    # Revisión G2 de Codex: un label vacío y un aria-labelledby a un id que no existe no nombran.
    ("label_vacio", ('<label for="t">Título</label>', '<label for="t"></label>'),
     "control sin nombre accesible: <input name=titulo>"),
    ("labelledby_roto", ('aria-label="Categoría"', 'aria-labelledby="nadie"'),
     "control sin nombre accesible: <select name=categoria>"),
]


class TestRevisarUx(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)

    def correr(self, *paginas):
        rutas = []
        for i, texto in enumerate(paginas):
            p = self.d / f"p{i}.html"
            p.write_text(texto, encoding="utf-8")
            rutas.append(str(p))
        return subprocess.run([sys.executable, str(SCRIPT), *rutas], capture_output=True,
                              text=True, timeout=60)

    def test_la_pagina_limpia_no_tiene_hallazgos_y_dice_que_miro(self):
        r = self.correr(LIMPIA)
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertNotIn("✗", r.stdout)
        self.assertIn("1 página(s), 3 control(es)", r.stdout)

    def test_cada_chequeo_se_dispara_solo_con_su_defecto(self):
        for nombre, (viejo, nuevo), esperado in CASOS:
            with self.subTest(nombre):
                self.assertEqual(1, LIMPIA.count(viejo), nombre)
                r = self.correr(LIMPIA.replace(viejo, nuevo))
                self.assertEqual(1, r.returncode, r.stdout)
                marcas = [l for l in r.stdout.splitlines() if "✗" in l]
                self.assertEqual(1, len(marcas), r.stdout)
                self.assertIn(esperado, marcas[0])

    def test_el_estilo_en_linea_cuenta_como_estilo(self):
        r = self.correr(LIMPIA.replace("<style>body{font-family:sans-serif}</style>", "")
                        .replace("<body>", '<body style="margin:0">'))
        self.assertEqual(0, r.returncode, r.stdout)

    def test_sin_paginas_no_es_todo_bien(self):
        r = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, timeout=60)
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertIn("⊘", r.stdout)

    def test_un_html_vacio_no_es_todo_bien(self):
        r = self.correr("")
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertNotIn("✓", r.stdout)

    def test_una_pagina_vacia_junto_a_una_limpia_no_sale_verde(self):
        r = self.correr(LIMPIA, "")
        self.assertEqual(2, r.returncode, r.stdout)
        self.assertIn("⊘", r.stdout)
        self.assertNotIn("✓", r.stdout, "con una página sin mirar no se dice «sin hallazgos»")

    def test_aria_labelledby_a_un_id_que_existe_nombra(self):
        r = self.correr(LIMPIA.replace('aria-label="Categoría"', 'aria-labelledby="t"'))
        self.assertEqual(0, r.returncode, r.stdout)


if __name__ == "__main__":
    unittest.main()
