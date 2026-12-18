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
