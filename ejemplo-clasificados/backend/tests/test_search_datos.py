"""Tests de la capa de DATOS de la búsqueda (T28a).

Sale de partir `test_search_backend.py`, que importaba los tres módulos al tope: con la
costura dentro del alcance de una sola tarea, un test de datos no podía ni importarse sin que
existieran también el servicio y la ruta, y los mutantes del gate sobrevivían por «la línea NO
se ejecuta». Las aserciones son las mismas; lo que cambia es que acá sólo entra `search_ads`.
"""
from unittest.mock import patch, MagicMock

from backend.app.datos.search_ads import buscar_anuncios


class TestSearchDatos:
    """Tests de la consulta a MySQL de la búsqueda de anuncios."""

    FILA = {
        'id': 1,
        'titulo': 'Laptop gaming',
        'descripcion': 'Laptop de alto rendimiento',
        'usuario_id': 123,
        'categoria_id': 'electronica',
    }

    def _con_resultados(self, mock_conexion):
        mock_cursor = MagicMock()
        mock_conn = MagicMock()
        mock_conexion.return_value.__enter__.return_value = mock_conn
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_cursor.fetchall.return_value = [self.FILA]
        return mock_cursor

    def test_buscar_anuncios_sin_categoria(self):
        """Búsqueda sin filtro por categoría."""
        with patch('backend.app.datos.search_ads.conexion') as mock_conexion:
            mock_cursor = self._con_resultados(mock_conexion)

            resultado = buscar_anuncios("laptop", None)

            assert mock_cursor.execute.called
            assert len(resultado) == 1
            assert resultado[0]['titulo'] == 'Laptop gaming'
            assert resultado[0]['descripcion'] == 'Laptop de alto rendimiento'
            assert resultado[0]['id'] == 1

    def test_buscar_anuncios_con_categoria(self):
        """Búsqueda con filtro por categoría."""
        with patch('backend.app.datos.search_ads.conexion') as mock_conexion:
            mock_cursor = self._con_resultados(mock_conexion)

            resultado = buscar_anuncios("laptop", "electronica")

            assert mock_cursor.execute.called
            assert len(resultado) == 1
            assert resultado[0]['titulo'] == 'Laptop gaming'
            assert resultado[0]['descripcion'] == 'Laptop de alto rendimiento'
            assert resultado[0]['id'] == 1
