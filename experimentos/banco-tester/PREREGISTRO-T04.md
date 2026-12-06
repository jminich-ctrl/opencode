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

## Resultado de la tanda 4 (2026-12-05)

| Brazo | Aceptadas por el método | Válidas contra la referencia | Cuenta |
|---|---|---|---|
| Luna | 1 de 3 (k3) | 0: exige 400 para `Content-Type: text/plain` | **0 de 3** |
| mini | 1 de 3 (k2) | 0: exige 400 para un campo extra `extra=sobra` | **0 de 3** |
| control | 0 de 3 | — | **0 de 3** |

**El control casi no corrió limpio.** k1 y k2 se anularon dos veces cada una por plataforma:
la sonda no contestó después de calentar 1212 a 1216 s. k3 se anuló una vez y corrió en la
repetición, con un intento cortado por la plataforma («upstream stream ended without a complete
EOS handshake»). Además, **el `juez.json` de control-k3 lo escribí a mano**: edité `correr.sh`
(la sonda de NVIDIA de la tanda 5) mientras esa corrida lo estaba ejecutando, bash leyó el
archivo corrido y el final del script dio error de sintaxis. `tests.log` dice «los tests no se
aceptan después de 3 intento(s)», y eso es lo que el script habría escrito.

**Juicio secundario, sacando el método que inventa contrato:** Luna captura 11 de 13 (12 si
se conserva el chequeo de 404 que vivía en el mismo método) y mini captura 5 de 13. Los intentos
rechazados de control-k3, juzgados: válido 6, válido 6, válido 2.

**Contra las preguntas:**

1. **¿T33 ayuda? Sí.** En la tanda 3 ninguna corrida se reanudó (0 de 9 logs). Acá se reanudan,
   los sobrevivientes bajan (Luna 4 → 1 → 1, mini 17 → 2) y aparecen las dos primeras aceptadas
   de T04.
2. **¿El gate deja pasar a alguien? Sí, pero tests inválidos.** Luna pasa el gate 1 de 3, con
   un test que inventa contrato. Por la regla fijada ninguna de las dos aceptadas cuenta.
   **Es un falso verde del método:** el cruce de contrato no detectó un requisito que el
   enunciado no tiene. Con el método congelado, se anota y no se arregla.
3. **mini contra el control:** 0 contra 0. Empate.

**Predicciones.** Luna 2 o más de 3: falló (65 % asignado). mini al menos 1 de 3: falló en la
cuenta válida, aunque acertó en la cruda. Control 0 de 3: acertó (70 %).

## Pre-registro de la tanda 5 (2026-12-05), escrito antes de correrla

**Por qué.** ColabHive tarda hasta 25 minutos en servir un modelo y anula la mitad de las
corridas: en la tanda 4 el control se anuló una vez en cada una de sus tres corridas. El
usuario pidió seguir afinando el método con los modelos gratuitos de NVIDIA build, para no
cargar ColabHive. El método sigue congelado en `82b8893`: esta tanda mide, no arregla.

**La analogía, y su límite.** NVIDIA no sirve ni Qwen, ni Devstral, ni gpt-oss. El par de cada
modelo de ColabHive se elige **por clase de tamaño**, no por pesos, así que un resultado de
acá **no** dice nada directo sobre el `f5d76140` del equipo:

| Brazo | Modelo en NVIDIA | Par en ColabHive |
|---|---|---|
| lightning | `nvidia/nemotron-3.5-lightning-30b-a3b` | Qwen3-Coder-30B-A3B (el control, ejecutor y tester del equipo) |
| nano | `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` | Qwen3.6 / Qwen4-35B-A3B (razonadores de la misma clase) |
| super | `nvidia/nemotron-3.5-super-vl-120b-a12b` | Nemotron-3-Super-120B-A12B y gpt-oss-120b |
| laguna | `poolside/laguna-xs-2.1` | Devstral-Small-2-24B (modelo chico de código) |

Sondeados el 2026-12-05 con un «hola» y una llamada a herramienta: los cuatro contestan las dos
cosas en menos de 5 s. Quedaron fuera porque no contestaron en 120 s o dieron 503: GLM-5.3-flash,
MiniMax-M3.1-flash y Kimi-K3.1-pro. Gemma-3 dio 404. Config: `config/nvidia.json`, fuera del
repo, con los mismos límites que `qwen-ajustado.json` (contexto 120 000, salida 16 000). La
config global de OpenCode no se toca.

**Qué no cambia.** Mismo ítem, misma base `146338b`, mismo juez, mismo instrumento
(`82b8893`), k = 3 por brazo. Los cuatro carriles corren en paralelo.

**Anulación.** La misma regla de antes, con sonda propia antes de cada corrida. Además, si el
log de un intento muestra un 429 o un 503 de NVIDIA, la corrida se anula por plataforma: es la
cuota gratuita, no el modelo. Se repite una vez, como siempre.

**Preguntas y reglas, fijadas ahora:**

1. **¿Algún modelo gratuito llega a tests aceptados y válidos?** Una aceptada cuenta sólo si
   pasa contra la referencia, como en la tanda 4: dos aceptadas que inventaron contrato
   contaron 0.
2. **¿La analogía se sostiene?** lightning se compara con el control en los intentos
   rechazados que se juzgaron en las tanda 3 y 4: válidos y capturas. Si lightning queda dentro
   del rango del control, sirve como sustituto barato para afinar. Si no, se publica que no
   sirve. Con el control casi todo anulado, esta comparación es débil y se dice así.
3. **¿El tamaño importa dentro de NVIDIA?** super contra lightning, con la regla de las
   tandas anteriores: mediana de la primaria, margen 2.

**Predicción.** Los tres chicos (lightning, nano y laguna) quedan en 0 de 3 aceptadas válidas
(60 %). super llega al menos a 1 de 3 válidas (30 %). Al menos una corrida se anula por cuota
(50 %).

## Resultado de la tanda 5 (2026-12-05)

Las 12 corridas se corrieron en paralelo entre las 12:54 y las 14:32 UTC. Ninguna se anuló:
no hubo un solo 429 ni un 503. Duraron de 22 s a 37 min, contra los 25 minutos que tarda
ColabHive solo en servir el modelo.

| Brazo | Aceptadas por el método | Válidas | Primaria (capturas de 13) | Cómo terminaron las rechazadas |
|---|---|---|---|---|
| lightning | 2 de 3 (k1, k3) | 1 (k3) | 0 · 0 · **5** | k1 inválida: exige 400 para un campo extra; k2 punto muerto por mutación |
| nano | 0 de 3 | — | 0 · 0 · 0 | k1 punto muerto; k2 y k3 permiso denegado |
| super | 0 de 3 | — | 0 · 0 · 0 | las tres por permiso denegado |
| laguna | 0 de 3 | — | 0 · 0 · 0 | k1 y k2 punto muerto; k3 permiso denegado |

**El primer test de T04 aceptado y válido.** Es el de lightning-k3, y es flojo: atrapa 5 de 13
variantes. **No atrapa `reinicio_borra`**, y la persistencia es uno de los tres requisitos del
encargo. Tampoco atrapa `error_cambia_listado`. El gate lo aceptó igual: la mutación mide si
el test nota los cambios en la implementación que escribió el propio agente, no si cubre el
contrato. Es un defecto del método, y se anota.

**Contra las preguntas:**

1. **¿Algún modelo gratuito llega a tests aceptados y válidos?** Sí, uno: lightning, en 1 de 3
   corridas.
2. **¿La analogía se sostiene?** Sólo en parte. En calidad de intento, sí: juzgados contra la
   referencia, los intentos rechazados válidos de lightning capturan 4 a 6 y los del control,
   en las tandas 3 y 4, 1 a 6. En conversión, no: lightning pasó el gate 2 de 3 veces y el
   control 0 de 4 corridas, pero con n tan chico eso puede ser ruido. **Y los otros tres
   brazos no se parecen al control en algo que importa:** 6 de sus 9 corridas terminaron
   porque el modelo quiso leer fuera de su worktree (`metodo-agentes/scripts/` vía la variable
   `AGENTES`, una carpeta de arriba, `fallidos-T04/`). En las tandas 3 y 4 eso no pasó ni una
   vez, con ningún modelo. Lightning tampoco lo hizo.
3. **¿El tamaño importa dentro de NVIDIA?** super contra lightning: medianas 0 y 0. Empate.
   super no llegó a mostrar nada: dos de sus tres corridas murieron en el primer intento, por
   curiosear el método que lo juzga.

**Fallas de plataforma que la regla no anula.** Tres intentos se perdieron por la plataforma:
un corte de stream «sin EOS» en super-k1 y dos 500 en nano-k1 y laguna-k2. La regla nombraba
sólo 429 y 503, así que esas corridas cuentan como rechazadas. El intento cortado de super-k1
traía tests e implementación, y juzgado aparte también es inválido: inventa el mismo «campo
extra → 400».

**Hallazgos para anotar, sin arreglar (el método sigue congelado):**

- **El enunciado de T04 es ambiguo.** «Requiere exactamente un valor para cada campo:
  `titulo`, `descripcion` y `precio_centavos`» lo leyeron como «exactamente esos campos» tres
  modelos independientes en cuatro tests: mini (tanda 4), lightning-k1 y super-k1. La
  referencia acepta campos extra. Puede que el defecto sea del ítem y no de los modelos. El ítem
  no se cambia a mitad de la serie.
- **Una sola lectura fuera del worktree, denegada, mata la corrida entera.** El método trata
  ese rechazo como «reintentar vuelve a pedir lo mismo» y no gasta los otros intentos. Con los
  modelos que exploran, eso decide el resultado.
- **El gate acepta tests que no cubren un requisito del encargo** (el caso de lightning-k3).

**Predicciones.** Los tres chicos en 0 de 3 válidas: falló, lightning sacó 1 (60 % asignado).
super al menos 1 de 3: falló (30 %). Al menos una anulación por cuota: falló (50 %); la cuota
gratuita no se notó con cuatro carriles en paralelo.

**Para seguir afinando con NVIDIA:** lightning es el único par que se comporta como el control
en lo que se pudo medir, y corre en minutos en vez de esperar 25. Los otros tres no sirven como
sustitutos mientras el método corte la corrida por una lectura curiosa.

## Pre-registro de la tanda 6 (2026-12-05), escrito antes de correrla

**Por qué.** El usuario levantó el congelamiento («arreglá todo»). Desde la tanda 5 cambiaron
tres cosas:

- **T34** (`5aa7236`): la lectura fuera del worktree reintenta.
- **T35** (`5aa7236`): un test por ítem del contrato.
- **El enunciado de T04, v2:** base `487bda2` en la rama `banco/T04-v2` del catálogo. Aclara el
  Content-Type, los campos de más y el reinicio. La referencia, las 13 variantes y el juez no
  cambian, porque el comportamiento pedido es el mismo.

**Límite declarado.** Las tres cambian juntas, así que esta tanda mide el paquete y no
atribuye el efecto a cada arreglo por separado.

**Diseño.** Los mismos cuatro brazos de NVIDIA de la tanda 5 (lightning, nano, super y laguna),
k = 3, en paralelo. La anulación cambia respecto de la tanda 5: también anula un corte que el
método clasifique como de plataforma (un 500 o un stream sin EOS), porque la tanda 5 mostró que
la regla de 429 y 503 se quedaba corta. El arnés ahora los cuenta en `tiempos.txt`.

**Preguntas y reglas, fijadas ahora:**

1. **¿Suben las aceptadas válidas?** En la tanda 5 fueron 1 de 12. Suben si son 3 o más de 12.
2. **¿Desaparecen las muertes por lectura de afuera?** En la tanda 5 terminaron así 6 de 12
   corridas. Desaparecen si terminan así 1 o ninguna.
3. **¿Los tests aceptados cubren el reinicio?** Toda aceptada válida tiene que atrapar
   `reinicio_borra`.

**Predicción.** 3 o más aceptadas válidas (45 %). 1 o ninguna corrida muerta por lectura de
afuera (70 %). Todas las válidas atrapan `reinicio_borra` (75 %). La primaria mediana de
lightning sube de 0 a 1 o más (40 %).

### Tanda 6, brazos de API (agregados el 2026-12-05, antes de lanzarlos)

El usuario pidió sumar los modelos por API: mini (`openai/gpt-5.4-mini`) y Luna
(`openai/gpt-6-luna`), con k = 3, el mismo método (`5aa7236`) y la misma base v2. Se comparan
contra sí mismos en la tanda 4, donde cada uno pasó el gate 1 de 3 con un test inválido.

**Predicción.** Luna saca 2 o más de 3 aceptadas válidas (55 %). mini saca 1 o más (45 %).
Toda aceptada válida atrapa `reinicio_borra` (75 %, la misma predicción que la de NVIDIA).

## Resultado de la tanda 6 (2026-12-06)

Método en `5aa7236` (T34 y T35), enunciado v2 (`487bda2`). Capturas de 13; «acept.» es lo
que dijo el gate y «válido» lo que dice `juzgar.py`.

| brazo | k1 | k2 | k3 |
|---|---|---|---|
| mini (API) | acept., válido, 12 | acept., válido, 12 | acept., **inválido** (usa `servidor.ruta_bd`, que el contrato no declara) |
| Luna (API) | rechazado | rechazado | rechazado |
| lightning | rechazado (2 cuelgues, matados a mano) | rechazado | **anulada**: colgada 17 h |
| nano | rechazado (lecturas fuera del worktree) | rechazado (ídem) | rechazado |
| super | rechazado | rechazado | rechazado |
| laguna | rechazado | rechazado | rechazado |

**Auditoría de los rechazos** (cada intento conservado, juzgado contra la referencia y las 13
variantes; script y filas en `prueba-clasificados-metodo/fase2a-ta-20261205/` (`juzgar_todo.sh`, `auditoria-rechazos.tsv`)): en esta
tanda el gate tiró **6 intentos válidos con 10 a 13 capturas**: Luna-k2 con **13/13** y con
12, Luna-k3 con 12, Luna-k1 con 11, y los primeros intentos de mini-k1 (12) y mini-k2 (10).
El 13/13 de Luna cayó por el falso rojo del cruce de contrato que arregla T36. En las tandas 4
y 5 el gate había tirado 12 intentos válidos más (uno de Luna con 12/13).

Predicciones de la tanda 6:
- NVIDIA ≥ 3/12 válidos (45 %): **no** (0).
- ≤ 1 muerte por permiso (70 %): **no** (nano, las tres).
- Los válidos atrapan `reinicio_borra` (75 %): **sí** (los dos de mini).
- Mediana de lightning ≥ 1 (40 %): **no**.
- Luna ≥ 2/3 válidos aceptados (55 %): **no** (0; sus rechazos eran válidos).
- mini ≥ 1 (45 %): **sí** (2).

**Qué dice:** el gate de la etapa de tests es el que falla, no el autor: rechazó los mejores
tests que se midieron y aceptó uno inválido. Es el hallazgo que motivó
`experimentos/plan-tests-del-arquitecto.md`; T36 y T37 (integrados en `6b01ba4`) arreglan
los dos defectos puntuales que se vieron acá (el falso rojo y los cuelgues), pero no el de
fondo, que es juzgar contra el borrador del propio agente.
