# T28c — Búsqueda servicio

**Estado:** pendiente
**Depende de:** T28a
**Archivos que podés tocar:** backend/app/servicios/search.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

La capa de servicio de la búsqueda: recibe los criterios y delega en la capa de datos.

> **Esta tarea sale de partir T28**, por la razón que explica `T28a`.

## Alcance

Entra:
- `buscar_anuncios(texto, categoria)`: delega en la capa de datos y devuelve la lista.

No entra:
- La consulta SQL: eso lo hace T28a y acá se usa.
- Endpoints HTTP ni parámetros query: son de T28d.

## Contrato

```python
# backend/app/servicios/search.py
from backend.app.datos.search_ads import buscar_anuncios as datos_buscar_anuncios

def buscar_anuncios(texto: str, categoria: str | None = None) -> list[dict]:
    """Delega en la capa de datos. Devuelve la lista tal cual."""
```

**El alias `datos_buscar_anuncios` es parte del contrato, no estilo:** el test que ya existe
mockea `backend.app.servicios.search.datos_buscar_anuncios` por ese nombre exacto, y pasa los
parámetros tal cual (`assert_called_once_with("laptop", None)`). Si la implementación importa
con otro nombre, el parche no encuentra a quién reemplazar y el rojo no se parece a su causa.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_search_servicio.py`, clase `TestSearchServicio`.

## Criterio de terminado

- [ ] `buscar_anuncios` existe con la firma del contrato y delega en `datos_buscar_anuncios`.
- [ ] Pasa texto y categoría tal cual los recibe.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
