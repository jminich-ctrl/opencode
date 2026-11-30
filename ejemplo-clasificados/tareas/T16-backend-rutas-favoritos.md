# T16 — Backend rutas favoritos

**Estado:** pendiente   ← al mergearla: `✅ hecha` (`estado.sh` lee esta línea)
**Depende de:** T15, T06c
**Archivos que podés tocar:** backend/app/rutas/favorites.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

Exponer los endpoints de favoritos a través de FastAPI.

## Alcance

Entra:
- Endpoint para toggle favorito.
- Endpoint para listar favoritos de un usuario.

No entra:
- Lógica de negocio ni UI.

## Contrato

```python
from fastapi import APIRouter

# La lógica NO vive acá: esta capa delega. La arquitectura del proyecto
# (scripts/_arquitectura.py) EXIGE que `rutas` consuma `servicios`.
from backend.app.servicios import favorites   # favorites.toggle_favorite_service(...)

router = APIRouter()

@router.post("/favorites/toggle")
async def toggle_favorite_endpoint(user_id: int, ad_id: int):
    """Endpoint que delega al servicio para marcar/desmarcar favorito.
    Devuelve 200 OK con cuerpo vacío si la operación es exitosa.
    Si el usuario no existe, devuelve 404.
    """

@router.get("/favorites/list")
async def list_favorites_endpoint(user_id: int):
    """Endpoint que devuelve la lista de anuncios favoritos del usuario.
    Devuelve 200 OK con un JSON que contiene una lista de objetos con las
    claves: id, ad_id, favorited (bool) y status (str).
    """
```

**El servicio se llama como ATRIBUTO del módulo, y eso lo impone el test, no el estilo:** con
`from backend.app.servicios.favorites import toggle_favorite_service` la ruta se queda con su propia referencia, el `@patch`
del test no aplica, la llamada va al servicio de verdad —que va a la base— y el rojo no se
parece a su causa. Misma trampa que documentan T04c, T05b y T26c.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_favorites_rutas.py`, clase `TestFavoritesRutas`.

## Criterio de terminado

- [ ] Endpoints implementados.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A
