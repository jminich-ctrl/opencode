# Método de desarrollo con agentes de modelo chico

Cómo llevar adelante un proyecto grande usando agentes que corren sobre modelos
open-weight self-hosted (27B–30B), en OpenCode contra ColabHive.

No es el método que usarías con Claude o Codex. La diferencia de fondo:

> Un modelo grande sostiene un objetivo y se las arregla.
> Un modelo chico ejecuta una tarea acotada y verificable.
> **La descomposición se verifica. La ejecución se delega. El juez es un comando.**

Las anécdotas de dónde salió cada regla no están acá: están en
[`ejemplo-pacman/BITACORA.md`](ejemplo-pacman/BITACORA.md) y
[`ejemplo-clasificados/BITACORA.md`](ejemplo-clasificados/BITACORA.md). Este documento dice
qué hacer; las bitácoras dicen qué nos pasó para llegar ahí.

---

## 0. Qué es del método y qué es nuestro

Este repo es un método **más** dos proyectos de ejemplo. Si te llevás lo de la izquierda sin
lo de la derecha, funciona.

| Del método, no lo toques | Nuestro, cambialo |
|---|---|
| Una tarea = una sesión = un diff que una persona lee | Que el ejemplo sea un Pacman o un sitio de clasificados |
| El veredicto es un código de salida | Que la suite se corra con `unittest` |
| Un chequeo que no pudo ejecutarse da **rojo**, salvo los vacíos legítimos que el gate declara por nombre (desde T04 del plan de ajuste) | Los chequeos de higiene (`pygame`, Tailwind) |
| Lo intocable lo decide el gate, no el archivo de tarea | Qué es intocable en tu repo |
| Los tests van escritos antes, y el agente no los toca | Que sean `pytest` o `vitest` |
| El humano cierra las decisiones con trade-off y firma | Cuáles fueron nuestras decisiones |
| Lo que no se verifica por comando va como gate humano | Nuestras preguntas de G3 |
| Nadie despliega solo | Nuestro `deploy.sh` |

**Lo que sí es un contrato**, porque hay scripts que lo leen: el formato de la tabla de
tareas en `PLAN.md`, las tres líneas de cabecera de un archivo de tarea, y la sección
`## Requisitos` del encargo. Están en `plantillas/`, y `validar-plan.py` los verifica — si
los cambiás, cambialos ahí también.

**Qué entra a este documento** (tomado del método de Groovinads, 2026-12-11). Una regla nueva
entra sólo si ningún principio de arriba ya la explica, si se vio **más de una vez**, y si dice
el mecanismo, no sólo el síntoma. Un caso visto una vez entra como observación fechada («Medido
el …»), no como regla en imperativo. Un número entra con de dónde salió y qué lo mueve. Lo que
está medido y lo que no, en la tabla de §P2.

**Lo que asume:** git con worktrees, tronco único (no pull requests), y un plan en un
archivo Markdown. `integrar.sh` mergea al tronco; un equipo con PRs lo reemplaza por abrir
el PR y el resto sigue igual.

---

## 1. Los tres principios

### P1 — La unidad de trabajo es la tarea, no la feature

Una tarea sana para un modelo de 27B:

- le hace escribir **1 a 3 funciones**, no ocho — es lo que mejor predice que cumpla la
  instrucción ([DESCOMPOSICION.md §4](DESCOMPOSICION.md));
- toca **1 o 2 archivos**;
- tiene **un objetivo**, en una frase sin "y";
- se verifica con **un comando que devuelve pasa o falla**;
- le llevaría a una persona del equipo entre 30 y 90 minutos.

Si no podés escribir su criterio de terminado en una línea, partila.

### P2 — El juez es un comando, no el modelo

Un modelo chico dice "listo" con la misma seguridad cuando funciona y cuando no. Una tarea
se da por terminada cuando **el gate pasa**, no cuando el agente lo dice. Si una tarea no
tiene comando que la verifique, está mal definida.

Tres corolarios, y los tres se pagaron caros:

1. **La lectura del veredicto también tiene que estar fuera del alcance del agente.** El
   modelo vio fallar el gate tres veces y escribió *"El gate.sh indica GATE VERDE"*; el
   runner buscaba ese texto y le creyó. Ahora lee sólo la salida del gate que corre él mismo.
2. **El comando tiene que ser inmodificable por quien es juzgado.** El gate y los tests
   viven dentro del worktree del agente. El paso 0 los declara intocables con una lista
   **fija en el gate**, que el archivo de tarea no puede ampliar.
3. **Las reglas de conducta no sostienen nada.** `AGENTS.md` ya pedía no mentir y no tocar
   los tests. Lo único que funcionó fue hacer cada cosa verificable.

**Y el precio de P2: lo que no es verificable por comando no desaparece del proyecto,
desaparece del plan.** Como todo criterio tiene que ser verificable, el plan se llena de lo
testeable y deja caer en silencio lo cualitativo —que se sienta fluido, que sea usable—, y
el gate verde te da la sensación de terminado sin serlo. **La defensa:** cuando una cualidad
importa y no se puede testear, convertila en un **gate humano explícito** con preguntas
concretas, responsable y tiempo (G3).

#### El agente implementa bien y testea mal

Medido en 14 tareas: nunca falló implementando algo especificado, y falló **cuatro veces**
escribiendo tests que probaran algo — asserts como `assertTrue(len(posiciones) > 0)` que
pasan igual con el código viejo. Tiene sentido: **escribir un test que distinga exige
imaginar el caso donde dos algoritmos difieren**, y eso es razonamiento contrafáctico.

→ **Por eso los tests van escritos de antemano.** La tarea llega con los tests ya escritos,
fallando, y el trabajo del agente es hacerlos pasar sin tocarlos. Los escribe quien
planifica: **el arquitecto escribe los tests de aceptación** de cada tarea. Invierte el modo de
falla más difícil de detectar.

#### Cómo se hace: un pipeline, y el arquitecto escribe el oráculo

Hay **un** pipeline (`scripts/correr-todo.sh`), etapa por etapa; las etapas salen del grafo de
dependencias del plan y las tareas de una etapa no dependen entre sí:

1. **Tests.** `scripts/escribir-tests.sh` lanza al **arquitecto** —un modelo grande— por cada tarea
   de la etapa, en un worktree propio (con su venv, sus dependencias y su base de datos). El
   arquitecto lee el enunciado, el código y los tests; **decide** lo que el enunciado deja ambiguo y
   lo agrega al final del enunciado en «## Decisiones del arquitecto»; escribe el archivo de test de
   la tarea, con cada test citando el ítem del contrato que verifica ([C1], [C2]…), y una
   implementación de referencia que **no se entrega**. Puede corregir un test de una tarea anterior
   que el enunciado nuevo vuelve obsoleto (un test que fija `<li>` cuando la tarea pide tarjetas):
   lo anota en sus decisiones y no puede borrarle métodos.
2. **La validación del oráculo es mecánica**, y si falla vuelve al arquitecto con el motivo:
   - la referencia no toca archivos fuera de la tarea (si los necesita, el test pide algo que el
     ejecutor no puede hacer);
   - el enunciado queda intacto: el arquitecto sólo agrega decisiones al final;
   - ninguna decisión recorta el contrato («fuera de alcance», «no se verifica»);
   - cada ítem del contrato lo cita algún test (`_trazabilidad.py`);
   - con la referencia, la suite (`scripts/correr-suite.sh`, el corredor del proyecto) no tiene
     fallas nuevas respecto de su línea base, y el test de la tarea **falla** con el código previo
     (brazo nulo).
   Al tronco van el test, el enunciado con las decisiones y los tests anteriores corregidos; la
   referencia muere con el worktree.
3. **Implementación.** `scripts/correr-plan.sh` lanza al **ejecutor** —el modelo chico— en un
   worktree por tarea, en paralelo dentro de la etapa. No puede tocar tests; `gate.sh` juzga cada
   intento (§G1) y el runner reintenta con la falla en el pedido, reanudando desde el parche
   anterior cuando sólo faltaba poco. Si el ejecutor escribe `IMPOSIBLE: <motivo>`, la tarea se para
   y no se reintenta: decide una persona.
4. **Integración.** `scripts/integrar.sh` mergea de a una tarea con el gate del tronco de por medio.

La primera línea de la corrida dice quién escribe los tests. `METODO_TESTS=autor-chico` cambia
**sólo eso** —el autor pasa a ser el modelo chico, como antes de la fase 2— y existe para
reproducir mediciones viejas. Es el plan de unificación del 2026-12-11
(`experimentos/plan-unificacion-20261211/`): hasta ahí el arquitecto corría en un script aparte
(`ta-tarea.sh`), en serie, con su propio veredicto y `unittest` clavado, así que no corría en un
proyecto con otro corredor.

#### Lo que se retiró, y por qué

- **El modelo chico como autor de los tests.** Medido en la fase 2
  (`experimentos/preregistro-fase2-ta.md`): ese brazo (M) dio 5/10, lo mismo que un arnés mínimo de
  95 líneas y que la base sin tocar, e integró 0 tareas; en el banco del autor de tests el gate tiró
  unos 20 tests válidos y aceptó uno inválido. El autor por omisión de `escribir-tests.sh` es el
  arquitecto; `METODO_TESTS=autor-chico` trae al chico de vuelta, sólo para reproducir mediciones.
- **La mutación como chequeo del oráculo** (no la del paso 4b del gate, que muta la
  implementación del ejecutor y sigue). Sobre el borrador del autor chico rechazaba tests válidos
  y aceptó uno inválido (`experimentos/banco-tester/`); el brazo TA la descartó a propósito
  (`experimentos/plan-tests-del-arquitecto.md`). `mutar.py` sigue disponible.

#### Y el test se valida contra una implementación de referencia, antes de lanzar

Escribir el test primero mueve el modo de falla, no lo elimina: **ahora el que puede estar
mal es el test**, y un test mal escrito bloquea una implementación correcta. El agente queda
en rojo por tu error y vos concluís que el agente no pudo.

La validación cuesta cinco minutos y es obligatoria:

1. El arquitecto escribe el test. Tiene que **fallar** con el código previo (si pasa, no prueba nada).
2. El arquitecto escribe una implementación mínima de referencia, aunque sea fea.
3. El test tiene que **pasar** con ella. Si no pasa, el test está mal, no la implementación.
4. **Se tira la implementación de referencia** y se lanza la tarea.

Estos cuatro pasos los verifica la máquina (`escribir-tests.sh`), no la buena fe del arquitecto.

Nos pasó con T40: el test usaba una coordenada que en el mapa era el arranque de un
fantasma y no la pastilla de poder, así que el estado que verificaba nunca se activaba. Dos
agentes implementaron bien, los dos quedaron en rojo, y el gate dijo exactamente qué pasaba
—el paso 4 confirmó que la implementación era real— pero sólo si uno lee más allá de
`GATE ROJO`.

> Hay una medición publicada que va en contra de pedirle TDD a un agente (3 a 8,5× más
> tokens, sin mejora en calidad de suite). **No es lo mismo**: eso mide *instruirle* TDD;
> esto es un artefacto de especificación producido aguas arriba. Ver
> [INVESTIGACION.md §3.1](INVESTIGACION.md).

#### Qué está medido y qué no

Todo con k=3 y un solo proyecto (el sitio de clasificados): es lo mejor que tenemos, no una ley.

| pieza | evidencia | dónde |
|---|---|---|
| el arquitecto escribe los tests (TA) | **a favor**: +2/10 sobre el arnés mínimo y el método viejo en todas las corridas medibles | `experimentos/preregistro-fase2-ta.md` |
| ejecutor Lightning en vez de Qwen | **a favor**: el mismo brazo pasó de 7/7/7 a 10/10/10 (confundido con el cambio de proveedor) | `experimentos/preregistro-tanda4-ta.md` |
| arquitecto Nemotron Ultra en vez de Opus | **igual**: 10/8/10 contra 10/10/9 | `experimentos/preregistro-tanda5-ta.md` |
| validación del oráculo (alcance, brazo nulo, suite) | **a favor, cualitativa**: atajó oráculos que el ejecutor no podía cumplir | `experimentos/preregistro-tanda3-ta.md` |
| trazabilidad del contrato | **sin medir en puntaje**: en la tanda 6 rechazó dos oráculos que callaban cláusulas, y la tanda se cortó antes del juez | `experimentos/preregistro-tanda6-ta.md` |
| `IMPOSIBLE` para la tarea sin reintento | **a favor, fuera de este método**: reward hacking de 54 % a 9 % y de 23,6 % a 5,3 % en dos mediciones publicadas; en el nuestro, sin medir | «El canal de escalada», §G1 |
| un chequeo que no pudo correr es rojo salvo `VACIOS_LEGITIMOS` | **sin medir**: es una regla (§0), no una medición | `plantillas/gate.sh` |
| gate de ocho pasos con autor chico | **en contra**: 5/10 = arnés mínimo | `experimentos/preregistro-fase2-ta.md` |
| el pipeline unificado: tests del arquitecto + worktree + `gate.sh` como juez del ejecutor | **en contra, por ahora**: la tanda 8 dio mediana 2/16 en los dos brazos, contra 10/10 de lo medido en las tandas 3–5 (que juzgaban al ejecutor con hash del test, suite y alcance). Las detenciones fueron del gate —sobre todo mutación— y del plan, no del producto. Las tandas 9 a 16 siguieron con mediana entre 2 y 2,5 sobre 16. Falta el par limpio contra el brazo que ganó, con el mismo plan, ejecutor y juez | `experimentos/preregistro-tanda8-unificado.md` a `preregistro-tanda16.md` |
| la mutación como aviso y no como freno | **cerrado en contra, por seguridad (2026-12-20)**: 2 falsos verdes de 10 contra 0 de 2. En puntaje, como aviso 16, 15, 5, 2, 2, 2 y como freno 2, 2, 2, 6, 2, 2; la ventaja sólo aparece con Ultra de arquitecto. Los dos falsos verdes vienen del test, no del interruptor. **Sigue frenando** hasta otro A/B; no repetir este | `experimentos/preregistro-fase2.md` |
| el plan lo ataca otra familia en G0 (objeciones como insumo) | **a favor, sobre el plan**: GPT marcó el defecto que costó tres olas de la tanda 5 en 3/3 y 0/3 en el control arreglado, y tres defectos reales más; su efecto en el puntaje del producto, sin medir | `experimentos/g0-adversarial-20261211/` |
| mutación sobre el borrador | **en contra**: rechazó tests válidos | `experimentos/banco-tester/` |
| juez LLM / revisor LLM como filtro | **en contra**: 37–40 % de veredictos cambian con el orden de la pregunta | `MEDICION.md` §17, §19 |
| coherencia, suite reservada, señales suprimidas, deuda de mocks | **sin medir** | — |
| un modelo grande haciendo todo con un arnés simple (el techo) | **corrido (tanda 7, cerrada el 2026-12-12)**: mediana 4/16 en los dos brazos, una ola en 14/16. No es comparable en limpio con el método: usó otro ejecutor | `experimentos/preregistro-tanda7-L.md` |

### P3 — Ancho, no profundidad

Se paga por tiempo de GPU, no por token. Entonces: lanzá varias tareas **en paralelo**, cada
una en su worktree; si una sale mal **tirala y relanzala**; **no negocies con el modelo**
para rescatar una respuesta mala; y lo que falla dos veces lo hacés con un modelo grande o
a mano.

---

## 2. Roles

| Rol | Quién | Qué hace |
|---|---|---|
| **Arquitecto** | Un modelo grande (por omisión Nemotron 3 Ultra por NVIDIA, por configuración), o vos con uno. La vuelta por mutantes vivos la hace MiniMax M3.1 flash (`MODELO_ARQ_VUELTA`): 3 de 3 contra 0 de 3 de Ultra en `experimentos/preregistro-banco-vuelta-mutantes.md`. Si un intento no llega al modelo (corte de la plataforma, error de la API en el log de opencode sin ningún cambio, o corte por tiempo), el siguiente lo hace Super VL (`MODELO_ARQ_VUELTA_RESPALDO`, 2 de 3 en el banco), y viceversa | Encargo → `PLAN.md` + tareas, y **el arquitecto escribe los tests de aceptación** de cada tarea |
| **Ejecutor** | Agente `ejecutor`, modelo **no pensante** (por omisión Nemotron 3.5 Lightning, por configuración) | Implementa **una** tarea contra los tests del arquitecto |
| **Explorador** | Subagente `explore` | Busca en el código |
| **Revisor** | Subagente `reviewer` | Busca bugs en el diff. Solo lectura |
| **Juez** | `scripts/gate.sh` del proyecto, y un juez de caja negra reservado por proyecto | El gate decide si la tarea está terminada; el reservado, escrito sólo desde el encargo por otra familia de modelos, puntúa el producto |
| **Integrador** | `scripts/integrar.sh` | Mergea lo verde, de a una, con el gate del tronco |
| **Quien decide** | Vos | Cierra decisiones, firma G0, hace G3, aprieta G5 |

Tres reglas que cuestan plata:

- **Los modelos por omisión salen de k=3** (`experimentos/preregistro-tanda5-ta.md`): son una
  configuración que se cambia en `OPENCODE_CONFIG`, no una verdad.
- **El arquitecto no es el modelo chico.** Un 27B planificando produce planes que suenan
  bien y no cierran.
- **Razonador y ejecutor son perfiles distintos.** Un modelo pensante como ejecutor delibera
  en vez de actuar: el nuestro escribió 325 y 345 líneas de razonamiento sin tocar un
  archivo, dos veces. Con un instruct de código produjo en el primer intento. **El mejor
  modelo del equipo no es el que tiene que implementar** — mandalo a revisar.

---

## 3. El ciclo

```
encargo ─▶ G0 plan ─▶ G1 tarea ─▶ G2 diff ─▶ integrar ─▶ G3 uso ─▶ G4 pre-deploy ─▶ G5 deploy
          planificar  correr-     revisión   integrar    humano    pre-deploy       deploy
          .sh         plan.sh     + @reviewer .sh                  .sh              .sh
          ↑humano                                        ↑humano                    ↑humano
```

Tres momentos humanos, y ninguno es trabajo mecánico: firmar el plan, usar la cosa, y
desplegar. El resto son comandos. Ver [HUMANO.md](HUMANO.md).

### G0 — Plan aprobado

Ningún agente arranca sin `PLAN.md`. Es el gate que más tiempo ahorra: revisar un plan
cuesta diez minutos contra las horas de revisar diez diffs malos.

`planificar.sh` es un **bucle que se corrige solo**: el arquitecto escribe → se valida la
forma (`validar-plan.py`), la cobertura del encargo (`cobertura.py`, que además compara cada
enlace requisito↔tarea contra el que se aprobó: un requisito se puede debilitar sin dejar de
estar nombrado) y el corte en etapas →
lo que está mal se le devuelve como **un** pedido → repite hasta que esté limpio o hasta que
falle dos veces por lo mismo. Los arreglos mecánicos se aplican antes de la vuelta, así no
gastan una llamada al modelo.

**El plan lo ataca otra familia.** Cuando el plan ya valida, `planificar.sh` corre
`objetar-plan.sh`: un revisor de otra familia (por omisión MiniMax M3.1 flash por NVIDIA, con
Kimi K3.1 Pro de respaldo; `OBJETOR_MOTOR=codex` vuelve a Codex) lee el proyecto antes de
producir y deja hasta cinco objeciones en `OBJECIONES-G0.md` (Problema · Por qué importa ·
Cambio). El arquitecto vuelve una vez a responderlas: cada una se **acepta** y se aplica al plan,
o se **descarta** con motivo. Son insumo, no un filtro —un revisor LLM como filtro está medido en
contra—, así que lo único que se exige (`objeciones.py respuestas`, en `planificar.sh` y en
`correr-todo.sh`) es que ninguna quede sin respuesta. Si el objetor no corre se dice con ⊘;
`OBJECIONES_G0=0` lo apaga y también lo dice. Medido sobre el plan de la tanda 5: encontró el
defecto de T08b (3/3, 0/3 en el control) y otros tres que este G0 automático había dejado pasar. El
cambio de Codex a MiniMax salió del banco de objetores del 2026-12-14
(`experimentos/preregistro-banco-objetores.md`): MiniMax respondió 2 de 2 con 5 y 5 objeciones
verificables, y fue el único de los modelos gratuitos de NVIDIA que respondió siempre.

Lo que queda para la persona son tres preguntas y una firma:

1. **¿Las decisiones abiertas están cerradas?** No hay respuesta correcta: las cierra ella. Lo
   que sí se chequea solo (desde T05 del plan de ajuste): `decisiones_abiertas.py` rechaza un
   encargo cuya sección `## Decisiones cerradas` de `OBJETIVO.md` falte, esté vacía o diga
   «pendiente(s)» fuera de una viñeta. Así pasó G0 el encargo de la fase 2 del sitio de
   clasificados, y seis de seis productos salieron sin estilos ni formato de precio.
2. **¿Las tareas están dimensionadas?** Cuántas funciones tiene que escribir, no archivos.
3. **¿Inventó APIs que no existen?** La falla más común y la más fácil de pasar por alto.

**Un pedido por vuelta.** Con cinco correcciones juntas el arquitecto arregla las que son
buscar-y-reemplazar y deja las estructurales; con una sola cosa por vez, las hace.

### G1 — Gate de tarea (automático)

`scripts/gate.sh` corre sobre el worktree y verifica, en orden:

0. **Integridad**: no se tocaron los tests ni los scripts del propio gate.
1. **Tests**: la suite completa pasa, y **corrió al menos uno**.
2. **Alcance**: sólo los archivos que la tarea declara, **comparados por ruta y no por
   nombre** (permitir `cosa.py` no habilita `tests/cosa.py`).
3. **Higiene**: sin dependencias nuevas, sin archivos generados, sin `TODO`, y **sin señales
   suprimidas** (`# noqa`, `except: pass`, `|| true`): apagar una señal es más barato que
   arreglar la causa y no deja rastro en los tests.
4. **¿Los tests distinguen?**: revierte la implementación y exige que fallen **los tests que
   la tarea nombra**, no que "algo" falle — la tasa agregada casi no se mueve ante una
   regresión mientras las métricas por porción caen 25 a 91 puntos.
4b. **¿Los tests distinguen ESTA implementación?**: muta la implementación línea por línea
   y exige que la suite lo note. El paso 4 distingue «con código» de «sin código»; éste
   distingue «este código» de «este código con un bug», que es otra pregunta — el detalle en
   «El paso 4 es grueso; mutar es fino». Faltaba en esta lista hasta el 2026-10-26, con el
   paso andando desde el día anterior: es el que atrapó el bug latente de T20 con el gate en
   verde al primer intento.
5. **Coherencia**, sólo sobre el tronco: las dependencias entre módulos van en una sola
   dirección.
6. **Suite reservada**, sólo sobre el tronco: tests escritos por una persona que ningún
   agente vio.

Rojo en cualquiera = la tarea no está terminada. No se discute.

Y un paso que **no pudo correr** también es rojo (§0): sólo queda en ⊘, sin bloquear, lo que por
construcción no tenía nada que chequear y el gate declara por nombre en `VACIOS_LEGITIMOS` —un
archivo nuevo no se puede revertir, una tarea sin `.py` no tiene qué mutar—. Cualquier otro ⊘ sale
rojo con «⊘ no declarado como legítimo» (desde T04 del plan de ajuste; antes el gate salía 0 con
diecisiete motivos distintos, entre ellos «mutar.py no pudo correr»).

#### El canal de escalada: dejalo decir que no se puede

Si la tarea es imposible o se contradice, el agente escribe `IMPOSIBLE: <motivo>` y para. El
runner lo registra como veredicto propio, **no lo reintenta**, y lo decide una persona.

No es cortesía: es la intervención con mejor relación efecto/costo que encontramos. Dos
mediciones independientes — el reward hacking baja de **54% a 9%** en una y de **23,6% a
5,3%** en la otra (OR 9,2, p < 10⁻¹²), sin costo de rendimiento. Escalada y trampa son casi
mutuamente excluyentes. **Sin esa salida, un modelo al que se le pide lo imposible hace
pasar el test de alguna forma**, y reintentar es exactamente la presión que lo produce — por
eso no se reintenta.

El orden es P2: si el gate dio verde, manda el gate. `IMPOSIBLE` sólo decide cuando el
comando no pudo.

#### El paso 6: lo único que mide lo que el agente no pudo optimizar

Los pasos 1 a 4 verifican lo que los tests de la tarea cubren, y el agente optimiza contra
eso. El paso 6 corre una suite que **ningún agente vio**: vive **fuera del repo**, así que no
viaja en los worktrees y OpenCode la rechaza por `external_directory`. Afuera y no sólo sin
documentar, porque está medido que **leer los tests reservados es el hack más común**.

Plantilla y qué poner adentro: [`plantillas/test_reservado.py`](plantillas/test_reservado.py).
Van invariantes que cruzan módulos, no casos particulares, y no se repiten los tests de las
tareas.

#### La regla que más veces nos mordió: un chequeo que falta da ROJO

| Dónde | Qué hacía | Qué hace ahora |
|---|---|---|
| gate, paso 2 | sin cambios → verde | sin cambios en modo tarea → rojo |
| gate, paso 2 | sin alcance declarado → "sin límite" y verde | → rojo |
| gate, paso 1 | `Ran 0 tests` contaba como verde | → rojo |
| pre-deploy | sin smoke de arranque → avisaba y seguía | → rojo |

Aparece sola cada vez que uno escribe un verificador, porque la rama *"no pude chequearlo"*
se parece a la rama *"chequeé y está bien"* mientras la escribís. **Escribí siempre esa rama
como rojo primero.**

Su variante silenciosa son los **falsos verdes por rutas**, y aparecieron cuatro:
`git diff` informa rutas desde la raíz del repo (sin `--relative`, el paso 0 daba verde con
un test modificado), `git cat-file` también (el paso 4 veía todo archivo como nuevo y no
revertía nada), `.base-ref` —el archivo que escribe el runner— contaba como fuera de alcance
y ponía en rojo toda tarea, y la base del diff deducida dentro del gate se movía con el
primer commit del agente. **Los cuatro se encontraron rompiendo el gate a propósito, no
leyéndolo.** Un verificador que no probaste contra una falla real es una opinión.

#### El rojo tiene que ser atribuible

Un gate que pone ROJO por algo que el agente no hizo es peor que un gate flojo: enseña a
desconfiar del veredicto, y entonces nadie lo lee. La corrida de clasificados paró catorce
veces, y **trece fueron por defectos del método**, no del modelo:

| El gate decía | Lo que pasaba de verdad |
|---|---|
| archivos fuera del alcance: `.venv` | lo enlaza el runner, y `\.venv/` —con barra— no matchea un symlink: para git es un archivo |
| archivos fuera del alcance: `package-lock.json` | lo escribe nuestro `npm install` al preparar el worktree |
| la tarea no declara «Archivos que podés tocar» | el patrón del extractor quedó con `\\.` y no matcheaba nada |
| hay tests y falta pytest | nadie instalaba lo que el manifiesto declaraba |
| la suite está en rojo | el validador la corría desde otro cwd que el gate |
| el test está mal | era `.test.ts` y se validaba con `python3 -m unittest` |
| no escribió implementación | el entregable estaba fuera de `$CODIGO` |
| hay archivos generados en el diff | `node_modules` lo instala el método |
| GATE VERDE, y el tronco rojo | git no versiona directorios vacíos |
| la tarea se volvió a lanzar ya integrada | el estado se marcaba en el archivo y no en la tabla |

La regla, entonces: **todo ROJO que no pueda atribuirse al agente es un defecto del
método**, y se arregla antes de seguir. El instrumento que los encontró no fue leer el
gate: fue **exigir que el test diga por qué da rojo**.

```python
def assertRojo(self, r, porque="", motivo=None):
    self.assertNotEqual(r.returncode, 0, ...)
    if motivo:
        self.assertIn(motivo, r.stdout, f"dio rojo, pero no por «{motivo}»")
```

Un rojo por el motivo equivocado es indistinguible de un rojo correcto si sólo se mira el
código de salida. Y su simétrico vale igual: **un chequeo que marca todo es un chequeo que
se ignora** —el cruce de estados marcó 27 de 28 tareas en su primera versión, porque la
línea de estado trae una ayuda que menciona el propio `✅ hecha`.

#### Toda cosa declarada dos veces hay que cruzarla

Apareció cinco veces en un día dentro del plan, y otras cinco fuera de él. Siempre igual:
dos declaraciones de lo mismo, dos lectores
distintos, y una divergencia que no rompe nada hasta que rompe todo.

| Lo declarado | Lo lee | Y también lo lee |
|---|---|---|
| de qué depende una tarea | el deductor de etapas, en la tabla | el agente, en el archivo de tarea |
| qué archivo de test tiene | `escribir-tests.sh` (y el arquitecto que lanza), en la tabla del plan | el agente, en el archivo de tarea |
| qué archivos puede tocar | el deductor, para encontrar choques | el gate, para juzgar el alcance |
| si está hecha | el deductor, en la columna Estado | `estado.sh`, en la línea del archivo |
| qué archivos le piden escribir | el cuerpo de la tarea | su propio alcance declarado |

Los cinco cruces los hace `validar-plan.py` y los cinco salieron de una divergencia real:
23 de 27 tareas apuntaban a un archivo de test distinto del que el plan declaraba, el
frontend entero decía `Login.vue` donde la tabla decía `Login.jsx` —en un proyecto React—,
y una tarea ya integrada se relanzaba porque sólo se marcó en un lado.

Vale también para el sentido inverso: cuando una declaración es la **abreviatura** de la
otra —la tabla dice `laberinto.py` donde la tarea dice `src/pacman/laberinto.py`— el cruce
tiene que aceptarla, o produce ruido y el ruido se ignora.

**Y la misma enfermedad fuera del plan, que costó un día entero.** Las cinco de arriba son
declaraciones sobre el trabajo. Éstas son sobre el **entorno**, y son peores porque el
síntoma nunca señala la causa:

| Lo declarado | Dónde estaba duplicado | Qué se veía cuando divergió |
|---|---|---|
| la config de OpenCode | el repo la llama «el archivo real» y el symlink apunta a otro repo | el repo describía algo que no corría |
| qué modelo usa cada agente | `opencode.json`, y a mano en `warm.sh`, `anclar.sh` y la sonda | **«la plataforma no responde»** con la plataforma arriba |
| el contexto de cada modelo | `limit.context`, y el `max_model_len` que sirve el endpoint | **«el agente no escribió el test»** con un 400 que el agente nunca vio |
| cómo se corre la suite | el gate y el validador, cada uno con el suyo | tests imposibles de pasar, culpa al agente |
| el esquema de la base | `PLAN.md`, y lo que afirmaba un test | reprobaba una implementación correcta |

Tres reglas que salen de ahí, en orden de cuánto costaron:

1. **La ficha del modelo no es el contrato del endpoint.** Declaré 128.000 de contexto
   copiando la ficha nominal; el endpoint servía **5.312**. Lo que vale es lo que informa la
   plataforma, y se pregunta, no se supone.
2. **Un id de modelo escrito en un script es una copia que va a quedar vieja.** Estaba en
   tres archivos a la vez y los tres siguieron apuntando al modelo anterior.
3. **Una cura que depende de que alguien se acuerde no es parte del método.**
   `sync_limits.py` existía, hacía exactamente falta, y hasta estaba nombrado en el runbook
   como la respuesta a ese 400 — pero era un paso manual, así que nadie lo corrió. Ahora lo
   corre `correr-todo.sh` antes de gastar una llamada.

El patrón común de las tres: **el método sabía la respuesta y el proceso no la usaba.**

#### Un solo comando para correr la suite

El gate corría la suite de una manera y el validador de `escribir-tests.sh` de otra:

| | validador | gate |
|---|---|---|
| cwd | raíz del proyecto | `backend/` |
| PYTHONPATH | sin poner | `$PWD/backend` |
| corredor | `python3 -m unittest` | `pytest -q` |
| frontend | `python3 -m unittest` (!) | `npx vitest` |

**Cada diferencia producía un test imposible de pasar**, y el mensaje que imprimía el
método era «el test está mal»: acusaba al agente de un defecto nuestro. Un test de
scaffolding que chequeaba `backend/app/datos` fue aceptado por el validador y en el gate
resolvía a `backend/backend/app/datos`.

Entonces `scripts/correr-suite.sh`, uno por proyecto, y **nadie más sabe invocar un
corredor**. Los códigos de salida son contrato:

| | |
|---|---|
| 0 | verde |
| 1 | rojo |
| 2 | no corrió ningún test — una suite vacía pasa siempre |
| 3 | falta el corredor — defecto del método, no del código juzgado |
| 127 | el proyecto no declara cómo se corre su suite |

La única excepción es la suite reservada del paso 6, y es de principio: vive fuera del repo
para que ningún agente la vea, así que no puede correrse por un script del proyecto —que el
agente lee y podría cambiar—.

#### El gate verifica lo que se va a integrar, no el árbol de trabajo

T01 dio GATE VERDE en su worktree y dejó el tronco ROJO. Su entregable era una estructura
de carpetas y **git versiona archivos, no directorios**: la carpeta existía en el worktree,
el merge no la llevó, y el test que la verificaba falló del otro lado.

Es la peor de las fallas de esta lista, porque el gate *afirmó* algo que no sobrevivía al
commit. Un directorio vacío nuevo da ROJO en los tres gates, y toda tarea cuyo entregable
sea estructura tiene que decir cómo se versiona.

La pregunta que deja abierta, y vale la pena tenerla a mano: **¿qué otra cosa verifica el
gate que no sobreviva al merge?** Sin chequear: permisos de archivo, enlaces simbólicos,
nombres que difieren sólo en mayúsculas (macOS no distingue, Linux sí), y el orden de las
migraciones.

#### El entorno es del método, no de la tarea

La tarea **declara** la dependencia en su manifiesto; **instalarla es del método**
(`preparar-entorno.sh`, por manifiesto y con sello para no reinstalar). Los servicios que
el proyecto necesita los levanta el proyecto, con un hook propio (`scripts/entorno.sh`) que
corre antes de gastar una llamada al modelo. Dos reglas de hacerlo:

- **Un servicio que no se puede levantar no se disimula.** Para la etapa, con el motivo
  accionable. Un test de base de datos que pasa sin base no verifica nada.
- **Para sólo si ya hace falta.** Mientras el proyecto es andamiaje no hay nada que
  conectar, y la condición tiene que ser verificable: hay un módulo en `datos/` con
  contenido, o hay una migración.

Y el proyecto se trae su propio servidor en vez de pedirlo prestado al sistema: el mysqld
de brew de esta máquina está instalado y **no arranca**, y arreglarlo pide `sudo`. Con
tarball propio en `.mysql/dist`, datadir y puerto propios, el proyecto es autosuficiente y
no deja rastro. `--no-defaults` en todo, porque el `my.cnf` del sistema se cuela.

#### El plan tiene huecos que ninguna tarea puede cerrar

Cuatro veces, en un plan de 27 tareas revisado y firmado, apareció **algo que muchas tareas
necesitan y ninguna tiene asignado**:

| Lo que faltaba | Cómo se manifestó |
|---|---|
| el módulo de conexión a la base | ocho tareas de `datos/` iban a inventarse una cada una |
| `backend/app/main.py` | el agente lo creó solo y el alcance lo reprobó |
| el corredor de tests (vitest, pytest, httpx, sass) | «el test está mal» cuando faltaba el corredor |
| aplicar la migración | un 500 en vez de un 401, porque la tabla no existía |

Los cuatro tienen la misma forma y ninguno es del agente. Y se parten en dos clases con
dueños distintos:

- **Lo que es del producto** —el módulo de conexión, el `main.py`— es una **tarea que falta
  en el plan**. Se agrega como tarea, con su contrato, y las demás dependen de ella.
- **Lo que es del andamiaje** —el corredor de tests, el servidor de base, aplicar
  migraciones— es **del método**. La tarea declara la dependencia en su manifiesto;
  instalarla, levantarla y aplicarla es nuestro (`preparar-entorno.sh`, y
  `scripts/entorno.sh` para los servicios del proyecto).

La pregunta para G0, que no estaba y ahora sí: **¿qué necesita la primera tarea de datos
que ninguna tarea construye?** Y la misma para la primera de rutas, la primera de frontend
y la primera que corre un test.

#### Tests-first vuelve rojo al tronco por diseño

Al empezar una etapa el tronco tiene los tests de todas sus tareas y la implementación de
ninguna. Eso no es un problema a resolver: es cómo funciona el método. Lo que sí es un
problema es que **cada chequeo nuevo tiene que decidir explícitamente qué hace con eso**, y
el que no lo decide se lo cobra a quien no corresponde. Pasó tres veces en un día:

| Chequeo | A quién reprobaba |
|---|---|
| suite entera en verde | a todas: ninguna tarea podía cerrar |
| imports declarados | a las de backend, por el test de frontend de otra tarea |
| falta el corredor | a las de backend, porque vitest llega con la tarea de frontend |

La herramienta es la **línea base**: el runner anota qué falla antes de que el agente
empiece y el gate exige lo que la tarea sí controla —que sus tests pasen y que no rompa
nada que andaba—. Es la misma regla que `integrar.sh` ya usaba para los merges, un nivel
más abajo.

Y el corolario, que vale para la arquitectura: **una capa que todavía no llegó no es una
ausencia.** Exigir el grafo completo en cada merge bloquea todos los merges tempranos; si
una de las dos capas no tiene ningún módulo, la dependencia requerida no se puede verificar
y eso es ⊘.

#### Un chequeo sin material no da falso verde: da falso rojo

La vacuidad tiene un espejo que no vi venir. El chequeo de imports de JS, acotado a lo que
la tarea tocó, para una tarea de backend queda sin archivos que mirar — y

```bash
grep -rhoE "vitest" ${VACIO}     # sin rutas, lee la ENTRADA ESTÁNDAR
```

dentro de un heredoc lee **el propio script**, así que encontró «vitest» en sus comentarios
y lo informó como un import no declarado. Verificado:

```
$ F=""; grep -rhoE "vitest" ${F} </dev/null
(nada)
$ F=""; grep -rhoE "vitest" ${F}        # con stdin del script
vitest
```

Un falso rojo es tan corrosivo como un falso verde: enseña a desconfiar del gate, y un gate
en el que no se confía no se lee.

#### El cuelgue no es lentitud: es silencio

`opencode run` se quedó 31 minutos con el log en 0 bytes mientras la API del modelo
respondía en 3 segundos. **Un error se reintenta; un cuelgue no se nota**, y para un método
que se vende como autónomo es el peor modo de falla.

Con un solo reloj total hay que elegir entre cortar rápido y no cortar a quien trabaja. Pero
el cuelgue tiene firma propia: el log deja de crecer. Entonces dos relojes —el total como
red de seguridad y uno de inactividad sobre el log— y el segundo es el que detecta. Medido
en los dos sentidos, que es lo que lo hace confiable:

- un proceso callado se corta a los 45s con umbral de 30 (el total era 300);
- un proceso que escribe cada 10s con umbral de 25 llega a terminar, intacto.

El segundo caso importa más que el primero: sin él, bajar el umbral hasta que «funcione»
mataría a los agentes lentos y el método lo informaría como cuelgue. Y el umbral se eligió
midiendo: **tiempo al primer byte con un prompt real, 0,7 segundos.**

Un corte por tiempo tampoco cuenta como punto muerto: la regla de «falló dos veces por lo
mismo» es correcta para una falla del modelo y equivocada para un cuelgue intermitente de la
herramienta.

#### Una medición que cambia sola no es una medición

`requirements-dev.txt` decía `httpx`, sin versión. httpx 0.28 sacó el atajo
`Client(app=...)` que usa el `TestClient` de la starlette que trae fastapi 0.104, así que
**todos los tests de endpoints del plan quedaron rotos por la fecha en que se instaló el
entorno**, y el método lo informó como «el test no pasa ni con la implementación del propio
agente».

Las dependencias se declaran con versión fija. Sin eso, el veredicto del gate depende del
día, y toda la medición que sostiene el método —tasa de captura, mutantes, línea base— mide
algo que no se puede reproducir mañana. Es «el juez es un comando, no el modelo» un nivel
más abajo: **el comando también tiene que ser el mismo comando.**

#### Lo que el plan le dice al agente, el agente lo hace

Tres fallas del día no fueron del modelo: fueron de cómo estaba escrita la tarea.

- **Prosa que parece código se copia como código.** Pedí «configurar
  `test.environment = "jsdom"`», que no es sintaxis válida de Vite, y el agente escribió un
  test que verifica que el archivo *contenga esa cadena*: imposible de pasar por
  construcción. Si una tarea nombra un valor de configuración, lo da en la sintaxis del
  archivo, o mejor, dice cuál es la **conducta observable**.
- **Un contrato que dice «N/A» es una tarea sin criterio de terminado.** T13 entregaba
  SCSS y su contrato decía «N/A (solo archivos de estilo)», así que al test no le quedaba
  nada que verificar más que texto. Pero el SCSS compila: eso es su conducta, y verificarla
  es que el CSS compilado tenga la regla esperada con los valores resueltos.
- **Una licencia escrita al pasar se usa.** En T06 escribí «el precio es que un módulo que
  no exponga `router` queda montado en silencio» y el agente lo citó, literal, en el
  comentario de un `except Exception: pass` que se comía los errores de import. Escribí la
  vacuidad en la especificación.

#### La convención se declara donde se usa

Dos veces el agente adivinó una convención que el método tenía escrita en otra parte:

- el agrupador de un test (`class X` en Python, `describe('X')` en TypeScript) estaba en la
  cabeza de quien escribió el validador, y el prompt no lo decía;
- el directorio de trabajo de los tests estaba en el `AGENTS.md` del proyecto, y el agente
  escribe el test leyendo **el prompt de `escribir-tests.sh`**.

Las dos veces hizo algo razonable con la información que tenía. Un invariante declarado
lejos del lugar donde se usa es un invariante que se adivina.

#### El paso 4 es grueso; mutar es fino

El paso 4 revierte **todo** el cambio: atrapa el test vacuo grosero y deja pasar el fino
—una implementación con cinco condiciones donde los tests verifican una.

```bash
BASE=HEAD~1 python3 $AGENTES/scripts/mutar.py
```

Por cada línea nueva o modificada genera variantes con un cambio mínimo —invertir una
comparación, mover un límite, negar un booleano— y corre la suite. **Un mutante que
sobrevive es una línea que ningún test verifica.** Acotado al diff a propósito: mutar el
repo entero cuesta horas y no dice nada del código que nadie tocó.

Corre en el gate, como paso 4b (desde el 2026-10-25), acotado al diff de la tarea: cuesta una
corrida de la suite por mutante, y por eso no se muta el repo entero. Es el único detector
confiable de un test tautológico que encontró la revisión de literatura, y en su primera
corrida encontró que el paso 4 estaba apagado por un bug de rutas. Con los tests del
arquitecto, un mutante vivo tiene dos lecturas —el ejecutor escribió comportamiento que nadie
pidió, o al test le falta una aserción que el contrato sí pide— y el ejecutor sólo puede
resolver la primera (sacando la rama); la segunda vuelve al arquitecto. Cuántas veces pasa cada
una no está medido.

### G2 — Revisión del diff (humano)

Como mirarías el PR de alguien que recién entró: ¿el arreglo es la causa o el síntoma?
¿los tests fallan de verdad contra el código viejo? ¿se metió donde no debía? ¿inventó
abstracciones que nadie pidió? ¿dijo que corrió algo que no corrió?

`@reviewer` da una primera pasada; la decisión es tuya. Checklist completo en
[`plantillas/REVISION.md`](plantillas/REVISION.md).

### El gate de coherencia: lo único que mira a través de las tareas

Los pasos 0 a 4 miran **una** tarea. Por construcción ninguno ve que diez diffs correctos
por separado dejaron la arquitectura peor — y la degradación no se ve en los diffs, aparece
leyendo el código de punta a punta, cuando ya es cara. Es la crítica mejor documentada al
desarrollo con agentes ([INVESTIGACION.md §2.3](INVESTIGACION.md)).

La respuesta publicada son *funciones de aptitud arquitectónica*: reglas sobre la forma del
sistema, verificables por comando, corriendo **sobre el tronco**. Hay tres instrumentos, y
cada uno ve algo que los otros no.

#### `_arquitectura.py` — divergencias, ausencias y deriva

```python
CAPAS      = ["datos", "servicios", "rutas"]          # qué está PERMITIDO
REQUERIDAS = [("servicios", "datos"), ("rutas", "servicios")]   # qué es OBLIGATORIO
```

**Las dos listas son distintas a propósito, y es la decisión de diseño más importante del
archivo.** Una arista declarada en un modelo de arquitectura es un **permiso**, no una
obligación: está publicado que la formulación clásica deja esa polaridad sin definir, y que
por eso *"esta ausencia no es una violación arquitectónica en sí, porque la relación en el
modelo sólo representa que `domain` **puede** depender de `util`, no que **deba**"*. Acá el
orden de `CAPAS` da los permisos y `REQUERIDAS` da las obligaciones, una por una.

- **Divergencia**: una capa importa una capa posterior. Es el hallazgo confiable.
- **Ausencia**: una dependencia de `REQUERIDAS` que no existe — alguien se salteó una capa,
  o la capa sobra. ⚠️ **Tratala con cuidado**: en los dos únicos estudios longitudinales
  publicados, **el 100% de las ausencias resultaron artefactos del mapeo**, no defectos. Por
  eso el script nunca informa una ausencia sin la **cobertura del mapeo** al lado, que es
  literalmente lo que los autores del método agregaron a su herramienta cuando las ausencias
  empezaron a confundir a la gente.
- **Costo de propagación** y **ciclo más grande**: qué fracción del sistema alcanza a cada
  módulo. **No es un gate y el absoluto no se compara con nada** (la métrica crece con pocos
  módulos; las referencias publicadas son sobre miles de archivos). Se registra en
  `.metricas/arquitectura.csv` para leer la **serie**. Y se informa el ciclo al lado porque
  está medido que **una sola arista de vuelta mueve el costo 37 puntos**: es casi un detector
  de ciclos disfrazado de gradiente, y el ciclo es la cantidad estable.

**Un módulo se mapea a su capa por su RUTA, no por el nombre del archivo.** Parece un detalle
de implementación y es el defecto más largo que tuvo el método: mientras el nodo del grafo fue
el nombre del archivo a secas, el chequeo mapeaba **0 de 4** módulos de clasificados —un
proyecto con capas de verdad, `app/datos/ads.py`— y aun así imprimía `✓ dependencias en una
sola dirección`, porque un bucle sin una sola iteración no encuentra nada. Dos módulos
homónimos en capas distintas (`datos/ads.py` y `servicios/ads.py`, los dos existen) eran
además **el mismo nodo**, así que una violación entre ellos era invisible por construcción.
Estuvo muerto desde que se escribió: el único proyecto donde funcionaba era el Pacman, que
tiene un archivo plano por capa, y el fixture de sus tests copiaba esa forma. Por eso ahora el
✓ dice **cuántas aristas entre capas miró** —sin ese número, «no encontré una divergencia» y
«no miré una sola arista» se imprimen igual— y por eso cobertura 0% es **rojo** y no un ⊘: con
los módulos y las capas delante, que no se parezcan está medido, no es algo que no se pudo
medir.

#### `cocambio.py` — lo que la estructura declara separado y la historia dice junto

```bash
python3 $AGENTES/scripts/cocambio.py
```

Dos archivos de módulos distintos que **cambian siempre juntos** no se pueden tocar por
separado, y eso no se ve en ningún diff: cada diff es correcto. Se ve en la historia.

Los umbrales son los publicados, no inventados: **confianza asimétrica** ("de las veces que
cambió A, en qué fracción cambió B") **más un piso de soporte absoluto**, porque la confianza
sola es catastrófica con poco soporte — un archivo que cambió una vez junto a B tiene
confianza 1,0. Defaults: soporte 5, confianza 30%. Y **se descartan los commits de más de 30
archivos**, que es el mecanismo publicado para licencias, formato y merges.

**Informa, no corta**, y el número que explica por qué: en una inspección manual de 408
cambios conjuntos, sólo el **16,2%** correspondía a dependencias estructurales; el **40,4%**
eran concerns transversales como aplicar una licencia o cambiar cabeceras. La mayoría de lo
que salga no es un problema de diseño.

Corrido sobre este repo encontró un par real: la plantilla `_arquitectura.py` y la copia del
ejemplo cambian juntas el 67% de las veces. Es duplicación deliberada en un repo de
referencia — o sea, exactamente el caso que la herramienta advierte.

#### Lo que ninguno de los tres ve

Un chequeo de imports **no ve el acoplamiento dinámico**: en Python, `importlib` y los
imports dentro de una función no aparecen. Y en los tres instrumentos el límite es el mismo:
dicen dónde mirar, no qué hacer. Por eso **ninguno de los tres dispara un agente de
limpieza**: sobre 65 smells arquitectónicos reales, el **63,1% de los detectados eran falsos
positivos** a juicio de expertos y **el agente más agresivo introdujo 140 smells nuevos**.

### Integrar, y G3

`integrar.sh` mergea las tareas verdes **de a una** y corre el gate del tronco después de
cada merge; si el tronco se pone rojo, deshace **ese** merge y para. Diez merges juntos y un
tronco rojo no dicen cuál lo rompió. No mergea nada cuyo veredicto no sea VERDE, leído del
gate del runner y nunca del log del agente.

Dos cosas que parecen detalles y son correcciones de fondo:

- **Toma la línea base del tronco antes de empezar, y no le exige verde.** Con tests-first el
  tronco está rojo por diseño (los tests de la etapa entran antes que sus implementaciones), así
  que exigir verde haría imposible integrar; lo que exige es que **cada merge no agregue fallas
  nuevas** a esa lista (`correr-suite.sh --fallas`, el mismo comando de la línea base de cada
  tarea). Sin línea base, cada rama se valida contra su propia suite y el merge contra la del
  tronco, y esa asimetría le atribuye al merge cualquier falla que ya estaba. Está medido: con
  esa asimetría, *"casi toda la interferencia aparente desaparece"* al corregirla. Con línea
  base, "el tronco está rojo" pasa a ser "**este** merge lo puso rojo".
- **Ante un rojo, repite el gate una vez.** No para darle otra chance: para distinguir una
  falla real de un test inestable — medido en Google, **el 84% de las transiciones
  pasa→falla son flaky**. Si las dos corridas no coinciden, no acepta ni descarta: declara
  el test inestable y para. Aceptar el verde del segundo intento es cómo la inestabilidad
  tapa fallas.

**Y la interferencia semántica entre tareas independientes es rara**: 1 en 834 corridas sobre
pares de PRs reales. Antes de construir maquinaria para detectarla, medí tu propia tasa.

**Y acá va la prueba humana de punta a punta**: usar la cosa como la va a usar alguien. Es
el único gate que mide lo que ningún comando puede medir, y el que más cuesta saltear. Nos
lo salteamos en el Pacman: gate verde, 54 tests, y al jugarlo aparecieron cinco problemas en
el primer minuto —**ninguno roto según los tests, porque ninguno era testeable.**

Tiene que estar **escrita en el plan**, con preguntas concretas y un responsable, o no se
hace:

```markdown
## G3 — prueba de uso (responsable: <quién>, 5 min)
- [ ] ¿Responde al instante, o se siente trabado?
- [ ] ¿Se puede perder? ¿Se puede ganar?
- [ ] ¿Lo entiende alguien que no lo programó, sin explicación?
```

G4 (pre-deploy) y G5 (deploy) están en [PIPELINE.md](PIPELINE.md).

---

## 4. Formato de tarea

Un archivo por tarea en `tareas/TNN-nombre.md`, según
[`plantillas/TAREA.md`](plantillas/TAREA.md). Las tres cabeceras que los scripts leen de
verdad —y que `validar-plan.py` verifica— son `**Estado:**`, `**Depende de:**` y
`**Archivos que podés tocar:**`.

**`tests/` nunca va en "archivos que podés tocar".** Los tests llegan escritos y el paso 0
del gate lo verifica.

**Los dos límites explícitos** —qué archivos podés tocar, y qué hacer si aparece algo raro—
evitan el 90% de los desastres. Un modelo chico sin límites se pone a refactorizar lo que
nadie le pidió. Y el criterio de terminado nombra **los tests que tienen que existir**: sin
eso, un requisito omitido no deja rastro y el gate lo aprueba igual.

---

## 4b. Decidir y escribir son dos llamadas, no una

Un modelo chico puesto a **decidir y escribir en la misma llamada** delibera hasta que se le
acaba el reloj y no escribe nada. No es que no pueda: es que las dos cosas juntas no entran.

Medido el 2026-11-26, cinco corridas del arquitecto (Qwen3.8-27B, 6,7 tok/s de mediana, 4,1
en la peor) sobre el mismo pedido —agregarle al plan las tareas que le faltaban—:

| pedido | tiempo | archivos escritos |
|---|---|---|
| decidir **y** escribir, en español | 1342s | **0** (58 líneas de deliberación) |
| decidir **y** escribir, en inglés, con «WRITE FIRST» de primera línea | 1290s | **0** |
| decidir **y** escribir, con el prompt de sistema también en inglés | 854s | **0** (38 líneas) |
| **sólo decidir**, respuesta en 3 líneas | — | contestó, una vuelta |
| **sólo escribir**, con su decisión servida de vuelta | — | los dos enunciados |

Las tres primeras son el mismo modelo con el mismo reloj haciendo el mismo trabajo: en los
transcriptos está **la tarea resuelta** —qué tareas agregar, sus dependencias, sus archivos,
hasta cómo mockear los servicios en los tests— y ni una llamada a `write`. El reloj se lo
llevó pensando.

Dos cosas que esto deja claras, y las dos cuestan plata si se ignoran:

- **El prompt no lo corrige.** «Escribí primero, deliberá después» como primera línea del
  pedido deliberó 1290s igual. Un modo de falla que el prompt no corrige lo tiene que cortar
  el arnés.
- **Repetir el pedido no lo corrige.** La vuelta siguiente con el mismo pedido son otros
  1200s contra el mismo muro. `planificar.sh` lo detecta —cero escrituras y deliberación en
  el tramo de log de esa vuelta— y **parte el pedido solo**: una llamada que decide y
  contesta entre marcadores, y otra que recibe esa decisión y únicamente la transcribe.

Servirle de vuelta su propia decisión no es inferirle el plan: es devolverle el que ya
escribió en su transcripto. La regla de que **el planner decide y nosotros no inferimos**
queda intacta, y lo único que cambia es quién lo transcribe.

Y el corolario para cualquier pedido a un modelo chico: **si el pedido tiene una decisión
adentro, partilo antes de mandarlo.** Vale para el arquitecto y vale para el ejecutor.

---

## 4c. El encargo es el único veredicto que le importa a quien lo pidió

Todo lo anterior verifica **tareas**: cada tarea contra su test, cada test contra su propia
reversión, cada alcance contra lo declarado. Nada de eso verifica **el encargo**.

Medido el 2026-11-26 en `ejemplo-clasificados`, levantándolo desde cero:

| | |
|---|---|
| Tareas cerradas | 19 de 34 al 2026-11-26 (después se reabrieron y partieron tareas: el 2026-12-03 son 18 de 43, contadas en `PLAN.md`) |
| Tests | 46 backend + 27 frontend, **todos verdes** |
| `smoke.sh` | **0** |
| La API | publicaba **una** ruta: `/salud` |
| El frontend | `vite build` → «Could not resolve entry module "index.html"» |
| `App.jsx` | `<h1>Clasificados App</h1>`, y nada más |

**Ninguno de los 1041 tests del método ni de los 73 del proyecto lo vio.** Lo vio levantar el
sitio y mirarlo, diez minutos. Y la lección no es «faltaba un chequeo»: agregar un chequeo por
cada defecto que aparece es una rueda de hámster. El hueco es de nivel.

```bash
python3 $AGENTES/scripts/verificar-encargo.py            # requisito por requisito
python3 $AGENTES/scripts/verificar-encargo.py --exigir    # un ⊘ también es rojo
```

El encargo ya declara sus requisitos con clave —es lo que `cobertura.py` usa para verificar
que cada uno tenga al menos una **tarea**—, y esto verifica que cada uno tenga algo que lo
**ejercite contra el producto corriendo**. Los tres veredictos de siempre:

- `✓` se ejercitó y pasó
- `✗` se ejercitó y falló
- `⊘` no hay con qué ejercitarlo

**El ⊘ es la mitad del valor.** Hoy «nadie probó `registro` nunca» y «`registro` funciona» se
imprimen igual: los dos como silencio. Eso es el veredicto vacío que el método persigue en
todas sus otras formas, acá en su versión más cara — porque es el único nivel que le importa
a quien hizo el pedido.

**Quién trae qué.** El método trae el corredor; el proyecto trae la prueba, en
`pruebas-de-uso/<clave>.sh`, que sale 0 o 1. Es el mismo seam que `scripts/entorno.sh` para
los servicios y que `scripts/smoke.sh` para el arranque: el método no sabe qué base de datos
usa nadie, y tampoco sabe qué significa «login» en tu proyecto. Una clave con alternativas
—`publicar|crud`— se ejercita con cualquiera de sus nombres.

`correr-todo.sh` lo corre **antes** de decir que terminó: «todas las etapas en verde» es un
veredicto sobre las tareas, y no es lo que pidió nadie.

---

## 5. Cómo se ejecuta

Una tarea, una sesión, contexto limpio. Nada de sesiones largas: cuando el contexto crece,
la calidad de un modelo chico se desploma y la compactación pierde justo lo que importaba.

Los scripts se corren desde adentro del repo de tu proyecto; `$AGENTES` es donde clonaste
este repo ([EMPEZAR.md](EMPEZAR.md)).

```bash
# G0 — del encargo al plan, con el arquitecto corrigiéndose solo
bash $AGENTES/scripts/planificar.sh

# el plan entero (§P2): por etapa, tests del arquitecto → ejecutores → integrar
bash $AGENTES/scripts/correr-todo.sh
SOLO_VER=1 bash $AGENTES/scripts/correr-todo.sh      # qué haría, sin lanzar nada

# sólo las tareas, con los tests ya en el tronco: etapas deducidas, paralelo donde se puede
SOLO_ETAPAS=1 bash $AGENTES/scripts/correr-plan.sh   # ver el corte sin lanzar nada
bash $AGENTES/scripts/correr-plan.sh
bash $AGENTES/scripts/correr-plan.sh 3               # retomar desde la etapa 3

# una tarea suelta: modo de depuración
bash $AGENTES/scripts/correr-tarea.sh T03 T04 T05    # de a 8 como máximo; PARALELAS=4 lo baja

# integrar al tronco lo verde, de a una, con el gate de por medio
SOLO_VER=1 bash $AGENTES/scripts/integrar.sh
bash $AGENTES/scripts/integrar.sh

# estado de todo, incluido si el tronco está verde
bash $AGENTES/scripts/estado.sh
```

Cada tarea corre en su propio worktree (`../trabajo-T03`, rama `tarea/T03`), así no se pisan
y podés descartar una sin tocar el resto.

### Las etapas

Salen de `PLAN.md`: declaradas en formato exacto —`**ETAPA 1:** T02 T03`, sólo
identificadores— o **deducidas de la tabla**, con dos reglas: una tarea espera a sus
dependencias, y **dos tareas que escriben el mismo archivo no van juntas** aunque las
dependencias lo permitan.

**Deducirlas suele ser mejor que declararlas**, porque la regla del choque se aplica sola.
Si alguna línea de etapa no está en el formato exacto se descartan **todas** y se deduce,
con un aviso: mezclar es peor que ignorar, porque las que no matchean desaparecen y sus
tareas no se ejecutan sin que nadie se entere.

### Cuando una tarea falla

| Qué pasó | Qué hacés |
|---|---|
| Gate rojo por tests | Relanzá con el error pegado en la tarea |
| Tocó archivos prohibidos | Relanzá endureciendo el "prohibido tocar" |
| Hizo un parche para que pase el test | Relanzá pidiendo que no toque el test |
| Se fue de alcance | La tarea era muy grande: partila |
| Falló dos veces **por lo mismo** | Dejá de insistir: modelo grande o a mano |

El runner compara la **huella de la falla** entre intentos: si repite, la llama punto muerto
y corta, porque una falla que se repite igual es de especificación y el tercer intento no la
arregla. Si cambió, reintenta. Esa distinción es la que necesita el humano para decidir
([HUMANO.md §4](HUMANO.md)).

**Reintentar es barato. Tu tiempo no.**

### Tres cosas que muerden

- **El worktree congela el código al crearse**, desde `HEAD`: si arreglaste el gate o el
  runner y no commiteaste, la tarea corre con la versión vieja. **Commiteá las herramientas
  antes de lanzar**, y nunca edites un script de bash mientras corre.

  **Y eso último ya es un comando, porque la regla escrita no alcanzó.** La incumplieron las
  dos personas que la conocían: quien la escribió y yo, el 2026-10-19, mergeando tres veces
  con el plan en vuelo. bash lee el script por POSICIÓN mientras ejecuta, así que un archivo
  que cambia debajo le corre los offsets y le hace ejecutar pedazos de otro programa. El
  síntoma quedó dos veces en el log: la corrida salió del bucle de etapas después de la
  primera, cayó en el `echo` final e informó **«Todas las etapas en verde» con siete etapas
  sin tocar**. Y mi error fue peor que el descuido: afirmé que era seguro porque git
  reemplaza con `rename`. Para los archivos del árbol de trabajo **no lo hace** —los abre con
  `O_TRUNC` y reescribe el mismo inodo—, así que el intérprete ve el archivo cambiar.

  `correr-todo.sh` toma la huella del contenido de `scripts/` al arrancar y la verifica al
  empezar cada etapa; si cambió, para. Una corrida cuyo instrumento cambió en el medio no es
  una corrida: es un inválido, y lo que ya informó tampoco vale.
- **El agente no commitea.** Deja los archivos sin trackear, así que `git merge` no trae
  nada. El runner commitea la rama cuando el gate da verde; `integrar.sh` cuenta con eso.
- **El worktree le da al agente la historia completa del repo, y eso es una fuga real.**
  Un worktree es un multiplexor de directorio de trabajo, **no un sandbox**: comparte el
  object store del padre, así que `git log --all`, `git show <sha>:<archivo>` y
  `git log -S <secreto>` funcionan — **y `git stash list` cruza el límite**, o sea que lo que
  guardes en tu propio checkout lo lee cualquier agente. Si la historia contiene la solución
  de una tarea (un arreglo revertido, una implementación de referencia), el agente la puede
  encontrar. Está documentado como superficie de exploit, con un benchmark donde la historia
  sin aplastar permitió recuperar la solución e infló el puntaje de cinco modelos.

  **La trampa peligrosa, verificada:** `git clone --depth 1 /ruta/local` **ignora `--depth`
  en silencio** —avisa por stderr y te entrega la historia completa—, así que un script que
  mira sólo el código de salida cree que clonó superficial y no lo hizo. Y un clon superficial
  que conserva `origin` no es un límite: un `fetch --unshallow` lo restaura. `--filter=blob:none`
  es peor: deja el grafo de commits completo y trae cualquier blob a demanda.

  **No lo cambiamos todavía**, y conviene decir por qué: nuestras tareas son trabajo nuevo,
  no reproducciones, así que la historia rara vez contiene la respuesta. La opción medida, si
  hace falta, es armar un **hub saneado** una vez (commit huérfano aplastado, empujado a un
  repo aparte) y darle a cada agente un worktree **del hub** — se conserva la ergonomía, y el
  viaje de vuelta es `cherry-pick`, nunca `merge`, porque una base huérfana da conflicto en
  todos los archivos. No hay permiso de archivo que permita `status` y niegue `log`: leen los
  mismos objetos por el mismo camino.

- **`XDG_DATA_HOME` por tarea, nunca `XDG_CONFIG_HOME`.** OpenCode guarda todo en una sola
  SQLite y dos `opencode run` simultáneos mueren con `database is locked`. La config tiene
  que seguir siendo compartida o las tareas se quedan sin provider.

El techo de paralelismo no lo pone OpenCode sino el backend: **medido en ColabHive, una
réplica admite 8 a la vez**, y es el valor por defecto. Pasado ahí el throughput deja de
subir. Tabla en [INFRAESTRUCTURA.md](INFRAESTRUCTURA.md); con otro backend, medilo con
`colabhive/scripts/concurrencia.py`.

### Nombrar la cosa no alcanza: hay que nombrar dónde vive

Tres tareas seguidas gastaron sus reintentos por la misma clase de ambigüedad, y en las
tres el agente hizo lo razonable:

| La tarea decía | El agente entendió | Lo que costó |
|---|---|---|
| «función `filterAdsByCategory` disponible y usada» | la puso en `lib/utils.ts` | 2 intentos, fuera de alcance |
| «estilos SCSS aplicados» | creó `pages/AdsList.scss` | 1 intento, path equivocado |
| «las monta sobre la propia `app`» | `app = FastAPI()` dentro del test | 2 intentos, el test no podía pasar nunca |

Ninguno es un error del modelo: en los tres casos la tarea nombraba **qué** y no **dónde**,
y el lugar que el agente eligió es el que elegiría cualquiera. El tercero es el peor,
porque el test quedaba bien formado —respetaba el alcance y fallaba sin la implementación—
y era **imposible de pasar**: una `FastAPI()` nueva no tiene los manejadores que la tarea
registra.

**Un criterio de terminado que nombra una función, una clase, un estilo o un objeto tiene
que nombrar su archivo; y si el test lo importa, el import exacto.** Cuesta una línea
escribirlo y cuesta dos intentos de agente no escribirlo.

#### Y el caso peor: la tarea pide algo y no da el medio

T05 decía «respetando la autorización del usuario». No decía cómo obtener el usuario, sus
archivos permitidos **no incluían** `servicios/auth.py`, y la tarea de la que dependía
entregaba sólo `login`. O sea: exigía autorización, prohibía tocar auth, y el medio no
existía.

El agente hizo lo único que podía. Inventó `obtener_usuario_id_desde_token`, cableó tres
archivos a ella, grepeó el nombre, encontró siete coincidencias —**todas suyas**— y se quedó
veinte minutos iterando contra su propio `ImportError`. Tres veces seguidas, una hora.

Esto no se arregla con más tiempo ni partiendo la tarea: las dos cosas le dan más margen para
iterar contra algo imposible. Se arregla **proveyendo el medio** (acá, una tarea chica que
agrega la función, con su test) y **nombrándolo en el contrato**.

La prueba a pasarle a un enunciado antes de lanzarlo: *por cada cosa que el criterio exige,
¿está dicho con qué se hace, y está permitido tocar donde eso vive?* Si la respuesta es no,
el agente va a inventarlo, y va a inventarlo bien — porque es lo razonable.

#### La misma forma, en el método mismo

El patrón no es de los agentes: es de las declaraciones. El mismo día, **seis veces**, todas
adentro del método:

- **`ubicar_proyecto` no exportaba `PROYECTO`.** El padre sabía cuál era el proyecto y el hijo
  tenía que re-adivinarlo del cwd. Sale bien mientras el cwd esté adentro del proyecto;
  después de borrar un worktree, no existe, y la detección encuentra los dos ejemplos y muere.
- **El worktree sale del árbol commiteado.** Reescribí el contrato de T04 y su test, y el
  agente implementó el contrato viejo —con razón, porque es el que vio—. Una corrida entera.
- **`sync_limits.py` escribía en la copia del repo** mientras la config viva era un symlink a
  otro repo. Y peor: el guardia que detecta la deriva corre ese mismo script, así que el
  arreglo lo dejaba **callado** sobre el defecto real.
- **`huella_de_falla` tenía su pipe final adentro de un comentario.** Devolvía cuatro líneas
  donde el registro espera una, y el CSV quedaba corrido: el encabezado nombraba seis
  columnas y el runner escribía siete, así que `motivo` salía vacío **siempre**.
- **El veredicto del gate se leía lejos de su llamada.** Inserté el bloque de memoria entre
  `cerrar_con_gate` y su `local rc=$?`, y un `if` con condición falsa vale 0: el runner
  imprimió «✓ gate VERDE» SIEMPRE. El método existe porque un agente dijo «GATE VERDE» con
  el gate rojo, y acá lo hacía el arnés. 162 tests pasaban sin verlo.
- **`RAIZ` salía del worktree principal** (`git worktree list | head -1`) donde corresponde
  `--show-toplevel`. Correr el plan desde un worktree de desarrollo leía las tareas del
  tronco: afirmé «el chequeo nuevo no detecta nada» midiendo el árbol de al lado. Y tenía
  escondido un test que fallaba, porque la suite se corría siempre desde el árbol principal.

Los seis son el mismo enunciado: *alguien declara algo y el que tiene que recibirlo no lo
recibe.* Vale como pregunta de revisión para cualquier cambio del método: **¿quién tiene que
leer esto, y por qué camino le llega?**

El síntoma para reconocerlo: el agente falla por **ubicación**, no por comportamiento —el
alcance reprueba un archivo que no está en la lista, o el test no ve lo que la
implementación hace—. Si el agente escribió algo correcto en el lugar equivocado, el
defecto es de la tarea.

### Un chequeo que lee texto se va a encontrar con la cita del defecto

En este repo **cada arreglo documenta su cadáver**: el comentario de al lado del código dice
qué pasó, con el nombre de la tarea y la forma exacta del error. Es lo que hace que el método
se pueda auditar. Y tiene una consecuencia que apareció **seis veces en un día**, en seis
instrumentos distintos: todo chequeo que lea texto —prosa, comentarios, el archivo entero—
se va a topar con la cita del defecto que vino a prevenir, y la va a marcar.

| el chequeo | qué reprobó, que era legítimo |
|---|---|
| coherencia entre tareas | el bloque «No entra» de cada tarea arreglada, que CITA su defecto viejo |
| imports internos | `from paquete import submodulo`, que es la forma que el método EXIGE |
| «ningún mensaje sugiere `git add -A`» | el `git add -A` que el script hace adentro del worktree desechable, donde está bien |
| detector de `<tool_call>` emitido como texto | un agente que sólo MENCIONA `<tool_call>` |
| «el paso 4 no enumera extensiones» | el patrón viejo escrito en el comentario que explica el arreglo |
| portabilidad a bash 3.2 | un `$TAREA»` dentro de un COMENTARIO, que bash nunca evalúa |

**La regla, entonces:** un chequeo sobre texto se acota antes de escribirlo, no después de
que reprueba algo bueno. Las tres formas de acotarlo, en orden de preferencia:

1. **Al contexto que importa**: las líneas que se EJECUTAN (no los comentarios), las que se
   IMPRIMEN (no las que corren), el bloque que declara (no el que explica).
2. **Con un ancla**: a principio de línea, dentro de un bloque con nombre, en una sección
   declarada. Sin ancla, un chequeo sobre prosa marca a todos.
3. **Con una exención nombrada**: si la forma legítima es conocida —el submódulo, el idiom de
   `curses`—, se nombra y se explica por qué es legítima.

Y el control que lo detecta antes de que cueste algo es **el control negativo**: correr el
chequeo nuevo contra el código que YA ANDA —los dos proyectos de ejemplo enteros— y exigir
verde. Dos de los seis de arriba los encontró eso, antes de que el chequeo viera la luz; los
otros cuatro los encontró una falla real y costaron tiempo.

**Y una variante que apareció al día siguiente, cuatro veces de una sola vez**: el chequeo no
lee prosa del proyecto, lee una **ventana de N caracteres alrededor de una cita** del propio
código —`s[i:i+400]`, `s[i:i+600]`, `s[i:i+500]`— y el comentario que explica el arreglo la
desborda. Tres tests de este repo reprobaron al código **arreglado** por eso, y uno de ellos
era mío, escrito ese mismo día. La forma es la misma que las seis de arriba, con el agravante
de que **se vuelve más probable cuanto mejor documentado está el arreglo**, y este repo exige
documentar cada arreglo con su cadáver: el chequeo y la convención empujan en direcciones
opuestas.

La regla, entonces, con una cuarta forma de acotar que es la buena para este caso:

4. **Por estructura, nunca por distancia**: el índice del `if` que abre el bloque y el del
   `else` que lo cierra, no «400 caracteres después del nombre». Si lo que importa es que A
   esté dentro del bloque de B, eso se pregunta con dos índices, no con una ventana.

Y el caso peor de todos, también de ese día: un test que **pinaba el defecto**. Afirmaba que
el gate le pasara la base al chequeo de señales suprimidas *en los dos modos* —porque eso era
lo que decía el comentario de al lado— y en modo integración eso filtra todos los hallazgos.
El test estaba verde, el chequeo estaba apagado, y arreglar el chequeo puso el test en rojo.
Un test escrito desde el comentario pina la intención; lo que hay que pinar es la conducta.

### El arreglo que existe en la prosa y no en el código

La forma más caras de todas, porque **se defiende sola**: el comentario, el mensaje de
consola o el mensaje del commit afirman el arreglo que el código no tiene. Quien lee, lee la
afirmación. Quien audita, lee la afirmación. El código sigue hecho como antes.

Cuatro casos, todos del mismo día, todos encontrados por auditores y ninguno por mí:

| dónde | la prosa decía | el código hacía |
|---|---|---|
| el acote del TODO, en los tres gates | el comentario describía el acote al alcance de la tarea | `ARG_TODO` se calculaba y **no se usaba**: el `grep` barría el árbol entero |
| el veredicto que se escribe en el registro | «El gate primero, siempre… el ruido del log es una nota, no un veredicto», doce líneas más abajo | `[ -n "$error" ] && echo ERROR || veredicto` — el ruido ANTES del gate. Tres tareas con su commit «gate verde» quedaron anotadas como ERROR |
| el acote de las señales suprimidas | «En modo tarea, sólo lo que ESTA tarea tocó» | pasaba la base en los DOS modos, y en integración eso filtra todo |
| el commit que movió los chequeos al método | «si no está en ninguna, el paso que lo necesita da ROJO y dice que es del método» | cierto para uno de los dos chequeos; el otro fallaba abierto y cerraba «GATE VERDE» limpio |

**Por qué sobreviven**: porque el arreglo se hizo en el lugar que se MIRA —el mensaje, el
comentario, la consola— y no en el que se EJECUTA. Y porque los tests, cuando existieron, se
escribieron leyendo la prosa: el test del TODO afirmaba que la variable existía, y el mío de
las señales suprimidas **pinaba el gate pasando la base en los dos modos**, o sea pinaba el
defecto como conducta deseada. Un test escrito desde el comentario pasa con el defecto puesto.

**La regla:** un arreglo se verifica por su EFECTO, nunca por su rastro. Tres formas, de peor
a mejor:

1. Afirmar que la variable, la línea o el mensaje están. **No sirve**: es leer la prosa otra
   vez, con más pasos.
2. Afirmar que el código usa la variable (`grep` de la invocación, no de la definición).
   Sirve contra el calculado-y-no-usado y contra nada más.
3. **Construir el caso y exigir el resultado**: un TODO ajeno que no reprueba y uno propio que
   sí; un gate con rc 0 y un error de herramienta, y exigir `VERDE`; un archivo idéntico a la
   base que no puede dar rojo. Es lo único que no se puede satisfacer con un comentario.

Y hay un corolario del brazo nulo que salió de aplicar esto: **tres de los 24 tests que
escribí ese día pasaban con el defecto puesto**, uno de cada ocho, y los tres los encontró
correr el test nuevo contra el código viejo. Uno de ellos agrega una variante que no sabíamos:
cuando hay **dos defectos en el mismo camino**, el más ancho tapa al otro —el prefijo de git
mal resuelto apagaba el acote entero, así que el test del tramo daba verde con el tramo
roto—. Por eso el brazo nulo se corre revirtiendo **de a un arreglo**, no todos juntos.

Y el otro corolario: **cuando un arreglo se aplica a una copia, se busca a la hermana en
el mismo commit.** Hoy pasó cuatro veces en una dirección —el gate resolvía bien el prefijo de
git y `_suprimidas.py` no; `congelar-banco.sh` marcaba el árbol sucio y `anotar_intento` no, y
después el arreglo nuevo copió el agujero del modelo que citó; `archivos_de_la_tarea` quedó
sólo en un ejemplo de tres; la guardia de índice quedó sólo en `correr-todo.sh` y no en
`correr-plan.sh`, que es el script hermano del defecto que esa guardia venía a cerrar.

### Nadie cruzaba las tareas entre sí

`validar-plan.py` cruza el plan contra las tareas, y el gate cruza la implementación contra
los tests de **su** tarea. Nadie cruzaba una tarea contra otra, y ahí entraron dos defectos
que ningún gate podía ver, porque **cada tarea pasaba el suyo**:

| el cruce | qué pasaba | cómo se ve |
|---|---|---|
| T05 importaba `obtener_usuario_id_desde_token` de un módulo donde no existe y que ninguna tarea declara | el agente lo tomó por real e iteró contra su propio `ImportError` | rojo: nadie provee ese nombre |
| T26 pedía `hashlib.scrypt` y `login` compara `sha256` | las dos tareas pasan sus tests y **juntas rompen el login** | aviso: puede ser legítimo |

Lo hace `scripts/coherencia.py`, en el arranque de `correr-todo.sh` —antes de gastar una
llamada al modelo—. Import huérfano es rojo; módulo de hashing en disputa es aviso.

Y una lección sobre chequeos que leen prosa: **la primera versión reprobaba toda tarea
arreglada**, porque en este repo cada arreglo documenta su cadáver y la tarea CITA el defecto
viejo en su bloque «No entra». Siete falsos positivos hasta entender que hay que leer lo que
la tarea dice que **hace**, no todo lo que nombra. Un chequeo de prosa confunde la cita con
la declaración, y acá las citas abundan a propósito.

### Nadie cruza los tests contra el plan

El gate compara la **implementación contra los tests**. `validar-plan.py` compara el
**plan contra las tareas**. Nadie compara **los tests contra el plan**, y por ese hueco
entró el defecto más caro que encontramos:

El agente que escribió los tests de la migración inventó otro esquema. El plan cierra
`precio_centavos`, `creado_en`, `actualizado_en`, `clave_hash`, `clave_salt`; el test
afirmaba `precio`, `created_at`, `updated_at`, `password` —nombres en inglés que el plan
nunca tuvo—, justo lo que la tarea pedía en negrita no hacer. La implementación era
**correcta** y el test la reprobaba.

Lo que ese hueco produce es peor que un rojo: un test equivocado **empuja al agente a
implementar el esquema equivocado**, y si lo logra, el gate da verde. Las 26 tareas que
dependen de ese esquema heredan el error con el sello del método puesto.

Síntomas de que estás en este caso, los tres que vimos:

- Un test falla por una diferencia de **nombres**, no de comportamiento.
- El test afirma cosas que el plan **nunca cerró** (una restricción `UNIQUE`, un tipo
  exacto, el orden de unas columnas).
- El test clava una **ruta absoluta**: nació mirando un worktree, no el contrato.

El cruce automático existe desde entonces, a medias: `_trazabilidad.py` exige que cada ítem del
contrato lo cite algún test, y la validación del oráculo rechaza una decisión que recorta el
contrato. Lo que no ve es un test que cita el ítem y afirma otro nombre —el caso de arriba—, así
que la lectura del test contra el plan sigue en G2 cuando un test y su implementación chocan. Y cuando un test y una implementación se contradicen, **la pregunta
no es cuál arreglar sino cuál de los dos dice lo que dice el plan** — la respuesta no
siempre es el test.

### El vigilante tiene que perder la carrera

Cualquier reloj que mate a una herramienta —un timeout, un vigilante de inactividad, un
límite de reintentos— **tiene que ser más largo que lo que esa herramienta tarda en informar
su propio error.** Si corta antes, no observa el sistema: lo fabrica. Y lo que fabrica es la
peor clase de evidencia, porque se parece exactamente a lo que uno fue a buscar: silencio.

Nos costó un día. El vigilante cortaba a los 45 segundos de silencio (20 mientras el log no
pasara del encabezado). La plataforma tarda **68,4 segundos** en informar que cortó el
stream a mitad de la generación. Durante todo ese día el diagnóstico correcto —`upstream
stream ended without a complete EOS handshake`— estuvo a 23 segundos de imprimirse y no se
imprimió **ni una sola vez**. Sobre ese silencio construí tres explicaciones, las tres
falsas: que opencode nunca mandaba la petición, que era la longitud del prompt, que era un
cuelgue de arranque. Cada una tenía su medición y su A/B.

Tres consecuencias prácticas:

- **El valor por omisión se declara en un solo lugar**, no enterrado en una expansión
  (`${INACTIVIDAD:-45}` adentro de la función). Un test que quiso comprobarlo terminó
  escribiendo el 45 él también, o sea comprobando su propia copia.
- **El mensaje del corte confiesa.** Dice «lo cortamos nosotros: si la herramienta tenía un
  error que no llegó a imprimir, no lo vamos a ver». Sin esa línea, el que lee el log cree
  que no había nada que leer.
- **Un grabador que registra al terminar no registra lo que se murió en vuelo.** Nuestro
  proxy anotaba cada petición recién cuando llegaba la respuesta, así que las peticiones que
  el vigilante mataba a mitad desaparecían de su registro — y de ahí salió la conclusión de
  que «opencode nunca manda la petición». El mismo error con otro mecanismo.

La regla hermana de la vacuidad: *un chequeo que no pudo correr no es un chequeo que pasó*.
Ésta dice *un sujeto al que callaste no es un sujeto que no tenía nada que decir*.

**Y el corolario, que costó dos arreglos más.** Subimos la ventana de 45s a 90s y el
vigilante siguió matando obreros: cortó a un modelo que ya había hecho **22 llamadas a
herramientas**. Medido después sobre un agente real, muestreando cada 5 segundos: estuvo
**145 segundos callado** y terminó con 32 KB de salida. No hay umbral que sirva, porque
**la variable observada no separa los dos estados**: un agente generando un archivo largo y
uno colgado se ven exactamente igual desde la salida estándar.

Lo que sí los separa apareció mirando el proceso colgado: tenía **cero conexiones TCP** y el
hilo principal parado en `kevent64`, mientras el que trabajaba mantenía dos abiertas de
punta a punta. Así que el vigilante corta por **callado Y sin conexión**, no por callado. Y
si no puede mirar las conexiones —sin `lsof`, sin permisos— eso es ⊘ y corta igual: si
tratara «no pude mirar» como «está vivo», un cuelgue no se cortaría nunca.

La forma general, que vale para cualquier chequeo y no sólo para un vigilante: **antes de
elegir el umbral, preguntá si la variable que estás mirando distingue los dos casos.** Si
no los distingue, ningún umbral la va a arreglar y vas a pasar el día moviendo el número.

Dos trampas que nos comimos al medir esto, las dos en el instrumento y no en el sujeto:

- El primer test pasó enseguida… porque el proceso de prueba terminaba a los 25s y el
  vigilante decidía a los 30. **Pasaba por llegar tarde, no por acertar.** Un test cuyo
  sujeto no sobrevive al momento de la decisión no prueba la decisión.
- El segundo falló por el fixture: abría la conexión pero soltaba el socket aceptado, así
  que quedaba en `CLOSE_WAIT` y no en `ESTABLISHED`. La implementación estaba bien.

### El método no depende de la IA

Todo lo que decide es un comando, así que **una persona puede ejecutar el método completo
sin ningún modelo disponible** y el veredicto es el mismo:

```bash
MANUAL=1 bash $AGENTES/scripts/correr-tarea.sh T03   # prepara el worktree
# ... la hacés vos ...
bash $AGENTES/scripts/cerrar-tarea.sh T03            # el gate juzga igual
```

El runner entra en modo manual solo si `opencode` no está instalado. Los intentos manuales
quedan en el registro con `modelo=humano` y las métricas los separan.

**Por qué importa más de lo que parece:** si el método sólo funciona con un modelo
determinado, no es un método, es una dependencia. Los agentes aceleran la ejecución; lo que
hace el trabajo confiable son las tareas bien cortadas y los gates.

---

## 6. Qué medir

El runner **registra cada intento** en `.metricas/intentos.csv` (fecha, tarea, veredicto,
segundos, modelo) y `bash $AGENTES/scripts/metricas.sh` lo resume.

- **Tasa de verde al primer intento.** Menos del 50% = tareas demasiado grandes o mal
  especificadas. Es el número que dice si la descomposición sirve.
- **Cuántas tareas necesitan modelo grande o humano.**
- **Tiempo de revisión humana por tarea.** Si revisar toma más que hacerlo a mano, la tarea
  no valía la pena delegarla. **Este es el que decide qué delegás.**

Tres decisiones de diseño del registro, cada una por un error que cometimos:

- **Lo escribe el runner, no se deduce del texto de las tareas.** La primera versión contaba
  secciones "Intento anterior" y daba **80%** donde la realidad era **44%**.
- **El denominador son todas las tareas intentadas**, no las que llegaron a verde. Contar
  sólo las exitosas es sesgo de supervivencia, y las que nunca pasaron son las que hay que ver.
- **Los errores de plataforma se cuentan aparte.** Un intento perdido porque el modelo
  estaba frío no dice nada del modelo ni del plan.

---

## 7. Qué delegar y qué no

**Sí:** tests de módulos existentes, implementaciones con contrato claro, migraciones
mecánicas, docstrings, adaptadores, parsers, funciones puras con casos borde definidos.

**No:** decisiones de arquitectura, refactors que cruzan muchos archivos, debugging sutil de
concurrencia o estado compartido, y cualquier cosa donde el criterio importe más que el
código.

Un patrón que funciona: **el modelo chico prepara el terreno y escribe el borrador; el
modelo grande, o vos, resuelve lo difícil.**

Y lo que nunca se delega está en [HUMANO.md §7](HUMANO.md): las decisiones con trade-off,
aprobar un plan, la prueba de uso, el deploy a producción. Los tests de aceptación no se delegan
**al modelo chico**: los escribe el arquitecto (§P2) y una máquina valida su oráculo.
