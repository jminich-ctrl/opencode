"""Tests de la capa de RUTAS de la búsqueda (T28d).

Sale de partir `test_search_backend.py`. El sujeto es la traducción a HTTP, así que se mockea
el SERVICIO y no la capa de datos.

El parche apunta a `backend.app.servicios.search.buscar_anuncios`, o sea al módulo del
servicio: eso **sólo funciona si la ruta llama al servicio como atributo del módulo**
(`search.buscar_anuncios(...)` con `from backend.app.servicios import search`). Con
`from backend.app.servicios.search import buscar_anuncios` la ruta se queda con su propia
referencia, el parche no aplica, y el rojo no se parece a su causa. Es la misma trampa que
documentan T04c, T05b y T26c, y acá está dicha del lado del test porque es el test el que la
impone.
"""
from unittest.mock import patch


class TestSearchRutas:
    """Tests del endpoint GET /search."""

    FILA = {
        'id': 1,
        'titulo': 'Laptop gaming',
        'descripcion': 'Laptop de alto rendimiento',
        'usuario_id': 123,
        'categoria_id': 'electronica',
    }

    def test_ruta_buscar_anuncios(self):
        """GET /search?q=... devuelve 200 y la lista que da el servicio."""
        with patch('backend.app.servicios.search.buscar_anuncios') as mock_servicio:
            mock_servicio.return_value = [self.FILA]

            from fastapi.testclient import TestClient
            from backend.app.main import app

            client = TestClient(app)
            response = client.get("/search?q=laptop")

            assert response.status_code == 200
            assert len(response.json()) == 1
            assert response.json()[0]['titulo'] == 'Laptop gaming'
