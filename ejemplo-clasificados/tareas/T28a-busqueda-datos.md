# T28a — Búsqueda datos (consulta por texto y categoría)

**Estado:** pendiente
**Depende de:** T05a, T06c
**Archivos que podés tocar:** backend/app/datos/search_ads.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

La capa de datos de la búsqueda: la consulta a `anuncios` con `LIKE` sobre el texto y filtro
opcional por `categoria_id`.

> **Esta tarea sale de partir T28**, que declaraba las tres capas en un solo alcance. Su test
> ya existía y **importaba los tres módulos al tope**, que es exactamente lo que esa forma
> produce: un test de datos no se podía ni importar sin que existieran el servicio y la ruta,
> y los mutantes del gate sobrevivían por «la línea NO se ejecuta». El test también se partió
> en tres, uno por capa, conservando sus aserciones.

## Alcance

Entra:
- `buscar_anuncios(texto, categoria)`: la consulta, con SQL a mano usando `conexion()`.
- `LIKE` para el texto y filtro por la columna `categoria_id` cuando viene categoría.

No entra:
- Decidir qué se busca ni normalizar la entrada: eso es de T28c.
- Endpoints HTTP ni parámetros query: son de T28d.
- Búsqueda inteligente (full-text, ranking) ni paginación avanzada.

## Contrato

```python
# backend/app/datos/search_ads.py
def buscar_anuncios(texto: str, categoria: str | None = None) -> list[dict]:
    """Devuelve los anuncios que coinciden con el texto y, opcionalmente, la categoría."""
```

**Los nombres de columna salen del esquema que `PLAN.md` ya cerró, no se inventan:**
`anuncios(id, usuario_id, categoria_id, titulo, descripcion, precio_centavos, …)`. **No hay
`fecha_creacion` ni `precio`**: el test no las verifica porque no existen, y pedirlas fue un
rojo propio en una corrida anterior.

**Quien abre conexiones es `backend/app/datos/conexion.py`** (`conexion()`, un context
manager). `get_db_connection` no existe en ninguna parte del repo.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_search_datos.py`, clase `TestSearchDatos`.

El test mockea `conexion` —`patch('backend.app.datos.search_ads.conexion')`— y verifica que se
ejecute una consulta y que vuelvan las filas. **No mockea `buscar_anuncios`**: es el sujeto.

## Criterio de terminado

- [ ] `buscar_anuncios` existe con la firma del contrato.
- [ ] Busca por texto con `LIKE` y filtra por `categoria_id` cuando viene categoría.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
