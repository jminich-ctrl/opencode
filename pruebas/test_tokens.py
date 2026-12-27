"""E3 del pre-registro de diseño visual: los tokens, su juez y lo que se genera de ellos.

`scripts/tokens.py` es un juez (verificar) y un generador. Cada chequeo tiene su par: la
plantilla cumple y la misma plantilla con un defecto sembrado no. `sembrar_diseno` (_comun.sh)
está prendido por omisión desde el 2026-12-26 (decisión de Jose, enmienda del pre-registro);
METODO_DISENO=0 lo apaga, que es como corre el brazo A.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"
PLANTILLA = RAIZ / "plantillas" / "diseno" / "tokens.json"
BASE_CSS = RAIZ / "plantillas" / "diseno" / "base.css"
sys.path.insert(0, str(SCRIPTS))
import tokens as T  # noqa: E402


def correr(args, cwd=None, **env):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **env})


class TestTokens(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="tokens-"))
        self.addCleanup(shutil.rmtree, self.d, True)

    def con(self, cambio):
        """Una copia de la plantilla con `cambio(datos)` aplicado."""
        datos = json.loads(PLANTILLA.read_text())
        cambio(datos)
        ruta = self.d / "tokens.json"
        ruta.write_text(json.dumps(datos))
        return ruta

    def tokens(self, sub, ruta):
        return correr([sys.executable, str(SCRIPTS / "tokens.py"), sub, str(ruta)])

    def test_la_plantilla_cumple_y_dice_que_miro(self):
        r = self.tokens("verificar", PLANTILLA)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("9 roles en 2 temas, 12 pares de contraste", r.stdout)

    def test_el_par_un_texto_sin_contraste_es_rojo_y_se_nombra(self):
        def gris(d):
            d["color"]["claro"]["texto"]["$value"] = "#bbbbbb"
        r = self.tokens("verificar", self.con(gris))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("tema claro: texto sobre fondo tiene contraste", r.stdout)

    def test_el_umbral_se_mide_al_borde(self):
        """#777777 sobre blanco es 4,48: por debajo de 4,5 por poco. #767676 es 4,54."""
        def con_texto(color):
            def cambio(d):
                d["color"]["claro"]["texto-secundario"]["$value"] = color
            return cambio
        abajo = self.tokens("verificar", self.con(con_texto("#777777")))
        self.assertEqual(abajo.returncode, 1, abajo.stdout)
        self.assertIn("texto-secundario sobre fondo tiene contraste 4.47", abajo.stdout)
        arriba = self.tokens("verificar", self.con(con_texto("#767676")))
        self.assertNotIn("texto-secundario sobre fondo", arriba.stdout)

    def test_cada_tema_se_mide_por_separado(self):
        def oscuro_malo(d):
            d["color"]["oscuro"]["acento"]["$value"] = "#20304a"
        r = self.tokens("verificar", self.con(oscuro_malo))
        self.assertEqual(r.returncode, 1)
        self.assertIn("tema oscuro: acento sobre fondo", r.stdout)
        self.assertNotIn("tema claro", r.stdout)

    def test_un_rol_que_falta_se_nombra(self):
        r = self.tokens("verificar", self.con(lambda d: d["color"]["oscuro"].pop("foco")))
        self.assertEqual(r.returncode, 1)
        self.assertIn("tema oscuro: faltan los roles foco", r.stdout)

    def test_el_proyecto_no_puede_bajar_un_minimo(self):
        """Si el umbral lo pusiera el autor de la paleta, `[texto, fondo, 1.0]` pasaría."""
        def bajar(d):
            d["color"]["claro"]["texto"]["$value"] = "#bbbbbb"
            d["$extensions"] = {"metodo.pares": [["texto", "fondo", 1.0]]}
        r = self.tokens("verificar", self.con(bajar))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("texto sobre fondo", r.stdout)

    def test_el_par_un_par_que_agrega_el_proyecto_se_mide(self):
        def agregar(d):
            d["$extensions"] = {"metodo.pares": [["deshabilitado", "fondo", 4.5]]}
        r = self.tokens("verificar", self.con(agregar))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("deshabilitado sobre fondo", r.stdout)

    def test_un_numero_escrito_como_texto_se_acepta_y_uno_que_no_es_numero_no(self):
        def texto(d):
            d["tipo"]["base"]["$value"] = "16px"
            d["tipo"]["razon"]["$value"] = "1.25"
        r = self.tokens("css", self.con(texto))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("--tipo-0: 1rem;", r.stdout)
        def roto(d):
            d["tipo"]["razon"]["$value"] = "mucho"
        r = self.tokens("verificar", self.con(roto))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no es un número", r.stdout)

    def test_el_paso_mas_chico_de_la_escala_tiene_que_leerse(self):
        def chica(d):
            d["tipo"]["base"]["$value"]["value"] = 14
            d["tipo"]["razon"]["$value"] = 1.6
        r = self.tokens("verificar", self.con(chica))
        self.assertEqual(r.returncode, 1)
        self.assertIn("paso más chico de la escala", r.stdout)

    def test_la_familia_termina_en_una_generica(self):
        r = self.tokens("verificar", self.con(lambda d: d["tipo"]["familia"].update({"$value": ["Inter"]})))
        self.assertEqual(r.returncode, 1)
        self.assertIn("no termina en una genérica", r.stdout)

    def test_cada_tema_declara_su_color_scheme(self):
        r = self.tokens("css", PLANTILLA)
        bloques = re.split(r"@media|:root\[data-tema=\"oscuro\"\]", r.stdout)
        self.assertIn("color-scheme: light;", bloques[0])
        self.assertNotIn("dark", bloques[0].split("color-scheme", 1)[1].split(";")[0])
        for b in bloques[1:]:
            self.assertIn("color-scheme: dark;", b)

    def test_escalas_fuera_de_regla(self):
        def mal(d):
            d["tipo"]["razon"]["$value"] = 2
            d["tipo"]["base"]["$value"]["value"] = 12
            d["espacio"]["unidad"]["$value"]["value"] = 4.5
        r = self.tokens("verificar", self.con(mal))
        self.assertEqual(r.returncode, 1)
        for frase in ("razón de la escala", "tipo base es 12", "unidad de espacio es 4.5"):
            self.assertIn(frase, r.stdout)

    def test_sin_archivo_es_no_verificado_y_no_pase(self):
        r = self.tokens("verificar", self.d / "no-existe.json")
        self.assertEqual(r.returncode, 2)
        self.assertIn("⊘", r.stdout)

    def test_no_emite_desde_tokens_que_no_cumplen(self):
        def gris(d):
            d["color"]["claro"]["texto"]["$value"] = "#bbbbbb"
        r = self.tokens("css", self.con(gris))
        self.assertEqual(r.returncode, 1)
        self.assertEqual("", r.stdout, "un CSS a medias sería un valor sin fuente válida")

    def test_el_contraste_es_el_de_wcag(self):
        self.assertAlmostEqual(T.contraste("#000000", "#ffffff"), 21.0, places=2)
        self.assertAlmostEqual(T.contraste("#777777", "#777777"), 1.0, places=6)
        self.assertAlmostEqual(T.contraste("#767676", "#ffffff"), 4.54, places=2)

    def test_el_css_trae_cada_rol_en_los_dos_temas_y_ningun_color_suelto(self):
        r = self.tokens("css", PLANTILLA)
        self.assertEqual(r.returncode, 0, r.stderr)
        datos = json.loads(PLANTILLA.read_text())
        bloques = re.split(r"@media|:root\[data-tema=\"oscuro\"\]", r.stdout)
        self.assertEqual(3, len(bloques), "claro, oscuro por preferencia y oscuro forzado")
        for tema, bloque in (("claro", bloques[0]), ("oscuro", bloques[1]), ("oscuro", bloques[2])):
            for rol, tok in datos["color"][tema].items():
                self.assertIn(f"--color-{rol}: {tok['$value']};", bloque)
        validos = {t["$value"] for tema in datos["color"].values() for t in tema.values()}
        self.assertEqual(set(), set(re.findall(r"#[0-9a-fA-F]{6}", r.stdout)) - validos)

    def test_la_familia_cita_solo_los_nombres_con_espacios(self):
        r = self.tokens("css", PLANTILLA)
        self.assertIn('"Segoe UI"', r.stdout)
        self.assertNotIn('"-apple-system"', r.stdout)
        self.assertNotIn('"system-ui"', r.stdout)

    def test_lo_que_emite_para_python_y_terminal_se_puede_importar(self):
        for sub, nombre in (("python", "TOKENS"), ("terminal", "COLORES")):
            r = self.tokens(sub, PLANTILLA)
            self.assertEqual(r.returncode, 0, r.stderr)
            ns = {}
            exec(compile(r.stdout, sub, "exec"), ns)
            self.assertIn(nombre, ns)
        self.assertEqual(json.loads(PLANTILLA.read_text())["color"]["oscuro"]["texto"]["$value"],
                         ns_python_color(self))
        colores = {}
        exec(self.tokens("terminal", PLANTILLA).stdout, colores)
        self.assertTrue(all(0 <= v["basico"] <= 7 for v in colores["COLORES"].values()))
        self.assertEqual(colores["COLORES"]["fondo"]["basico"], 0, "un fondo casi negro es el negro")

    def test_el_js_es_json_valido_detras_del_export(self):
        r = self.tokens("js", PLANTILLA)
        cuerpo = r.stdout.split("export const tokens = ", 1)[1].rstrip().rstrip(";")
        self.assertIn("claro", json.loads(cuerpo)["color"])


def ns_python_color(caso):
    ns = {}
    exec(caso.tokens("python", PLANTILLA).stdout, ns)
    return ns["TOKENS"]["color"]["oscuro"]["texto"]


class TestLaHojaBase(unittest.TestCase):
    """La hoja base no trae valores propios: cada color o tamaño sale de una variable que
    tokens.css define. Si no, cambiar tokens.json no cambiaría el aspecto."""

    def test_no_tiene_colores_ni_clases(self):
        texto = re.sub(r"/\*.*?\*/", "", BASE_CSS.read_text(), flags=re.S)
        self.assertEqual([], re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", texto))
        selectores = re.findall(r"(?:^|})\s*([^{}]+)\{", texto)
        self.assertEqual([], [s for s in selectores if re.search(r"(?<![\d\w])\.[a-zA-Z]", s)],
                         "sin clases: la hoja se aplica a cualquier HTML")

    def test_cada_variable_que_usa_la_define_tokens_css(self):
        usadas = set(re.findall(r"var\((--[a-z0-9-]+)\)", BASE_CSS.read_text()))
        css = correr([sys.executable, str(SCRIPTS / "tokens.py"), "css", str(PLANTILLA)]).stdout
        definidas = set(re.findall(r"(--[a-z0-9-]+):", css))
        self.assertTrue(usadas)
        self.assertEqual(set(), usadas - definidas)


class TestSembrarDiseno(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="sembrar-")).resolve()
        self.addCleanup(shutil.rmtree, self.d, True)
        correr(["git", "init", "-q"], self.d)

    def encargo(self, interfaz):
        (self.d / "OBJETIVO.md").write_text(f"# Algo\n\n**Interfaz:** {interfaz}\n")
        correr(["git", "add", "-A"], self.d)
        correr(["git", "-c", "user.email=a@b", "-c", "user.name=c", "commit", "-qm", "e"], self.d)

    def sembrar(self, **env):
        return correr(["bash", "-c", f'. "{SCRIPTS}/_comun.sh" >/dev/null 2>&1; '
                       f'sembrar_diseno "$PWD" "{RAIZ}"'], self.d, **env)

    def test_prendido_por_omision(self):
        self.encargo("web")
        r = correr(["env", "-u", "METODO_DISENO", "bash", "-c",
                    f'. "{SCRIPTS}/_comun.sh" >/dev/null 2>&1; sembrar_diseno "$PWD" "{RAIZ}"'],
                   self.d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.d / "diseno" / "tokens.css").is_file(),
                        "una interfaz web sin diseño es un sitio de los 90")

    def test_el_par_con_cero_se_apaga(self):
        self.encargo("web")
        r = self.sembrar(METODO_DISENO="0")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse((self.d / "diseno").exists(), "el brazo A corre sin diseño")

    def test_lo_que_se_le_pide_copiado_tal_cual_no_es_una_plantilla_sin_completar(self):
        """Medido el 2026-12-27: el pedido traía `<title>` suelto, el arquitecto lo copió al
        contrato y el validador se lo dio en rojo hasta el punto muerto. Lo que el método pide
        tiene que pasar por el juez del método."""
        import re
        fuente = (SCRIPTS / "validar-plan.py").read_text()
        cuerpo = re.search(r"^def placeholders\(.*?\n(?=\S)", fuente, re.M | re.S).group(0)
        ambito = {"re": re}
        exec(cuerpo, ambito)
        self.assertEqual({"<title>"}, ambito["placeholders"]("lleva <title>"), "el juez ve algo")
        for interfaz in ("web", "terminal", "canvas"):
            with self.subTest(interfaz=interfaz):
                self.encargo(interfaz)
                r = self.sembrar(METODO_DISENO="1")
                self.assertTrue(r.stdout, r.stderr)
                self.assertEqual(set(), ambito["placeholders"](r.stdout))

    def test_a_la_web_se_le_pide_una_pagina_de_hoy(self):
        self.encargo("web")
        r = self.sembrar(METODO_DISENO="1")
        for pide in ('name="viewport"', 'rel="stylesheet"', "ruta ABSOLUTA",
                     "GET /diseno/tokens.css", "base.css no se toca", "Primero el celular",
                     'charset="utf-8"', "la lista vacía",
                     "El contrato de la tarea que sirve la página nombra esas rutas"):
            self.assertIn(pide, r.stdout)

    def test_no_y_false_tambien_apagan(self):
        self.encargo("web")
        for apagado in ("no", "false"):
            self.assertEqual("", self.sembrar(METODO_DISENO=apagado).stdout)
        self.assertFalse((self.d / "diseno").exists())

    def test_el_par_a_la_terminal_no_se_le_pide_html(self):
        self.encargo("terminal")
        r = self.sembrar(METODO_DISENO="1")
        self.assertNotIn("viewport", r.stdout)

    def test_web_deja_la_fuente_y_lo_generado_commiteados(self):
        self.encargo("web")
        r = self.sembrar(METODO_DISENO="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        for f in ("tokens.json", "tokens.css", "base.css"):
            self.assertTrue((self.d / "diseno" / f).is_file(), f)
        self.assertIn("diseno/tokens.css diseno/base.css lo que el método armó", r.stdout)
        self.assertEqual("", correr(["git", "status", "--porcelain"], self.d).stdout)

    def test_el_css_se_rehace_desde_la_fuente_del_proyecto(self):
        self.encargo("web")
        self.sembrar(METODO_DISENO="1")
        fuente = self.d / "diseno" / "tokens.json"
        datos = json.loads(fuente.read_text())
        datos["color"]["claro"]["acento"]["$value"] = "#0b5c3b"
        fuente.write_text(json.dumps(datos))
        self.sembrar(METODO_DISENO="1")
        self.assertIn("--color-acento: #0b5c3b;", (self.d / "diseno" / "tokens.css").read_text())

    def test_terminal_deja_colores_y_ninguna_no_deja_nada(self):
        self.encargo("terminal")
        self.sembrar(METODO_DISENO="1")
        self.assertTrue((self.d / "diseno" / "colores.py").is_file())
        self.assertFalse((self.d / "diseno" / "tokens.css").exists())
        otro = pathlib.Path(tempfile.mkdtemp(prefix="sembrar-")).resolve()
        self.addCleanup(shutil.rmtree, otro, True)
        self.d = otro
        correr(["git", "init", "-q"], self.d)
        self.encargo("ninguna")
        self.sembrar(METODO_DISENO="1")
        self.assertFalse((self.d / "diseno").exists())

    def test_tokens_del_proyecto_que_no_cumplen_frenan(self):
        self.encargo("web")
        (self.d / "diseno").mkdir()
        datos = json.loads(PLANTILLA.read_text())
        datos["color"]["claro"]["texto"]["$value"] = "#dddddd"
        (self.d / "diseno" / "tokens.json").write_text(json.dumps(datos))
        r = self.sembrar(METODO_DISENO="1")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("no cumple la regla de los tokens", r.stderr, "dice por qué, antes de generar")
        self.assertFalse((self.d / "diseno" / "tokens.css").exists())


class TestElPlanificadorSiembraElDisenoSoloEnElBrazoB(unittest.TestCase):
    """De punta a punta con el andamio de test_objeciones_g0: el pedido del planificador nombra
    `diseno/` sólo con METODO_DISENO=1, y el proyecto queda con lo sembrado commiteado."""

    def setUp(self):
        sys.path.insert(0, str(RAIZ / "pruebas"))
        import test_objeciones_g0 as og
        self.og = og
        self.caso = og.TestPlanificarRespondeLasObjeciones("test_con_las_objeciones_respondidas_g0_da_verde")
        self.caso.setUp()
        self.addCleanup(self.caso.doCleanups)
        objetivo = self.caso.proy / "OBJETIVO.md"
        objetivo.write_text(objetivo.read_text() + "\n**Interfaz:** web\n")
        correr(["git", "add", "OBJETIVO.md"], self.caso.proy)
        correr(["git", "-c", "user.email=a@b", "-c", "user.name=c", "commit", "-qm", "interfaz"], self.caso.proy)

    def pedidos(self):
        f = self.caso.marcas / "arquitecto"
        return f.read_text() if f.exists() else ""

    def test_con_el_brazo_b_el_pedido_nombra_el_diseno(self):
        r = self.caso.planificar(METODO_DISENO="1")
        self.assertIn("El diseño del proyecto ya existe en diseno/", self.pedidos(), r.stdout[-2000:] + r.stderr[-2000:])
        self.assertTrue((self.caso.proy / "diseno" / "tokens.css").is_file())
        log = correr(["git", "log", "--format=%s"], self.caso.proy).stdout
        self.assertIn("Diseño del método (metodo)", log)

    def test_el_par_sin_el_brazo_b_no_hay_diseno(self):
        r = self.caso.planificar(METODO_DISENO="0")
        self.assertTrue(self.pedidos(), r.stdout[-2000:] + r.stderr[-2000:])
        self.assertNotIn("diseno/", self.pedidos())
        self.assertFalse((self.caso.proy / "diseno").exists())


class TestElGuiaNoDejaUnaInterfazSinAspecto(unittest.TestCase):
    def test_sin_preferencia_escribe_el_diseno_por_omision(self):
        guia = " ".join((RAIZ / "plantillas" / "agente-metodo.md").read_text().split())
        self.assertIn("Nunca dejes una interfaz sin esta sección", guia)
        self.assertNotIn("borrá esta sección", guia)


if __name__ == "__main__":
    unittest.main()
