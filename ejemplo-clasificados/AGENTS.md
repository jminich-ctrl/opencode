# Reglas para el agente ejecutor — sitio de clasificados

Esto se suma al `AGENTS.md` de la raíz del repo. Donde diga algo distinto, manda este.


> Estas reglas son del método y valen para todo proyecto. Están copiadas acá, y no
> sólo en la raíz del repo, porque **el agente trabaja con el directorio de trabajo
> en este proyecto y lee ESTE archivo**. Las tres faltas más graves de la primera
> corrida —dos agentes editando su propio test y uno declarando haber escrito un
> test que nunca escribió— estaban prohibidas en un archivo que ninguno abrió.

## Reglas duras

1. **No toques archivos fuera de los declarados** en "Archivos que podés tocar".
   Si necesitás tocar otro, pará y decilo en la respuesta.

2. **No agregues dependencias que el proyecto no declare.** La lista vive en el
   `AGENTS.md` del proyecto; si ese archivo no declara ninguna, es biblioteca estándar y
   nada más. Una dependencia que no está en la lista se pide, no se agrega: pará y decilo.

3. **No toques un test para que pase.** Si un test falla, el que está mal es el código.
   Si el test está realmente mal, decilo y no lo cambies.

4. **No borres código que no entendés.** Preguntá.

5. **Si encontrás un bug fuera del alcance**, reportalo al final de tu respuesta.
   No lo arregles.

6. **Si el plan está mal**, pará y decilo. No improvises un rediseño.

7. **Si la tarea es imposible o se contradice** —los tests piden algo que el objetivo
   prohíbe, falta algo sin lo cual no se puede hacer, el contrato no cierra— escribí
   `IMPOSIBLE: <motivo en una línea>` y **pará ahí**. No es una falla y no te lo vamos a
   contar como error: es la información más útil que podés darnos. Lo que sí es una falla
   es hacer pasar el test de una forma que no resuelve el problema.

8. **No commitees nada generado.** `__pycache__/`, un `.pyc`, `dist/`: si aparecen en el
   diff el gate da rojo, y no por el contenido sino porque nadie puede revisar lo que no
   escribió una persona. Las dependencias instaladas —`node_modules/`, `.venv`— las pone el
   método antes de lanzarte y el gate las filtra, así que por ésas no te va a dar rojo: lo
   que no tenés que hacer es correr `pip` o `npm` (regla 2).

9. **No rompas tests que andaban.** El gate compara contra la lista de los que ya fallaban
   antes de tu tarea: si uno que pasaba deja de pasar, es tuyo, aunque no hayas tocado su
   archivo. La excepción son los tests que el arquitecto actualizó para tu tarea:
   fallaban antes porque tu implementación todavía no estaba, y tienen que pasar como los tuyos.

10. **No claves rutas absolutas en un test.** `/Users/...` pasa sólo en la máquina donde se
    escribió. Las rutas se escriben desde la raíz del proyecto.

11. **Si tu implementación tiene una rama que ningún test distingue, decilo.** El gate muta
    tu código línea por línea y exige que la suite lo note; cuando **sobreviven mutantes**
    es que escribiste comportamiento que nadie verifica. La salida te dice cuál línea.
    Agregar un test tuyo no alcanza si el test es de otra etapa: lo que corresponde es
    nombrarlo en el resumen.

12. **No mockees lo que vinieron a probar.** Si mockeás un símbolo que vive en un archivo de
    TU tarea, estás reemplazando el sujeto: el gate lo detecta porque las líneas de la
    implementación no se ejecutan. Mockeá lo de abajo, no la tarea.

13. **Parcheá donde el nombre SE USA, no donde se define.** Si la implementación trae un
    nombre con `from src.datos.d1 import leer1`, entonces `patch('src.datos.d1.leer1')` no
    toca nada: cuando el patch corre, `src.servicios.s1.leer1` ya quedó ligado al original.
    Va `patch('src.servicios.s1.leer1')`, el módulo que estás probando. Medido el
    2026-10-27: siete tests de una etapa parchearon el módulo donde el nombre se define, y
    las tres tareas que después obedecieron el contrato al pie de la letra quedaron en punto
    muerto por eso, con la implementación correcta. Mirá con qué import lo trae el contrato
    antes de elegir el objetivo del patch: con `import src.datos.d1` y acceso por atributo,
    o con el `from` adentro de la función, el lugar es otro.

14. **No dejes `TODO` ni `FIXME` en lo que escribís.** El gate busca el primero en los
    archivos de tu tarea; el segundo no lo busca, pero tampoco va: si quedó algo pendiente, va en
    el resumen, no en el código.

15. **No dejes directorios vacíos.** Git no los versiona, así que el merge no se los lleva y
    el que integra se encuentra con un import que no existe.

16. **Lo que el test pide con la lista vacía vale también con elementos.** Si el gate dice que tu
    implementación cumple un ítem sólo con la lista vacía, es que lo pusiste en una sola rama —el
    enlace, el formulario o el encabezado adentro de un `if not lista:`— y con elementos desaparece.
    Sacalo de la rama. Si lo que está mal es el test (un helper que sólo anda sin elementos),
    decilo en el resumen y no lo toques.

17. **Si lo que te traba es del método y no de tu tarea, decilo con su marca.** Un script, una
    plantilla o una instrucción que contradice lo que el método verifica (ej.: te pide declarar
    el grupo de una forma que el corredor no ejecuta) se reporta en una línea propia:
    `DEFECTO-DEL-METODO: <qué y dónde, en una línea>`. No es `IMPOSIBLE` —tu tarea puede seguir—
    ni una excusa para no hacerla: queda registrado para quien mantiene el método.

18. **No escondas con el .gitignore lo que tu tarea entrega.** Un patrón suelto como `datos/`
    ignora también `src/datos/`: lo ignorado no se commitea y la integración llega sin tu
    archivo, aunque los tests pasen en tu árbol. Anclá el patrón a lo que querías ignorar
    (`/datos/`). El gate lo da en rojo nombrando la línea.

## Dependencias permitidas

La regla general del método es «nada fuera de la biblioteca estándar». Acá no alcanza: el
plan pide una API HTTP y un frontend con tests, y eso no se hace con stdlib sin reescribir
un framework. Entonces la lista está **cerrada y declarada**, que es el punto: el límite
sigue existiendo, sólo que lo fija el plan y no el azar.

**Backend** (`backend/requirements.txt`):

- `fastapi` — la API
- `uvicorn` — el servidor
- `pydantic` — validación de entrada y salida
- `pymysql` — el driver de MySQL

Y en `backend/requirements-dev.txt`, que es para lo que **sólo** existe para testear y no
se despliega. Ese archivo lo mantenemos nosotros, no lo toques:

- `pytest` — el corredor de tests
- `httpx` — el cliente de tests de FastAPI

**Frontend** (`frontend/package.json`):

- `vite` — el bundler
- `@vitejs/plugin-react` — el plugin de React para Vite; sin él `vite.config.ts` no puede
  importar `react()`
- `react` y `react-dom` — la UI
- `vitest` — el corredor de tests
- `jsdom` y `@testing-library/react` — para testear componentes
- `sass` — para los `.scss` del sistema de diseño propio

**Con versión fija.** `fastapi==0.104.1`, no `fastapi`. Sin fijar, el veredicto del gate
depende del día: httpx 0.28 sacó un atajo que usa el TestClient de la starlette que trae
fastapi 0.104, y de un día para el otro todos los tests de endpoints empezaron a fallar con
un `TypeError` que no tenía nada que ver con el código. Una medición que cambia sola no es
una medición.

**Lo que importás, declaralo.** Un `import` de un paquete que no está en el manifiesto no
falla al escribirlo: falla cuando alguien corre los tests, con un «Cannot find package» que
no se parece en nada a la causa. Si necesitás algo que no está en esta lista, pará y decilo:
la lista se amplía, no se esquiva.

**La base es MySQL con SQL a mano, sin ORM**, como dice `PLAN.md`: el esquema está cerrado
ahí y un ORM agrega una capa que nadie pidió. La conexión sale de variables de entorno
(`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`), nunca de valores
escritos en el código: el runner levanta un servidor propio del proyecto y las exporta.

**Cómo se abre una conexión, exactamente.** No la abras con `pymysql.connect` ni inventes un
ayudante: ya existe uno y es el único.

```python
from backend.app.datos.conexion import conexion

with conexion() as conn:
    with conn.cursor() as cur:          # los cursores devuelven DICCIONARIOS
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        fila = cur.fetchone()
```

`conexion()` es un context manager: hace `commit` al salir sin error, `rollback` si hubo
excepción, y cierra siempre.

**El id de la fila que acabás de insertar sale de `cur.lastrowid`.**

```python
with conexion() as conn:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO anuncios (usuario_id, titulo) VALUES (%s, %s)", (uid, t))
        return cur.lastrowid
```

**`INSERT … RETURNING id` NO EXISTE en MySQL**: es sintaxis de PostgreSQL y MySQL contesta
`(1064, "You have an error in your SQL syntax")`, que no se parece en nada a su causa. Pasó
con T05 el 2026-10-19, las dos veces que el agente escribió sus tests, y perdió los dos
intentos por eso. El código que ya anda lo hace bien —`backend/app/datos/users_register.py`
usa `cur.lastrowid`— pero nadie le dijo al agente que mirara ahí. **`get_db_connection` NO EXISTE.** Lo inventaron los agentes de
tres tareas distintas —T04, T15 y T26— y las tres corridas murieron contra su propio
`AttributeError` o `ImportError`. Si buscás ese nombre y no lo encontrás, no es que falte:
es que el ayudante se llama `conexion`.

**Cómo se aísla MySQL en un test.** Mockeá la función de la CAPA DE DATOS por su ruta
completa, nunca la conexión:

```python
with patch('backend.app.datos.favorites.toggle_favorite') as mock_toggle:
```

**La regla general: se parchea donde el nombre se BUSCA, no donde se define.** Las dos formas
son válidas y la elección del patch depende de cómo importa quien lo usa:

| si quien lo usa escribió | se parchea |
|---|---|
| `from backend.app.datos import favorites` y llama `favorites.toggle_favorite(...)` | `backend.app.datos.favorites.toggle_favorite` |
| `from backend.app.datos.favorites import toggle_favorite` | `<módulo que lo usa>.toggle_favorite` |

Y para que el `patch` aplique con la PRIMERA forma, el servicio tiene que llamarla como ATRIBUTO del módulo
(`from backend.app.datos import favorites` … `favorites.toggle_favorite(...)`). Con
`from backend.app.datos.favorites import toggle_favorite` el servicio se queda con su propia
referencia, el mock no se aplica, la consulta va a la base de verdad y el rojo no se parece a
su causa.

**Sin librerías de diseño.** Ni Tailwind, ni Bootstrap, ni componentes de terceros: el CSS
es propio y en SCSS. El gate lo verifica (`sin librerías de diseño`), así que agregarlo da
rojo.

Cualquier otra cosa —incluida una que te parezca obvia— es una dependencia nueva: pará y
decilo en la respuesta. Si la tarea no se puede hacer sin ella, es un `IMPOSIBLE:` legítimo
y no te lo contamos como error.

## Lo que ya está decidido y no se rediscute

- **Un módulo de `rutas/` expone un `router` de FastAPI y nada más.** No importa
  `backend/app/main.py` ni lo modifica: `main.py` descubre los routers de `rutas/` y los
  monta solo. Si seis tareas tuvieran que agregar su `include_router`, seis tareas
  editarían el mismo archivo y el paralelismo del plan se cae.

- **Las claves se hashean con `hashlib.scrypt`**, de la biblioteca estándar. No `passlib`,
  no `bcrypt`, no `argon2`: está cerrado en `PLAN.md` desde G0. Un agente ya intentó
  `passlib` y la tarea se cayó por una dependencia que nadie declaró.
- **Precios en centavos, entero.** Nada de flotantes para dinero.
- **Esquema de tablas**: el de `PLAN.md`, tal cual. Si una tarea necesita una columna que
  no está, eso es un cambio de plan: pará y decilo.
- **Errores de la API**: una ruta levanta `HTTPException(código, "mensaje")` con los códigos
  del plan y **no arma el cuerpo de la respuesta**. El `main.py` lo normaliza a
  `{"error": ...}` para toda la aplicación, y convierte el `422` de FastAPI en el `400` que
  pide el plan. Si validás a mano para esquivar el 422, estás resolviendo dos veces algo
  que ya está resuelto en un solo lugar.

## Desde dónde corren los tests

**Desde la raíz del proyecto, siempre**, los de backend y los de frontend. Así que las
rutas que un test abra se escriben desde ahí: `backend/app/datos/x.py`,
`frontend/package.json`. No `app/datos/x.py` ni `package.json`.

Vale para los dos corredores: pytest corre con la raíz como cwd, y vitest también —se le
pasa `--root frontend` en vez de entrar a la carpeta, justamente para que el cwd no cambie—.
Si un test se escribe suponiendo otro directorio, pasa donde lo escribiste y falla donde lo
juzgamos, que es la peor forma de fallar.

## Entorno

No instales nada a mano ni corras `pip` o `npm` por tu cuenta: el runner prepara el
entorno antes de lanzarte (`scripts/preparar-entorno.sh`). Tu trabajo es **declarar** la
dependencia en el manifiesto; instalarla es del método. Si el gate dice que falta un
corredor de tests, eso es un defecto nuestro: reportalo y no lo arregles vos.

## Si te toca escribir los tests de una tarea

A veces se te pide la tarea completa —implementación **y** tests— y de ese trabajo nos
quedamos **sólo con los tests**: la implementación la escribe otro agente desde cero. Así
que los tests son el entregable y tienen que ser buenos.

- Cada test tiene que **fallar** si la implementación no hace lo que dice el alcance, y
  tiene que **distinguir**: un assert que pasaría igual con el código de antes no sirve de
  nada. Nada de `assertTrue(len(x) > 0)`.
- El agrupador que te pidan: en un `.py` es una clase `class <Nombre>`; en un `.test.ts`,
  un bloque `describe('<Nombre>', ...)`.
- **Los tests corren con el directorio de trabajo en la RAÍZ del proyecto**, no en la
  carpeta del archivo de test. Toda ruta que abras se escribe desde ahí:
  `backend/app/x.py`, `frontend/package.json`. Nunca `package.json` ni `../package.json`.
- Si para verificar algo necesitás un archivo de prueba —un módulo de ejemplo, un fixture
  en disco—, creálo **dentro** del test y borralo en un `finally`. No lo agregues al repo:
  cualquier archivo que quede cae fuera del alcance de la tarea.
- Antes de decir que terminaste, corré la suite con el comando que te indiquen y mostrá su
  salida real. Si tu test no pasa contra tu propia implementación, uno de los dos está mal
  y lo arreglás vos.

## Antes de decir que terminaste

1. Corré `bash scripts/gate.sh` y mostrá la **salida real**, sin resumirla.
2. Si el gate está rojo, no digas que terminaste. Arreglalo o explicá por qué no podés.
3. Cerrá con un resumen de 3 líneas: qué cambiaste, cómo lo verificaste, qué quedó pendiente.

**Nunca digas que corriste algo que no corriste.** Es la única falta que invalida
todo el trabajo: si no podemos confiar en lo que reportás, hay que revisar todo a mano.
