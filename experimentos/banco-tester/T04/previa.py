"""Sirve la página de referencia de Clasificados por HTTP."""

from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, HTTPServer


class PaginaInicial(BaseHTTPRequestHandler):
    def do_GET(self):
        """Entrega la página inicial o responde 404 para otra ruta."""
        if self.path != "/":
            self.send_error(404)
            return
        pagina = (
            '<!doctype html><html lang="es"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Clasificados</title></head><body><h1>Clasificados</h1></body></html>'
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(pagina.encode("utf-8"))


def crear_servidor(puerto: int = 0) -> HTTPServer:
    """Devuelve un servidor creado en el puerto indicado de loopback."""
    return HTTPServer(("127.0.0.1", puerto), PaginaInicial)


def main():
    """Arranca el servidor en el puerto indicado por la línea de comandos."""
    opciones = ArgumentParser(description="Sitio local de clasificados")
    opciones.add_argument("--puerto", type=int, default=8000)
    with crear_servidor(opciones.parse_args().puerto) as servidor:
        servidor.serve_forever()


if __name__ == "__main__":
    main()
