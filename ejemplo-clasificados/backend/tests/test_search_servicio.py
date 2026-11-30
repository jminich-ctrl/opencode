"""Tests de la capa de SERVICIO de la búsqueda (T28c).

Sale de partir `test_search_backend.py`. Acá sólo entra `servicios.search`, y la capa de datos
se mockea por el nombre con el que el servicio la alcanza.
"""
from unittest.mock import patch

from backend.app.servicios.search import buscar_anuncios


class TestSearchServicio:
    """Tests del servicio de búsqueda."""

    FILA = {
        'id': 1,
        'titulo': 'Laptop gaming',
        'descripcion': 'Laptop de alto rendimiento',
        'usuario_id': 123,
        'categoria_id': 'electronica',
    }

    def test_servicio_delega_en_la_capa_de_datos(self):
        """El servicio pasa los parámetros tal cual y devuelve lo que le da la capa de datos."""
        with patch('backend.app.servicios.search.datos_buscar_anuncios') as mock_datos:
            mock_datos.return_value = [self.FILA]

            resultado = buscar_anuncios("laptop", None)

            mock_datos.assert_called_once_with("laptop", None)
            assert len(resultado) == 1
            assert resultado[0]['titulo'] == 'Laptop gaming'
