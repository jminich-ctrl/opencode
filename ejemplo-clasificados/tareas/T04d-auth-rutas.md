# T04d — Auth rutas (POST /auth/login)

**Estado:** pendiente
**Depende de:** T04c, T04b
**Archivos que podés tocar:** backend/app/rutas/auth.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

El endpoint HTTP del login: recibe el pedido, llama al servicio y traduce su respuesta a
códigos de estado.

> **Esta tarea sale de partir T04**, por la razón que explica `T04a`.

## Alcance

Entra:
- `router`: un `APIRouter` con `POST /auth/login`.
- La traducción a códigos: 200 con el token, 401 cuando el servicio devuelve `None`.

No entra:
- Verificar el password ni emitir el token: eso es de T04c y acá se llama.
- Leer de MySQL: es de T04a.
- **Cookie de sesión httpOnly y logout.** Los pedía la versión original de T04 y **ningún test
  los cubre**: por P2, lo que no verifica un comando no entra al plan. Si hacen falta, van en
  una tarea propia con sus tests.

## Contrato

```python
# backend/app/rutas/auth.py
# La lógica NO vive acá: esta capa delega. La arquitectura del proyecto
# (scripts/_arquitectura.py) EXIGE que `rutas` consuma `servicios`.
from backend.app.servicios import auth   # auth.login(email, password)

router  # APIRouter con POST /auth/login — main.py lo monta solo si existe `router`
```

**El prefijo va en la ruta y el test pega a `/auth/login`.** La primera versión del criterio
de T04 decía «endpoint `/login`» y el test pegaba a `/auth/login`: el test es el contrato
—P2, el juez es un comando— así que el criterio estaba mal, no el test.

**El montaje lo hace T06b y no esta tarea:** `main.py` recorre `backend/app/rutas/*.py` y monta
lo que exponga `router`. Por eso el nombre `router` no es decorativo.

**El servicio se llama como ATRIBUTO del módulo, y eso lo impone el test, no el estilo:** con
`from backend.app.servicios.auth import login` la ruta se queda con su propia referencia, el `@patch`
del test no aplica, la llamada va al servicio de verdad —que va a la base— y el rojo no se
parece a su causa. Misma trampa que documentan T04c, T05b y T26c.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_auth_rutas.py`, clase `TestAuthRutas`.

El test mockea el SERVICIO —`patch('backend.app.rutas.auth.login')` o el módulo, según cómo lo
importe la implementación— y no la capa de datos: el sujeto es la traducción a códigos.

## Criterio de terminado

- [ ] `POST /auth/login` con credenciales válidas devuelve **200** y un `token` en el cuerpo.
- [ ] Con password incorrecto devuelve **401**.
- [ ] Con usuario inexistente devuelve **401**.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
