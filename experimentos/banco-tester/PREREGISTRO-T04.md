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

## Resultado (2026-12-04/05)

Nueve corridas, ninguna anulada por la sonda. Una corrida del control (`control-k2`) se
anuló una vez porque la sonda no contestó y se repitió, como fija la regla.

| Corrida | Aceptado | Primaria (de 13) | Intentos rechazados, juzgados igual (capturas; `inv` = no pasa con la referencia) | Motivos del rechazo final |
|---|---|---|---|---|
| mini-k1 | no, 3 intentos | 0 | 6 · inv · 5 | mutantes vivos (404 de POST, topes, `--base`) |
| mini-k2 | no, 3 intentos | 0 | 6 · 5 · 4 | mutantes vivos |
| mini-k3 | no, 3 intentos | 0 | 6 · 8 · inv | mutantes vivos; el último obliga una clave que el enunciado no declara |
| control-k1 | no | 0 | inv · inv · inv · inv · 1 | dos cortes de plataforma, un import de `datos` sin `src.`, un test que no pasa con su implementación, tres cortes por el límite de 1200 s |
| control-k2 | no, 3 intentos | 0 | 6 · inv · 3 | un test que no pasa, un archivo de base fuera del alcance, mutantes vivos |
| control-k3 | no, 3 intentos | 0 | 2 · 2 · 1 | un corte de plataforma, mutantes vivos, un import de `web` |
| qwen36-k1 | no, punto muerto | 0 | inv | no escribió el archivo |
| qwen36-k2 | no, punto muerto | 0 | (ningún archivo) | no escribió el archivo |
| qwen36-k3 | no, punto muerto | 0 | (ningún archivo) | no escribió el archivo |

### Contra la regla

Medianas de la primaria: mini 0, control 0. La diferencia es menor que 2: **empate** por
la letra de la regla. Es un empate en el piso. **Ningún modelo** consiguió que el método
le aceptara tests de T04 en tres intentos. La regla no previó ese caso, y mini **no** gana.

### Contra la predicción

- mini gana (60 %): **no se cumplió**.
- control con mediana entre 6 y 9: **no se cumplió**, dio 0. Sus intentos rechazados
  atrapan entre 1 y 6.
- el exploratorio repite el punto muerto en al menos 1 de 3 (50 %): **se cumplió en 3 de 3**.
  Los logs de Qwen3.6 pesan unos 64 KB y terminan a mitad de línea: escribía el archivo como
  texto y no con la herramienta, y se cortó cerca del tope de 16 000 tokens de salida que le
  da `config/candidatos.json`. Es en parte la configuración del brazo, no sólo el modelo.

### Qué dice y qué no

- **Dice:** con lo medido, **no hay evidencia para cambiar el tester**. La ventaja de mini en
  T05 (2 de 2 aceptadas, 5 de 5) no se repite en T04. En lo secundario —qué atrapan los
  intentos rechazados— mini queda arriba: su mejor intento por corrida atrapa 6, 6 y 8,
  contra 1, 6 y 2 del control. Pero ninguno llega al método.
- **Dice, del método:** el gate rechazó con razón. Clasificados a mano, los sobrevivientes
  son casi todos requisitos del contrato que los tests no verifican: el 404 para un POST a
  otra ruta, los topes de largo y precio, `--base`. Una minoría son ramas que el modelo
  inventó en su implementación descartable, como el chequeo de `Content-Type`, que el
  enunciado no pide: es la misma pregunta de diseño que dejó abierta la criba. Coincide con
  el piloto 8, donde los tests de T04 necesitaron una recuperación a mano.
- **No dice:** que T04 sea imposible para un modelo chico. Dice que no lo logran en tres
  intentos con este pedido. Si se le da más intentos, o si se parte la tarea, es otra
  pregunta y necesita otro pre-registro.

## Pre-registro de la tanda 4 (2026-12-05), escrito antes de correrla

**Por qué.** Tres revisores independientes encontraron que el reintento de la etapa de
tests no le servía al agente (T33, `82b8893`), y uno señaló que esta tanda no tenía techo:
sin un modelo grande no se distingue «los chicos no pueden» de «el gate no deja pasar a
nadie». El usuario autorizó usar Luna como brazo de techo.

**Qué cambia.** Sólo el instrumento: T33 aplicado. Mismo ítem, misma base `146338b`, mismo
juez. Brazos, k = 3 cada uno: control (`f5d76140`), mini (`openai/gpt-5.4-mini`) y techo
(`openai/gpt-6-luna`). El exploratorio Qwen3.6 no se repite.

**Preguntas y reglas, fijadas ahora:**

1. **¿T33 ayuda?** Se compara cada brazo contra sí mismo en la tanda 3. Ayuda si sube la
   cantidad de corridas aceptadas, o si en las corridas que se reanudan los sobrevivientes
   bajan entre intentos. En la tanda 3 bajaron en 1 de 6 secuencias de mutación.
2. **¿El gate deja pasar a alguien?** Si Luna queda 0 de 3 aceptadas, el cuello está en el
   gate o en el enunciado, no en el tester. Si Luna llega a 2 o más de 3, el gate es
   alcanzable y el cuello son los modelos chicos.
3. **mini contra el control:** la misma regla de arriba (mediana de la primaria, margen 2).

**Predicción.** Luna 2 o más de 3 aceptadas (65 %). Con T33, mini al menos 1 de 3 (50 %).
El control sigue en 0 de 3 (70 %).
