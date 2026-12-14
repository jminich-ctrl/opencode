# Pre-registro: genericidad, un tercer proyecto de otro tipo

Escrito el 2026-12-12, antes de planificar nada en el proyecto nuevo.

## Pregunta

¿El método, tal como está, lleva un encargo de otro tipo desde `OBJETIVO.md` hasta un producto
que aprueba un juez independiente? Hasta hoy sólo se midió en clasificados (web) y pacman
(juego).

## El proyecto

**Gastos compartidos.** Es una herramienta de línea de comandos que persiste en JSON, calcula
reparto, saldos y liquidación, y rechaza entradas inválidas. No es web ni juego. Está en
`prueba-clasificados-metodo/genericidad-20261212/`:

- `encargo/OBJETIVO.md` es el encargo que vio el juez. Lo escribió Claude haciendo de Jose.
- `base/` es el esqueleto armado con `EMPEZAR.md` §1. Al encargo le agrega una sección «Decisiones
  cerradas» con la arquitectura (`almacen`, `cuentas`, `gastos`), que es el papel de Jose. Está
  en el commit 19c0933, y declara las capas en `scripts/_arquitectura.py`.
- `juez/juez.py` (sha256 `4a61564f76a8c29f…`) tiene 21 chequeos de caja negra. Lo escribió un
  subagente que sólo vio el encargo: no conoce el método ni sus tests, y la tarea no le dijo para
  qué era. Calibración, re-corrida por Claude:
  - referencia: 21/21;
  - directorio vacío: 0/21;
  - dos variantes rotas: 19/21 y 20/21, y cada una pierde sólo sus chequeos.

  El juez y la referencia quedan fuera del proyecto, y ningún agente del método los ve.

## Diseño

- Un brazo: **UU**. Arquitecto Nemotron 3 Ultra, ejecutor Lightning, con las configs de la tanda 3,
  igual que la tanda 9.
- k = 3 olas, cada una sobre un clon limpio de `base/`. Tres pasos:
  1. `planificar.sh`, del encargo al plan, con el G0 adversarial. Enmienda del 2026-12-13,
     antes de la primera ola válida: todo NVIDIA, a pedido de Jose. El objetor es Kimi K3.1 Pro,
     llamado por la API con `objetor-kimi.sh`. En `g0-adversarial-20261211` midió igual que
     Codex: marcó el defecto 3 de 3 veces y los controles 0 de 3. Un primer lanzamiento salió
     anulado en 0 s: la base no versionaba `tareas/`. Quedó en `anuladas-20261212/`.
  2. `correr-todo.sh`, el pipeline unificado.
  3. El juez, sobre la rama `main` del proyecto.
- El método congelado es el mismo commit que la tanda 9.
- Corre **después** de la tanda 9, para no sumar carga a NVIDIA mientras corren sus dos brazos.

## Predicciones

1. `planificar.sh` deja un plan que valida en al menos 2 de las 3 olas.
2. En al menos 1 ola el pipeline integra todas las tareas del plan.
3. La mediana del juez es al menos 11/21.

## Regla de decisión

- **Mediana de al menos 15/21:** el método es genérico para este tipo de proyecto (CLI con
  persistencia), sin cambios. Se dice así, con la reserva de que es un solo proyecto.
- **Entre 8 y 14:** genericidad parcial. Cada detención se clasifica:
  - (a) defecto del método que el dominio nuevo destapa;
  - (b) defecto del plan;
  - (c) el modelo no lo resolvió.

  El arreglo va a la clase con más detenciones.
- **Menos de 8:** no es genérico hoy. Se dice dónde se cae, con la misma clasificación.
- Una ola con más de una tarea ⊘ por la plataforma no cuenta y se repite.
- **No se cambia el método durante las 3 olas.** Si aparece un defecto (a), se anota, se arregla
  después y se re-mide aparte.

## Lo que esto no puede decir

Que sea genérico para otros stacks: es Python, como los otros dos. Que lo sea para proyectos
grandes: éste tiene tres módulos.

## Medición 1 (2026-12-13): 0/21 en las 3 olas, no cuenta como medición del método

Método congelado en `ae9bee6`, con Kimi como objetor. Ninguna ola llegó a la primera tarea. Dos
defectos del método, que destapó este dominio, y uno de armado:

- **(a) Rojo falso del validador del plan, olas 1 y 2.** T03 decía «`--datos RUTA` (default:
  `gastos.json` en cwd)», y `validar-plan.py` lo leyó como «le pide escribir `gastos.json` y nadie
  lo va a escribir». El arquitecto (Ultra) gastó la segunda vuelta entera en ese rojo: editó T01
  y quiso editar T03 sin cambios. Los otros dos rojos quedaron iguales y el G0 se detuvo en
  punto muerto. Esos otros rojos eran genuinos: claves de requisitos que no aparecían en la tabla
  de tareas, y plantillas sin completar. **Arreglado** en `es_valor_por_omision` de
  `validar-plan.py`, con un par discriminante en `test_metodo.py`; sin el arreglo, el caso del
  valor por omisión da rojo.
- **(a) La documentación decía una cosa y el código otra, ola 3.** El plan pasó el G0 con las
  objeciones de Kimi (5 aceptadas). Después `correr-todo.sh` en modo autónomo exige
  `pruebas-de-uso/<clave>.sh` para cada requisito y se detuvo antes de la primera tarea, aunque
  `EMPEZAR.md` §3c decía que «no hace falta tenerlas todas». **Arreglado en `EMPEZAR.md`**: en
  modo autónomo sí hacen falta.
- **De armado, mío haciendo de Jose.** El proyecto no traía pruebas de uso, que según §3c las
  pone el proyecto. Las escribí en `base/pruebas-de-uso/` (commit 7b125fc), una por clave, a
  partir del contrato de OBJETIVO.md y no del juez. Calibración: pasan las 6 con la referencia,
  fallan las 6 sin producto, y pasan con las dos variantes rotas (son pruebas de humo; el detalle
  lo mide el juez). Además, mi lanzador hacía `checkout main` y la rama de la base es `master`.
  El juez corre igual sobre el árbol de trabajo.

**Lo que sigue, por la regla:** se re-mide aparte, con k = 3 y el método congelado en el commit
que trae los dos arreglos.

## Medición 2 (2026-12-13): 0/21 en las 3 olas, el plan no converge

Método congelado en `887aa58`, Kimi como objetor, base `7b125fc`. Ninguna ola llegó a la primera
tarea: las tres terminaron con el G0 en rojo.

- **Ola 1, (c), 978 s.** Ultra armó un plan de muchas tareas con imports y dependencias que no
  cerraban entre sí, y en 8 vueltas no lo hizo converger.
- **Ola 2, (a) de diagnóstico, 262 s.** El arquitecto puso «Archivos que podés tocar» en una
  lista de viñetas debajo del campo. El validador respondió «declara vacío», y en dos vueltas no
  supo qué cambiar; `plantillas/FORMA.md` tampoco decía que va en la misma línea. **Arreglado**:
  el validador explica cómo escribirlo, FORMA lo dice, y hay un par en `test_metodo.py`.
- **Ola 3, (c), 2282 s.** Con 4 objeciones aceptadas, el plan quedó en 8 vueltas con `Depende de`
  que no coincidían con la tabla (las tareas partidas T00a–c contra T00), tareas sin test en la
  tabla y T03 sin el import de su capa.

**Un hallazgo del instrumento, en la ola 3.** El juez dio **21/21** con el plan en rojo. Mientras
planificaba, el arquitecto había escrito `src/*.py` y `tests/*.py` en el directorio del
proyecto, sin commitear, y el juez miraba el directorio. Juzgado sobre `git archive HEAD`, que es
lo que el método integró, da **0/21**. Es el verde falso del catálogo: «el veredicto sobre un
sujeto provisional». Dos arreglos:

- **En el método:** `planificar.sh` aparta a `.fuera-del-plan/` lo que el arquitecto escribe
  fuera de PLAN.md, `tareas/`, OBJECIONES-G0.md y los registros. Hay un par en
  `test_objeciones_g0.py`: lo que ya estaba antes de planificar no se toca, y el brazo nulo da
  rojo.
- **Enmienda a este pre-registro, escrita antes de la medición 3:** el juez corre sobre el export
  de HEAD del proyecto (`lanzar.sh`), no sobre el directorio. Las mediciones 1 y 2 no cambian:
  0/21 en las dos lecturas, salvo la ola 3 de la medición 2, que queda en 0/21.

**Clasificación:** 2 (c) y 1 (a). Por la regla, el arreglo va a la clase con más detenciones, que
es la (c): el arquitecto no hace converger un plan para este dominio. La medición 3 se hace con
los arreglos de la tanda 9 y del banco ya en el método congelado.

## Medición 3 (en curso, método `30db2e1`)

- **Ola 1: 0/21, G0 rojo tras 8 vueltas.** Los rojos que más se repiten:
  - **(a) Partes de una tarea partida con el mismo archivo de test,** 6 veces: T02a, T02b y T02c
    con `tests/test_cuentas.py`. El rojo dice «el segundo pisa al primero» y no el camino, que
    es darle a cada parte su archivo y su clase. Es la misma forma que el «intocable» de la
    tanda 10: un rojo sin camino. Se arregla en main.
  - **(c) Requisito `errores` sin fila,** 6 veces: el mensaje ya dice qué hacer (la clave en el
    título de una fila, o falta la tarea), y Ultra no lo hizo.
  - **(a) ya arreglada en `47976b9`:** «T01c-tests-almacen» declara un test. Esta medición corre
    sobre el método anterior.
  - **Arreglo del test compartido, hecho:** el rojo propone un archivo propio para cada parte
    salvo la primera (`tests/test_cuentas_t02b.py`, `tests/test_cuentas_t02c.py` sobre el
    plan real de la ola 1), sin chocar con otro test declarado. Par (mismo test: rojo con la
    propuesta; un test por tarea: sin ese rojo), brazo nulo (falla el caso nuevo). G2 de Ultra:
    ciertos «una sola propuesta» y «puede chocar con otro test», arreglados (el del choque,
    sin test propio: lo declaro); descartado «ruta sin extensión» (la tabla siempre la trae).
- **Ola 2: 0/21, G0 verde, T01 integrada, detención en T02.** Sobrevivieron mutantes, hubo la
  única vuelta al arquitecto de este método (la vuelta con progreso es de `993b188`), y en el
  intento siguiente Lightning dejó `src/cuentas.py.orig` y `src/cuentas.py.bak2` fuera del
  alcance, con los reintentos agotados. Clase **(c), ejecutor**: el chequeo de alcance es
  correcto. El juez da 0/21 porque sin T03 no existe `src.gastos`, el punto de entrada.
- **Ola 3: 0/21, G0 rojo tras 8 vueltas.** Dominan dos rojos:
  - **(a) «T0x tiene más de un archivo»,** 6 veces por cada una de T01, T02 y T03: Ultra
    escribió dos enunciados con el mismo ID (`T02-cuentas.md` y `T02-saldos-liquidar.md`), y
    el arquitecto no tiene herramienta para borrar (FORMA, regla 15). Un rojo sin salida.
  - **(c) Cabeceras como secciones,** 4 veces: `## Estado` en vez de `**Estado:**`. El
    mensaje y FORMA dicen la forma.
- **Arreglo de la (a), hecho:** `planificar.sh` aparta los enunciados repetidos nuevos de la
  sesión. Conserva el que nombra PLAN.md, si no el commiteado, si no el primero escrito, y le
  dice al arquitecto qué apartó y que una tarea distinta lleva un ID propio. Brazo nulo:
  reproduce la falla de la ola 3, rojo «más de un archivo» dos veces, punto muerto y G0 rojo.
  Con el arreglo el plan valida y el commiteado queda. G2 de Ultra: «`T01-*.md` toma
  `T01a-z.md`», falso, verificado con archivos; nada más.

### Resultado de la medición 3

0/21 en las 3 olas, sobre el método `30db2e1`. Detenciones: (a) 3, (c) 3.

- **(a):** el test compartido, los enunciados repetidos, y una ya arreglada (tarea de test).
- **(c):** el requisito sin fila, los respaldos de Lightning y las cabeceras como secciones.

Los arreglos (a) están en main. La genericidad se vuelve a medir con el método que los trae,
después de la tanda 11.

## Medición 4 (pre-registro, 2026-12-13, antes de lanzar)

Mismo diseño que la medición 3 (UU, k = 3, objetor Kimi, juez de genericidad sobre
`git archive HEAD`, sha `4a61564f76a8c29f`), con el método congelado en `bfa455c`. Trae los
cinco arreglos (a) de la tanda 10 y los dos de la medición 3. Se lanza al terminar la tanda 11.

**Predicciones:**

1. **G0.** El plan pasa el G0 en al menos 2 de 3 olas (en la m3, 1 de 3). Ninguna ola tiene
   el rojo «tiene más de un archivo» ni el de test compartido sin propuesta.
2. **Avance.** Al menos una ola integra T02 (en la m3, ninguna).
3. **Puntaje.** Sin predicción de calificar (21/21); cualquier ola por encima de 0/21 es la
   primera de la genericidad.

**Regla:** la de siempre. Cada detención se clasifica (a), (b) o (c), y el próximo arreglo va a
la clase con más. Si 3 de 3 olas terminan en (c) del mismo modelo, el próximo paso es probar
otro arquitecto u otro ejecutor en este proyecto, no tocar el método.

### Medición 4, durante la corrida

- **Ola 1: 0/21, G0 verde** (la predicción 1 se cumple en esta ola). Detención en los tests de
  T01, clase **(a), rojo falso del método**: `_contrato.py` acusó `otra_cosa`, la clave de un
  dict que el test le pasa a `escribir` y compara con lo que vuelve («escribir no valida,
  escribe lo que reciba»). La implementación no tiene que conocer esa clave. Dos rechazos y
  punto muerto.
- **Arreglo, en main:** el dict asignado a una variable que el test pasa como argumento Y
  compara en un assert es de ida y vuelta, y sus claves no son contrato.
  - Par: sólo comparado, o sólo pasado, sigue siendo contrato.
  - Brazo nulo: falla el caso nuevo.
  - Caso real: viejo rc 1, nuevo rc 0.
  - Guarda «T20 y T21 siguen marcados»: pasa.
  - Barrido sobre 84 pares test/tarea de las tandas 10 y 11 y la genericidad: ningún
    veredicto cambia.
  - G2 de Ultra: sus tres «verdes falsos» son ida y vuelta real (el test obliga a conservar lo
    recibido, no el nombre de la clave), descartados. Su «rojo falso» (dos variables distintas
    con las mismas claves) es comportamiento previo, aceptado como límite.
- **Olas 2 y 3: 0/21, G0 rojo, la misma (a).** El arquitecto puso «Archivos que podés tocar»
  en viñetas debajo del campo, en T01, T02 y T03. El validador emitía dos rojos por tarea, y
  el primero era falso: «la tabla declara y la tarea no: src/almacen.py», cuando la tarea sí
  lo declara, en la lista. Como el arquitecto recibe un problema por vuelta, recibió ése; en
  la ola 2 «arregló» T01 agregando otro archivo, y las dos olas terminaron en punto muerto.
- **Arreglo:** con el campo vacío no se compara contra la tabla. Ese caso ya lo informa el
  rojo de la lista, que dice cómo escribirlo.
  - Test: con la lista debajo no aparece «no declaran los mismos archivos».
  - Par: con otro archivo en la misma línea, el rojo de desacuerdo sigue saliendo (test
    existente).

**Resultado de la medición 4: 0/21 ×3.** Predicciones:

1. G0 ≥ 2/3: **no**. Verde 1 de 3; las dos rojas por la (a) de arriba.
2. Ningún rojo de enunciado repetido ni de test compartido: **se cumple**. No apareció
   ninguno en las tres olas.
3. Al menos una ola integra T02: **no**. La ola 1 paró antes, en T01, por la (a) del contrato
   de ida y vuelta.

Las tres detenciones fueron (a), las dos ya arregladas en main. La medición 5 va con los dos
arreglos.

## Medición 5 (pre-registrada el 2026-12-14, antes de lanzar)

Método congelado en el mismo commit que la tanda 12: los dos arreglos de la m4, más el objetor
que reintenta (`OBJETOR=objetor-kimi-reintento.sh`). Corre encadenada detrás de la tanda 12,
con el mismo juez (`4a61564f76a8c29f`), 3 olas.

**Predicciones:**

1. G0 verde en ≥ 2 de 3.
2. Ningún rojo «el test obliga un contrato» sobre un dict de ida y vuelta, y ningún rojo
   «no declaran los mismos archivos» con el campo vacío.
3. Al menos una ola integra T01 y T02.

**Regla:** si se cumple la 3, la próxima medición sube a cuánto del juez cubre. Si no, cada
detención se clasifica; una (a) se arregla, y con (c) en 3 de 3 se cambia el modelo del papel
que falló.

### Medición 5, durante la corrida

- **Ola 1: 0/21, G0 verde.** Los tests de T01 y T02 se aceptaron al primer intento. En la m4
  T01 no había pasado; la predicción 2 se cumple en esta ola.
- **Primeros intentos del ejecutor, (c) de Lightning:** T01 tenía «señales suprimidas»
  (`except OSError` que no hace nada), y en T02 el modelo emitió una llamada a herramienta como
  texto.
- **Reintentos, (a) del método:** los dos dieron «⊘ la tarea no declara su test». El gate
  (`test_de_la_tarea`) buscaba la declaración sólo en el enunciado, y el arquitecto la había
  puesto únicamente en la tabla «Tests que tenemos que escribir» de PLAN.md, que es de donde
  la lee `escribir-tests.sh`. Sin poder mutar, el ⊘ se contó como rojo.
- **Arreglo, en main y en las tres copias del gate:** si el enunciado no declara el test, la
  función lee la fila de la tabla de tests. Sólo cuenta una fila con una ruta de test sin
  espacios y una clase que no sea un id de tarea.
  - Test, que corre la función de cada copia: lee la tabla; no toma la tabla de tareas; el
    enunciado manda sobre la tabla.
  - Brazo nulo: falla.
  - Proyecto real: la función vieja da vacío para T01–T03; la nueva, las tres filas.
  - G2 de Ultra: un hallazgo cierto, una descripción que termina en ruta de test con una
    dependencia `T02` al lado; ya tiene guarda, y el test la cubre y falla sin ella. Tres
    descartados: la ruta con espacios es limitación previa del consumidor; `TAREA` vacía no
    llega a la función; con 4 columnas `$4` sigue siendo la clase.
- **Ola 1, otro rojo de contrato en los tests de T01, que no fue detención (costó un intento):**
  `json.dump({"otra_clave": "valor"}, f)` arma un archivo con una clave ajena para verificar
  que `leer` la ignore. No es ida y vuelta: el dict va a `json.dump`, no a la implementación, y
  no se compara. Es una clave que la implementación tiene que no conocer. **No se arregla:** la
  única forma de distinguirla de una entrada que la implementación sí lee es semántica, y una
  regla más ancha dejaría pasar contratos inventados. Queda como candidato.
- **Ola 2: 0/21, G0 rojo por la plataforma.** El plan venía bajando rojos (3, 2, …) y en la
  vuelta 3 NVIDIA devolvió `Bad Gateway` (502). `planificar.sh` terminó el G0 ahí, cuando
  `escribir-tests.sh` trata ese mismo corte como «no cuenta» y reintenta. Arreglo preparado:
  un corte pasajero (5xx, 429, conexión) no gasta una vuelta, con tope de 2. Se aplica y se
  prueba fuera de la corrida.
- **Ola 3: 0/21, G0 rojo, (c) del arquitecto.** Ocho vueltas, y los rojos fueron 3, 2, 8, 9,
  10, 9, 9 y 7: no converge. Al partir T02 y T03 en sub-tareas creó entregas duplicadas
  (`liquidar` lo entregan T02c y T03d, `main` lo entregan cuatro) y dependencias sin declarar.
  Un problema por vuelta lo hizo más lento —el mismo rojo de capa en T03a, T03b, T03c y T03d,
  uno por vuelta—, pero el plan empeoraba igual.

**Resultado de la medición 5: 0/21 ×3.** Predicciones:

1. G0 ≥ 2/3: **no**. 1 de 3; ola 2 por la plataforma, ola 3 (c).
2. Ningún rojo sobre un dict de ida y vuelta ni de lista con el campo vacío: **se cumple**.
   Hubo un rojo de contrato de otra forma (la clave ajena), que costó un intento.
3. Integrar T01 y T02: **no**. La ola 1 tuvo los tests aceptados y paró en la implementación:
   (c) de Lightning, y después la (a) del gate que no leía la tabla de tests, ya arreglada.

**Regla:** no se cumple la 3. Detenciones: una (a) arreglada (la tabla de tests), una de
plataforma con su arreglo preparado y una (c) del arquitecto. La medición 6 va con los dos
arreglos.
