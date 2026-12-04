"""Implementación de referencia de T05 del catálogo, para juzgar tests (no para el proyecto).

Escrita a mano el 2026-12-04, antes de correr ningún candidato. Cumple el contrato de
`tareas/T05-catalogo-datos.md` del piloto 8: migra una base existente agregando
`categoria` (las filas viejas quedan en `otros`, la opción por defecto de la decisión
abierta de PLAN.md) y `foto_url` (sin valor), valida los cuatro slugs y que la foto sea
una URL HTTPS, y mantiene compatibles las llamadas anteriores.
"""

import sqlite3

__all__ = ["inicializar", "crear_aviso", "listar_avisos"]

CATEGORIAS_VALIDAS = {"hogar", "tecnologia", "movilidad", "otros"}


def _conectar(ruta: str) -> sqlite3.Connection:
    """Conecta a la base SQLite en ``ruta``."""
    return sqlite3.connect(ruta)


def inicializar(ruta: str) -> None:
    """Crea la tabla si no existe y agrega las columnas del catálogo si faltan."""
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
        columnas = {fila[1] for fila in cursor.execute("PRAGMA table_info(avisos)")}
        if "categoria" not in columnas:
            cursor.execute(
                "ALTER TABLE avisos ADD COLUMN categoria TEXT NOT NULL DEFAULT 'otros'"
            )
        if "foto_url" not in columnas:
            cursor.execute("ALTER TABLE avisos ADD COLUMN foto_url TEXT")
        conn.commit()
    finally:
        conn.close()


def crear_aviso(
    ruta: str,
    titulo: str,
    descripcion: str,
    precio_centavos: int,
    categoria: str = "otros",
    foto_url: str | None = None,
) -> int:
    """Inserta un aviso y devuelve su id; rechaza categoría o foto inválidas."""
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValueError(f"categoría inválida: {categoria}")
    if foto_url is not None and not (
        isinstance(foto_url, str) and foto_url.startswith("https://") and len(foto_url) > 8
    ):
        raise ValueError(f"la foto tiene que ser una URL HTTPS: {foto_url}")
    conn = _conectar(ruta)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO avisos (titulo, descripcion, precio_centavos, categoria, foto_url)"
            " VALUES (?, ?, ?, ?, ?)",
            (titulo, descripcion, precio_centavos, categoria, foto_url),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def listar_avisos(ruta: str) -> list[dict]:
    """Devuelve los avisos por id descendente, con categoría y foto."""
    conn = _conectar(ruta)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, titulo, descripcion, precio_centavos, categoria, foto_url"
            " FROM avisos ORDER BY id DESC"
        )
        return [
            {
                "id": f[0],
                "titulo": f[1],
                "descripcion": f[2],
                "precio_centavos": f[3],
                "categoria": f[4],
                "foto_url": f[5],
            }
            for f in cursor.fetchall()
        ]
    finally:
        conn.close()
