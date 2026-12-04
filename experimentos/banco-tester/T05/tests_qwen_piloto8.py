import unittest
import tempfile
import os
from src.datos import inicializar, crear_aviso, listar_avisos


class TestDatosCatalogo(unittest.TestCase):
    def setUp(self):
        # Crear una base de datos temporal para cada test
        self.db_file = tempfile.NamedTemporaryFile(delete=False)
        self.db_file.close()
        
    def tearDown(self):
        # Eliminar el archivo de base de datos temporal
        os.unlink(self.db_file.name)
    
    def test_inicializar_crea_tabla(self):
        """Verifica que inicializar cree la tabla correctamente."""
        inicializar(self.db_file.name)
        
        # Verificar que la tabla fue creada
        avisos = listar_avisos(self.db_file.name)
        self.assertEqual(avisos, [])
        
    def test_crear_aviso_con_categoria_y_foto(self):
        """Verifica que se pueda crear un aviso con categoría y foto."""
        inicializar(self.db_file.name)
        
        # Crear un aviso con categoría y foto
        id_aviso = crear_aviso(
            self.db_file.name,
            "Titulo de prueba",
            "Descripcion de prueba",
            1000,
            "hogar",
            "https://ejemplo.com/foto.jpg"
        )
        
        # Verificar que se devolvió un ID válido
        self.assertIsInstance(id_aviso, int)
        self.assertGreater(id_aviso, 0)
        
        # Verificar que el aviso fue creado correctamente
        avisos = listar_avisos(self.db_file.name)
        self.assertEqual(len(avisos), 1)
        
        aviso = avisos[0]
        self.assertEqual(aviso["id"], id_aviso)
        self.assertEqual(aviso["titulo"], "Titulo de prueba")
        self.assertEqual(aviso["descripcion"], "Descripcion de prueba")
        self.assertEqual(aviso["precio_centavos"], 1000)
        self.assertEqual(aviso["categoria"], "hogar")
        self.assertEqual(aviso["foto_url"], "https://ejemplo.com/foto.jpg")
        
    def test_crear_aviso_sin_categoria(self):
        """Verifica que se pueda crear un aviso sin especificar categoría (debe ser 'otros')."""
        inicializar(self.db_file.name)
        
        # Crear un aviso sin categoría
        id_aviso = crear_aviso(
            self.db_file.name,
            "Titulo de prueba",
            "Descripcion de prueba",
            1000
        )
        
        # Verificar que se devolvió un ID válido
        self.assertIsInstance(id_aviso, int)
        self.assertGreater(id_aviso, 0)
        
        # Verificar que el aviso fue creado correctamente
        avisos = listar_avisos(self.db_file.name)
        self.assertEqual(len(avisos), 1)
        
        aviso = avisos[0]
        self.assertEqual(aviso["id"], id_aviso)
        self.assertEqual(aviso["titulo"], "Titulo de prueba")
        self.assertEqual(aviso["descripcion"], "Descripcion de prueba")
        self.assertEqual(aviso["precio_centavos"], 1000)
        self.assertEqual(aviso["categoria"], "otros")
        self.assertIsNone(aviso["foto_url"])
        
    def test_crear_aviso_con_categorias_validas(self):
        """Verifica que se puedan crear avisos con categorías válidas."""
        inicializar(self.db_file.name)
        
        # Probar con todas las categorías válidas
        categorias_validas = ["hogar", "tecnologia", "movilidad", "otros"]
        
        for i, categoria in enumerate(categorias_validas):
            id_aviso = crear_aviso(
                self.db_file.name,
                f"Titulo {categoria}",
                f"Descripcion {categoria}",
                1000 + i,
                categoria
            )
            
            # Verificar que se creó correctamente
            avisos = listar_avisos(self.db_file.name)
            self.assertEqual(len(avisos), i + 1)
            
            # Verificar que la categoría del último aviso es la correcta
            # (como se ordenan por ID descendente, el último es el primero en la lista)
            ultimo_aviso = avisos[0]  # Primer elemento es el de mayor ID
            self.assertEqual(ultimo_aviso["categoria"], categoria)
            
    def test_crear_aviso_con_categorias_invalidas(self):
        """Verifica que se lance una excepción al crear un aviso con categoría inválida."""
        inicializar(self.db_file.name)
        
        # Probar con una categoría inválida
        with self.assertRaises(ValueError):  # La excepción específica debe ser ValueError
            crear_aviso(
                self.db_file.name,
                "Titulo de prueba",
                "Descripcion de prueba",
                1000,
                "categoria_invalida"
            )
            
    def test_listar_avisos_ordena_por_id_descendente(self):
        """Verifica que listar_avisos ordene por ID descendente."""
        inicializar(self.db_file.name)
        
        # Crear varios avisos
        ids = []
        for i in range(5):
            id_aviso = crear_aviso(
                self.db_file.name,
                f"Titulo {i}",
                f"Descripcion {i}",
                1000 + i
            )
            ids.append(id_aviso)
            
        # Verificar que se listan en orden descendente de ID
        avisos = listar_avisos(self.db_file.name)
        self.assertEqual(len(avisos), 5)
        
        # Los IDs deben estar en orden descendente
        sorted_ids = sorted(ids, reverse=True)
        for i, aviso in enumerate(avisos):
            self.assertEqual(aviso["id"], sorted_ids[i])
            
    def test_compatibilidad_con_llamadas_anteriores(self):
        """Verifica que las llamadas anteriores a crear_aviso sigan funcionando."""
        inicializar(self.db_file.name)
        
        # Llamada antigua sin categoría ni foto
        id_aviso = crear_aviso(
            self.db_file.name,
            "Titulo de prueba",
            "Descripcion de prueba",
            1000
        )
        
        # Verificar que se creó correctamente
        avisos = listar_avisos(self.db_file.name)
        self.assertEqual(len(avisos), 1)
        
        aviso = avisos[0]
        self.assertEqual(aviso["id"], id_aviso)
        self.assertEqual(aviso["titulo"], "Titulo de prueba")
        self.assertEqual(aviso["descripcion"], "Descripcion de prueba")
        self.assertEqual(aviso["precio_centavos"], 1000)
        self.assertEqual(aviso["categoria"], "otros")
        self.assertIsNone(aviso["foto_url"])


if __name__ == '__main__':
    unittest.main()