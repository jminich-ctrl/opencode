# Pre-registro: el arquitecto prueba cada ítem en todos los estados en que vale (banco T06a)

Escrito el 2026-12-20, antes de lanzar, después del cierre de la fase 2 (`preregistro-fase2.md`).
Revisión G2: Qwen4-35B, 23 hallazgos; la nota del final dice qué se tomó.

## Por qué

Los dos falsos verdes de la fase 2 (brazo B, olas 2 y 3) son T06a integrada con `acceso_a_publicar`
rojo en el juez. El enunciado de T06a tiene dos ítems distintos: «Hay un enlace visible con el texto
«Publicar» a `#publicar`», sin estado, o sea siempre; y «Sin avisos, la página lo dice y ofrece un
enlace a `#publicar`». El arquitecto probó el primero sólo con `pagina_avisos([])`, que es el estado
del segundo. La implementación de la ola 2 pone el enlace sólo en la rama sin avisos, y el juez lo
busca con un aviso publicado. El ítem tenía test: le faltaba el estado con datos.

## Qué se compara

- **P0:** el pedido actual del arquitecto (`escribir-tests.sh`).
- **P1:** el mismo pedido con el interruptor `ORACULO_ESTADOS=1`, que agrega esta oración al final
  del paso 2, después de «Tu test tiene que FALLAR con el código de hoy.»:
  «Un ítem que no dice en qué estado vale, vale en todos: si la función recibe una lista, testealo
  con la lista vacía y con al menos un elemento, no sólo en uno de los dos.»
  No nombra filtros ni estados que el enunciado no distinga. Sin el interruptor, el pedido es
  idéntico byte a byte al de hoy. Lo fija un test, y el interruptor aparece una sola vez en el
  script.

**Alcance, dicho de frente.** Se mide sólo la etapa de tests. «Discrimina el par» es necesario y no
suficiente para que el falso verde no se repita: el de la fase 2 involucró ejecutor, gate y juez.

## Diseño

- **Arquitecto:** se sondea Ultra al lanzar. Si responde, es Ultra; si no, Super VL. Queda fijo
  para las 8 corridas (`MODELO_ARQ`) y se anota. Una corrida que contestó con otro modelo se excluye
  y se repone una vez.
- **Punto de partida:** el commit del proyecto de la fase 2 donde T05 está integrada y sigue T06a.
  Se toma de un brazo A y se verifica que no contiene `tests/test_vistas_catalogo.py`, ni el par, ni
  nada del juez. Cada corrida clona su propio directorio desde ese commit.
- **Lo que corre:** sólo `escribir-tests.sh T06a`, con sus reintentos y su validación. Sin ejecutor
  y sin gate.
- **k = 4 por brazo**, 8 corridas en paralelo. El orden de lanzamiento sale de una semilla anotada.
  Tope de 2 h por corrida. Una corrida que expira o que corta la plataforma no se mide y se repone
  una vez.
- **Por corrida se registra:** brazo, modelo, sha del pedido mandado (`.pedido.txt`), inicio y fin,
  validación sí/no con su motivo, tests corridos de cada lado, tests que discriminan.
  **Verificación antes de medir:** las 4 corridas de P1 tienen la oración en `.pedido.txt` y las 4
  de P0 no. Si alguna no cumple, se aborta.

## El par discriminante y sus controles (antes de lanzar, con la salida guardada)

- **mala:** `src/vistas.py` de la fase 2, ola 2 U1, tal cual. El enlace está sólo en el `else` de
  `if avisos:`.
- **buena:** la misma, con la línea `html_parts.append('  <a href="#publicar">Publicar</a>')` sacada
  de ese `else` y puesta justo después del `if avisos: … else: …`, al nivel de la función. El diff
  tiene que ser exactamente ese movimiento.
- **Pre-vuelo obligatorio** (si algo falla, no se corre):
  1. el `test_acceso_a_publicar` del juez da rojo con la mala y verde con la buena;
  2. un control negativo vacío (un archivo sin tests) da «no discrimina»;
  3. un control negativo real (el `test_vistas_catalogo.py` de la ola 2 U1) da «no discrimina»;
  4. un control positivo escrito a mano (busca el enlace con un aviso en la lista) da «discrimina»;
  5. el test de identidad del pedido pasa.

  Los controles entran directo al arnés del par, sin la validación del arquitecto.
- **Arnés:** cada implementación en su propia copia, un proceso por lado. Corre el archivo de tests
  de la corrida, con `unittest` y un resultado por método.

**Unidad:** el método de test. Un método **discrimina** si pasa con la buena y falla con la mala,
por aserción o por error; se informan las dos cosas por separado. **La corrida discrimina** si al
menos un método discrimina y al menos uno corre sin error en las dos implementaciones.

## Medidas

1. **Primaria:** corridas que discriminan, sobre 4. Una corrida que no pasa su validación cuenta
   como que no discrimina: un arquitecto cuyos tests no se aceptan no cierra el hueco. También se
   informa sobre las que sí pasaron la validación.
2. **Secundaria:** corridas que pasan la validación, sobre 4.
3. **Control de sobre-especificación:** tests por corrida, tests que fallan en las dos
   implementaciones y líneas de «Decisiones del arquitecto». Se informan y no deciden.
4. Minutos por corrida. Si la mediana de P1 supera 1,5 veces la de P0, se informa como costo.

## Regla de decisión, en orden

| # | condición | veredicto |
|---|---|---|
| 0 | un brazo con 0 corridas medidas, o un pre-vuelo que falla | se aborta y se revisa el arnés; no es un resultado |
| 1 | P1 pasa la validación en 2 corridas o más por debajo de P0 | P1 rechazado por costo: frena al arquitecto |
| 2 | P1 discrimina en 3 o más de 4 y P0 en 1 o menos | P1 pasa a una tanda completa (fase 2 repetida con P1, pre-registro aparte). No es el pedido por omisión hasta esa tanda |
| 3 | P0 y P1 discriminan los dos en 3 o más de 4 | no se adopta: los datos no distinguen si P0 ya alcanza o si la fase 2 fue atípica |
| 4 | cualquier otro caso | inconcluso: no se adopta y se informa con los números |

Si la validación de P1 cae en 1 sola corrida respecto de P0, se informa y no decide.

**Poder, dicho de frente.** Con k = 4 sólo se ve un efecto grande. Si P0 discrimina 1 de cada 4
y P1 3 de cada 4, la fila 2 se cumple alrededor de la mitad de las veces. Este banco sirve para
decidir si vale la pena una tanda completa.

## Predicción de quien escribe esto

Fila 2: P1 discrimina en 3 o 4, P0 en 0 o 1, sin costo en validación. Si P0 discrimina en 3 o más,
antes de leer la fila 3 se revisa que el punto de partida no le haya mostrado la respuesta.

## Nota de la G2

Se tomaron los hallazgos 1 a 6, 7 (acotar el texto), 8, 9, 11, 12, 14 y 15, 17 a 21 y 23. El 10 queda
como regla de informe y no de decisión, porque con k = 4 una corrida de diferencia es ruido. El 13 no
aplica: `pagina_avisos` es una función pura, sin servidor ni puerto. El 16 queda en «Alcance». El 22
queda en la predicción.

## Primera corrida, 2026-12-20: fila 0, ninguna corrida medida

Las 8 corridas (10:13 a 11:20) terminaron igual: `✗ T06a: 13 cortes seguidos y el último fue de
plataforma`, con 11 a 13 respuestas `429 Too Many Requests` cada una. Con 8 arquitectos en paralelo
contra la misma clave, NVIDIA cortó por cuota. Ninguna corrida se mide (§ diseño: «una corrida que
corta la plataforma no se mide»), así que es la fila 0: no es un resultado sobre P1.

Dos defectos del arnés salieron al leerlo, y los dos se arreglan antes de reponer:

1. **`evaluar.py` contaba como validada una corrida cortada.** La regla era `rc == 0` y archivo de
   tests presente. P0-4 dejó el archivo de un intento cortado y salió «valida 1/4, discrimina 1/4».
   Ahora la validación se lee del log (`✓ T06a:`), y el corte de plataforma o el tope de 2 h dejan
   la corrida sin medir. Releída con el evaluador corregido, la corrida da 0/4 medidas por brazo.
2. **`escribir-tests.sh` sale con 0 aunque la tarea termine en ✗.** Todas las corridas dieron
   `fin rc=0`. Lo miré: su único consumidor, `correr-todo.sh`, lo llama con `|| true` a propósito
   y decide por lo que llegó al tronco, así que ese rc no es un verde falso del método. El defecto
   del método estaba una costura más allá: el corte de plataforma no dejaba marca, y
   `correr-todo.sh` lo habría informado como «los tests no pasaron su propia validación. Los
   escribe una persona». Arreglado en un commit propio, con su par y su mutante.

**Reposición (enmienda escrita antes de lanzarla).** Se repone una vez cada corrida, como dice el
diseño, con la misma semilla, el mismo orden y el mismo AG (`f6ea55b`). Lo único que cambia es el
paralelismo: **de a 2** en lugar de 8, que es lo que la fase 2 sostuvo sin 429. El directorio es
`banco-estados-20261220-r1`. Si la reposición vuelve a dejar un brazo sin corridas medidas, es fila 0
otra vez y el banco se cierra sin resultado. La regla de decisión no cambia.

## Resultado de la reposición, 2026-12-20 (11:26 a 19:20, de a 2)

Las 8 corridas quedaron medidas: de 0 a 4 respuestas 429 cada una, ninguna agotó los cortes.
Pedido verificado: los intentos de P1 llevan la oración, los de P0 no.

| brazo | medidas | validan | discriminan | cómo terminaron las que no validan |
|---|---|---|---|---|
| P0 | 4/4 | 1/4 (P0-1) | 0/4 | 2 ciclo, 1 tres intentos agotados |
| P1 | 4/4 | 1/4 (P1-3) | 0/4 | 1 ciclo, 1 tres intentos, 1 punto muerto por [C11] |

**Veredicto: fila 4, inconcluso. P1 no se adopta.** No es la fila 1, porque P1 valida lo mismo que
P0. Tampoco es la fila 2: P1 discrimina en 0 de 4. **Predicción ✗.**

**Lo que se ve además, y no estaba pre-registrado (exploratorio, se dice como tal).** Miré el
archivo de tests final de cada una de las 8 corridas. En todas, los métodos que piden el enlace
«Publicar» llaman a `pagina_avisos([])` y a nada más: ninguno lo pide con avisos en la lista. Eso
incluye las 4 de P1 y la aceptada P1-3, que testea [C6] con la lista vacía como en la fase 2. La
oración llegó en el pedido y no cambió el test en el punto que tenía que cambiar. Es más fuerte que
un «0 de 4 discrimina»: no hay un test que lo haya intentado y fallado.

Lo segundo: con Super VL de arquitecto, la etapa de tests valida 2 de 8 en total. Es la observación
3 del cierre de la fase 2, con un n más grande. Ahí está el freno, antes que en la oración.

**Qué sigue.** Una oración más en el pedido no alcanza para cerrar el hueco del oráculo. Las dos
salidas que quedan son de otra clase y cada una pide su propio pre-registro:
1. **Mecánica, sin depender del modelo.** El juez del contrato marca un ítem que se testea con un
   solo estado de la entrada, y lo devuelve como rojo con motivo. Sería un chequeo del gate, no un
   pedido.
2. **De arquitecto.** Repetir este banco con Ultra cuando vuelva. En la fase 2, Ultra validaba sus
   tests, y la pregunta del oráculo es suya.
