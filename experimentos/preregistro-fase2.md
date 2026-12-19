# Pre-registro: fase 2 del plan de reconsideración — A contra B

Escrito el 2026-12-18, antes de la primera ola. Plan de referencia:
`experimentos/plan-reconsideracion-20261218.md` (§ «Fase 2»). Lo que acá se fija y el plan no
dice, manda esto; lo que el plan dice y esto no repite, manda el plan.

## Qué se compara

- **A — el método tal cual**, worktree congelado `metodo-<SHA_AG>`.
- **B — el mismo worktree con `MUTACION=senal`.** El paso 4b del gate corre `mutar.py` igual;
  un mutante vivo imprime `⚑ señal, no frena` y agrega la salida a
  `<corrida>/mutacion/mutacion-senal-<TAREA>.txt`, sin sumar fallos. Por eso en B no hay vuelta
  al arquitecto por mutantes. Todo lo demás es el código de A. El interruptor tiene su par en
  `TestElGateNoPreguntabaSiElTestDistingueESTAImplementacion` (rojo sin él, verde y en disco
  con él; errata rojo; informe que no se puede guardar rojo), y cada mitad se vio fallar con
  un mutante del propio interruptor antes del commit.

## Lo que queda fijo (el lanzador aborta la ola si algo no coincide)

| pieza | valor |
|---|---|
| método (AG) | `<SHA_AG>`, sin cambios sin commitear |
| plan | `fase1-plan-20261218/plan`, rama `fase3-r1` = `7e2a3b6` |
| mapa requisito→tarea | `mapa-final.json` sha256 `aa8eff145dd27f29` |
| juez reservado v2 | sha256 `c374228dce641c33` |
| config del ejecutor | `tanda3-20261208/config/ejecutor-nvidia.json` sha256 `f88f1a3bc1fac430` |
| config del arquitecto | `tanda3-20261208/config/arquitecto-nvidia.json` sha256 `577ee6d2667ab57c` |
| ejecutor | `nvidia/nemotron-3.5-lightning-30b-a3b` por opencode (en la config) |
| arquitecto | `nvidia/nemotron-3-ultra-550b-a55b`; objetor G0 y vuelta por mutantes: los del método en AG (MiniMax, respaldo Super VL) |
| topes | `REINTENTOS`, `LIMITE_AGENTE`, `CORTES_MAX`: los valores por omisión de AG, sin tocar |

Lanzador: `experimentos/lanzar-fase2.sh`, la copia del worktree congelado AG (deja todo en
`prueba-clasificados-metodo/fase2-ab-20261218/`). Análisis: `experimentos/analizar_fase2.py`,
escrito antes de la primera ola y probado sólo contra corridas de la tanda 16. Arranca cuando termina la
tanda 16 (`ESPERAR_PID`), para no sumar carga a NVIDIA ni mezclar las dos.

## Diseño

6 olas, `OLAS="1 2 3 4 5 6"`. En cada ola, A y B en paralelo, separados 20 s; **A en U1 en las
olas impares, en U2 en las pares** (fijo en el lanzador, no se elige). La unidad es la ola: 6
diferencias d = B − A en requisitos del juez sobre 16, medidos sobre `integrado/` (el HEAD
exportado de `main`).

## Testigos antes de mirar resultados

Por corrida, antes de contar requisitos:

1. **El interruptor llegó a B y no a A.** En B, al menos una línea `modo: MUTACION=senal` en los
   logs de tarea; en A, cero. Una corrida de B sin testigo **no es B**: la ola se anula.
2. **La mutación corrió en B.** En B, que el paso «4b.» aparezca en los logs. Si en B ninguna
   tarea llegó al 4b (todas frenaron antes), la ola cuenta igual, pero se informa: B y A no
   difirieron en nada.

## Anulación, sin mirar el brazo

La del plan: una corrida se anula si `durmio_desde` marca un sueño dentro de una tarea que
terminó cortada, o si su último freno es de plataforma (`⊘` de plataforma, RC 142 o
`AI_APICallError`). Se suma el testigo 1. La ola anulada se repite **completa**, los dos brazos,
con `REINTENTO=1` y después `REINTENTO=2` (directorios `ola<n>-r1`, `ola<n>-r2`); después la ola
queda perdida. Todo intento se registra. Si un brazo acumula dos anulaciones más que el otro, se
informa como posible sesgo y el análisis se repite contando las anuladas con su puntaje parcial.
Más de 1/3 de las olas perdidas: se pausa y se informa (plan, «Presupuesto y cortes»).

## Medidas

- **Primaria:** d = B − A, requisitos del juez sobre 16, por ola.
- **Seguridad — tasa de falsos verdes por brazo.** Una tarea cuenta como *verde en el gate* si
  quedó integrada en `main`. Es *falso verde* si alguno de los requisitos que `mapa-final.json`
  le asigna está rojo en el juez de esa corrida. Tasa = falsos verdes / tareas verdes con algún
  requisito asignado, sumando sobre las corridas válidas del brazo. Los dos requisitos sin tarea
  (`publicar`, `persistencia`) no entran.
- **Secundarias, que no deciden:** minutos de agente, llamadas al arquitecto, tareas integradas,
  mutantes vivos informados en B (del informe en disco).

## Regla de decisión

La tabla del plan, en orden, sin cambios: (1) falsos verdes de B más de 10 puntos sobre A →
refutada por seguridad; (2) d < 0 en ≥ 5 de 6 → refutada; (3) d > 0 en 6 de 6 → confirmada;
(4) |mediana d| ≤ 1 y d < 0 en ≤ 1 ola → no inferior; (5) resto → inconcluso, una única
extensión a 10 olas (9 de 10 confirma o refuta).

## Predicción de quien escribe esto

Por la fase 0 (8 de 9 unidades frenadas en T06a/T06b ganaban requisitos sin perder, 7 de ellas
frenadas sólo por la mutación): **fila 4 o fila 5**, no la 3. Las corridas de la tanda 16 se
cortan seguido antes de llegar a T06a, y una ola donde los dos brazos frenan en T05 por
plataforma da d = 0. Si sale la fila 3, el efecto es mayor que el que la fase 0 deja esperar.

## Enmienda del 2026-12-19, 03:00, antes de cualquier veredicto del juez

Durante la ola 1, antes de que terminara ninguna corrida: el testigo 1 («una línea `modo:
MUTACION=senal` en los logs de tarea») no se puede medir, porque los `.tarea.log` se van con el
worktree de la tarea cuando se integra y `corrida.log` no copia la salida del gate. Lo que sí queda
es el informe de `MUTACION_DIR` (`<corrida>/mutacion/`), que sólo escribe B: en la ola 1, B ya
tiene los de T05 y T06a.

Nuevo testigo: **A no puede tener ningún informe en `mutacion/`** (si tiene uno, no es A y se
anula). **B con informes es B.** B sin informe ni línea «modo:» no se anula: quiere decir que
ningún mutante vivo llegó a informarse, o sea que en esa corrida B no se comportó distinto de A.
La ola cuenta y se marca «sin diferencia». El conteo `testigos senal` que imprime el lanzador
congelado mira sólo las líneas «modo:» y va a decir 0: se lee el de `analizar_fase2.py`.

## Segunda enmienda del testigo, 2026-12-19 11:40, con los puntajes de la ola 2 ya a la vista

El análisis anuló el A de la ola 2 por «1 rastro del interruptor». Era falso: `mutacion/` de esa
corrida está vacía, y la línea contada es el CÓDIGO de `scripts/gate.sh`, que el ejecutor leyó con
`cat` y quedó en su `.tarea.log` (`    senal) echo "     modo: MUTACION=senal ..."`). El conteo
buscaba el texto en cualquier lugar de la línea. Ahora cuenta sólo la salida del gate: líneas que
empiezan con `     modo: MUTACION=senal (`. El cambio es igual para los dos brazos y no mira
ningún puntaje, pero se hizo con los de la ola 2 visibles (A 2/16, B 15/16) y así se informa. El
conteo «testigos senal» que imprime el lanzador congelado tiene el mismo defecto: no se lee.

## Hueco de la regla de seguridad, anotado el 2026-12-19 con 2 olas juzgadas

La fila 1 compara la tasa de falsos verdes de B contra la de A. Con 2 olas, A no integró ninguna
tarea con requisitos propios (0/0: tasa indefinida) y B tiene 1/8 (T06a de la ola 2, integrada con
`acceso_a_publicar` rojo). `analizar_fase2.py` toma la indefinida como 0 y daría la fila 1. El
pre-registro no dice qué hacer con un denominador 0, y decidirlo ahora sería decidirlo mirando.
**No se cambia la regla.** Al cerrar la fase se informan las dos lecturas: (a) la literal del
script, y (b) la tasa de B contra la de A sólo si A tiene denominador > 0; con A en 0/0, la fila 1
queda «no evaluable» y se dice así, junto con el número absoluto de falsos verdes de cada brazo.

Dato para leerlo, no para decidir: el único mutante vivo que B dejó pasar en esa T06a borra el
`</select>` de `src/vistas.py`, que no toca el enlace a «Publicar». El defecto del falso verde no
lo habría atrapado la mutación. En la tanda 16 (sin interruptor), ola 1 U1 integró T06a con el
mismo requisito en rojo.
