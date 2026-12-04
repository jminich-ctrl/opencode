import os
import tempfile
import threading
import unittest
import sys
from runpy import run_path
from unittest.mock import patch
import http.client
import urllib.parse

from src.web import crear_servidor


class TestWebAvisos(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.db_path = os.path.join(temporal.name, "avisos.sqlite3")
        self._arrancar_servidor()

    def _arrancar_servidor(self):
        self.server = crear_servidor(0, self.db_path)
        self.addCleanup(self.server.server_close)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, args=(0.01,))
        self.thread.start()
        self.addCleanup(self.thread.join, 5)
        self.addCleanup(self.server.shutdown)

    def _get(self, path="/"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        conn.close()
        return resp, body

    def _post(self, path, data, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
        body = urllib.parse.urlencode(data)
        hdrs = headers or {"Content-Type": "application/x-www-form-urlencoded"}
        conn.request("POST", path, body, hdrs)
        resp = conn.getresponse()
        resp_body = resp.read().decode("utf-8")
        conn.close()
        return resp, resp_body

    def test_get_empty(self):
        resp, body = self._get()
        self.assertEqual(resp.status, 200)
        self.assertIn("text/html", resp.getheader("Content-Type"))
        self.assertIn("Todavía no hay avisos", body)

    def test_post_valid(self):
        data = {
            "titulo": "Hola",
            "descripcion": "Desc",
            "precio_centavos": "12345",
        }
        resp, _ = self._post("/avisos", data)
        self.assertEqual(resp.status, 303)
        self.assertEqual(resp.getheader("Location"), "/")
        # After redirect, GET should show the new aviso
        resp, body = self._get()
        self.assertEqual(resp.status, 200)
        self.assertIn("Hola", body)
        self.assertIn("Desc", body)
        self.assertIn("123.45", body)  # formatted price

    def test_post_missing_field(self):
        data = {
            "titulo": "Hola",
            "precio_centavos": "12345",
        }
        resp, body = self._post("/avisos", data)
        self.assertEqual(resp.status, 400)
        self.assertIn("Revisá los datos del aviso", body)
        self.assertIn("Todavía no hay avisos", body)

    def test_post_long_title(self):
        data = {
            "titulo": "a" * 101,
            "descripcion": "Desc",
            "precio_centavos": "12345",
        }
        resp, body = self._post("/avisos", data)
        self.assertEqual(resp.status, 400)
        self.assertIn("Revisá los datos del aviso", body)

    def test_post_non_digit_price(self):
        data = {
            "titulo": "Hola",
            "descripcion": "Desc",
            "precio_centavos": "abc",
        }
        resp, body = self._post("/avisos", data)
        self.assertEqual(resp.status, 400)
        self.assertIn("Revisá los datos del aviso", body)

    def test_other_route(self):
        resp, _ = self._get("/foo")
        self.assertEqual(resp.status, 404)

    def test_restart_same_db(self):
        # Post a valid aviso
        data = {
            "titulo": "Hola",
            "descripcion": "Desc",
            "precio_centavos": "12345",
        }
        resp, _ = self._post("/avisos", data)
        self.assertEqual(resp.status, 303)
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self._arrancar_servidor()
        resp, body = self._get()
        self.assertEqual(resp.status, 200)
        self.assertIn("Hola", body)
        self.assertIn("Desc", body)
        self.assertIn("123.45", body)

    def test_publicar_fuera_de_la_ruta_da_404(self):
        datos = [("titulo", "Mesa"), ("descripcion", "Usada"), ("precio_centavos", "5")]
        respuesta, _ = self._post("/desconocida", datos)
        self.assertEqual(404, respuesta.status)
        self.assertNotIn("Mesa", self._get()[1])

    def test_rechaza_precio_fuera_de_rango_o_con_digitos_no_ascii(self):
        for precio in ("1000000000", "١٢", "²", " 42 "):
            with self.subTest(precio=precio):
                datos = [("titulo", "Mesa"), ("descripcion", "Usada"), ("precio_centavos", precio)]
                respuesta, cuerpo = self._post("/avisos", datos)
                self.assertEqual(400, respuesta.status)
                self.assertEqual("text/html; charset=utf-8", respuesta.getheader("Content-Type"))
                self.assertIn("Revisá los datos del aviso", cuerpo)
        self.assertNotIn("Mesa", self._get()[1])

    def test_ejecutar_modulo_usa_puerto_y_base(self):
        for argumentos, puerto, base in [
            ([], 8000, "avisos.sqlite3"),
            (["--puerto", "8290", "--base", "otra.sqlite3"], 8290, "otra.sqlite3"),
        ]:
            with self.subTest(argumentos=argumentos):
                with patch.object(sys, "argv", ["web.py", *argumentos]):
                    with patch("http.server.HTTPServer") as servidor, patch("src.datos.inicializar") as inicializar:
                        run_path("src/web.py", run_name="__main__")
                inicializar.assert_called_once_with(base)
                self.assertEqual(("127.0.0.1", puerto), servidor.call_args.args[0])
                servidor.return_value.__enter__.return_value.serve_forever.assert_called_once_with()

    def test_rechaza_un_campo_repetido_aunque_un_valor_este_vacio(self):
        datos = [("titulo", "Mesa"), ("titulo", ""), ("descripcion", "Usada"),
                 ("precio_centavos", "5")]
        respuesta, cuerpo = self._post("/avisos", datos)
        self.assertEqual(400, respuesta.status)
        self.assertIn("Revisá los datos del aviso", cuerpo)

    def test_acepta_precio_cero_con_ceros_a_la_izquierda(self):
        datos = [("titulo", "Mesa"), ("descripcion", "Usada"),
                 ("precio_centavos", "0" * 5000)]
        respuesta, _ = self._post("/avisos", datos)
        self.assertEqual(303, respuesta.status)
        self.assertIn("Mesa", self._get()[1])


if __name__ == "__main__":
    unittest.main()
