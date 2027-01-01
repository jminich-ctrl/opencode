# Estado — 2026-12-31

Dónde está el método hoy, qué se midió y qué falta. Es el único documento de estado: lo que
estaba en `experimentos/fase2-ta-ESTADO.md` quedó absorbido acá, y los estados, handoffs,
auditorías y planes viejos están en [`historia/`](historia/LEEME.md). Se actualiza al cerrar
cada sesión de trabajo.

- El método: [`METODO.md`](METODO.md); qué pieza está medida y cuál no, en su §«Qué está
  medido y qué no».
- Los experimentos: [`experimentos/README.md`](experimentos/README.md) y los pre-registros
  `experimentos/preregistro-*.md`.
- Por qué se frenaron las tandas: [`experimentos/investigacion-por-que-cuesta-2026-12-10.md`](experimentos/investigacion-por-que-cuesta-2026-12-10.md).

---

## En una frase

El método es **un pipeline**: `scripts/correr-todo.sh` corre, etapa por etapa, el arquitecto
(un modelo grande) escribiendo los tests de aceptación (`escribir-tests.sh`, que valida el
oráculo), un ejecutor chico implementando contra ellos (`correr-plan.sh`, juzgado por el gate) e
`integrar.sh`. Lo medido a favor es TA (tabla de abajo); el pipeline unificado corrió de punta a
punta una vez con agentes reales y todavía no se midió contra las tandas.

## Novedades (2026-12-31)

- **OpenCode queda en pausa; se sigue con pi.** Una corrida por brazo, exploratoria: ninguno entregó. Ver [el registro](experimentos/preregistro-metodo-en-pi.md).
- **Arreglado en main (`9f4115f`):** un ejecutor que pisaba su registro convertía un gate verde en rojo. Suite completa: 2.104 pasan, 5 fallan. Tres son las conocidas y dos son de tiempos.
- **Cortar a un agente ya no tira su trabajo (`4a99f78`, `93c9d17`, en main):** ningún agente tiene tope de tiempo total. El reloj vuelve a cero con cada versión nueva de los archivos y corta tras `SIN_AVANCE_S` sin ninguna (3600 s, número puesto a ojo). Costo aceptado: un agente que escriba cosas nuevas sin parar, aunque no sirvan, no se corta solo.
- **La prueba intermitente del gate escondía una pérdida real:** cortado en plena suite, el gate tardaba 19,7 s en reponer el código y el método lo mata a los 5 s, así que el trabajo quedaba revertido. Ahora lo repone en 0,5 s y apaga la suite.
- **Suite de `93c9d17`:** 2.116 pasan, 4 fallan. Tres son las conocidas. La cuarta, `test_el_mutante_que_cuelga_muere_por_tope…`, pasa 3 de 3 sola, acá y en la versión anterior: mide la suite una vez para fijar el tope y, con la máquina cargada, la segunda medición lo deja corto (6 s contra 6,30). Sigue **intermitente bajo carga**.
- **`/equipo` de pi, sin método, encargo de turnos:** terminó solo, 11 de 11 en el juez, 51,8 minutos. Es una sola corrida. Inventó un horario de 8 a 20 que el pedido no decía, y el juez no lo detecta.
- **`/equipo` de pi, encargo de gastos:** terminó solo, 21 de 21 en el juez, 104 minutos, 80 de ellos en dos revisiones. Con dos encargos, 2 de 2 entregados. Tiene un error que ni el revisor ni el juez vieron: con `--entre Ana,Ana` se pierde la mitad del gasto y los saldos no suman cero. El juez da nota completa a un programa con un error de plata: su 21 no es una medida entera de calidad.
- **El método con pi llegó al final y el producto no sirve:** 4 de 4 tareas en verde en 40 minutos, 0 de 4 pruebas de uso, 3 de 12 en el juez. El encargo no les llega a los agentes: el formato del archivo se perdió al pasar al plan y el autor de los tests inventó otro. Ver [el resultado](experimentos/preregistro-metodo-en-pi.md).
- **Cada proyecto lleva su copia del gate** y el método no avisa si quedó atrasada: los arreglos no llegan a los proyectos ya creados.
- **`/equipo` en recetas:** 12 de 12 en 21 minutos. **En una sesión real con un pacman, no:** casi 9 horas y un juego que no se puede terminar, entregado como completo. El revisor lo avisó en 9 de 11 informes y quien construye nunca lo midió. Causas, cambios y prueba en curso: [el registro](experimentos/preregistro-equipo-como-base.md).
- **El revisor de `/equipo` ahora prueba reglas que se cumplen siempre**, con entradas al azar. Encontró los dos errores conocidos y tres nuevos, sin acusar de más.
- **Sigue, a decidir:** que cada agente reciba `OBJETIVO.md` entero y que una prueba de uso en rojo vuelva a quien programa. Propuesta: tomar `/equipo` como base, que ya hace las dos cosas.

## Dónde quedamos (2026-12-28)

**Sin avance real en lo que importa: el método no entrega productos.** En las dos rondas de plan a producto, 0 de 5 entregados, los cinco frenados por el método. El código del
método no había cambiado desde `1f7fce2`; lo de ese día son documentos y experimentos en pausa.

- **Segunda ronda, cerrada:** recetas y gastos frenaron por el método, así que se dejó de arreglar de a un defecto. Ver [el cierre](experimentos/preregistro-de-plan-a-producto-2.md).
- **Un modelo solo, en pausa:** los mismos encargos y jueces, sin método. Super 120B terminó recetas (12 y 12 de 12), turnos (11 de 11) y gastos (15 y 21 de 21). Lightning 30B es más
  desparejo. **Es exploratorio:** el experimento tiene un defecto y hay que correrlo de nuevo. Ver [el registro](experimentos/preregistro-modelo-solo.md).
- **Entregar no es calidad.** Ningún juez mide diseño, tests ni código. Falta escribir esa medida.
- **Replanteo de la ejecución, en pausa:** [plan](experimentos/plan-ejecucion-20261228.md) y [líneas del contrato](experimentos/preregistro-lineas-del-contrato.md).

**Para retomar, en este orden:** (1) arreglar el lanzador del modelo solo: rechazos de permiso y servidores que quedan prendidos; (2) escribir la medida de calidad; (3) correr las 18 de nuevo;
(4) recién ahí decidir qué parte del método se queda.

## Lo último (2026-12-14 a 2026-12-27)

Leer esto antes de planificar: dos planes propusieron repetir el A/B de la mutación porque su cierre
no estaba acá.

- **A/B de la mutación (fase 2), cerrado el 2026-12-20:** «refutada por seguridad». La mutación
  sigue frenando. Los números y sus límites, en [el cierre](experimentos/preregistro-fase2.md).
- **Tandas 13 a 16, cerradas:** la mediana sigue entre 2 y 2,5 sobre 16. **Gemelos de estado,**
  cerrada el 2026-12-21 sin poder decidir. **Genericidad:** la medición 5 también dio 0/21 en las 3 olas.
- **clasificados-v2:** 3 de 4 tareas. T04 gastó 24,5 h de agente sin cerrar. De sus 30 intentos
  rechazados, 24 pasan las tres pruebas de uso, que cubren un solo recorrido feliz.
- **Tope por tarea, simulado sobre los registros (2026-12-26):** ver
  [el pre-registro y su resultado](experimentos/preregistro-tope-por-tarea.md). No está implementado.
- **Uso contra mutación (2026-12-26):** no alcanza; las seis pruebas de uso ven 1 de 17 rotas. Ver
  [el pre-registro](experimentos/preregistro-uso-contra-mutacion.md).
- **Uso escrito frase por frase (2026-12-26):** no alcanza, 0 de 3. Entre 37 y 41 pruebas por muestra,
  y rechazan del 36 al 96 % de las sanas. Ver [el pre-registro](experimentos/preregistro-uso-por-frase.md).
- **Gemelos de estado, prendidos por omisión (2026-12-26):** ven 14 de las 14 con el enlace sólo en la
  rama vacía y acusan a 1 de 49 sanas. Fuera del catálogo no se arma ninguno. No es un chequeo nuevo: estaba
  apagado. Ver [el pre-registro](experimentos/preregistro-gemelos-archivados.md).
- **Comparar ejecutores (2026-12-27): no se corre.** De 146 tareas archivadas, sólo 14 no cerraron porque el
  código no pasa los tests, y con el tamaño posible no se distingue ni un rival perfecto. Sigue un producto
  entero con el método de hoy: ver [el pre-registro](experimentos/preregistro-producto-hoy.md).
- **Un producto entero con el método de hoy (2026-12-27): se frenó las tres veces antes de escribir código,** por
  tres defectos distintos del método al declarar el corredor y planificar. No dice nada de tests, implementación ni gate.
- **De un plan verde al producto (2026-12-27): 0 de 3 entregados, los tres frenados por defectos del método en la
  ejecución** ([cierre](experimentos/preregistro-de-plan-a-producto.md)). Arreglados en `cfc5b03`. La
  [segunda ronda](experimentos/preregistro-de-plan-a-producto-2.md) también cerró: 0 de 2.
- **Hasta el 2027-01-23 no entran chequeos nuevos.** Sí se corrigen o se quitan los que dan rojos
  falsos.
- **OpenCode queda en 1.19.6.** La 2.x cambia permisos y no corre los plugins de la 1.x; nada de
  eso se ensayó con el método.

## Dónde está el método

- **Plan de unificación** (U01–U06, integrado el 2026-12-11):
  [`experimentos/plan-unificacion-20261211/PLAN.md`](experimentos/plan-unificacion-20261211/PLAN.md).
  Un solo camino y un solo juez del ejecutor (el gate); el camino TA paralelo
  (`ta-tarea.sh` y sus ayudantes) salió. `METODO_TESTS=autor-chico` sólo cambia quién escribe
  los tests.
- **Corrida real** (U05, 2026-12-11): un proyecto chico de 3 tareas (contador de palabras),
  arquitecto Opus 5.5 por `claude -p`, ejecutor Nemotron 3.5 Lightning (NVIDIA). **3/3 verdes al
  primer intento**, los 3 oráculos aceptados al primero, tronco con 50 tests en verde. Encontró
  un defecto del método, arreglado: el commit «gate verde» metía `.pedido.txt` al tronco cuando
  el `.gitignore` del proyecto era corto.
- **Ensayo** (agentes falsos, `scripts/ensayo.sh`): «cumple» cierra 3/3 con la suite verde;
  «miente» lo reprueba el gate; y si el pipeline se detiene antes de que un juez juzgue (la
  plataforma caída), el ensayo ahora da rojo en vez de ✓ — antes daba ✓.
- **Plan de ajuste** (T01–T08, integrado el 2026-12-11):
  [`experimentos/plan-ajuste-20261210/PLAN.md`](experimentos/plan-ajuste-20261210/PLAN.md).

| tarea | qué | estado |
|---|---|---|
| U01 | `METODO.md`, README y LEEME cuentan un pipeline | hecha |
| U02 | `escribir-tests.sh` con el arquitecto como autor (validación del oráculo C4a–g) | hecha, revisada por Codex (G2), correcciones aplicadas |
| U03 | `correr-todo.sh` corre un pipeline; ensayo; C5: un mutante vivo vuelve una vez al arquitecto | hecha, revisada por Codex (G2), correcciones aplicadas |
| U04 | lo que quedó abierto: `con_limite` corta a los N s, coherencia del gate, suite vacía, `validar-plan.py` | hecha, revisada por Codex (G2), correcciones aplicadas |
| U05 | corrida real de punta a punta | hecha: 3/3 |
| U06 | validación de expertos que faltaban (E1–E5) | hecha: E1, E2, E3, E5 adoptados; E4 no adoptado (GPT 0/3 y Nemotron VL 0/3, corrido el 2026-12-12: ven los síntomas, no la causa) |

## Resultados: tandas 3 a 6

Puntaje del juez reservado por ola. Juez v1: 10 requisitos (la base da 5/10); juez v2: 16
requisitos. Ejecutor Nemotron 3.5 Lightning (NVIDIA) en todas.

| tanda | brazo | arquitecto | ola 1 | ola 2 | ola 3 | mediana | fuente |
|---|---|---|---|---|---|---|---|
| 3 | TA2 (brazo v4) | Opus 5.5 | 10 | 10 | 9 | **10**/10 | `experimentos/preregistro-tanda3-ta.md` |
| 3 | TAN (brazo v4) | Nemotron 3 Ultra | 8 | 8 | 10 | 8/10 | ídem |
| 4 | TAV (brazo de la fase 2) | Opus 5.5 | 10 | 10 | 10 | **10**/10 | `experimentos/preregistro-tanda4-ta.md` |
| 5 | TAU (brazo v5) | Nemotron 3 Ultra 550B | 10 | 8 | 10 | **10**/10 | `experimentos/preregistro-tanda5-ta.md` |
| 5 | TAS (brazo v5) | Nemotron 3.5 Super VL 120B | 10 | 8 | 8 | 8/10 | ídem |
| 5 | TAM (brazo v5) | Mistral Large 4 | 6 | — | — | — | ídem (olas 2 y 3 sin correr) |
| 6 | TAU, TAS (brazo v6, juez v2) | Ultra, Super | — | — | — | sin puntaje | `experimentos/preregistro-tanda6-ta.md` |

Para comparar, la fase 2 (ejecutor Qwen3-Coder-30B, `experimentos/preregistro-fase2-ta.md`): TA
7/7/7, arnés mínimo A 5/5/5, método viejo M 5/sin dato/5.

Lo que dicen, según la regla de decisión de cada pre-registro:

- **Tanda 3:** los arreglos del brazo se quedan; Nemotron Ultra no reemplaza a Opus (mediana 8
  y una anulación de plataforma). El salto desde la fase 2 no tiene causa única: cambiaron a la
  vez el brazo y el ejecutor.
- **Tanda 4:** con el brazo de la fase 2 y Lightning da 10/10/10, así que **el salto es del
  ejecutor**. Por qué Lightning rinde más que Qwen (modelo, proveedor o caídas de ColabHive) no
  está medido.
- **Tanda 5:** **Ultra reemplaza a Opus como arquitecto** (al nivel de Opus, no por encima).
  Las olas perdidas de TAU y TAS caen todas en T08b y el enlace del catálogo a la ficha: un
  defecto del plan, no del arquitecto.
- **Tanda 6:** cortada el 2026-12-10 ~22:30, sin puntaje del juez. En la ola 1 la trazabilidad
  rechazó dos oráculos que callaban cláusulas y el arquitecto los corrigió en el reintento.

Lo que el juez no mide (revisión del entregable de la tanda 3): los 6 sitios funcionan y
escapan el texto, pero ninguno tiene CSS, formato de pesos ni conserva el formulario tras un
error. Y en la tanda 5, ola 3 TAU (10/10 con el juez v1), el ejecutor arma el enlace a la ficha
con el título **sin escapar**: inyección de HTML guardada, el único caso de 9 proyectos de las
tandas 4 y 5.

## G0 adversarial (2026-12-11)

`planificar.sh` hace que otra familia ataque el plan cuando ya valida (`scripts/objetar-plan.sh`,
Codex por omisión): las objeciones quedan en `OBJECIONES-G0.md` y el arquitecto acepta o descarta
cada una con motivo; G0 y `correr-todo.sh` no siguen con alguna sin responder. Medido antes de
adoptarlo: sobre el plan de la tanda 5, GPT encontró el defecto de T08b en 3/3 y 0/3 en el control
arreglado, más tres defectos reales que el G0 automático había dejado pasar
([`experimentos/g0-adversarial-20261211/`](experimentos/g0-adversarial-20261211/RESULTADOS.md)).
Kimi corrió después (2026-12-12): 3/3 sobre el defecto, 0/3 en los dos controles, igual que GPT.

**2026-12-12, refuerzo:**
- **Mutación sin rojos falsos.** Los tests que ya pasaban también matan mutantes
  (`SUITE_REGRESION`), y el gate nombra el test que mata a cada uno.
  [Pre-registro y resultados](experimentos/preregistro-mutacion-regresion.md).
- **El mensaje falso «es del entorno».** Ya no sale cuando la vuelta C5 deja el oráculo idéntico.
- **Experto de UX/UI en dos capas.** La capa 1, `scripts/revisar-ux.py`, es determinista: entra
  en `revisar_entregable.sh` y no bloquea. La capa 2 es Claude con la rúbrica de Nielsen: 6/8
  sobre defectos sembrados a ciegas (7/8 con la captura angosta corregida), 6/6 «sin estilos» en la tanda 3, 0 FP.
  [Resultados](experimentos/experto-ux/RESULTADOS.md).

Los tres pasaron por la revisión G2 de Codex, que encontró 13 problemas; están corregidos y cada
uno tiene su test.

## Pendientes

1. **Tandas 7 y 8, cerradas (2026-12-12).**
   - **Tanda 8** (unificado): mediana 2/16 en los dos brazos (olas 2–4). Ningún brazo califica. Se
     detiene en el gate: en la mutación, que ya está arreglada, y en el defecto de compatibilidad
     de T06a.
   - **Tanda 7** (techo L): mediana 4/16 en los dos brazos, con una ola de LS en 14/16. Su regla no
     se puede aplicar, porque la tanda 6 no tiene puntaje.
   - **Lo que sigue es la tanda 9** (punto 4), y antes conviene resolver la compatibilidad de T06a
     en el plan. El G0 adversarial ya la marca.
2. ~~Jose lee los planes de ajuste y de unificación~~. Hecho el 2026-12-12 por un revisor
   independiente que hizo de Jose. Firmó A1–A8, U2 y U3; vetó U1, U4, U5 y la línea base de
   «3 fallas».
   - **T08: el test de copias del gate estaba rojo en HEAD.** El commit 6108a50 cambió la
     plantilla y no los ejemplos. Ya está arreglado: las copias tienen el cambio y su
     `correr-suite.sh` tiene `--fallas-estricto`.
   - **U4 (Opus por omisión):** revertido. El arquitecto de `escribir-tests.sh` vuelve a ser Ultra
     por opencode, y `ARQ_MOTOR=claude` queda como opción.
   - **U1 (el gate como juez):** la tanda 9 es la medición. Si la mutación vuelve a dar rojos falsos
     en 2 o más olas, pasa a aviso.
   - **U5:** la tabla de METODO.md ya no dice «funciona»; registra el 2/16 de la tanda 8.
   - **Línea base:** se corre la suite completa antes de cada commit, no un subconjunto. El rojo
     de T08 se escapó por correr un subconjunto.
   - Los estados de los dos PLAN.md quedaron al día.
3. **Sin medir todavía**: si los arreglos v4 ayudan con un ejecutor más débil que Lightning; las
   muestras independientes del ejecutor cuando el reintento lineal se estanca; la vuelta al
   arquitecto por mutantes vivos (C5 de U03), que sólo se ejercitó con agentes falsos; y las
   ideas 2 y 3 de Groovinads, adoptadas como texto.
4. **Tanda 9, cerrada (2026-12-13):** 2/16 en las 6 olas, y ningún brazo califica. T06a no se
   integra en ninguna ola. [Veredicto](experimentos/preregistro-tanda9.md).
5. **Banco de arquitectos de NVIDIA, cerrado (2026-12-13):** 10 modelos, k = 2. T06a se integró
   en 0 de 20 corridas, así que no hay ganador y Ultra sigue por omisión. MiniMax, Mistral y Step
   quedaron sin medir porque la plataforma los da por DEGRADED. Al mirar el contrato de T06a
   apareció la causa de fondo: el G0 delegaba en «la persona mantenedora» corregir tests viejos.
   Ahora `validar-plan.py` lo rechaza.
   [Resultado](experimentos/preregistro-banco-arquitectos-nvidia.md).
6. **Genericidad** (CLI de gastos, juez ciego de 21 chequeos). La medición 1 se anuló por
   defectos del método que destapó el dominio. Las mediciones 2 y 3 dieron 0/21 en las 3 olas.
   - **Medición 2:** destapó un verde falso. El juez miraba el directorio, donde el planificador
     había dejado código, y dio 21/21 con el plan en rojo. Ahora el juez corre sobre HEAD.
   - **Medición 3:** dos (a), arregladas: el rojo de test compartido no decía el camino, y un
     enunciado repetido no tenía salida para el arquitecto.
   - **Medición 4:** 0/21 ×3 con 3 (a), arregladas. La medición 5 corre sobre `51343d0`.
   [Mediciones](experimentos/preregistro-genericidad.md).
7. **Tandas 10 y 11, cerradas (2026-12-13), todo NVIDIA, con Kimi de objetor.**
   - **Resultados:** T06a se integró por primera vez, en 1 de 6 olas en cada tanda. El máximo
     es 5/16 (tanda 11, ola 3, UU) y las medianas siguen en 2/16.
   - **Arreglos (a) que salieron de ahí, con par, brazo nulo y G2 de Ultra:**
     - el contrato heredado;
     - el pedido al objetor y el rojo de «intocable» sobre un test;
     - la vuelta por mutantes mientras haya progreso;
     - todos los tests sin anotar en un solo rechazo.
   - **Lo que queda es (c):**
     - Super queda descartado como arquitecto de tareas que corrigen tests viejos (3 de 3).
     - Ultra no usa la salida «Sobra:» de la vuelta por mutantes.
     - Lightning deja archivos fuera del alcance.
   - **Próximo:** una tanda con el objetor que reintenta (`objetor-kimi-reintento.sh`: quedó ⊘
     en 3 de 6 olas de UU) y el método en `4679538` o posterior. Hay que buscarle reemplazo a
     Super o dejar sólo UU.
   [Tanda 10](experimentos/preregistro-tanda10.md), [tanda 11](experimentos/preregistro-tanda11.md).
8. **Tanda 12, cerrada (2026-12-14):** Ultra replicado, sin Super.
   - **Resultados:** U1 2, 6, 4 y U2 2, 3, 2. El máximo pasa a 6/16; la mediana, a 2,5. T06a
     se integró en 3 de 6.
   - **Detenciones:** ninguna (a). (c) de Ultra en 4 de 6, tres de ellas la vuelta por
     mutantes con el oráculo idéntico; ese caso ya da rojo del intento (`[C5v]`, `f1ad59e`).
     (c) de Lightning en 2.
   - **Objetor:** el reintento no alcanzó (⊘ en 2 de 6). El v2 tiene tope por intento.
   - **Genericidad:** la medición 4 cerró en 0/21 con 3 (a), arregladas en `51343d0`. La
     medición 5 corre sobre `51343d0`.
   - **Próximo:** la tanda 13, pre-registrada.
   [Tanda 12](experimentos/preregistro-tanda12.md), [tanda 13](experimentos/preregistro-tanda13.md).
9. ~~Rutas con espacios en `mutar.py`~~ resuelto el 2026-12-12 (`git diff -z` y `ARCHIVOS`, una
   ruta por línea).
10. ~~El desborde en el teléfono~~ resuelto el 2026-12-12: `capturar.sh` lo mide con un `iframe`
   de 390 px del mismo origen, y la capa 2 sube a 7/8 sobre los sembrados.
