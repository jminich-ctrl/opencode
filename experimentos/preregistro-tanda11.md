# Pre-registro: tanda 11, los arreglos de las olas 1 y 2 de la tanda 10, todo NVIDIA

Escrito el 2026-12-13, antes de lanzar. La tanda 10 todavía corre su ola 3 sobre el método
anterior (`30db2e1`); esta tanda mide el método en `47976b9`.

## Pregunta

¿Con los dos arreglos que salieron de la tanda 10, UU pasa el G0 y llega más allá de T07a?

En la tanda 10 hubo dos detenciones (a) de UU, que es el brazo que integró T06a por primera vez:

- **Ola 1:** `_contrato.py` no leía lo que el enunciado hereda («Todo lo de T06a sigue
  valiendo») y dio punto muerto sobre el test correcto de T07a. Arreglado en `8844c8a`.
- **Olas 2 y 3:** el objetor propuso una tarea aparte para actualizar los tests viejos, Ultra
  la armó, y el rojo de «intocable» no decía el camino. G0 rojo tras 8 vueltas, dos veces.
  Arreglado en `47976b9`: el pedido al objetor dice la regla y el rojo dice el camino.

## Enmienda antes de lanzar (2026-12-13)

La ola 3 de la tanda 10 terminó después de escribir esto, con una cuarta (a): la vuelta por
mutantes era una sola aunque hubiera progreso. Se arregló antes de que esta tanda arrancara
(esperaba a la genericidad m3), así que el método congelado pasa al commit que la trae, y se
agrega la predicción 4. Entra también el arreglo del rojo de test compartido, de la
genericidad m3 (un camino en un mensaje del validador). Nada más cambia.

## Diseño

Es el de la tanda 10 sin más cambio que el método congelado en el commit de la enmienda
(worktree nuevo; antes decía `47976b9`; queda en el commit de este arreglo, ver `version.txt`):

- Objetor Kimi K3.1 Pro por NVIDIA.
- Juez v2 (sha256 `c374228dce641c33…`) sobre `git archive HEAD`.
- Plan de la fase 3 sin tocar.
- **Brazos:** UU y US, Lightning de ejecutor; k = 3 olas en serie, brazos en paralelo.
- Se lanza cuando termina la medición 3 de genericidad, para no sumar carga a NVIDIA.

## Predicciones

1. **G0.** UU termina el G0 en verde en al menos 2 de 3 olas en que el objetor corre, y en
   ninguna el plan trae una tarea que declara un test viejo.
2. **T07a.** En las olas de UU que llegan a T07a, su etapa de tests no se detiene por
   «contrato que el enunciado no declara» sobre claves que una tarea nombrada declara.
3. **Alcance.** UU integra T06a en al menos 2 de 3 olas, y su mediana sube de 2/16.
4. **Vuelta por mutantes.** Ninguna tarea se detiene por punto muerto de mutantes con la
   firma cambiando entre vueltas (el log dice «vuelta N al arquitecto» con N > 1 cuando hace
   falta).
5. **US.** Sin predicción de mejora: sus detenciones de la tanda 10 fueron (c) (Super no
   escribe la línea de anotación). Se registra para comparar.

## Regla de decisión

Es la de la tanda 10, con un agregado:

- **Calificar:** mediana de al menos 14/16.
- **Si ningún brazo califica:** cada detención se clasifica (a), (b) o (c), y el próximo
  arreglo va a la clase con más detenciones.
- **Ola que no cuenta:** la que tiene más de una tarea ⊘ por la plataforma. Se repite al final.
- **Si el objetor da ⊘,** la ola cuenta igual y se informa.
- **Si UU vuelve a dar G0 rojo por una tarea de tests viejos** con el pedido nuevo, el arreglo
  por texto no alcanza. El paso siguiente es mecánico: que `planificar.sh` saque esa tarea del
  plan y lleve la indicación al enunciado de la tarea que la motivó.
- **Si US da (c) en T06a en 3 de 3,** Super queda descartado como arquitecto para tareas que
  corrigen tests viejos.

## Lo que esta tanda no puede decir

- Si el método generaliza: eso lo mide la genericidad, aparte.
- Nada sobre otros objetores ni sobre Codex.
- Con k = 3, un 2 de 3 no separa de 1 de 3 con confianza. Es una señal de dirección, no una
  estimación.

## Durante la corrida (ola 1)

- **Objetor:** corrió en los dos brazos, y **los dos pasaron el G0** (en la tanda 10, UU dio
  G0 rojo en las olas 2 y 3).
- **UU, 2/16:** T05 integrada (con una vuelta por mutantes resuelta). Los tests de T06a se
  aceptaron al primer intento, y la implementación quedó en rojo dos veces, **(c) ejecutor**:
  Lightning dejó `SUMMARY.md` fuera del alcance, y en el segundo intento (136 s) no agregó
  `q`, `categoria` ni `valores` a la firma de `pagina_avisos`, que el contrato declara.
- **US, (c) arquitecto:** los tests de T06a no se aceptaron en 3 intentos: no trazó los ítems
  del contrato y no escribió la clase.

## Durante la corrida (ola 2)

- **Objetor:** ⊘ en UU (503 de NVIDIA a los 109 s); corrió en US. La ola cuenta igual.
- **UU, 2/16, detención en T06a (etapa de tests), clase (a):** Ultra cambió
  `tests/test_vistas.py` y `tests/test_web_avisos.py` sin anotar. El rojo nombró sólo el
  primero (`break` después del primer archivo); Ultra lo anotó con la línea literal, y el
  segundo se comió otro reintento, hasta el punto muerto. Arreglo en main: `escribir-tests.sh`
  junta todos los tests sin anotar en un solo rechazo, con una línea literal por archivo. Par
  (dos sin anotar: los dos en el rojo; uno anotado: sólo el otro), brazo nulo (falla el caso
  nuevo). Corre sobre `c7e11de`, así que esta tanda no lo mide.
- **US, 2/16, (c) arquitecto:** punto muerto en los tests de T06a, no escribió la clase.
  G2 de Ultra: 4 hallazgos, ninguno cierto como defecto del cambio. Rutas con espacios es un
  límite que `$VIEJOS` ya tenía, aceptado. «Una sola línea» es a propósito: el reintento pasa
  las líneas con ✗. «Falta la anotación en el test» es falso: era el `+` del diff, y el test
  pasa. «Código muerto tras `malo`» es falso: `malo` no termina el proceso.

## Durante la corrida (ola 3)

- **Cortada por un apagado de la máquina** (UU en T05, US en T06a). Se apartó en
  `ola3-cortada-por-apagado` y se repite entera con el mismo método (`c7e11de`), como una ola
  perdida por la plataforma.
- **UU (repetida), 5/16, el mejor puntaje hasta ahora:** objetor ⊘ (otra vez), G0 verde.
  T05, **T06a** y T06b integradas. T06a quedó en punto muerto por mutantes, y **la vuelta por
  mutantes la rescató**. Los tests de T07a se aceptaron, sin el rojo falso del contrato
  heredado. Detención en T07a, **(c) arquitecto:** en la vuelta por mutantes Ultra dejó el
  test idéntico; no agregó la aserción ni anotó «Sobra:», que eran los dos caminos que el
  pedido le daba. Rojo correcto: «la vuelta no dejó un oráculo nuevo».
- **US (repetida), 2/16, (c) arquitecto:** los tests de T06a no se aceptaron en 3 intentos
  (no escribió la clase, no anotó, no trazó [C1]).

## Resultado (2026-12-13)

| ola | UU | US |
|---|---|---|
| 1 | 2/16: T05; (c) ejecutor en T06a (`SUMMARY.md`, firma sin `q`/`valores`) | 2/16: T05; (c) tests de T06a |
| 2 | 2/16: T05; (a) un rojo por test sin anotar, ya arreglado en `4679538` | 2/16: T05; (c) tests de T06a |
| 3 | **5/16**: T05, **T06a**, T06b; (c) arquitecto en la vuelta de T07a | 2/16: T05; (c) tests de T06a |

Objetor: corrió en las 3 olas de US y sólo en la ola 1 de UU (⊘ por 503 en la 2 y la 3).

**Predicciones:**

1. **G0: se cumple con una sola ola.** UU pasó el G0 en la única ola en que corrió el objetor.
   Ningún plan trae una tarea que declare un test viejo (0 de 6).
2. **T07a: se cumple.** Ningún rojo de contrato sobre claves heredadas.
3. **Alcance: no se cumple.** UU integró T06a en 1 de 3 y su mediana sigue en 2/16. El máximo
   sube a 5/16, el mejor puntaje medido.
4. **Vuelta por mutantes: se cumple.** T06a de UU, ola 3, llegó a punto muerto por mutantes y
   la vuelta la rescató. Ninguna tarea se detuvo con la firma cambiando.
5. **US:** (c) en T06a en 3 de 3, así que se dispara la regla. **Super queda descartado como
   arquitecto para tareas que corrigen tests viejos.**

**Regla:** ningún brazo califica. Detenciones: (c) 5 y (a) 1, esta ya arreglada. El próximo
paso va a la (c), y las (c) que quedan una vez descartado Super son de los modelos:

- Lightning de ejecutor (ola 1): archivo fuera del alcance y firma incompleta.
- Ultra de arquitecto (ola 3): no usó ninguno de los dos caminos de la vuelta por mutantes.

Lo que el método todavía puede hacer, además de cambiar modelos: que el objetor reintente
ante un 503 o un 404 de NVIDIA. Quedó ⊘ en 3 de 6 olas de UU entre las tandas 10 y 11.
