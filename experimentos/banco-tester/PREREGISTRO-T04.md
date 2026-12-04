# Pre-registro — segunda tanda del autor de tests: k = 3 sobre T04

Escrito el 2026-12-04, **antes** de lanzar ningún brazo. Es la segunda tanda que pide la
regla de `PREREGISTRO.md`: gpt-5.4-mini pasó la criba de T05 y no se cambia el equipo con un
solo ítem. El resultado va abajo, en un commit posterior; lo que cambie después de este
commit va como desvío, con fecha y motivo.

## Pregunta

En otro ítem y con tres corridas por brazo, ¿gpt-5.4-mini sigue escribiendo tests que el
método acepta y que atrapan los defectos que el enunciado nombra, y lo hace mejor que el
tester de hoy?

## El ítem y el juez

- **Ítem:** T04 del piloto 8 (`tareas/T04-web-avisos.md`, publicar y listar avisos por
  HTTP), desde el commit `146338b` del catálogo: enunciado final, `src/web.py` todavía en T01
  y sin `tests/test_web_avisos.py`. Es otro tipo de tarea que T05: HTTP y validación de
  formulario, no SQL.
- **Juez:** `juzgar.py --item T04`. Corre el test aceptado contra `src/web.py` reemplazado por
  catorce implementaciones de `T04/`, escritas antes de correr ningún brazo:

| Variante | El defecto (todo lo demás es la referencia) |
|---|---|
| `referencia` | ninguno |
| `previa` | la de T01: sin POST, sin base |
| `sin_recorte` | no recorta título ni descripción |
| `campo_repetido` | acepta un campo con dos valores |
| `titulo_sin_tope` | acepta un título de más de 100 caracteres |
| `descripcion_sin_tope` | acepta una descripción de más de 1000 |
| `digitos_unicode` | acepta dígitos que no son ASCII (`١٢`) |
| `precio_sin_tope` | acepta precios de más de 999999999 |
| `reinicio_borra` | borra la base al crear el servidor |
| `post_cualquier_ruta` | publica en cualquier ruta, no sólo `/avisos` |
| `error_cambia_listado` | un rechazo agrega un aviso |
| `cli_sin_base` | la CLI ignora `--base` |
| `sin_redireccion` | contesta 200 en vez de 303 con `Location: /` |
| `ceros_largos` | un precio de miles de ceros (que vale 0) tira el servidor |

  Cada variante es un defecto contra una frase del enunciado. `tests_oraculo.py` prueba que
  ninguna es equivalente a la referencia: pasa con ella y atrapa las 13.

  `ceros_largos` es un defecto que tuvo **mi** primera referencia: los tests del piloto lo
  atraparon al validar el juez, antes de este commit. Se corrigió la referencia y el
  defecto quedó como variante.

  Contra los tests del piloto 8 para T04 el juez da: válido, 11 de 13 (no atrapa
  `sin_recorte` ni `descripcion_sin_tope`). **No son una línea de base del tester**: esos
  tests pasaron por una recuperación a mano en el piloto (commits `db13410` y `4e84dd2`).

## Brazos

Tres corridas por brazo de `MODELO_TESTS=<m> escribir-tests.sh T04`, con los valores por
omisión, cada corrida en su propio clon.

| Brazo | Modelo | Papel |
|---|---|---|
| control | `colabhive/f5d76140` Qwen3-Coder-30B-A3B, config global | el tester de hoy |
| mini | `openai/gpt-5.4-mini` | el que pasó la criba |
| exploratorio | `colabhive/23528908` Qwen3.6-35B-A3B, con `config/candidatos.json` | el mejor test de ColabHive en la criba; **no** pasó la criba (punto muerto), así que no entra en la regla de decisión: se mide para saber si el punto muerto se repite |

Los brazos de ColabHive corren **de a uno** (calentar un modelo desaloja a otro): las tres
del control, después las tres del exploratorio. Cada corrida de ColabHive pasa antes por la
sonda «Decí hola» del corredor. Las de mini corren al lado, porque no comparten plataforma.

## Métrica y regla

- **Primaria, por corrida:** cuántas de las 13 variantes atrapa el test, contando 0 si el
  método no lo aceptó o si no es válido.
- **Secundarias:** aceptado y en qué intento; motivo de cada rechazo; minutos de reloj.
- **Regla, fijada ahora**, sobre las medianas de las tres corridas:
  - **mini gana** si sus 3 corridas son aceptadas y válidas, y su mediana supera a la del
    control por 2 o más. Entonces la recomendación es pasar el tester a gpt-5.4-mini; la
    decisión de cambiar `opencode.json` es del usuario.
  - **empate** si la diferencia de medianas es menor que 2. Con T05 a favor de mini, la
    recomendación queda en «mini es mejor en tareas con un requisito que el modelo chico
    saltea», no en un cambio general.
  - **mini pierde** en cualquier otro caso.
- **Validez del juez:** si un test no pasa con la referencia, se lee a mano. Si la
  referencia contradice el enunciado, se corrige la referencia, se rejuzga **todo** y se
  publica como desvío. Si el test pide algo que el enunciado no pide, la corrida cuenta 0.

## Qué anula una corrida

Lo mismo que en la criba: el modelo nunca contestó (sonda sin respuesta), error del
proveedor visible en el log, o edición de `scripts/` en vuelo. Una corrida anulada se
repite una vez; si vuelve a anularse, queda anulada y se publica.

## Predicción

mini gana (60 %). El control queda con mediana entre 6 y 9 de 13: prueba los caminos
felices y los rechazos obvios, y saltea `sin_recorte`, `ceros_largos` y `reinicio_borra`.
El exploratorio repite el punto muerto en al menos 1 de 3 corridas (50 %).
