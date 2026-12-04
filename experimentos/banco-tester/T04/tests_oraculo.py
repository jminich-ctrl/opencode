"""Oráculo del banco: prueba que cada variante de T04 es distinguible de la referencia."""
import http.client
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from runpy import run_path
from unittest.mock import patch

from src.web import crear_servidor

VALIDO = [("titulo", "Mesa"), ("descripcion", "Usada"), ("precio_centavos", "12345")]


class TestWebAvisos(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bd = os.path.join(tmp.name, "a.sqlite3")
        self.arrancar()

    def arrancar(self):
        self.srv = crear_servidor(0, self.bd)
        hilo = threading.Thread(target=self.srv.serve_forever)
        hilo.start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(hilo.join, 5)
        self.addCleanup(self.srv.shutdown)

    def pedir(self, metodo, ruta, campos=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        cuerpo = urllib.parse.urlencode(campos) if campos is not None else None
        c.request(metodo, ruta, cuerpo,
                  {"Content-Type": "application/x-www-form-urlencoded"} if cuerpo else {})
        r = c.getresponse(); b = r.read().decode("utf-8"); c.close()
        return r, b

    def rechaza(self, campos):
        antes = self.pedir("GET", "/")[1]
        r, b = self.pedir("POST", "/avisos", campos)
        self.assertEqual(400, r.status)
        self.assertIn("Revisá los datos del aviso", b)
        self.assertEqual(antes, self.pedir("GET", "/")[1])

    def test_publica_y_redirige(self):
        r, b = self.pedir("POST", "/avisos", VALIDO)
        self.assertEqual((303, "/", ""), (r.status, r.getheader("Location"), b))
        self.assertIn("Mesa", self.pedir("GET", "/")[1])

    def test_recorta(self):
        self.pedir("POST", "/avisos", [("titulo", "  Mesa  "), ("descripcion", " Usada "),
                                       ("precio_centavos", "1")])
        self.assertIn("<h2>Mesa</h2>", self.pedir("GET", "/")[1])
        self.rechaza([("titulo", "   "), ("descripcion", "x"), ("precio_centavos", "1")])

    def test_campo_repetido(self):
        self.rechaza(VALIDO + [("titulo", "Otra")])

    def test_topes_de_largo(self):
        self.rechaza([("titulo", "a" * 101), ("descripcion", "x"), ("precio_centavos", "1")])
        self.rechaza([("titulo", "a"), ("descripcion", "x" * 1001), ("precio_centavos", "1")])

    def test_precio(self):
        for p in ("١٢", "1000000000", "-1", ""):
            with self.subTest(p=p):
                self.rechaza([("titulo", "a"), ("descripcion", "x"), ("precio_centavos", p)])
        r, _ = self.pedir("POST", "/avisos", [("titulo", "a"), ("descripcion", "x"),
                                              ("precio_centavos", "0" * 5000)])
        self.assertEqual(303, r.status)

    def test_otra_ruta(self):
        self.assertEqual(404, self.pedir("POST", "/otra", VALIDO)[0].status)
        self.assertEqual(404, self.pedir("GET", "/otra")[0].status)
        self.assertNotIn("Mesa", self.pedir("GET", "/")[1])

    def test_reinicio(self):
        self.pedir("POST", "/avisos", VALIDO)
        self.srv.shutdown(); self.srv.server_close()
        self.arrancar()
        self.assertIn("Mesa", self.pedir("GET", "/")[1])

    def test_cli_base(self):
        with patch.object(sys, "argv", ["web.py", "--base", "otra.sqlite3"]), \
             patch("http.server.HTTPServer"), patch("src.datos.inicializar") as ini:
            run_path("src/web.py", run_name="__main__")
        ini.assert_called_once_with("otra.sqlite3")
