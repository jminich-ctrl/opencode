import pytest
from unittest.mock import patch, MagicMock
from backend.app.datos.users_register import insert_user


class TestRegisterDatos:
    def test_insert_user(self):
        """Verifica que se haga el INSERT con los parámetros correctos y se devuelva el id."""
        # Configurar el mock de conexion
        with patch('backend.app.datos.users_register.conexion') as mock_conexion:
            # Crear un mock de conexión y cursor
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            
            # Configurar el comportamiento esperado
            mock_conexion.return_value.__enter__.return_value = mock_conn
            mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
            mock_cursor.lastrowid = 42
            
            # Ejecutar la función
            result = insert_user("test@example.com", "hash123", "salt456")
            
            # Verificaciones
            assert result == 42
            mock_cursor.execute.assert_called_once_with(
                "INSERT INTO usuarios (email, clave_hash, clave_salt) VALUES (%s, %s, %s)",
                ("test@example.com", "hash123", "salt456")
            )