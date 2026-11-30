# T26a — Registro datos (insertar el usuario)

**Estado:** pendiente
**Depende de:** T03, T06c
**Archivos que podés tocar:** backend/app/datos/users_register.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

La capa de datos del registro: insertar la fila en `usuarios` y devolver el id nuevo.

> **Esta tarea sale de partir T26**, y la partición cierra lo que su reapertura del
> 2026-10-25 dejó abierto. Esa reapertura dice: «su enunciado nombra `password_hash` cuatro
> veces —incluida la firma `insert_user(email, password_hash)` que le pide escribir— y la
> tabla `usuarios` tiene `clave_hash` y `clave_salt`, las dos NOT NULL sin default. El agente
> escribió `password_hash` y MySQL lo rechazó con `Unknown column`. El enunciado se contradice
> a sí mismo: lo resuelve el planificador, no el que lo ejecuta.»
>
> **Resuelto acá, en G0**: manda el esquema de la tabla y el contrato que `T04c` declara.
> Son DOS columnas, `clave_hash` y `clave_salt`, y el hash es `hashlib.scrypt` con la sal por
> usuario — el mismo que `T04c` recomputa para verificar. La versión vieja de T26 decía
> «sha256 sin sal, lo mismo que verifica login», y era cierto de un `login` anterior: cuando
> T04 se reabrió y pasó a scrypt, esta tarea quedó describiendo un login que ya no existe.
> Es la familia dominante del repo —el arreglo vive en un hermano y no en el otro— entre dos
> enunciados.

## Alcance

Entra:
- `insert_user`, con SQL a mano usando `conexion()` (ver `AGENTS.md`).

No entra:
- Validar el email o el password: eso es de T26c.
- Calcular el hash o la sal: también de T26c. Acá llegan ya calculados.
- Endpoints HTTP: son de T26d.
- Leer usuarios para el login: es de T04a.

## Contrato

```python
# backend/app/datos/users_register.py
def insert_user(email: str, clave_hash: str, clave_salt: str) -> int:
    """Inserta la fila y devuelve el id nuevo. Lanza si el email ya existe.
    Recibe el hash y la sal YA calculados: el hasheo es del servicio, no de la capa de datos."""
```

**Los nombres de columna salen del esquema que `PLAN.md` ya cerró, no se inventan:**
`usuarios(id, email, clave_hash NOT NULL, clave_salt NOT NULL, …)`. Las dos son NOT NULL y sin
default, así que un INSERT que omita una de las dos lo rechaza MySQL.

**El id sale de `cur.lastrowid`**, porque `INSERT … RETURNING id` es de PostgreSQL y MySQL
contesta un 1064. Y quien abre conexiones es `backend/app/datos/conexion.py` —`conexion()`, un
context manager—: `get_db_connection` **no existe en ninguna parte del repo**. El escritor de
tests lo inventó tres corridas seguidas y el test falló contra la implementación del propio
agente con `AttributeError`.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_register_datos.py`, clase `TestRegisterDatos`.

El test mockea `conexion` —`patch('backend.app.datos.users_register.conexion')`— y verifica
que el INSERT nombre las dos columnas y que el id vuelva de `lastrowid`. **No mockea
`insert_user`**: es el sujeto.

## Criterio de terminado

- [ ] `insert_user` existe con la firma del contrato y devuelve el id de `cur.lastrowid`.
- [ ] El INSERT escribe `email`, `clave_hash` y `clave_salt`.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
