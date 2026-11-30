# T04a — Auth datos (lectura del usuario)

**Estado:** pendiente
**Depende de:** T02, T03, T06c
**Archivos que podés tocar:** backend/app/datos/users.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

La capa de datos del login: leer un usuario por su email desde MySQL, con SQL a mano.

> **Esta tarea sale de partir T04.** T04 pedía las tres capas en un solo enunciado y la
> reapertura del 2026-10-25 encontró exactamente lo que esa forma produce: la capa de datos
> **no implementaba nada** —una función que devolvía `None` con un comentario que lo admitía—
> y los tres tests la mockeaban, así que el verde no lo ganó el producto. Con la costura
> dentro del alcance de una sola tarea no hay dónde poner un doble que no apague las líneas
> que el gate va a mutar. El plan ya partía así todo lo demás: avisos en T05a/T05b/T05c,
> favoritos en T14/T15/T16, mensajes en T20/T21/T22.

## Alcance

Entra:
- `read_user_by_email`, con SQL a mano usando `conexion()` (ver `AGENTS.md`).

No entra:
- Verificar el password: eso es de T04c.
- Emitir el token: también de T04c.
- Endpoints HTTP: son de T04d.
- Registro de usuarios: es de T26a.

## Contrato

```python
# backend/app/datos/users.py
def read_user_by_email(email: str) -> dict | None:
    """El usuario como dict con al menos `id`, `email`, `clave_hash` y `clave_salt`,
    o None si no existe."""
```

**Los nombres de columna salen del esquema que `PLAN.md` ya cerró, no se inventan:**
`usuarios(id, email, clave_hash, clave_salt, …)`. Son `clave_hash` y `clave_salt`, dos
columnas: la sal es por usuario y T04c la necesita para recomputar el hash.

**Tiene que consultar la base de verdad.** Devolver `None` sin consultar, o un dict armado a
mano, es lo que esta tarea existe para no repetir: pasó, los tests de arriba lo mockeaban y la
reapertura lo encontró. Cómo se abre la conexión está en `AGENTS.md` —`conexion()` es el único
ayudante, `get_db_connection` no existe—.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_auth_datos.py`, clase `TestAuthDatos`.

El test mockea `conexion` —`patch('backend.app.datos.users.conexion')`— y verifica que la
consulta se haga y que el dict devuelto traiga las cuatro claves. **No mockea
`read_user_by_email`**: es el sujeto.

## Criterio de terminado

- [ ] `read_user_by_email` existe con la firma del contrato y consulta la base por `email`.
- [ ] Devuelve un dict con `id`, `email`, `clave_hash` y `clave_salt` cuando el usuario existe.
- [ ] Devuelve `None` cuando no existe.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
