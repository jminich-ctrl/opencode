# Variante del banco: la referencia con UN defecto (reinicio_borra).
"""Sirve la página de Clasificados por HTTP: lista avisos y publica desde el formulario."""

from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from src import datos, vistas

MENSAJE = "Revisá los datos del aviso"
CAMPOS = ("titulo", "descripcion", "precio_centavos")


def _validar(cuerpo: str):
    """Devuelve (titulo, descripcion, precio) si el formulario es válido, o None."""
    valores = parse_qs(cuerpo, keep_blank_values=True)
    if any(len(valores.get(campo, [])) != 1 for campo in CAMPOS):
        return None
    titulo = valores["titulo"][0].strip()
    descripcion = valores["descripcion"][0].strip()
    precio = valores["precio_centavos"][0]
    if not 1 <= len(titulo) <= 100:
        return None
    if not 1 <= len(descripcion) <= 1000:
        return None
    if not precio or not precio.isascii() or not precio.isdigit():
        return None
    # Sin los ceros de la izquierda: «0000…0» vale 0 y no hay que convertir 5000 dígitos.
    precio = precio.lstrip("0") or "0"
    if len(precio) > 9:
        return None
    return titulo, descripcion, int(precio)


def crear_servidor(puerto: int = 0, ruta_bd: str = "avisos.sqlite3") -> HTTPServer:
    """Inicializa la base y devuelve un servidor de loopback en el puerto indicado."""
    import os
    if os.path.exists(ruta_bd):
        os.remove(ruta_bd)
    datos.inicializar(ruta_bd)

    class Manejador(BaseHTTPRequestHandler):
        def _pagina(self, estado: int, error: str = "") -> None:
            pagina = vistas.pagina_avisos(datos.listar_avisos(ruta_bd), error)
            self.send_response(estado)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(pagina.encode("utf-8"))

        def do_GET(self):
            """Entrega el listado o responde 404 para otra ruta."""
            if self.path != "/":
                self.send_error(404)
                return
            self._pagina(200)

        def do_POST(self):
            """Publica un aviso válido o devuelve 400 con el mensaje de error."""
            if self.path != "/avisos":
                self.send_error(404)
                return
            largo = int(self.headers.get("Content-Length", 0))
            aviso = _validar(self.rfile.read(largo).decode("utf-8", errors="replace"))
            if aviso is None:
                self._pagina(400, MENSAJE)
                return
            datos.crear_aviso(ruta_bd, *aviso)
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Content-Length", "0")
            self.end_headers()

    return HTTPServer(("127.0.0.1", puerto), Manejador)


def main():
    """Arranca el servidor con el puerto y la base indicados por la línea de comandos."""
    opciones = ArgumentParser(description="Sitio local de clasificados")
    opciones.add_argument("--puerto", type=int, default=8000)
    opciones.add_argument("--base", default="avisos.sqlite3")
    argumentos = opciones.parse_args()
    with crear_servidor(argumentos.puerto, argumentos.base) as servidor:
        servidor.serve_forever()


if __name__ == "__main__":
    main()
