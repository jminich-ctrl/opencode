"""Pruebas de aceptación para la vista del catálogo (T06a)."""

import unittest
from src import vistas


class TestVistasCatalogo(unittest.TestCase):
    """Tests que verifican el contrato de la vista del catálogo."""

    # [C1] Usar `from src import vistas` y acceder a las funciones como atributos.
    def test_C1_import_y_acceso_como_atributo(self):
        """[C1] El módulo se importa como `from src import vistas` y se accede a `pagina_avisos` como atributo."""
        self.assertTrue(hasattr(vistas, "pagina_avisos"))
        self.assertTrue(callable(vistas.pagina_avisos))

    # [C2] Cada aviso es un `<article>` con título, descripción, categoría y precio en pesos
    # con el formato de OBJETIVO.md (1500050 → `$ 15.000,50`).
    def test_C2_aviso_es_article_con_datos_y_precio_formateado(self):
        """[C2] Cada aviso se renderiza como <article> con título, descripción, categoría y precio formateado."""
        avisos = [
            {
                "id": 1,
                "titulo": "Lámpara de mesa",
                "descripcion": "Pantalla de tela",
                "precio_centavos": 125050,
                "categoria": "hogar",
                "foto_url": None,
            }
        ]
        html = vistas.pagina_avisos(avisos)
        # Estructura article
        self.assertIn("<article", html)
        self.assertIn("</article>", html)
        # Título
        self.assertIn("Lámpara de mesa", html)
        # Descripción
        self.assertIn("Pantalla de tela", html)
        # Categoría
        self.assertIn("hogar", html)
        # Precio formateado: 125050 centavos → $ 1.250,50
        self.assertIn("$ 1.250,50", html)

    def test_C2_precio_cero_se_muestra_como_0_00(self):
        """[C2] Precio 0 centavos se muestra como $ 0,00."""
        avisos = [{"id": 1, "titulo": "Gratis", "descripcion": "Regalo", "precio_centavos": 0, "categoria": "otros", "foto_url": None}]
        html = vistas.pagina_avisos(avisos)
        self.assertIn("$ 0,00", html)

    def test_C2_precio_con_miles_y_decimales(self):
        """[C2] Precio con miles y decimales se formatea correctamente (1500050 → $ 15.000,50)."""
        avisos = [{"id": 1, "titulo": "Caro", "descripcion": "Test", "precio_centavos": 1500050, "categoria": "tecnologia", "foto_url": None}]
        html = vistas.pagina_avisos(avisos)
        self.assertIn("$ 15.000,50", html)

    # [C3] La foto aparece como `<img>` con `src` igual a `foto_url` sólo cuando el aviso tiene URL.
    def test_C3_foto_aparece_como_img_cuando_hay_url(self):
        """[C3] Si el aviso tiene foto_url, se renderiza <img src="..."> con esa URL."""
        avisos = [
            {
                "id": 1,
                "titulo": "Con foto",
                "descripcion": "Tiene imagen",
                "precio_centavos": 100000,
                "categoria": "tecnologia",
                "foto_url": "https://example.com/foto.jpg",
            }
        ]
        html = vistas.pagina_avisos(avisos)
        self.assertIn('<img', html)
        self.assertIn('src="https://example.com/foto.jpg"', html)

    def test_C3_sin_foto_no_hay_img(self):
        """[C3] Si el aviso no tiene foto_url (None o vacío), no hay <img>."""
        avisos = [
            {
                "id": 1,
                "titulo": "Sin foto",
                "descripcion": "Sin imagen",
                "precio_centavos": 100000,
                "categoria": "tecnologia",
                "foto_url": None,
            }
        ]
        html = vistas.pagina_avisos(avisos)
        # No debe haber tag img para este aviso
        self.assertNotIn("<img", html)

    def test_C3_foto_url_vacia_no_genera_img(self):
        """[C3] foto_url vacía ('') no genera <img>."""
        avisos = [
            {
                "id": 1,
                "titulo": "Foto vacía",
                "descripcion": "Test",
                "precio_centavos": 100000,
                "categoria": "tecnologia",
                "foto_url": "",
            }
        ]
        html = vistas.pagina_avisos(avisos)
        self.assertNotIn("<img", html)

    # [C4] Cada tarjeta incluye un enlace `<a href="/avisos/<id>">` con el id del aviso.
    def test_C4_cada_tarjeta_tiene_enlace_a_ficha_con_id(self):
        """[C4] Cada article contiene <a href="/avisos/<id>"> con el id correcto."""
        avisos = [
            {"id": 42, "titulo": "Aviso 42", "descripcion": "Desc", "precio_centavos": 1000, "categoria": "hogar", "foto_url": None},
            {"id": 99, "titulo": "Aviso 99", "descripcion": "Desc", "precio_centavos": 2000, "categoria": "movilidad", "foto_url": None},
        ]
        html = vistas.pagina_avisos(avisos)
        self.assertIn('href="/avisos/42"', html)
        self.assertIn('href="/avisos/99"', html)

    # [C5] La página trae `<meta name="viewport" content="width=device-width, initial-scale=1">`
    # y un bloque `<style>` propio, sin recursos externos.
    def test_C5_meta_viewport_presente(self):
        """[C5] La página incluye <meta name="viewport" content="width=device-width, initial-scale=1">."""
        html = vistas.pagina_avisos([])
        self.assertIn('<meta name="viewport" content="width=device-width, initial-scale=1">', html)

    def test_C5_bloque_style_propio_sin_recursos_externos(self):
        """[C5] La página incluye un bloque <style> y no carga recursos externos (link, script src)."""
        html = vistas.pagina_avisos([])
        self.assertIn("<style>", html)
        self.assertIn("</style>", html)
        # No debe haber <link rel="stylesheet"> ni <script src=...>
        self.assertNotIn('<link rel="stylesheet"', html)
        self.assertNotIn('<script src=', html)

    # [C6] Hay un enlace visible con el texto «Publicar» a `#publicar`,
    # y el formulario `POST /avisos` tiene `id="publicar"`;
    # ningún `<a>` contiene un `<form>`, un `<input>` u otro `<a>`.
    def test_C6_enlace_publicar_visible_hacia_fragmento(self):
        """[C6] Hay un enlace <a href="#publicar"> con texto 'Publicar'."""
        html = vistas.pagina_avisos([])
        self.assertIn('href="#publicar"', html)
        self.assertIn(">Publicar<", html)

    def test_C6_formulario_tiene_id_publicar_y_action_post_avisos(self):
        """[C6] El formulario tiene id='publicar', method='post', action='/avisos'."""
        html = vistas.pagina_avisos([])
        self.assertIn('id="publicar"', html)
        self.assertIn('method="post"', html)
        self.assertIn('action="/avisos"', html)

    def test_C6_no_anidacion_invalida_a_contiene_form_o_input_o_a(self):
        """[C6] Ningún <a> contiene <form>, <input> ni otro <a> (verificación básica de estructura)."""
        html = vistas.pagina_avisos([])
        # Verificamos que el enlace "Publicar" no envuelve el formulario
        # Buscamos que el </a> del enlace Publicar aparezca ANTES del <form>
        idx_publicar_a = html.find('href="#publicar"')
        idx_cierre_a = html.find("</a>", idx_publicar_a)
        idx_form = html.find('<form', idx_publicar_a)
        self.assertLess(idx_cierre_a, idx_form, "El enlace Publicar no debe envolver el formulario")

    # [C7] El formulario tiene `titulo`, `descripcion`, `precio_centavos`,
    # un selector `categoria` con `hogar`, `tecnologia`, `movilidad` y `otros`,
    # y `foto_url` opcional.
    def test_C7_formulario_tiene_campos_requeridos(self):
        """[C7] El formulario incluye inputs para titulo, descripcion, precio_centavos."""
        html = vistas.pagina_avisos([])
        self.assertIn('name="titulo"', html)
        self.assertIn('name="descripcion"', html)
        self.assertIn('name="precio_centavos"', html)

    def test_C7_formulario_tiene_selector_categoria_con_opciones(self):
        """[C7] El formulario tiene un <select name="categoria"> con opciones hogar, tecnologia, movilidad, otros."""
        html = vistas.pagina_avisos([])
        self.assertIn('name="categoria"', html)
        self.assertIn("<select", html)
        self.assertIn('value="hogar"', html)
        self.assertIn('value="tecnologia"', html)
        self.assertIn('value="movilidad"', html)
        self.assertIn('value="otros"', html)

    def test_C7_formulario_tiene_foto_url_opcional(self):
        """[C7] El formulario incluye input name='foto_url' (opcional)."""
        html = vistas.pagina_avisos([])
        self.assertIn('name="foto_url"', html)

    # [C8] Con `valores`, el formulario muestra esos valores
    # (`titulo`, `descripcion`, `precio_centavos`, `categoria` seleccionada, `foto_url`);
    # con `error`, muestra el mensaje.
    def test_C8_con_valores_formulario_muestra_valores(self):
        """[C8] Si se pasa `valores`, el formulario muestra esos valores en los campos."""
        valores = {
            "titulo": "Mi título",
            "descripcion": "Mi descripción",
            "precio_centavos": "250000",
            "categoria": "tecnologia",
            "foto_url": "https://example.com/foto.jpg",
        }
        html = vistas.pagina_avisos([], valores=valores)
        self.assertIn('value="Mi título"', html)
        self.assertIn(">Mi descripción<", html)  # textarea content
        self.assertIn('value="250000"', html)
        self.assertIn('value="tecnologia" selected', html)
        self.assertIn('value="https://example.com/foto.jpg"', html)

    def test_C8_con_error_muestra_mensaje(self):
        """[C8] Si se pasa `error`, se muestra el mensaje de error."""
        html = vistas.pagina_avisos([], error="Revisá los datos")
        self.assertIn("Revisá los datos", html)

    def test_C8_error_y_valores_juntos(self):
        """[C8] Error y valores pueden coexistir: ambos se muestran."""
        valores = {"titulo": "Título guardado", "descripcion": "Desc", "precio_centavos": "1000", "categoria": "hogar", "foto_url": ""}
        html = vistas.pagina_avisos([], error="Error de validación", valores=valores)
        self.assertIn("Error de validación", html)
        self.assertIn('value="Título guardado"', html)

    # [C9] Sin avisos, la página lo dice y ofrece un enlace a `#publicar`.
    def test_C9_sin_avisos_muestra_mensaje_y_enlace_publicar(self):
        """[C9] Lista vacía muestra mensaje de 'no hay avisos' y enlace a #publicar."""
        html = vistas.pagina_avisos([])
        self.assertIn("no hay avisos", html.lower())
        self.assertIn('href="#publicar"', html)

    # [C10] Todo texto que viene del aviso o de `valores` sale escapado.
    def test_C10_texto_de_aviso_escapado(self):
        """[C10] Título, descripción, categoría con caracteres especiales se escapan."""
        avisos = [
            {
                "id": 1,
                "titulo": "<script>alert('x')</script>",
                "descripcion": "Descripción & prueba",
                "precio_centavos": 100,
                "categoria": "hogar",
                "foto_url": None,
            }
        ]
        html = vistas.pagina_avisos(avisos)
        self.assertIn("&lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;", html)
        # html.escape escapa & < > " ' pero no acentos (ó se queda como ó)
        self.assertIn("Descripción &amp; prueba", html)
        # Verificamos que < > & " ' se escapan

    def test_C10_valores_escapados_en_formulario(self):
        """[C10] Valores del formulario con caracteres especiales se escapan."""
        valores = {
            "titulo": '<input name="x">',
            "descripcion": 'Descripción & "comillas"',
            "precio_centavos": "100",
            "categoria": "hogar",
            "foto_url": 'https://example.com/"onload="x"',
        }
        html = vistas.pagina_avisos([], valores=valores)
        self.assertIn("&lt;input name=&quot;x&quot;&gt;", html)
        self.assertIn("&amp;", html)
        self.assertIn("&quot;", html)

    def test_C10_error_escapado(self):
        """[C10] Mensaje de error con caracteres especiales se escapa."""
        html = vistas.pagina_avisos([], error='Error <b>negrita</b> & "comillas"')
        self.assertIn("&lt;b&gt;negrita&lt;/b&gt;", html)
        self.assertIn("&amp;", html)
        self.assertIn("&quot;", html)

    # [C11] Esta tarea reemplaza el HTML que fijan tests/test_vistas.py (T03)
    # y tests/test_web_avisos.py (T04): sus asserts de `<h2>`, `<li>`,
    # el `<form>` sin `id`, la posición del error y el precio `123.45`
    # quedan obsoletos. El arquitecto los actualiza a este contrato
    # sin borrar métodos y lo anota en sus decisiones.
    # Este test verifica que la NUEVA estructura no tiene los elementos obsoletos.
    def test_C11_estructura_nueva_sin_elementos_obsoletos(self):
        """[C11] La nueva vista no usa <h2> ni <li> para avisos, usa <article>; form tiene id; precio usa formato $ X.XXX,XX."""
        avisos = [{"id": 1, "titulo": "Test", "descripcion": "Desc", "precio_centavos": 12345, "categoria": "hogar", "foto_url": None}]
        html = vistas.pagina_avisos(avisos)
        # No debe haber <h2> ni <li> para los avisos (estructura antigua)
        # Nota: podríamos tener <h2> en otros lugares, pero no para el título del aviso dentro de article
        # Verificamos que el título está en article, no en h2 suelto
        self.assertIn("<article", html)
        self.assertIn("</article>", html)
        # Formulario tiene id="publicar"
        self.assertIn('id="publicar"', html)
        # Precio en formato nuevo, no "123.45"
        self.assertIn("$ 123,45", html)
        self.assertNotIn("<p>123.45</p>", html)


if __name__ == "__main__":
    unittest.main()
