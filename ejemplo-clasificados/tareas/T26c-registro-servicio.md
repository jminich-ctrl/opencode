# T26c — Registro servicio (validar y hashear)

**Estado:** pendiente
**Depende de:** T26a
**Archivos que podés tocar:** backend/app/servicios/register.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

La capa de servicio del registro: validar el email y el password, calcular el hash con su sal,
y delegar el INSERT.

> **Esta tarea sale de partir T26.** La decisión que su reapertura dejó abierta está cerrada en
> `T26a`: son dos columnas y el hash es `hashlib.scrypt` con sal por usuario, el mismo esquema
> que `T04c` recomputa para verificar.

## Alcance

Entra:
- `crear_usuario(email, password)`: valida, genera la sal, hashea, delega y devuelve el id.

No entra:
- Escribir en MySQL: eso lo hace T26a y acá se usa.
- Endpoints HTTP ni códigos de estado: son de T26d.
- Verificación de email por mail, roles o permisos.
- **Cambiar el esquema de hash.** Está fijado por `T04c`, que es quien lo verifica: tocarlo
  acá rompe el login de todo usuario registrado y ninguna prueba cruza registro con login.
  Si hay que migrarlo, es una tarea propia con un test que cruce los dos.

## Contrato

```python
# backend/app/servicios/register.py
# El servicio importa el MÓDULO, no la función directamente
from backend.app.datos import users_register

def crear_usuario(email: str, password: str) -> int:
    """Valida, genera la sal, hashea con scrypt y delega en
    `users_register.insert_user(email, clave_hash, clave_salt)`. Devuelve el id."""
```

**Tres cosas que el test impone y que no se deducen leyéndolo rápido:**

1. **El hash es `hashlib.scrypt` del password con una sal nueva por usuario**, y se guardan
   los dos: el hash y la sal. Es el mismo esquema que `T04c` recomputa con `clave_salt` para
   verificar. Si acá se guarda otra cosa, las dos tareas pasan sus tests y juntas rompen el
   login: el paso 5 del gate mira capas, no esquemas, y ninguna prueba cruza registro con
   login. Ya pasó.
2. **`insert_user` se llama como ATRIBUTO del módulo**: `users_register.insert_user(...)` con
   `from backend.app.datos import users_register`. Con
   `from backend.app.datos.users_register import insert_user` el servicio se queda con su
   propia referencia, el `@patch` del test no aplica, la consulta va a la base de verdad y el
   rojo no se parece a su causa. Misma trampa que documentan T04c y T05b.
3. **La costura para aislar MySQL es `insert_user`**, y el test la mockea por su nombre
   completo: `@patch('backend.app.servicios.register.users_register.insert_user')`. **No
   mockees la conexión**: desde acá no se ve, y `get_db_connection` no existe en el repo.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_register_servicio.py`, clase `TestRegisterServicio`.

## Criterio de terminado

- [ ] `crear_usuario` valida email y password y rechaza los inválidos.
- [ ] Hashea con `hashlib.scrypt` y pasa hash Y sal a `insert_user`.
- [ ] Devuelve el id que devuelve `insert_user`.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
