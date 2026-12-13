# Pre-registro: tanda 10, los arreglos de la tanda 9, del banco y de la genericidad, todo NVIDIA

Escrito el 2026-12-13, antes de lanzar.

## Pregunta

¿Con los arreglos que salieron de la tanda 9, del banco de arquitectos y de la medición 2 de
genericidad, T06a se integra y el puntaje sube de 2/16? En la tanda 9 y en el banco (20 corridas,
diez arquitectos) T06a no se integró nunca. La causa de fondo:

- **(b)** El G0 aceptó «T06a rompe tests viejos» y lo respondió dejándoselo a «la persona
  mantenedora», y en modo autónomo nadie lo hace. Ahora `validar-plan.py` lo rechaza y dice
  cómo resolverlo dentro de la tarea.

Los arreglos de diagnóstico que acompañan:

- la línea literal de anotación;
- la vuelta por mutantes con formato fijo;
- las decisiones en el medio del enunciado se mueven al final;
- el test en otra carpeta dice dónde va;
- el campo «Archivos» en lista dice cómo escribirlo;
- el plan no escribe código: lo de fuera del plan se aparta.

## Diseño

Es el de la tanda 9, con cuatro cambios:

1. **Método congelado** en el commit que trae todos estos arreglos, en un worktree nuevo.
2. **Objetor de otra familia: Kimi K3.1 Pro por API de NVIDIA** (`objetor-kimi.sh`), no Codex.
   Lo pidió Jose: todo NVIDIA.
3. **El juez corre sobre `git archive HEAD`**, no sobre el directorio. La medición 2 de
   genericidad mostró que el directorio puede traer código que el método nunca integró.
4. **Plan:** el de la fase 3 sin tocar (`fase2-20261206/base`, rama `fase3`).

Lo demás no cambia:

- Juez v2 (sha256 `c374228dce641c33…`).
- **Brazos:** UU (Ultra de arquitecto) y US (Super VL), con Lightning de ejecutor en los dos.
- k = 3 olas en serie, con los dos brazos en paralelo.
- Capa 2 de UX aparte.

## Predicciones

1. **Ninguna detención (a) de las ya arregladas:**
   - delegación en una persona;
   - decisiones en el medio;
   - test en otra carpeta;
   - Archivos en lista;
   - el juez leyendo lo no integrado.
2. **G0 sobre T06a.** En al menos 4 de las 6 olas el plan que sale del G0 no delega en una persona,
   y el enunciado de T06a dice que su arquitecto corrige los tests viejos que el contrato
   contradice.
3. **T06a.** Se integra en al menos 3 de las 6 olas.
4. **Puntaje.** La mediana de al menos un brazo sube de 2/16.

## Regla de decisión

Es la de la tanda 9:

- **Calificar:** mediana de al menos 14/16.
- **Si ningún brazo califica:** cada detención se clasifica (a), (b) o (c), y el próximo arreglo va
  a la clase con más detenciones.
- **Ola que no cuenta:** la que tiene más de una tarea ⊘ por la plataforma. Se repite al final.
- **Si el objetor da ⊘,** la ola cuenta igual y se informa.
- **Si T06a se integra en 0 de 6 con el plan ya sin delegación,** el contrato de T06a es
  demasiado grande para un arquitecto de NVIDIA. El próximo paso es partirla en el plan (G0),
  no tocar el gate.

## Lo que esta tanda no puede decir

Cambian varias cosas a la vez, y una mejora no se atribuye a una sola. Lo que sí se lee es el
motivo de cada detención. El objetor también cambia de Codex a Kimi: en
`g0-adversarial-20261211` Kimi marcó T06a en 6 de 9 corridas, así que no se espera que eso
empeore la predicción 2, pero es una diferencia.

## Después

La medición 3 de genericidad, con el mismo worktree congelado, encadenada al final de esta tanda.

## Revisión G2 de los arreglos (antes de lanzar)

Kimi K3.1 Pro, por la API de NVIDIA, no la pudo hacer. Sobre el diff entero terminó por `length`
sin texto. Partido en tres, dio dos 503 y una respuesta vacía. La hizo Nemotron 3 Ultra, también
de otra familia: 24 hallazgos en tres partes.

**Confirmados y arreglados, cada uno con su caso en el test:**

- `planificar.sh` comparaba líneas de `git status`. Un archivo que ya estaba y cambiaba de `??` a
  `A` se apartaba igual. Ahora compara rutas.
- Las rutas con espacios llegaban entre comillas. Ahora se lee `status -z`.
- Dos apartados en el mismo segundo podían ir al mismo destino. Ahora cada destino es único.
- El test no cubría un archivo versionado. Ahora cubre uno versionado y uno con espacio.
- `decisiones_al_final` duplicaba la cabecera cuando el original ya tenía la sección, y
  rechazaba un bloque en el medio cuando además se había agregado algo al final. Arreglado, con un
  caso nuevo en `test_autor_arquitecto.py`.

**Descartados, con su motivo:**

- Que los tests de «Archivos en lista» fallan: pasan.
- Que `printf '%s' "$X"` interpreta formatos en X: no, el formato es fijo.
- Que `tareas/*` no cruza `/` en un `case`: en bash sí lo cruza.
- Que la ruta va sin comillas en `cat-file`: va entre comillas.
- Que `checkout HEAD --` deja el índice sucio: restaura también el índice.

**Aceptados como límites y no arreglados.** La regla de delegación sólo lee frases en singular,
en una línea, con la ruta entre backticks y con los verbos que se midieron. Se acota a propósito
a la forma observada, en 4 de 4 casos, sin falsos positivos en 17 planes, porque la regla no puede
ser más ancha que el defecto. Si aparece otra forma, se agrega con su par.

## Durante la corrida (ola 1)

- **Objetor ⊘ en los dos brazos:** HTTP 404 de NVIDIA a los 62 s, a la vez; Kimi respondió
  bien a una prueba mínima minutos después. Por la regla de arriba, la ola cuenta y se informa.
- **US, detención en T06a (etapa de tests), clase (c):** Super cambió `tests/test_vistas.py`
  y `tests/test_web_avisos.py` sin la línea «- Corregí …» que el rechazo le daba escrita;
  sus decisiones son de diseño y ninguna nombra los tests viejos. Rojo verdadero.
- **UU, T05 + T06a + T06b integradas: primera vez que T06a se integra** (0/19 en el banco).
  Detención en T07a, clase **(a), rojo falso del método**: `_contrato.py` acusó `titulo`,
  `descripcion`, `precio_centavos` y `foto_url` como contrato inventado. T07a dice «Todo lo de
  T06a sigue valiendo» y T06a las declara, pero el chequeo leía sólo el enunciado propio, y
  el proyecto crea su tabla en Python, no en una migración, así que tampoco eran columna.
  Arreglo (en main, no en el worktree congelado de la tanda): el chequeo suma el texto de las
  tareas que el enunciado NOMBRA en su cuerpo, con la misma regla hacia atrás. No la línea
  «Depende de»: seguir todas las dependencias se comía T21 de clasificados, hallazgo
  verificado a mano (T20 nombra `message_id` sólo como parámetro). Par discriminante, brazo
  nulo (falla el caso nuevo), y sobre el test real de T07a: viejo rc=1, nuevo rc=0. G2 de
  Ultra: 3 hallazgos; arreglado el de la línea «Depende de» con sangría; descartados el
  archivo sin guión (el plan nombra `TNN-tema.md`) y dos archivos con el mismo ID (no se vio
  nunca; el efecto sería sólo más permisivo), aceptado como límite.
- **Puntaje de la ola 1:** UU 4/16, US 2/16.

## Durante la corrida (ola 2)

- **Objetor:** corrió en los dos brazos (Kimi, 3 objeciones en UU).
- **UU, G0 rojo tras 8 vueltas, clase (a), el método no transmite su regla:** la objeción 1 de
  Kimi vio bien el conflicto (los tests heredados contradicen T06a) y recomendó lo que el
  método no puede correr: «una etapa explícita de actualización de los tests heredados» antes
  de T06a. Ultra la creó (T05b/T05c, sólo tests viejos), y el validador le dijo «intocable,
  insatisfacible» y «pendiente con su código commiteado», sin decir el camino del método: que
  los corrige el arquitecto de T06a al escribir sus tests, anotándolo. Ocho vueltas oscilando
  entre armar y desarmar esa tarea. Arreglos (en main): el pedido al objetor dice la regla, y
  el mensaje de «intocable» sobre un test dice el camino.
- **US, detención en T06a (etapa de tests), clase (c):** igual que en la ola 1, Super cambió
  `tests/test_vistas.py` sin la línea «- Corregí …»; después no escribió la clase, y el tercer
  intento no trazó ningún ítem del contrato. Rojo verdadero.
- **Puntaje de la ola 2:** UU 2/16 (nada integrado, G0 rojo); US 2/16 (T05 integrada).
- **Arreglo de la (a) de la ola 2, hecho:** `objetar-plan.sh` le dice al objetor que un test
  viejo que el contrato nuevo contradice no es una tarea aparte, sino que lo corrige el
  arquitecto de esa tarea anotándolo; `validar-plan.py`, en el rojo de «intocable» sobre un
  test (todo lo intocable que no es `scripts/`, con el mismo patrón del gate), dice ese
  camino y que se borre la tarea. Par (test sí, `scripts/` no), brazo nulo (fallan sólo los
  casos nuevos). G2 de Ultra: «comillas simples que rompen PEDIDO», falso (cero comillas en
  lo agregado, `bash -n` bien, el test recibe el pedido entero); «tests en `pruebas/` o con
  otras formas no casan», cierto para mi regex propia: la reemplacé por el patrón del gate.

## Durante la corrida (ola 3)

- **UU, G0 rojo tras 8 vueltas, la misma (a) de la ola 2:** la objeción 1 de Kimi volvió a
  ver los tests heredados contra T06a; Ultra armó T05a/T05b/T05c para «actualizar» los tests
  viejos, y el validador los rechazó como intocables sin camino. Corre sobre el worktree
  congelado, anterior al arreglo, así que no lo mide.

## Durante la corrida (ola 3, US)

- **US, detención en T06a (implementación), clase (a):** por primera vez Super anotó la
  corrección y sus tests de T06a se aceptaron. Lightning implementó con una rama por categoría
  (`" selected" if cat == "movilidad" else ""`), sobrevivieron mutantes dos veces, hubo la
  única vuelta al arquitecto (Super reforzó el test, aceptado), y la nueva implementación dejó
  vivos mutantes DISTINTOS (`</select>` antes; `movilidad` y otra comparación después) otras
  dos veces. Punto muerto. Es (a): el método da una sola vuelta por mutantes aunque haya
  progreso, y el detector de punto muerto compara la clase del motivo, no el conjunto de
  mutantes.

## Resultado (2026-12-13)

| ola | UU | US |
|---|---|---|
| 1 | 4/16: T05, **T06a**, T06b; (a) contrato heredado en T07a | 2/16: (c) T06a sin anotar |
| 2 | 2/16: G0 rojo, (a) tarea de tests viejos | 2/16: T05; (c) T06a sin anotar |
| 3 | 2/16: G0 rojo, la misma (a) | 2/16: T05; (a) vuelta por mutantes única |

Objetor: ⊘ en la ola 1 (404 de NVIDIA), corrió en las olas 2 y 3.

**Predicciones:**

1. **Ninguna (a) de las ya arregladas: se cumple.** Las cuatro (a) son nuevas.
2. **G0 sobre T06a: no se cumple.** Ninguna ola delega en una persona (6 de 6), pero en 0 de 6
   el enunciado de T06a dice que su arquitecto corrige los tests viejos. El arquitecto lo
   hizo igual en UU ola 1 y US ola 3, guiado por el rechazo de la etapa de tests.
3. **T06a en al menos 3 de 6: no se cumple.** Se integró en 1 de 6 (UU, ola 1). Es la primera
   vez: 0 de 20 en el banco y 0 en la tanda 9.
4. **Mediana: no se cumple.** UU 2/16 (4, 2, 2), US 2/16.

**Regla:** ningún brazo califica. Hay 4 detenciones (a) y 2 (c), así que el próximo arreglo va
a la (a). Tres ya están hechos (`8844c8a`, `47976b9`). La cuarta, la vuelta por mutantes, va
aparte. La regla de partir T06a no se dispara, porque se integró en 1 de 6.

**Arreglo de la cuarta (a), hecho:** `correr-todo.sh` vuelve al arquitecto por mutantes
mientras cambie la firma de los vivos (`firma_mutantes` en `_comun.sh`: archivo, operador y
código, sin número de línea), con tope `VUELTAS_MUTANTES` = 3. Con la misma firma corta: eso
sí es punto muerto. Sobre el log real de la ola 3 la firma da los dos mutantes del último
gate. Par (mismo mutante en otra línea: misma firma; otro mutante: otra), brazo nulo (4 de 5
fallan; el quinto es el control de firma vacía). G2 de Ultra (la primera respuesta llegó
vacía; la segunda): cierto el temporal que quedaba si `parar` cortaba dentro del bucle,
arreglado; falsos «`rojas` no se recalcula» (se recalcula tras relanzar) y «para por otra
tarea roja» (es correcto: está roja); `\033` en awk igual que `solo_mutantes_vivos`.
