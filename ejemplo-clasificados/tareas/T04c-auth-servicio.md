# T04c — Auth servicio (verificar credenciales y emitir token)

**Estado:** pendiente
**Depende de:** T04a
**Archivos que podés tocar:** backend/app/servicios/auth.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

La capa de servicio del login: verificar el password contra el hash almacenado y devolver un
token. Es la mitad de T04 donde vive la decisión, y por eso va sola.

> **Esta tarea sale de partir T04**, por la razón que explica `T04a`.

## Alcance

Entra:
- `login(email, password)`: lee el usuario por la capa de datos, verifica y emite el token.

No entra:
- Leer de MySQL: eso lo hace T04a y acá se usa.
- Endpoints HTTP ni códigos de estado: son de T04d.
- `usuario_desde_token`: es de T04b, que depende de esta.

## Contrato

```python
# backend/app/servicios/auth.py
# El servicio importa el MÓDULO users, no la función directamente
from backend.app.datos import users

def login(email: str, password: str) -> dict | None:
    """Verifica credenciales. Devuelve algo con `token` si son válidas, o None."""
```

**Dos cosas que el test impone y que no se deducen leyéndolo rápido:**

1. **El hash almacenado es `hashlib.scrypt` del password con la sal por usuario guardada en
   `clave_salt`.** La verificación recalcula el hash con esa misma sal y lo compara contra
   `clave_hash`. El test mockea el usuario con `clave_hash` y `clave_salt` coherentes, así que
   la verificación tiene que recomputar el scrypt con la sal del usuario. (Una versión
   anterior del test mockeaba el literal `'hashed_password'`, que ningún hash real produce:
   sólo pasaba con una verificación falsa. Se corrigió el test.)
2. **`read_user_by_email` se llama como ATRIBUTO del módulo**:
   `users.read_user_by_email(email)` con `from backend.app.datos import users`. Con
   `from backend.app.datos.users import read_user_by_email` el servicio se queda con su propia
   referencia, el `@patch` del test no aplica, la consulta va a la base de verdad y el test
   falla con 401 — un rojo que no se parece a su causa.
   **Para que el patch funcione, el test debe usar**
   ```python
   patch('backend.app.servicios.auth.users.read_user_by_email')
   ```
   en lugar de `patch('backend.app.datos.users.read_user_by_email')`.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_auth_servicio.py`, clase `TestAuthServicio`.

## Criterio de terminado

- [ ] `login` con credenciales válidas devuelve algo con `token`.
- [ ] Con password incorrecto devuelve `None`.
- [ ] Con usuario inexistente devuelve `None`.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
