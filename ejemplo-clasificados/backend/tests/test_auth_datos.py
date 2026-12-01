import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import patch, MagicMock
from backend.app.datos.users import read_user_by_email


class TestAuthDatos:
    
    def test_read_user_by_email_exists(self):
        """Verifica que la función read_user_by_email exista"""
        assert callable(read_user_by_email)
    
    def test_read_user_by_email_returns_dict_when_user_exists(self):
        """Verifica que se devuelva un diccionario cuando el usuario existe"""
        # Configurar el mock
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {
            'id': 1,
            'email': 'test@example.com',
            'clave_hash': 'hash_value',
            'clave_salt': 'salt_value'
        }
        
        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_conn.__enter__.return_value = mock_conn
        
        with patch('backend.app.datos.users.conexion') as mock_conexion:
            mock_conexion.return_value = mock_conn
            
            result = read_user_by_email('test@example.com')
            
            # Verificar que se hizo la consulta correctamente
            mock_cursor.execute.assert_called_once_with(
                "SELECT id, email, clave_hash, clave_salt FROM usuarios WHERE email = %s",
                ('test@example.com',)
            )
            
            # Verificar que se devolvió un diccionario con las claves esperadas
            assert isinstance(result, dict)
            assert 'id' in result
            assert 'email' in result
            assert 'clave_hash' in result
            assert 'clave_salt' in result
    
    def test_read_user_by_email_returns_none_when_user_does_not_exist(self):
        """Verifica que se devuelva None cuando el usuario no existe"""
        # Configurar el mock
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None
        
        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_conn.__enter__.return_value = mock_conn
        
        with patch('backend.app.datos.users.conexion') as mock_conexion:
            mock_conexion.return_value = mock_conn
            
            result = read_user_by_email('nonexistent@example.com')
            
            # Verificar que se hizo la consulta correctamente
            mock_cursor.execute.assert_called_once_with(
                "SELECT id, email, clave_hash, clave_salt FROM usuarios WHERE email = %s",
                ('nonexistent@example.com',)
            )
            
            # Verificar que se devolvió None
            assert result is None