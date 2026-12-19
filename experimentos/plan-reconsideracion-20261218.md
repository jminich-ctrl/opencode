# Plan de reconsideración — reutilizar, medir, recién después decidir

Escrito el 2026-12-18, a pedido de Jose («arma un plan serio y revalidado, no tiremos todo lo que
hicimos, reutilicémoslo»). Sale de `reports/Arquitectura en vez de capacidad neuronal.md`. Es el
pre-registro de las fases 0 a 2, revisado por dos revisores de otra familia (al final). Lo que
cambie después de su commit se escribe como desvío, con fecha y motivo. Las fases 3 y 4 quedan
esbozadas y se pre-registran aparte cuando su condición de entrada se cumpla.

## 0. Principio: nada se tira, todo se vuelve brazo, instrumento o control

Simplificar **no** es reescribir. La arquitectura actual pasa a ser el **brazo de control A**, y
cada hipótesis se prueba como **un interruptor sobre el mismo commit**, no como un sistema nuevo:
así se mide la variable, no la reescritura.

| Lo que ya existe | Para qué se reusa |
|---|---|
| Juez reservado v2 (`juez-reservado-v2-20261210/juez.py`, sha `c374228dce641c33…`): 16 pruebas HTTP locales, sin modelos | métrica primaria de todas las fases; no se toca |
| Worktrees frenados `trabajo-T*` y parches `fallidos-T*/` de las tandas 8–16 | sujeto de la fase 0, sin gastar un token |
| `planificar.sh` + G0 (`objetar-plan.sh`) y el plan `origin/fase3` (c264414) | plan único congelado para todos los brazos |
| `escribir-tests.sh` (arquitecto TA, primera pasada) | oráculo visible, el mismo mecanismo en A y B |
| `gate.sh` + `mutar.py` | en A, barrera; en B, la misma salida guardada como **señal** |
| `experimentos/arnes_minimo.sh` | contexto descriptivo (tanda 7); no es comparador (ver §1) |
| `lanzar.sh` de la tanda 16 (U1/U2 en paralelo, `caffeinate`, olas, `AG` congelado) | lanzador de los pares A/B, versionado con sha |
| `durmio_desde` + detección de plataforma (d5d88a4, 1c3881e) | criterio objetivo para anular corridas |
| `_atribucion.py`, `reparto_por_causa.py` | clasificar por qué frenó cada unidad |
| `huella_instrumento` (`_comun.sh`) y `_estadistica.py` | manifiesto de ejecución y análisis |
| La disciplina: pre-registro, brazo nulo, pares discriminantes, G2 de otra familia | sin cambios |

Regla durante todo el plan: **no se agrega ningún chequeo `[C*]` nuevo**. Un arreglo de
plataforma sí entra, con su test, porque no cambia veredictos sobre el código; si entra durante
la fase 2, entra en los dos brazos a la vez y se anota como desvío.

## 1. Revalidación del informe antes de usarlo

El informe lo sintetizó un agente sobre notas de otros agentes. Antes de decidir con él:

- **Corrección [Medido]: el techo L no es un par limpio.** En la tanda 7 el arnés mínimo usó de
  ejecutor a Ultra (LU) y a Super VL (LS), no a Lightning (`preregistro-tanda7-L.md`, «Diseño»).
  Su 4/16 contra el 2/16 del método mezcla «cadena simple» con «ejecutor grande». No hay todavía
  **ninguna** corrida con cadena simple y ejecutor chico; la fase 2 es la que la produce. La
  tanda 7 queda como contexto descriptivo, no como techo ni como ancla del tamaño de efecto.
- **Confirmado [Medido]:** hay 25 `trabajo-T*` en las corridas válidas de las tandas 8–16 (sin
  `anuladas/` ni las cortadas por apagado); en 19 el ejecutor dejó cambios sin commitear en `src/`
  sobre el commit «tests de TNN (arquitecto)». El código que el gate frenó está ahí tal cual.
  El inventario de `rejuzgar_frenados.py --solo-inventario`, corrido antes del commit y sin
  juzgar nada, da: E1 19, E2 0, E3 6, corridas sin `trabajo-T*` 21, excluidas 12 (en las tandas
  8 y 9 el juez se corrió sobre `proyecto/`, que no tiene `integrado/`; el script usa ése).
- **Pendiente, paso R de la fase 0:** rederivar «mediana 2/16 en 42 corridas» y «76 % de las
  detenciones en la maquinaria» con un script versionado. Si una cifra no reproduce, se corrige el
  informe antes de la fase 2.

## Fase 0 — re-juzgar lo que el gate frenó (exploratoria, sin modelos, ~1 día)

La fase 0 es **exploratoria**: orienta, no confirma. Sus proporciones se reportan con intervalo
de Wilson al 95 %, y con unas 19 unidades una sola mueve la cuenta ~5 puntos. Ninguna rama de la
fase 0 cambia el diseño de la fase 2, que está fijado abajo; sólo cambia **qué se escribe en el
informe** y qué fase se prioriza después.

**Entorno.** El `python3` del sistema y el `correr-suite.sh` que trae cada proyecto, los mismos
que usó la corrida. El juez es local. Cero llamadas a modelos; si un paso necesitara una, se para
y se anota.

**Universo y estratos.** El script lista toda corrida de las tandas 8–16 con su destino, con
cuentas (testigo con números):

| Estrato | Criterio objetivo | Qué se mide |
|---|---|---|
| E1 — ejecutor terminó, gate frenó | `trabajo-T*` con cambios en `src/` y un bloque `GATE ROJO` en su `.tarea.log` sin un corte (`cortado por tiempo`, `⊘` de plataforma, `AI_APICallError`) después | M1, M2, M3 |
| E2 — código parcial | cambios en `src/` y, después del último `GATE ROJO` o sin ninguno, un corte | M1, M3, aparte |
| E3 — freno antes del ejecutor | sin cambios en `src/` | sólo M2 |
| Excluidas | `anuladas/`, cortadas por apagado, sin `juez.txt` | se listan con su motivo |

**Medidas por unidad.** Todas se toman sobre una **copia** del worktree (`cp -R` a la carpeta de
la fase), nunca sobre el original. Se registra el sha del árbol antes y después.

1. **M1 — oráculo visible:** el test del arquitecto de esa tarea (el del commit «tests de TNN»),
   corrido con `bash scripts/correr-suite.sh <archivo>::<Clase>`. Verde o rojo.
2. **M2 — motivo del freno:** las secciones del gate (`── 1. Tests`, `── 4b. ¿Los tests
   distinguen ESTA implementación?`, …) que tienen una línea `✗` en el **último** bloque
   `GATE ROJO` del `.tarea.log` del worktree. Es la salida del gate tal cual, sin reinterpretarla.
   Aparte, el motivo con que `corrida.log` cerró la tarea (`punto muerto —`, `queda roja`),
   clasificado con `_atribucion.py`, para ver si la vuelta al arquitecto cambió el destino.
3. **M3 — cambio en el juez, por requisito:** `juez.py` sobre la copia contra `juez.py` sobre el
   `integrado/` de la misma corrida, comparando el conjunto de los ✓. Categorías excluyentes:
   **solo gana**, **solo pierde**, **mixta**, **sin cambio**. Una **regresión** es cualquier
   requisito perdido, sea cual sea el neto.

**Revalidación del instrumento, antes de contar nada.**

- **Reproducción:** `juez.py` sobre cada `integrado/` tiene que dar el mismo conjunto de ✓ que su
  `juez.txt`. La corrida que no reproduce se excluye y se dice; si no reproducen más de dos, se
  para la fase: derivó el juez o el entorno.
- **Brazo nulo:** en otra copia, cada archivo de `src/` cambiado se reemplaza por
  `git show HEAD:<archivo>` leído del worktree original (el worktree comparte metadatos con su
  repo, así que en la copia no se corre ningún comando de git que escriba) y se borran los no
  versionados de `src/` que creó el ejecutor, con la lista guardada. El juez tiene que dar el conjunto
  del integrado. Si una unidad no lo da, sale de M3 y se cuenta; si fallan más de dos, se para.
- **Sensibilidad por requisito:** en copias de integrados donde T05, T06a y T06b se integraron,
  revertir los archivos de esa tarea (dos corridas por tarea). Tienen que caer **los requisitos que
  el mapa le asigna a esa tarea** (el mapa se hace en este paso; ver fase 1.2), no sólo el neto. Si
  una tarea no hace caer ninguno de los suyos, M3 no se lee para esa tarea.

**Predicciones [Hipótesis], fijadas ahora.**

1. En E1, al menos 1/3 de las unidades da M1 verde: el código pasaba el oráculo visible.
2. En E1, al menos 1/4 de las unidades es **solo gana**.
3. En E1, las unidades con regresión (solo pierde + mixta) son menos que las **solo gana**.

**Qué se escribe según el resultado** (tabla completa; la fila se elige mecánicamente):

| 1 | 2 | 3 | Lectura |
|---|---|---|---|
| sí | sí | sí | El gate frena código que el juez premia y casi nunca una regresión: H1 gana apoyo exploratorio |
| sí | sí | no | El gate frena código útil **y** regresiones reales: la mutación tiene valor de barrera; la fase 2 decide el balance |
| sí | no | — | El código pasa tests visibles que el juez no premia: el oráculo del arquitecto no se alinea con el encargo; la capa de especificación pasa adelante de H1 |
| no | — | — | El código frenado tampoco pasaba el test del arquitecto: el cuello es el ejecutor; H1 se debilita y se pre-registra aparte una prueba de ejecutor más grande |

**Paso R.** `experimentos/rederivar_informe.py` lee `juez.txt` y `corrida.log` de las tandas 8–15
y emite la mediana, el reparto por causa y el número de corridas, que se comparan con el informe.

## Fase 1 — un plan, un juez, un mapa (1–2 días)

1. **Corregir el defecto (b) de T06a** en el plan `origin/fase3` (c264414): su contrato no
   declara la compatibilidad con `tests/test_vistas.py`.
   - Lo escribe Claude haciendo de Jose. El diff textual exacto, con su sha, va a este archivo
     como desvío **antes** de congelar.
   - Prueba ejecutable con su par discriminante: correr `tests/test_vistas.py` contra la
     implementación de referencia que el arquitecto escribe para T06a. Con el plan **sin corregir**
     (el de la tanda 16, que queda guardado) tiene que aparecer al menos una falla que no estaba en
     la línea base; con el plan corregido, ninguna. Comando, línea base y salida esperada se fijan
     en el desvío. Si con el plan viejo no falla, la prueba no detecta el defecto y no se usa.
   - Además, `validar-plan.py` y `coherencia.py` en verde.
2. **Mapa requisito → tarea**, para medir falsos verdes. Lo hacen dos anotadores independientes:
   Claude, desde `NOTAS.md` del juez y `PLAN.md`, y Super VL con la misma instrucción y sin ver el
   mapa de Claude. Se reporta el acuerdo; los desacuerdos los resuelve la tabla «Test ↔ frase» de
   `NOTAS.md` y, si ella no alcanza, el requisito queda «sin tarea» y sale de la métrica. El mapa
   se congela con sha antes de la primera corrida de la fase 2.
3. **Congelar:** worktree `metodo-<commit>` del método, `lanzar.sh`, el plan corregido, el juez y
   el mapa, con sus sha256 en el pre-registro de la tanda. `lanzar.sh` verifica los sha al
   arrancar cada ola y aborta si no coinciden.

## Fase 2 — A contra B, con el mismo ejecutor chico (confirmatoria)

**Pregunta (H1).** Con el mismo plan, el mismo mecanismo de oráculo visible, el mismo ejecutor y
los mismos topes, ¿quitarle a la mutación el poder de frenar sube los requisitos del juez sin subir
los falsos verdes?

**Brazos, sobre el mismo commit del método** (que incluye el arreglo del sueño, así que vale igual
para los dos):

- **A — actual.** El método tal cual.
- **B — mutación como señal.** Un solo interruptor nuevo, `MUTACION=senal`. `gate.sh` corre
  `mutar.py` igual, guarda los mutantes vivos en disco y los imprime, pero esa sección no pone el
  gate en rojo; por eso no hay vuelta al arquitecto por mutantes. Todo lo demás —suite completa,
  alcance, línea base, integración, reintentos— es el código de A.
- El interruptor entra con su par de tests (con `senal`, un mutante vivo deja el gate verde y su
  informe en disco; sin el interruptor, el mismo caso da rojo) y la suite completa en verde.

**Manifiesto de ejecución, igual en los dos brazos.** Ejecutor Nemotron 3.5 Lightning 30B-A3B (`nvidia/nemotron-3.5-lightning-30b-a3b`)
por opencode con la copia de configuración `OPENCODE_CONFIG` congelada (sha en el pre-registro; la
temperatura y los demás parámetros son los de esa copia). Arquitecto Ultra, objetor del G0 MiniMax,
los de la tanda 16. Mismos topes por papel: `REINTENTOS`, `LIMITE_AGENTE`, `CORTES_MAX`. La API no
expone semilla: **«semilla» quiere decir ola**, o sea una ventana de tiempo. El consumo real
(minutos y tokens por papel) se registra; no se iguala, porque B por diseño llama menos al
arquitecto.

**Diseño.** 6 olas. En cada ola, un par A/B lanzado en paralelo; la asignación de A y B a U1 y U2
se alterna por ola (A en U1 en las impares). La unidad de análisis es la **ola**: 6 diferencias
pareadas d = B − A en requisitos del juez sobre 16.

**Anulación, sin mirar el brazo.** Una corrida se anula si `durmio_desde` marca un sueño dentro
de una tarea que terminó cortada, o si su último freno es de plataforma (`⊘` de plataforma, RC 142
o `AI_APICallError`). La ola anulada se repite completa, **los dos brazos**, como máximo dos veces;
después la ola queda perdida. Se registran todos los intentos y las anulaciones por brazo. Si un
brazo acumula dos anulaciones más que el otro, se informa como posible sesgo y el análisis se
repite contando las corridas anuladas con su puntaje parcial (sensibilidad).

**Poder, dicho de frente.** Con 6 olas la prueba de signos sólo es significativa con 6 de 6
(p = 0,016, una cola). Esta fase **sólo detecta un efecto grande y consistente**, del orden de B
mejor que A en todas las olas. Un efecto chico va a salir «inconcluso», y eso no es evidencia de
igualdad.

**Regla de decisión, exhaustiva y en orden** (gana la primera fila que se cumpla):

| # | Condición | Veredicto |
|---|---|---|
| 1 | Tasa de falsos verdes de B (tareas verdes en el gate con un requisito suyo rojo en el juez, sobre tareas verdes, agrupadas por corrida) supera la de A por más de 10 puntos | **H1 refutada por seguridad** |
| 2 | d < 0 en al menos 5 de 6 olas | **H1 refutada** |
| 3 | d > 0 en las 6 olas | **H1 confirmada** |
| 4 | \|mediana de d\| ≤ 1 y d < 0 en a lo sumo 1 ola | **No inferior**: B iguala con menos maquinaria. Se escribe así, no como mejora |
| 5 | cualquier otro caso | **Inconcluso**: se extiende una sola vez a 10 olas; con 10, confirma 9 de 10 (p = 0,011) y refuta 9 de 10 en contra; el resto queda inconcluso y se informa así |

El costo (minutos de agente y llamadas al arquitecto por requisito resuelto) es secundaria: se
reporta en todas las filas y no decide ninguna.

## Fase 3 — k candidatos (H2), sólo si la fase 2 da la fila 3 o 4

B más k = 4 ejecuciones independientes por tarea, con contexto limpio y elección por los tests
visibles; los mutantes vivos sólo desempatan. Primero el baseline barato de k intentos; nada de
búsqueda con estado hasta que ése gane. Pre-registro aparte.

## Fase 4 — local (H3), con hardware confirmado

**Fuera del trabajo de Claude** (Jose, 2026-12-18): el hardware local no lo gestiona Claude. La
premisa local queda sin probar y se dice así; lo que sigue de esta fase queda como referencia.

El ejecutor y el planificador locales en las 2×3090 necesitan saber dónde están y cómo se accede.
Hasta entonces las fases 0–2 corren con el ejecutor por API. Eso no invalida H1 ni H2, porque los
dos brazos usan el mismo ejecutor, pero la premisa local queda **sin probar** y se dice así en todo
informe hasta la fase 4. Antes del primer brazo se miden throughput, VRAM y concurrencia.

## Lo que corre mientras tanto

La tanda 16 termina con el método congelado en e72cce6 y se cierra con su pre-registro. Sus
corridas entran a la fase 0 como unidades, no como brazo A de la fase 2.

## Presupuesto y cortes

| Fase | Persona | Cómputo | Se corta si |
|---|---|---|---|
| 0 | 1 día | 0 tokens; unas horas de juez local | más de dos integrados no reproducen, o más de dos brazos nulos fallan |
| 1 | 1–2 días | una llamada de Super VL para el mapa | la prueba de T06a no discrimina el plan roto del corregido |
| 2 | 2–4 de armado + ~3–5 de corrida | 12–20 corridas, NVIDIA gratuita | más de 1/3 de las olas perdidas por plataforma: se pausa y se informa |
| 3 | 2–3 | ~4× ejecutor | la fase 2 no da la fila 3 o 4 |
| 4 | 4–9 | 120–250 GPU-h | sin acceso a las 3090 |

## G2 del plan

Ultra, el revisor de siempre, se cortó dos veces por tiempo de lectura (~960 s), el mismo síntoma
que esa tarde frenaba a la tanda 16. Revisaron dos de otra familia: Super VL (93 s, 12 hallazgos) y
MiniMax M3.1 Flash (612 s, 12 hallazgos). Respuestas guardadas en la carpeta de la fase 0.

**Aceptados** (el plan de arriba ya los incorpora):

- *Los «36 pares cruzados» no existen* (los dos): eran las 6 × 6 comparaciones dependientes. Ahora
  la unidad es la ola, con 6 diferencias pareadas.
- *Sin poder declarado* (los dos): se dice cuál es el único resultado significativo con 6 olas y
  se pre-registra la extensión única a 10.
- *La regla de empate le daba la victoria a B* (Super VL) y *la regla no era exhaustiva* (MiniMax):
  tabla en orden con no inferioridad definida y «inconcluso» explícito.
- *Ejecutor sin identificar* (los dos): manifiesto con modelo, configuración congelada, topes y la
  aclaración de que la API no da semilla.
- *El arreglo del sueño en un brazo sí y en otro no* (Super VL): los dos brazos salen del mismo
  commit.
- *Anulación sin criterio ni tope, con riesgo de desgaste diferencial* (los dos): criterio
  objetivo, repetición de la ola entera, máximo dos y análisis de sensibilidad.
- *Cambiar la predicción después de ver la fase 0* (MiniMax) y *el brazo extra sin
  pre-registro* (Super VL): la fase 0 pasa a exploratoria con una tabla que no toca la fase 2, y el
  ejecutor grande va a un pre-registro aparte.
- *«Neto negativo» no es «regresión»* (MiniMax): cuatro categorías excluyentes y regresión como
  cualquier requisito perdido.
- *Estratos mezclados en la unidad de la fase 0* (MiniMax): E1, E2, E3 con criterio objetivo.
- *`git stash` no es una reversión limpia* (MiniMax): copias, lista de archivos y sha del árbol.
- *Sensibilidad del juez con una sola tarea y por neto* (los dos): tres tareas, por requisito.
- *Mapa a mano sin protocolo* (los dos): dos anotadores independientes, acuerdo y congelamiento.
- *Par discriminante de T06a inviable si la corrección entra en todos lados* (Super VL) y *prueba
  no especificada* (MiniMax): se guarda el plan viejo y el comando, la línea base y la salida
  esperada van al desvío.
- *Sha de todo lo congelado, y `lanzar.sh` sin versionar* (Super VL): fase 1.3.
- *La «fase 3» ambigua* (MiniMax): ahora dice `origin/fase3` (c264414).
- *La regla del punto 3 no cambiaba nada en B* (MiniMax): la tabla de la fase 0 ya no prescribe
  cambios a B; el valor de barrera de la mutación lo decide la fase 2 con la fila 1.

**Descartados, con motivo:**

- *La fase 0 puede gastar tokens* (Super VL #10, MiniMax #11): `correr-suite.sh` corre `unittest`
  y `juez.py` es HTTP local; ninguno llama a un modelo (leído en los dos). Queda la regla de parar
  si algún paso lo necesitara.
- *Definir la métrica primaria con requisitos «no aplicables»* (Super VL #6): el juez son 16 pruebas
  fijas sobre la app entera, sin «no aplicables»; la métrica es la cuenta de ✓, como en todas las
  tandas desde la 7.
- *Validar la sensibilidad del juez juzgando pares con y sin mutantes vivos* (Super VL #7): el juez
  no mide mutantes, mide requisitos. La validez que hace falta es que vea una tarea, y eso lo cubre
  la sensibilidad por requisito de la fase 0.
- *Doble anotación con adjudicador humano* (los dos, en parte): no hay un tercero humano; el
  desempate por la tabla de `NOTAS.md`, que escribió el juez antes de estas corridas, cumple esa
  función sin agregar a nadie que haya visto resultados.

## Resultados de la fase 0 (2026-12-18, después del commit c7e7f15)

Corrida con `rejuzgar_frenados.py` y `sensibilidad_juez.py`, sin llamar a ningún modelo. Salidas
en `~/prueba-clasificados-metodo/fase0-rejuzgar-20261218/` (`unidades.jsonl`,
`reproduccion.jsonl`, `sensibilidad.json`, `resumen.md`).

**Instrumento.**
- Reproducción: **18 de 19** integrados dan el mismo conjunto de ✓ que su `juez.txt`. El que no
  reproduce, tanda 9 ola 3 US, da 0/16 donde tenía 2/16. En las tandas 8 y 9 el juez corría
  sobre el checkout vivo `proyecto/`, que pudo cambiar después: se excluye, como dice la regla.
- Brazo nulo: **0 de 18** fallan. Con `src/` devuelto a HEAD, cada copia da exactamente el
  integrado: lo que cambia viene del código del ejecutor.
- Sensibilidad, en tres corridas con T05, T06a y T06b integradas. Sacar T05 hace caer
  `catalogo`, `contrato_post_avisos_303` y `listar` (más `acceso_a_publicar` en dos); sacar T06a,
  `acceso_a_publicar`, `catalogo`, `formulario_conserva_lo_escrito` y `listar`; sacar T06b,
  `catalogo` y `formulario_conserva_lo_escrito`. **Todo lo que las unidades E1 ganaron cae dentro
  de lo que se pierde al sacar su tarea**: el juez premia la tarea, no otra cosa.
- **Límite que la sensibilidad deja a la vista:** T05 se ve sólo cuando ya hay vistas encima. En
  una corrida frenada **en** T05 todavía no hay vista que muestre la categoría, así que las 4
  unidades de T05 dan «sin cambio» por construcción. Lo mismo vale para las 5 de T07a, cuyo
  efecto necesita la ruta de T07b. M3 sólo se puede leer en T06a y T06b.
- Falta del instrumento: la clasificación del cierre en `corrida.log` con `_atribucion.py` dio
  `sin_clasificar` en las 19. La regla no reconoce el texto «punto muerto — …» ni el de «queda
  roja». M2 se tomó del gate, que era la medida principal, y esto queda como pendiente.

**Predicciones, sobre las 18 unidades E1 válidas.**

| | Resultado | IC 95 % (Wilson) | ¿Se cumple? |
|---|---|---|---|
| 1. M1 verde ≥ 1/3 | 14/18 = 78 % | 55–91 % | sí |
| 2. «solo gana» ≥ 1/4 | 8/18 = 44 % | 25–66 % | sí |
| 3. regresiones < «solo gana» | 0 contra 8 | — | sí |

Es la fila **sí/sí/sí**: el gate frena código que el juez premia y, en estas 18 unidades, ninguna
regresión. Es apoyo **exploratorio** a H1, no confirmación.

**Lo que dice cada sección del gate.** En 16 de las 18 el único ✗ fue `4b. ¿Los tests distinguen
ESTA implementación?` (mutantes vivos). En 1 fue el alcance y en 1 la suite (`1. Tests`).

**Lectura en las tareas que el juez puede ver (T06a y T06b, 9 unidades).**
- 8 de 9 ganan 1 o 2 requisitos sin perder ninguno.
- 7 de esas 8 frenaron sólo por mutantes vivos; la otra (tanda 8 ola 2 UU, T06b), por alcance.
- La que no gana (tanda 13 ola 1 U2, T06a) es la única con la suite roja (`1. Tests`): el gate la
  frenó con razón, y el juez coincide.
- El otro M1 rojo (tanda 9 ola 1 UU, T06a) igual gana `acceso_a_publicar` y `listar`, y su gate
  pasó la sección de tests. M1 corrió también `tests/test_vistas.py` y `tests/test_web_avisos.py`,
  que el commit del arquitecto tocó, y M1 no descuenta la línea base de fallas previas; el gate sí.
  Puede ser ruido de M1: queda anotado, sin corregir la cuenta.

**Lo que esto no dice.** No mide qué habría pasado después: la corrida frenada nunca corrió las
tareas siguientes, y código con ramas que ningún test distingue puede romper una tarea posterior.
Eso lo mide la fase 2, que integra y sigue. Tampoco dice nada de T05 ni de T07a.

## Fase 1 — hecha el 2026-12-18 (desvíos incluidos)

Todo vive en `~/prueba-clasificados-metodo/fase1-plan-20261218/`.

**1. T06a corregido.**
- **Desvío de fecha:** el plan que usaron las tandas es `fase3` en **019ba7c**, el hijo de
  c264414. La corrección parte de ahí, en un clon (`plan/`, rama `fase3-r1`, commit **7e2a3b6**);
  la rama `fase3` del repo base no se tocó, porque la tanda 16 la sigue clonando.
- **Diff exacto:** un renglón agregado al final de `## Contrato` de `tareas/T06a-vistas-catalogo.md`
  (sha del archivo `76bc37f1a0d0b6b7`):
  > - Esta tarea reemplaza el HTML que fijan `tests/test_vistas.py` (T03) y
  > `tests/test_web_avisos.py` (T04): sus asserts de `<h2>`, `<li>`, el `<form>` sin `id`, la
  > posición del error y el precio `123.45` quedan obsoletos. El arquitecto los actualiza a este
  > contrato sin borrar métodos y lo anota en sus decisiones; el ejecutor no toca `tests/`.
- **Contra la regla de la tanda 9** («el plan no se arregla a mano: la tanda mediría a Claude»):
  esa regla protege una medición del método entero contra el encargo. La fase 2 mide la
  **diferencia** entre dos brazos que reciben el mismo plan, así que el arreglo entra en los dos y
  no favorece a ninguno. Lo que sí se pierde es la comparación directa con las tandas 8–16, y se
  dice así.
- **Prueba (`experimentos/compat_heredados.py`).** Las sondas son las tres `src/` de T06a que el
  juez premió en la fase 0 (tanda 12 ola 1 U2, tanda 13 ola 2 U1, tanda 15 ola 1 U2), puestas
  sobre el plan. En las tres fallan `tests/test_vistas.py` y `tests/test_web_avisos.py`, y los
  asserts que fallan son justo los de la contradicción: `<h2>`, `<form method="post"
  action="/avisos">`, la posición del error y `123.45`.
  - **Plan sin corregir:** rc 1, «fallan y el plan no los declara».
  - **Plan corregido:** rc 0. El par discrimina.
  - **Brazo nulo** (la `src/` original del plan): no falla ningún archivo, rc 0.
  - `validar-plan.py` y `coherencia.py` dan lo mismo que con el plan sin corregir: verde, con el
    mismo aviso de «borrador» y el mismo de cobertura en T05.

**2. Mapa requisito → tarea.** Es la tarea del plan cuya integración es la primera después de la
cual el requisito puede pasar.
- **El acuerdo fue bajo:** Claude y Super VL (82 s, sin ver el mapa de Claude) coinciden en
  **7 de 16**.
- **Desvío:** la tabla de `NOTAS.md` no alcanza para resolver los desacuerdos, porque no son sobre
  qué mide cada prueba sino sobre qué tarea lo habilita. Se agregaron dos criterios, en este orden:
  - **Empírico:** la tarea más temprana en la que el requisito se vio pasar en algún `juez.txt` de
    las tandas 8–16. Corrige a los dos anotadores: `contrato_post_avisos_303` ya pasa con T04 (los
    dos dijeron T06b); `listar` pasa con T06a (Super VL dijo T04); `catalogo` nunca pasa con T06a
    sola en 4 corridas (Super VL dijo T06a).
  - **«El juez es HTTP»** (`NOTAS.md`, primer renglón): una vista sin ruta no se ve. Por eso
    `precio_en_pesos`, `diseno_coherente_y_minimo` y `enlace_a_la_ficha` van a T08b, no a T08a, y
    `estado_vacio` («o sin resultados para los filtros») va a T07b, no a T07a.
  - **Sin tarea:** `publicar` y `persistencia`. Un anotador dice T04 y el otro T06b, y ninguna
    corrida los pasó nunca, ni con T06b integrada (7 corridas). No entran en la tasa de falsos
    verdes.
- **Mapa final** (`mapa-final.json`, sha `aa8eff145dd27f29`): T04 `campos_del_formulario`,
  `contrato_post_avisos_303`; T06a `acceso_a_publicar`, `listar`; T06b `catalogo`,
  `formulario_conserva_lo_escrito`; T07b `buscar`, `contrato_inicio_get`, `estado_vacio`; T08b
  `ficha`, `contrato_ficha_get_404`, `precio_en_pesos`, `diseno_coherente_y_minimo`,
  `enlace_a_la_ficha`.
- **Contaminación declarada:** Claude anotó después de ver la sensibilidad de la fase 0. Super VL
  no la vio. El criterio empírico usa resultados previos a esta fase, no de la fase 2.

**3. Falta para congelar:** el interruptor `MUTACION=senal` con su par de tests, el commit del
método que lo incluya (`metodo-<commit>`), el `lanzar.sh` de la fase 2 y los sha de todo en su
pre-registro. Eso cambia código del método, así que va con su suite completa y su G2.
