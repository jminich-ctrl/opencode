# T26d — Registro rutas (POST /register)

**Estado:** pendiente
**Depende de:** T26c
**Archivos que podés tocar:** backend/app/rutas/register.py
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

El endpoint HTTP del registro: recibe el pedido, llama al servicio y traduce su respuesta a
códigos de estado.

> **Esta tarea sale de partir T26**, por la razón que explica `T26a`.

## Alcance

Entra:
- `router`: un `APIRouter` con `POST /register`.
- La traducción a códigos: 201 con el id creado, 409 si el email ya existe, 400 si los datos
  no validan.

No entra:
- Validar o hashear: eso es de T26c y acá se llama.
- Escribir en MySQL: es de T26a.

## Contrato

```python
# backend/app/rutas/register.py
# La lógica NO vive acá: esta capa delega. La arquitectura del proyecto
# (scripts/_arquitectura.py) EXIGE que `rutas` consuma `servicios`.
from backend.app.servicios import register   # register.crear_usuario(email, password)

router  # APIRouter con POST /register — main.py monta solo los módulos de rutas/ que
        # tengan un atributo `router`, así que sin ese nombre el endpoint no existe
```

**El montaje lo hace T06b y no esta tarea:** `main.py` recorre `backend/app/rutas/*.py` y monta
lo que exponga `router`. Por eso el nombre `router` no es decorativo.

**Los códigos los normaliza T06c**, que ya cerró: el cuerpo de error sigue el contrato del
plan. No inventes una forma nueva de error acá.

**El servicio se llama como ATRIBUTO del módulo, y eso lo impone el test, no el estilo:** con
`from backend.app.servicios.register import crear_usuario` la ruta se queda con su propia referencia, el `@patch`
del test no aplica, la llamada va al servicio de verdad —que va a la base— y el rojo no se
parece a su causa. Misma trampa que documentan T04c, T05b y T26c.

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `backend/tests/test_register_rutas.py`, clase `TestRegisterRutas`.

El test mockea el SERVICIO —`crear_usuario`, por el nombre con el que la ruta lo alcanza— y no
la capa de datos: el sujeto es la traducción a códigos.

## Criterio de terminado

- [ ] `POST /register` con datos válidos devuelve **201** y el id.
- [ ] Con un email ya existente devuelve **409**.
- [ ] Con datos que no validan devuelve **400**.
- [ ] `bash scripts/gate.sh` verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

- ¿Se muestra un mensaje de error claro al intentar registrar un email ya existente?
- Responsable: Jose.

## Si algo no cierra

- Bug fuera del alcance: reportalo, no lo arregles.
- El plan no cierra: pará y decilo, no improvises.
- Necesitás tocar un archivo prohibido: pará y decilo.
