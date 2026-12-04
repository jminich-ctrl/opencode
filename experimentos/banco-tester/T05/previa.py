"""Módulo de acceso a datos para avisos.

Este módulo implementa un pequeño contrato sobre una base de datos SQLite.
Las funciones son:

- ``inicializar``: crea la tabla ``avisos`` si no existe. Se puede llamar
  varias veces sin borrar datos.
- ``crear_aviso``: inserta un aviso y devuelve su id autoincremental.
- ``listar_avisos``: devuelve una lista de diccionarios con los avisos ordenados
  descendente por id.

Los tests usan un archivo temporal y mockean ``sqlite3.connect`` para
verificar que las conexiones se cierran y que se llama a ``commit``.
"""

import sqlite3

__all__ = ["inicializar", "crear_aviso", "listar_avisos"]


def _conectar(ruta: str) -> sqlite3.Connection:
    """Conecta a la base de datos SQLite en ``ruta``.

    Se devuelve la conexión sin usar un contexto, porque los tests patchan
    ``sqlite3.connect`` y esperan que se llame a ``close`` explícitamente.
    """
    return sqlite3.connect(ruta)


def inicializar(ruta: str) -> None:
    """Crea la tabla ``avisos`` si no existe.

    La tabla tiene las columnas:

    - ``id`` INTEGER PRIMARY KEY AUTOINCREMENT
    - ``titulo`` TEXT
    - ``descripcion`` TEXT
    - ``precio_centavos`` INTEGER

    Se confirma la transacción y se cierra la conexión.
    """
    conn = _conectar(ruta)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS avisos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT,
                descripcion TEXT,
                precio_centavos INTEGER
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def crear_aviso(ruta: str, titulo: str, descripcion: str, precio_centavos: int) -> int:
    """Inserta un aviso y devuelve su id.

    Se usan parámetros SQL para evitar inyección. La transacción se confirma
    y la conexión se cierra.
    """
    conn = _conectar(ruta)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO avisos (titulo, descripcion, precio_centavos) VALUES (?, ?, ?)",
            (titulo, descripcion, precio_centavos),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def listar_avisos(ruta: str) -> list[dict]:
    """Devuelve todos los avisos ordenados por id descendente.

    Cada aviso es un diccionario con las claves ``id``, ``titulo``,
    ``descripcion`` y ``precio_centavos``.
    """
    conn = _conectar(ruta)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, titulo, descripcion, precio_centavos FROM avisos ORDER BY id DESC"
        )
        rows = cursor.fetchall()
        return [
            {
                "id": row[0],
                "titulo": row[1],
                "descripcion": row[2],
                "precio_centavos": row[3],
            }
            for row in rows
        ]
    finally:
        conn.close()
