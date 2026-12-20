import unittest
from src import vistas

class TestVistasCatalogo(unittest.TestCase):
    AVISO = {"id": 1, "titulo": "Silla", "descripcion": "de madera", "categoria": "hogar",
             "precio_centavos": 150000, "foto_url": ""}

    def test_enlace_publicar_con_avisos(self):
        """Control positivo: el enlace «Publicar» a #publicar se ve también con un aviso."""
        html = vistas.pagina_avisos([self.AVISO])
        self.assertIn('<a href="#publicar">Publicar</a>', html)

    def test_enlace_publicar_sin_avisos(self):
        """Control: sin avisos el enlace también está (pasa en las dos)."""
        self.assertIn('href="#publicar"', vistas.pagina_avisos([]))
