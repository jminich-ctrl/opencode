# T28d — Búsqueda rutas (GET /search)

**Estado:** pendiente
**Depende de:** T28c
**Archivos que podés tocar:** backend/app/rutas/search.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

El endpoint HTTP de la búsqueda: lee los parámetros query, llama al servicio y devuelve la
lista.

> **Esta tarea sale de partir T28**, por la razón que explica `T28a`.

## Alcance

Entra:
- `router`: un `APIRouter` con `GET /search`.
- Los parámetros query `q` (texto) y `category` (opcional).

No entra:
- La consulta SQL: es de T28a.
- La delegación: es de T28c y acá se llama.

## Contrato

```python
# backend/app/rutas/search.py
# El servicio se llama como ATRIBUTO del módulo: el test lo exige
from backend.app.servicios import search

router  # APIRouter con GET /search — main.py lo monta solo si existe `router`
```

**Esto no es estilo, lo impone el test:** mockea
`backend.app.servicios.search.buscar_anuncios`, o sea el atributo DEL MÓDULO del servicio. Con
`from backend.app.servicios.search import buscar_anuncios` la ruta se queda con su propia
referencia, el parche no aplica, la llamada va al servicio de verdad —que va a la base— y el
rojo no se parece a su causa. Misma trampa que documentan T04c, T05b y T26c.

**El montaje lo hace T06b y no esta tarea:** `main.py` recorre `backend/app/rutas/*.py` y monta
lo que exponga `router`.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_search_rutas.py`, clase `TestSearchRutas`.

## Criterio de terminado

- [ ] `GET /search?q=...` devuelve **200** y la lista que da el servicio.
- [ ] Acepta `category` como parámetro opcional.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
