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

## Tercera enmienda: modelos de reemplazo, 2026-12-19 20:00, con 3 olas juzgadas y la 4 anulada

Desde las 14:20 NVIDIA no sirve los modelos grandes del diseño. Ultra da `HTTP 400` («DEGRADED
function») en 22 sondas seguidas cada 15 minutos. MiniMax M3.1 flash y Kimi K3.1 pro no contestan
en 400 s. Step-5 no contesta en 180 s. Mistral Large 4 da `410 Gone`, o sea que el catálogo lo
retiró. Sí responden (sonda de 19:55): Super VL (1 s), Lightning (2 s), Inkling-2-small (9 s),
Qwen4-35B (40 s) y GLM-5.3-flash (85 s). Con el catálogo cambiando, esperar puede no terminar
nunca. Las olas 4 en adelante corren con reemplazos fijados ahora, antes de correr ninguna:

| papel | diseño | reemplazo | por qué ése |
|---|---|---|---|
| arquitecto de tests y respuesta al G0 (`MODELO_ARQ`, `MODELO`) | Ultra | Super VL | es el respaldo que `escribir-tests.sh` ya declara para el arquitecto (`MODELO_ARQ_VUELTA_RESPALDO`) |
| vuelta al arquitecto (`MODELO_ARQ_VUELTA`) | MiniMax, respaldo Super VL | Super VL | se pasa directo al respaldo declarado, en vez de esperar el corte de MiniMax en cada vuelta |
| objetor G0 (`OBJETOR_MODELOS`) | MiniMax, respaldo Kimi | GLM-5.3-flash, respaldo Qwen4-35B | los dos declarados están caídos. El objetor tiene que ser de otra familia que el arquitecto (Nemotron): GLM es el más grande que responde y Qwen4 el siguiente. Ninguno pasó por el banco de objetores |

Lo demás no cambia: ejecutor Lightning, plan, mapa, juez, configs, interruptor, asignación de
brazos y reglas de anulación. Los reemplazos son los mismos en A y B dentro de cada ola, así que la
diferencia pareada d de cada ola sigue midiendo sólo el interruptor. Lo que cambia es el nivel: con
otro arquitecto, A y B pueden integrar más o menos que en las olas 1-3.

- **Estratos.** El estrato lo fija el lanzador con `ESTRATO=1|2`: el valor elige los tres modelos
  y sin él no corre. `asignacion.txt` anota el estrato y los modelos. Un intento pertenece al
  estrato que dice su `asignacion.txt`, no al que diga su número. Las olas 1-3 son del estrato 1.
  La 4 original está anulada y no cuenta. De la 4-r1 en adelante es estrato 2. No se repite
  ninguna ola del estrato 1.
- **Sin volver atrás.** Si Ultra vuelve a mitad del estrato 2, el estrato 2 termina con los
  reemplazos. No se mezclan modelos dentro de un estrato.
- **Decisión.** La tabla de decisión se aplica a las 6 olas juntas, como estaba. Además se informa
  cada estrato por separado. Hay **contradicción entre estratos** cuando el signo de d mayoritario
  en las olas válidas de un estrato es el opuesto del otro (d=0 no suma a ningún lado). Si la hay,
  la lectura conjunta queda «inconclusa por cambio de modelo», diga lo que diga la tabla, y eso
  vale para «confirmada» y para «refutada». La fila 1 (seguridad) no se toca: se informa igual,
  con las dos lecturas que dice la sección del hueco.
- **Anulación.** Sigue igual. Una ola que se corta por plataforma con un reemplazo se repite con
  el mismo reemplazo. Si un reemplazo desaparece del catálogo (410) o no responde en dos sondas
  seguidas, la fase se pausa y se informa. No se elige un tercer modelo sin otra enmienda.
- **Respaldo del objetor.** El objetor puede contestar con GLM o, si GLM se cae, con Qwen4, y no
  necesariamente igual en A y en B. Al cerrar se informa qué modelo contestó en cada brazo de cada
  ola (sale del log del G0). Si en una misma ola los dos brazos tuvieron objetores distintos, se
  marca y se informa el resultado con esa ola y sin ella.
- **Límites conocidos.** Los topes de tiempo (`CORTES_MAX`, `LIMITE_AGENTE`) no cambian, pero con
  modelos más lentos o más rápidos pueden pesar distinto. Lo mide d entre estratos y no se corrige.
  La vuelta deja de ser una segunda opinión de otro modelo: la hace el mismo Super VL.

Escrito con los puntajes de las olas 1-3 a la vista (d = +14, +13, +3). Los reemplazos salen de los
respaldos declarados y de qué responde, no de esos puntajes. La predicción de esta enmienda: con Super
VL de arquitecto, A sigue frenado en una etapa temprana y d queda positivo, aunque más chico que en
las olas 1-2.

## Cierre de la fase 2, 2026-12-20

Corrieron 6 olas válidas. Ninguna se perdió: la 4 necesitó dos repeticiones, una anulada por
plataforma (Ultra caído) y otra por configuración (el objetor no recibía `OBJETOR_MODELOS`,
arreglado en 0ae832a). La Mac no se durmió. Hubo dos cortes de plataforma sueltos (ola 4-r2 U2,
ola 6 U2) y ninguno fue el último freno. Salida de `analizar_fase2.py`:

| ola | estrato | A | B | d | dónde frenó A / B |
|---|---|---|---|---|---|
| 1 | 1 (Ultra) | 2 | 16 | +14 | T06a, tests siguen fallando / pipeline completo |
| 2 | 1 | 2 | 15 | +13 | T06a, vuelta en punto muerto / 15 de 16 |
| 3 | 1 | 2 | 5 | +3 | T06a / T07a, tests de Ultra no pasan su validación |
| 4-r2 | 2 (Super VL) | 6 | 2 | −4 | T07a / T06a, tests siguen fallando, sin mutante vivo («sin diferencia») |
| 5 | 2 | 2 | 2 | 0 | los dos: T06a, tests de Super VL no pasan su validación |
| 6 | 2 | 2 | 2 | 0 | los dos: T06a, tests de Super VL no pasan su validación |

Falsos verdes: A 0 de 2 tareas verdes con requisito; B 2 de 10 (20 %). Mediana de d: 1,5. d<0 en
1 ola y d>0 en 3.

**Veredicto por la regla: fila 1, H1 refutada por seguridad.** Las dos lecturas que pedía la sección
del hueco coinciden. A ahora tiene denominador 2, así que la tasa es evaluable: 20 % contra 0 % son
más de 10 puntos. La lectura literal da lo mismo. La fase 3 no corre, porque pedía la fila 3 o la 4.

**Estratos.** El estrato 1 da d = +14, +13, +3 (signo +). El estrato 2 da −4, 0, 0 (signo −).
Hay contradicción entre estratos. Según la tercera enmienda, eso no toca la fila 1, pero cualquier
lectura de las filas 2-5 queda «inconclusa por cambio de modelo». Sin la ola 5, donde B no tuvo
objetor y A tuvo a Qwen4, la regla da lo mismo: d = 14, 13, 3, −4, 0, falsos verdes sin cambio.

**Predicciones.** Fila 4 o 5: ✗, dio la 1. Estrato 2 «A frenado temprano, d positivo y más chico»:
✗, d fue 0 o negativo.

Lo que sigue no decide nada, pero sirve para la próxima pregunta:

1. **Con Ultra, lo que frenaba a A era la mutación.** En las olas 1-2, B integró 15-16 de 16 con el
   mismo ejecutor. El cuello no estaba en el ejecutor chico.
2. **Los dos falsos verdes de B tienen la misma causa, y no es el interruptor.** Los dos son T06a
   integrada con `acceso_a_publicar` rojo. Los tests de aceptación de T06a sí piden el enlace
   «Publicar» a `#publicar`, pero sólo con el catálogo vacío: llaman a `pagina_avisos([])`. La
   implementación de la ola 2 (U1, `src/vistas.py`) pone el enlace sólo en la rama sin avisos,
   aunque el comentario dice «siempre visible». El juez publica un aviso y busca el enlace en esa
   página. El requisito tiene test, pero el test lo prueba en un solo estado. Los mutantes que
   sobrevivieron (`</select>`, `</article>`, un signo) no tocan ese enlace, y ningún mutante de una
   línea mueve una rama. En la tanda 16, sin interruptor, el método integró T06a una vez con el mismo
   requisito en rojo. La regla de seguridad hizo lo que tenía que hacer, pero la causa está en el
   oráculo, aguas arriba de la mutación. (Primero escribí que ningún test pedía el enlace. Lo revisé
   antes del commit y era falso.)
3. **Con Super VL, el freno se mueve al arquitecto.** En 4 de 6 brazos del estrato 2, los tests de
   T06a no pasaron su propia validación: no declaran el archivo o la clase, o tocan tests viejos sin
   anotarlo. Ahí la mutación no llega a correr, por eso B se comporta como A.
4. **Pregunta siguiente** (pre-registro aparte): ¿pedirle al arquitecto que pruebe cada requisito
   de una vista en sus estados (catálogo vacío y con avisos, con filtros y sin filtros) cierra los
   falsos verdes de B sin volver a frenar a A? Un chequeo de trazabilidad requisito→test no
   alcanza: acá el requisito tenía test. Lo que faltaba era el segundo estado.
