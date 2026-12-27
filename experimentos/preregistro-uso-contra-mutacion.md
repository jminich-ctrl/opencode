# Pre-registro — ¿las pruebas de uso separan un producto sano de uno roto mejor que la mutación?

Escrito el 2026-12-26, antes de correr ninguna prueba de uso sobre estas unidades. No llama a
ningún modelo y no cambia el gate: su resultado sólo decide si vale la pena un A/B nuevo. La
mutación sigue frenando (cierre de la fase 2, 2026-12-20).

## Qué se sabía al escribirlo

- La fase 0 (2026-12-18) ya mostró el juez sobre 18 unidades frenadas: 8 «solo gana», 0 con
  regresión. Los dos falsos verdes de la fase 2 son T06a con `acceso_a_publicar` en rojo.
- T04 de clasificados-v2 ya se miró entero con sus pruebas de uso: queda afuera, es exploratorio.
- De estas unidades se contaron los parches por tarea y la forma de sus logs. No se corrió ninguna
  prueba de uso ni se cruzó mutación con juez sobre los parches.

## Unidad

Un parche del EJECUTOR (`fallidos-TNN/parche-*.diff` que toca `src/` y no `tests/`) de las tandas
8 a 16, la de gemelos y la fase 2, incluidas las corridas anuladas: la anulación invalida el
puntaje de la corrida, no el código que quedó. Se aplica sobre el commit más nuevo, anterior al
parche, cuyos archivos tienen la huella que el parche declara. Si el resultado no da la huella
final que declara el parche, la unidad se excluye y se cuenta. Árboles `src/` idénticos de la misma
tarea cuentan una vez; si sus veredictos de mutación difieren, se excluyen y se informan.

**Población primaria:** unidades de tareas con requisito propio en el juez (T06a, T06b, T07b, T08b),
con el paso 4b evaluado y el resto del último gate en verde. Son las que decide la mutación sola.
T05, T07a y T08a se informan aparte: ahí el juez sólo puede ver regresiones, y sumarlas inflaría
los sanos.

## Veredictos

- **Verdad (juez reservado v2, `c374228d…`, con `mapa-final.json` `aa8eff14…`).** Se exige lo que ya
  pasaba en la base más lo que el mapa le asigna a la tarea. **Rota** si falla algo exigido, **sana**
  si no. El juez corre dos veces; si las dos no coinciden, la unidad se excluye y se cuenta.
- **Mutación:** roja si la sección 4b del último gate tiene `✗` o `⚑` (modo señal), verde si no.
- **Uso:** las pruebas de `fase1-plan-20261218/plan/pruebas-de-uso`, las mismas para todas. Se
  exigen las que pasan en la base más la propia de la tarea: `catalogo` en T07a (pide el campo
  `q`), `buscar` en T07b, `ficha` en T08b. Asignación hecha leyendo las pruebas, sin correrlas.
  T06a y T06b no tienen prueba propia: ahí el uso sólo puede ver regresiones. Es una limitación
  real de cómo se usan hoy, no un defecto de la medición.

## Controles, antes de leer nada

1. Un servidor que contesta siempre la misma página tiene que fallar las 6 pruebas.
2. La base de T07b tiene que fallar `buscar`, y la de T08b `ficha`. Ninguna base puede pasar
   la de su tarea.
3. El producto con 16/16 de la fase 2 (ola 1, U2) tiene que pasar las 6.

Si un control falla, se para y se informa. Arreglar la prueba obliga a otro pre-registro.

## Regla de decisión, sobre la población primaria

| condición | lectura |
|---|---|
| menos de 8 rotas o menos de 8 sanas | **inconcluso** |
| uso detecta ≥ 80 % de las rotas, rechaza ≤ 10 % de las sanas y supera a la mutación en las dos | a favor: se pre-registra el A/B (etapa 4) |
| cualquier otra cosa | **no alcanza**: las pruebas de uso, como están, no reemplazan a la mutación |

Se informan intervalos de Wilson al 95 %, y cuántas corridas distintas hay detrás de cada celda:
las unidades de una corrida comparten base y arquitecto y no son independientes. Los umbrales son
elegidos, no salen de un cálculo de potencia.

**Secundario, no decide:** (a) sólo unidades cuya base cumple todo lo de las tareas anteriores;
(b) qué requisito falla en cada rota que el uso no ve; (c) las tareas informadas aparte.

**Predicción:** «no alcanza». El uso detecta menos de la mitad de las rotas, porque la mayoría va a
ser T06a sin prueba propia, y rechaza menos sanas que la mutación.

Script: `experimentos/uso_contra_mutacion.py`. Lo que cambie después de este commit va como desvío.

## Enmienda tras la G2 de Qwen (2026-12-26), antes de correr el juez y las pruebas de uso

Ocho puntos, verificados contra el código y los 149 logs:

- **Aceptados.** 2: el control 2 toleraba una base que ya pasara; ahora ninguna puede. 6: la
  predicción se separa de la salida de la regla: predigo «no alcanza» o «inconcluso», y aparte, que el
  uso detecta menos de la mitad de las rotas. 8: el análisis también exige los controles.
- **No ocurren en los datos.** 1: ninguna unidad adentro tiene la mutación sin evaluar (el inventario
  las saca). 3 y 4: las marcas del veredicto tienen siempre la misma sangría y el título de la sección
  es siempre el mismo. 5: el último gate está completo en las 149.
- **Rechazado.** 7: la señal `⚑` es un mutante vivo; sin el interruptor habría frenado. Contarla como
  verde mediría el interruptor y no la mutación.

Inventario: 466 parches, 187 del ejecutor, 32 sin mutación evaluada, 6 duplicadas, 149 adentro. Población
primaria: 66 (T06a 39, T06b 21, T07b 3, T08b 3). Todas las huellas finales coinciden.

**Desvío, 2026-12-26, antes de ver ningún resultado del uso ni del juez.** La máquina está muy cargada
y una prueba de uso puede fallar por tiempo. Igual que el juez, el uso corre dos veces completas, la
segunda sin otro trabajo mío en paralelo. La unidad cuyas dos pasadas no coinciden se excluye y se
cuenta.

## Resultado (2026-12-26)

Controles en verde. Juez y uso, estables en sus dos pasadas en todas las unidades.
Primaria: 17 rotas (13 corridas) y 49 sanas (25 corridas).

| | detecta rotas | rechaza sanas | ¿distingue? (Fisher, posterior) |
|---|---|---|---|
| pruebas de uso | 1/17 = 6 % [1, 27] | 4/49 = 8 % [3, 19] | p = 1,00 |
| mutación | 9/17 = 53 % [31, 74] | 22/49 = 45 % [32, 59] | p = 0,59 |

**Por la regla: no alcanza.** El A/B de la etapa 4 no se corre y la mutación sigue frenando. Las dos
partes de la predicción se cumplieron.

Lo que sigue es posterior, no decide:

- **La mutación tampoco distingue acá.** Pone en rojo casi la misma proporción de sanas que de rotas.
  No prueba que no sirva (17 rotas, unidades no independientes); sí que en estos datos su rojo no
  informa si el producto cumple.
- **14 de las 17 rotas son un solo requisito**, `acceso_a_publicar`. Está en las decisiones cerradas del
  encargo y no en la lista `## Requisitos`, que es de donde salen las pruebas de uso: ninguna lo
  mira. Las otras 3 son `formulario_conserva_lo_escrito` (2) y `catalogo` (1). Es un resultado
  sobre un hueco del encargo repetido 14 veces, no sobre 17 defectos distintos.
- **De los 4 rechazos del uso a sanas**, 3 exigen el texto «Todavía no hay avisos», que el encargo no
  fija: son falsos. El otro es una unidad que publica un precio de −1: el juez no lo mira.
- La lectura secundaria (a) salió vacía: `publicar` y `persistencia`, sin tarea en el mapa, ya
  fallaban en las bases revisadas. La definición de base limpia estaba mal; no se rehace.
- En T05, T07a y T08a no hay rotas. La mutación rechaza 30 de 83 y el uso 8 de 83.

**Pregunta que sigue:** ¿pruebas de uso escritas a partir de cada frase verificable del encargo, y no de
la lista corta, separan? Va en `preregistro-uso-por-frase.md`.
