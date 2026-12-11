# Plan de mejoras del método

Segunda versión, 2026-11-29, sobre `ed8a660`. La primera la escribí yo con cuatro
investigaciones medidas; un revisor adversario la demolió y **tenía razón en los tres lugares
donde el plan más apostaba**. Esta versión empieza por lo que se cayó, porque si no queda
escrito vuelve.

Cada afirmación trae su archivo:línea o el comando que la produjo. Lo que no se pudo verificar
va como **⊘**, y ⊘ no es ✓. Lo que viene de fuera del repo trae su fuente.

## Lo que la revisión mató

| afirmación de la v1 | qué pasó |
|---|---|
| «El log lo dice textual: *I can only write files, not delete them. Hmm.*» | **es un empalme.** Son dos líneas distintas, `.plan-vuelta.log:219` y `:221`, separadas por una tercera. La frase que cité aparece **0 veces**. Presenté un compuesto como verbatim en el renglón donde apoyaba la causa |
| «La causa próxima es nuestra: se quedó preguntándose qué hacer con el T04 viejo» | **es la inferencia que el repo ya retractó por escrito.** `36e5135`: «Lo deduje leyendo los transcripts. Medidos, los tres **CORTAN A MITAD DE PALABRA**… no es un arquitecto que decidió no escribir: es uno al que **se le acabó el presupuesto**». Y el log que usé termina en `…Let me also check if there's a\n`: **corte a mitad de oración, sin ningún marcador de error** |
| «Es lo que consumió la corrida» | el tramo del huérfano es **1.848 B de 15.995 = 11,6 %** |
| «M2 es lo más barato que puede desbloquear una corrida» | **imposible por la aritmética del propio plan**: el payload son 7.113 tokens y `limit.output` del arquitecto es **4.600**. Aunque M2 borrara el 100 % de la deliberación, no entra |
| la columna «% del techo **7320**» | elegí el techo más flojo sin declararlo. 7320 es el del reloj; el que **corta** es `limit.output` = 4600 (`af4fd64`: «gastó su TOPE DE SALIDA entero, que es `limit.output`»). Contra 4600: hoy **155 %**, con enunciados mínimos **113 %**, con delta **26 %** |
| «M0-B destapa un rojo **verdadero**» | **el rojo es falso.** `datos/ads.py` lo declara **T05a** (único `grep -l`), T05a está `✅ hecha` y **T05b ya declara `Depende de: T05a`**. Y «arreglarlo» agregando T05c crearía un **ciclo**: `T05c` ya depende de T05b |
| «sacar las cuatro secciones que ningún chequeo lee» | **la peor idea del plan.** `plantillas/TAREA.md:99-107`, una de las que quería borrar, trae su defensa con una medición **ajena** —no nuestra—: la salida `IMPOSIBLE` baja el reward hacking **de 54 % a 9 %** en un estudio y de 23,6 % a 5,3 % en otro (ImpossibleBench y otro, citados en `INVESTIGACION.md:368`; **sin réplica local**). Y `METODO.md:32,82`, `DESCOMPOSICION.md:387`, `HUMANO.md:122` y los dos `prompts/arquitecto*.md:39` dicen que lo que no se verifica por comando **va igual** como gate humano |
| «el empalme por sección ya funcionó» | cité la línea que produce un **falso veredicto**. `AUDITORIA-20261126.md:48-53`, Ola 0 ítem 2: el `orig.index("## Tests")` muere con `ValueError` en los enunciados sin esa sección. Medido: **17 de 19** en pacman |
| «el prompt nombra `write` y no nombra `edit` — verificado» | **falso.** `planificar.sh:232`: «Do not write or **edit** any single file». Es cierto sólo de `prompts/arquitecto.md`, que no distinguí |
| «un `commit-msg` que exija nombrar el test y la doc» | es exactamente la forma que `METODO.md:1079` nombra como la más cara —«**el mensaje del commit** afirma el arreglo que el código no tiene»— y que `:1098-1101` descarta: «**No sirve**: es leer la prosa otra vez, con más pasos» |
| «ocho modelos sin ningún papel» | **siete.** `a9aa41f2` es el `small_model` del top-level de la config. Heredé el error del plan hermano mientras decía corregirlo |
| «seis scripts resuelven por el glob» | **quince**, y `planificar.sh:287` es una línea `#`: la resolución está en `:325` |
| «4 usos de `diff --name-only HEAD`» | **ocho**, en cuatro archivos |
| «42 bytes de decorado» | **59-62** |
| «24,1 % de boilerplate» | **22,41 %**, y el segundo bloque **no es idéntico**: va de 157 a 315 caracteres porque su última oración trae la ruta y la clase del test de cada tarea, que es justo lo que `validar-plan.py:533` y `gate.sh:291` leen |
| la mediana de 1979 B como medida del enunciado | el repo ya declaró eso un defecto: commit `08bc57b`, «**El presupuesto se calcula con el peor caso, no con la mediana**». La media es 2471,6 B (+25 %) y el máximo 5451 B |
| «no hay tokenizador de Qwen3 en esta máquina» | **sobredeclarado.** No hace falta: la API devuelve `usage.prompt_tokens` con el tokenizador del modelo. Medido abajo |
| «`PIPELINE.md:280` dice ocho pasos, contradiciendo a los otros cuatro» | **al revés**: `plantillas/gate.sh:3-6` enumera ocho y dice «Son OCHO. El encabezado nombraba seis». Metí el correcto en la lista de los equivocados |
| «`INFRAESTRUCTURA.md:196` también desfasado» | es un ejemplo de **Ollama local**, no del ejecutor |
| «el −9,2 % de tokens del pedido en inglés» | **sin fuente.** El único 9,2 % del repo es `INVESTIGACION.md:205` y es Terminal-Bench 2.0 de un modelo 9B. Sale del plan |
| «la huella de los cuatro es `9e13e37`» | **no era auditable**: los UUID completos de esos modelos no existían en el repo. Van escritos abajo |
| «los seis pares que ningún test cruza» | **cuatro.** `replanificar*` + `dos_fases` lo cruza `TestLaFaseDeDecisionDeclaraSuPresupuesto` (`test_metodo.py:23450`), cuyo docstring nombra la familia |

Y una autoincoherencia que el revisor marcó bien: la v1 condenaba las tablas de estado
copiadas a mano en un `.md` **tres renglones después de escribir una**.

---

## El diagnóstico, por tercera vez y con lo medido hoy

Lo que sí aguanta de la medición, verificado dos veces:

    grep -cE '→ .*(Write|Edit)'  ejemplo-clasificados/.plan.log  → 0
    grep -cE '→ .*Read'                                          → 153   única herramienta trazada
    grep -c  '^---DECISION---'                                   → 0     los marcadores nunca se emitieron
    tail -c 30 .plan-vuelta.log  →  "…Let me also check if there's a\n"   corte a mitad de oración

Y lo que el repo ya tenía escrito y yo ignoré: **esto ya se diagnosticó dos veces y las dos
veces la explicación «deliberó sobre permisos» se retractó.** `ESTADO.md`: «Con el motivo
correcto adelante, verificado verbatim en el prompt, el arquitecto igual no reescribió T04,
T26 ni T28. El arreglo era real y necesario; **no era la causa**». El patrón dominante del log
es otro, y también tiene commit: `a1b138f` — «no se murió juntando contexto: **se murió
re-verificando**». Medible: deriva la convención de nombres de test **cuatro veces** en tramos
separados y dice `T04d` 19 veces.

**Lo que agrega la medición de hoy, y es nueva.** Le pedí al arquitecto, con la réplica
caliente y por stream, lo más chico que se le puede pedir: un título, dos líneas y tres
criterios. Sin archivos que leer, sin ambigüedad, sin nada que decidir.

    arquitecto 1af07b1f   200   239 tokens   TODOS en `content`   texto producido: ninguno

Los 239 tokens son esto: *«We need to respond to user in Spanish. User: "Escribí el
enunciado…" Need output only Markdown task statement… Could be: # Título … Need no extra.
Spanish. Mayb»* — y ahí se corta. **Gastó el presupuesto entero deliberando sobre un pedido sin
un solo hueco.** Eso no lo arregla el pedido, no lo arregla el formato y no lo arregla la
lectura. Es lo que `experimentos/plan-robustez.md:255` ya había cerrado: «**Eso es un perfil de
modelo, no una configuración.** Tres intervenciones sobre sus entradas y cero cambio en
especie».

Con eso, la aritmética manda y el orden del plan cambia: **el techo que ata es `limit.output`
4600, el payload es 7113, y la única forma medida que pasa por abajo es el delta (1200 tok,
26 %).** Ningún cambio de prompt cierra esa brecha.

---

## M1 · La sonda no puede pasar con un modelo frío · *el arreglo está probado*

Lo más barato del plan y el único item con el arreglo **medido hoy de punta a punta**.

El gateway rechaza así, y es un mensaje que el repo nunca leyó (`grep -rn no_warm_replica` →
**cero**):

> «The model was not ready within the 300 s the API edge allows for a **non-streamed** answer
> (`no_warm_replica`); the request was cancelled. Retry after the Retry-After delay, **or send
> it with `stream=true` to wait for the model**.»

`scripts/_comun.sh:676-684` manda el pedido de la sonda **sin `stream`**. De ahí:

| | medido hoy, mismo modelo, mismo minuto |
|---|---|
| sin `stream` | **HTTP 503** `no_warm_replica` a los 297 s |
| con `stream: true` | **HTTP 200**, 1046 B de texto real |

1. **`ARRANQUE_FRIO=330` es inalcanzable.** Los 30 s que le subí ayer no se pueden usar: el
   edge cancela a los 300. Lo que ayer leí como «la plataforma está intermitente a los
   296,6–299,9 s» era un tope duro para pedidos sin stream, y le subí la paciencia a un reloj
   que no es el que corta.
2. **La sonda es estructuralmente incapaz de pasar con un modelo frío**, que es para lo que
   existe (`_comun.sh:653`: «Con 45, la sonda no sobrevive al arranque de un modelo
   desalojado»). Y el arquitecto es `configured`, no `resident`: frío es su estado normal.
3. **El arreglo vive en los hermanos.** Siete scripts ya mandan `stream: true` —
   `medir-tps.py:52`, `juez_puntual.py:128`, `check_cache.py:25`, `smoke_test.py:38`,
   `concurrencia.py:27`, `keepalive_burst.py:38` — y la sonda es la única que no.
4. **Y no lo supimos porque la sonda tira el cuerpo del error.** `_comun.sh:692-697` imprime el
   body **sólo cuando el HTTP es 200**; con 503 informa la secuencia de códigos y descarta el
   mensaje. La plataforma nos venía diciendo el arreglo en cada rechazo.

**Arreglo:** `"stream": true` en el pedido de la sonda, con lectura del primer trozo como
señal de vida; e imprimir el `error.message` en todo código ≠ 200. Con el canario de barrido
que exija `stream` en todo pedido del repo que espere un modelo frío. Un commit.

---

## M2 · Dos falsos verdes en nuestros propios jueces

### M2-A · El guardia que cruza el gate con lo que el agente leyó mira una palabra del castellano

El hallazgo mejor sostenido de la v1, y la revisión lo confirmó entero.
`pruebas/test_metodo.py:7729`:

    if debe_decir.lower() not in agentes.lower():

con `DEL_AGENTE["quedaron TODO sueltos"] = "TODO"` y `["creaste directorios vacíos"] = "directorio"`.
Como subcadena y en minúsculas, `todo` casa con la palabra castellana (5 en `AGENTS.md`, 8 en
cada ejemplo, 9 en la plantilla) y `directorio` con «el directorio de trabajo». **Las dos
aserciones pasan sin medir nada.**

| archivo | regla TODO/FIXME | regla directorios vacíos |
|---|---|---|
| `plantillas/AGENTS.md` | SÍ | SÍ |
| `AGENTS.md` (raíz) | **NO** | **NO** |
| `ejemplo-clasificados/AGENTS.md` | **NO** | **NO** |
| `ejemplo-pacman/AGENTS.md` | **NO** | **NO** |

Y las castigan **los tres** gates: `plantillas/gate.sh:753` y `:843`,
`ejemplo-clasificados/scripts/gate.sh:669`, `ejemplo-pacman/scripts/gate.sh:667`. El cobro al
agente es real en los dos proyectos vivos.

**Arreglo:** exigir una frase que sólo pueda venir de la regla (`FIXME`, `directorios vacíos`)
y compararla contra **la línea de la regla**, no contra el archivo entero.

**Y la decisión que la v1 no declaraba: dónde entran las dos reglas.** Si van en la posición
8/9 como en la plantilla, la regla 13 de la raíz pasa a ser otra y **rompe las cinco citas de
«regla 13 de `AGENTS.md`»** (`DESCOMPOSICION.md:203`, `MEDICION.md:2842`,
`test_metodo.py:3270`, `test_metodo.py:22459`, `validar-plan.py:294`). Si van al final, la
plantilla queda desalineada y el defecto de numeración sigue abierto. **Van al final, y la
cita por número se reemplaza por cita por texto** en los cinco lugares: una regla referida por
su número es un dato declarado que nadie cruza contra su sujeto.

### M2-B · `coherencia.py` lee «hecha» en el comentario de la plantilla

`scripts/coherencia.py:578` usa `RE_ESTADO = ^\*\*Estado:\*\*\s*(.+)$` y **no corta en `←`**;
`validar-plan.py:230-232` sí, con un comentario que explica por qué. Con la línea que
`plantillas/TAREA.md:3` reparte:

    coherencia lee:   'pendiente   ← al mergearla: `✅ hecha` (`estado.sh`…'   → la cree hecha
    validar-plan lee: 'pendiente'

Son **59-62 bytes** de decorado, en **11 de los 37** enunciados de clasificados.

**Lo que la v1 afirmaba y es falso:** que destapa un rojo verdadero. El rojo que aparece
—«T05b importa `ads` de `backend.app.datos`, que entrega T05c»— es **falso**:
`datos/ads.py` lo declara **T05a** (único `grep -l`), T05a está `✅ hecha`, y **T05b ya declara
`Depende de: T05a`**. El mecanismo del falso positivo es `coherencia.py:684`, que registra como
símbolo provisto el **stem** del archivo: T05a (`datos/ads.py`), T05b (`servicios/ads.py`) y
T05c (`rutas/ads.py`) proveen los tres el símbolo `ads`, y el cruce de `:829` filtra por
símbolo sin mirar el módulo. Y «arreglarlo» agregando T05c al `Depende de` de T05b crea un
**ciclo**, porque `T05c` ya depende de T05b. El repo tiene un commit llamado «Un ciclo no es
progreso» (`0249809`).

**Entonces este item son dos, no uno, y el segundo es el que importa:**

- **M2-B1**: el corte en `←`. El defecto es **exclusivamente** de `coherencia.py`: los nueve
  lectores en bash (`auditar-cerradas.sh:58,:99`, `correr-plan.sh:134`, `estado.sh:20,:64`,
  `reabrir.sh:91`, `_comun.sh:2098`) están **anclados al inicio del valor** y el decorado no
  les afecta. Son **once lectores en nueve archivos y dos lenguajes**, así que «un solo lector»
  no se puede hacer entre un `.sh` y un `.py`: lo que se unifica es **la semántica**, con un
  test que la cruce en los once.
- **M2-B2**: el cruce por `stem` de `coherencia.py:684`/`:829`, que confunde tres capas del
  mismo nombre. Es un juez que acusa al sujeto equivocado, igual que el de M2-A pero al revés.
  Este es el arreglo que vale.

---

## M3 · El comparador miente al revés

**M3-A · `ARCHIVOS` contra `HEAD`.** `scripts/comparar-modelos.sh:144`, mientras
`cerrar_con_gate` commitea al dar verde (`_comun.sh:144-149`): **el brazo que gana informa 0
archivos.** El hermano con el arreglo es `3937f62`, del 2026-11-03: **26 días exactos**. Hay
**ocho** usos de `diff --name-only HEAD` en `scripts/`, en cuatro archivos, y varios pueden ser
legítimos — el canario tiene que distinguir, no barrer a ciegas.

Y el comentario de `comparar-modelos.sh:138-139` **afirma el arreglo que el código no tiene**
(«Archivos: del commit que deja el runner al dar verde»): el caso de libro de `METODO.md:1079`,
dentro del archivo que vamos a tocar.

**M3-B · La leyenda de `:187` es inservible.** Dice «TOOLS alto y DELIB bajo = el modelo actúa.
Al revés = delibera y no produce», y `tools ≤ delib` siempre, porque salen del mismo flujo
(`:134-136`, `grep -c` contra `wc -l`). La v1 lo llamó «aritméticamente imposible» y eso es
leerla de más: la leyenda compara **entre brazos**, no dentro de una fila. Es mala, no
imposible. La cantidad que esas dos columnas pueden decir es `delib − tools`.

---

## M4 · Ola 0: lo que está mintiendo hoy en el camino vivo

`AUDITORIA-20261126.md:35-61` tiene una sección entera de defectos **en la corrida que no
cierra**, y la v1 no mencionó ninguno mientras decía cubrir los pendientes. Van antes que M5
porque M5 depende del ítem 2.

1. **`brief_tarea.py` le dice al ejecutor que lo prohibido no existe** — 14 de 53 tareas.
2. **El relevo no puede replanificar ninguna tarea de pacman.** `replanificar-relevo.sh:245`
   parte con `orig.index("## Tests")`, sin anclar y sin manejar la ausencia: `ValueError`, el
   archivo queda intacto y el arnés informa «✗ se descarta: no reescribió nada». **El agente sí
   escribió.** Medido hoy: `grep -L '^## Tests' ejemplo-pacman/tareas/*.md` → **17 de 19**.
3. **Backticks y cuatro lectores del alcance** — 17 de 53.
4. **La cuarta copia del pipeline del alcance sin el acote.**

El ítem 2 es la **precondición de M5-C**: no se puede construir el camino del delta sobre el
mecanismo que hoy produce un veredicto con el sujeto equivocado.

---

## M5 · El techo que ata, y el único camino que pasa por abajo

Los números, contra el techo correcto:

| forma | tok por `bytes/4` | **tok medidos** (×1,17) | % de `limit.output` = **4600** |
|---|---|---|---|
| hoy, con `write` (3 enunciados + `PLAN.md` entero + T04b entero) | 7113 | **~8322** | **181 %** |
| con los enunciados en la forma mínima | 5214 | ~6100 | **133 %** |
| **delta con marca sobre lo que ya existe** | 1200 | **~1404** | **31 %** |

El factor 1,17 no es un supuesto: le pedí a la API el `usage.prompt_tokens` del enunciado
mediano con el tokenizador del propio arquitecto — `T20-backend-datos-mensajes.md`, **1979 B →
578 tokens**, contra los 494 que daba `bytes/4`. **El estimador del repo subestima un 17 %** —⊘ n=1, un solo enunciado, y los artefactos están en la lista de ⊘ de este mismo plan; y **`experimentos/plan-robustez.md:366` mide 2,08 chars/token para el mismo modelo sobre prosa española, o sea «subestima 2×»**: 1,17× contra 1,92×, dos números de este repo que no se citaban entre sí. El ×1,17 se propaga a las tres filas de la tabla de M5 y a su conclusión, así que esa aritmética queda ⊘ hasta que alguien mida con n>1— y
siempre en la dirección que nos conviene creer. Las tres filas de arriba empeoran y la
conclusión no cambia: sólo el delta pasa por abajo.

`PLAN.md` son **13.268 B = 47 % del payload** porque `planificar.sh:432` dice «tu única salida
son archivos, escritos con la herramienta `write`» y `write` reescribe entero: **para cambiar
una fila de tabla cobra 13 KB**. Y `AUDITORIA-20261126.md:274-276` ya lo había cerrado: «a
4,1 tok/s el reloj permite 4920 tokens y el diagnóstico necesitó más de 6000. **No hay valor
del tope que cierre eso.**»

**Conclusión que invierte la escalera de la v1: el delta no es el último paso, es el único.**

**M5-A · No nombrarle dos herramientas.** La v1 proponía nombrarle `edit` además de `write`.
El repo midió lo contrario: `ejemplo-clasificados/BITACORA.md:59-74` — «el arreglo era una
línea del prompt… *archivos en el disco, escritos con la herramienta `write`*… Resultado:
`PLAN.md` de 79 líneas, 8 tareas, **10 llamadas a `write`**. **La regla:** a un modelo chico
**decile la herramienta**, no sólo el entregable». Y el modo de falla medido de este modelo es
deliberar sobre elecciones (`test_metodo.py:23717`: «el transcripto muestra tres "But wait"
seguidos sobre una regla que ya tenía»). Entonces: **una sola herramienta por fase**, nombrada,
sin alternativa. Si la fase edita, `edit` es la única que se nombra. Y se cambia en **los cinco
prompts** que hoy dicen «write» —`planificar.sh:432`, `escribir-tests.sh:447`,
`replanificar.sh:210`, `replanificar-relevo.sh:270`, `prompts/arquitecto.md:5`— o el arreglo
vive en un hermano otra vez.

**Y no es «sin tocar la config», como decía la v1.** Dos motivos medidos. Primero,
`prompts/arquitecto.md` y `arquitecto.en.md` **viven dentro de las dos copias de la config**:
dejar el pedido y el prompt de sistema diciendo cosas distintas sobre qué herramientas hay es
el defecto de los hermanos otra vez. Segundo, y más grave:

    build, ejecutor, ejecutor_en, tester, devops, migrador →
        permission.edit = {"tests/**": deny, "*/tests/**": deny, "scripts/**": deny, "*": allow}
    reviewer, seguridad → edit: deny
    arquitecto, arquitecto_en → SIN permission, y no hay permission de nivel superior

Los seis agentes que escriben código tienen el `edit` **acotado por ruta**; el arquitecto no
tiene ninguno. Darle `edit` sin tocar la config lo dejaría como **el único escritor del repo
con `edit` libre sobre `scripts/` y `tests/`** — justo lo que el paso 0 del gate y la regla 3
de `AGENTS.md` existen para impedir. Lo que está apagado para todos los demás no es `edit`: es
`edit` sin límite. **Si entra `edit`, entra con su bloque `permission` en las dos copias, en el
mismo movimiento.**

**M5-B · Que el arnés aplique el delta, no que el modelo reescriba el archivo.** El empalme por
sección existe (`replanificar-relevo.sh:256-288`) y hay evidencia en disco de que el modelo
cumple su parte en los **tres** casos, no en los dos que elegí en la v1:

| cuerpo escrito | enunciado | ratio |
|---|---|---|
| `.replan-T04-cuerpo.md` 2292 B | 4688 B | 48,9 % |
| `.replan-T28-cuerpo.md` 807 B | 2874 B | 28,1 % |
| **`.replan-T16-cuerpo.md` 1631 B** | **1998 B** | **81,6 %** |

En el tercero el empalme ahorró **18 %**, no 51-72 %. Media de los tres: 53 %, con una varianza
que **no permite prometer nada**. La v1 citó los dos favorables y calló el otro.
para **modificar** un enunciado, no para crear tres ni para tocar la tabla de `PLAN.md`. Lo que
falta es el caso «agregar filas a una tabla» y «crear un archivo nuevo», y ese es trabajo de
arnés, no de prompt.

**M5-C · Lo que el minimizador mide, y lo que no.** La fila de «enunciados mínimos» (5214 tok,
113 %) sale de un reductor que **reemplaza cada `## Objetivo` por la letra `X`** y borra
`## Alcance` entero (`minim.py:30`: `obj = "## Objetivo\n\nX\n\n"`). Que `validar-plan.py`
dé salida byte a byte idéntica con eso **mide la indiferencia del validador, no la suficiencia
del texto**: el validador chequea que la sección exista, no qué dice.

Y eso choca de frente con M2 de este mismo plan, que argumenta que al arquitecto **le falta
texto**. Las dos cosas son verdad y conviven mal: el enunciado tiene 63,6 % de material que
ningún chequeo mira, **y al mismo tiempo** le falta la regla mecánica que necesita para
nombrar un archivo. No es una contradicción, es la razón por la que adelgazar y completar son
dos trabajos distintos — pero el plan tiene que decirlo, porque la v1 no lo veía.

**M5-D · Lo que NO se hace.** No se tocan las secciones de `plantillas/TAREA.md`. La v1 quería
borrar cuatro «que ningún chequeo lee» y ese criterio es inválido: `METODO.md:32,82`,
`DESCOMPOSICION.md:387`, `HUMANO.md:122` y `prompts/arquitecto.md:39` dicen que lo que no se
verifica por comando **va igual** como gate humano, y `plantillas/TAREA.md:99-107` trae su
medición AJENA, que no es lo mismo que nuestra: la salida `IMPOSIBLE` baja el reward hacking
**de 54 % a 9 %** y de 23,6 % a 5,3 % en dos estudios externos, citados correctamente en
`INVESTIGACION.md:368` y **sin réplica local**. La palabra «propia» acá significaba «la sección
trae su defensa», y una auditoría del 2026-12-01 la leyó —con razón— como «lo medimos
nosotros». Esos dos números habían salido del repo presentados como nuestros. Ahorrar 300 bytes a cambio de eso es el peor canje del plan. Y el protocolo no es
decorativo: `IMPOSIBLE:` lo leen **siete scripts y la suite, en 26 ocurrencias** (`_comun.sh` 6,
`correr-plan.sh` 6, `_corredor.sh` 5, `metricas.sh` 3, `correr-todo.sh` 2, `auditar-cerradas.sh`
1, `estado.sh` 1, `test_metodo.py` 2). Mi grep buscaba **el encabezado** de la sección y la
decisión era sobre **su función**: medí una cosa y concluí sobre otra. **Y tampoco se pasa nada a
JSON**, y ahora está **medido con el tokenizador del propio arquitecto** y no estimado: le pedí
a la API `usage.prompt_tokens` del mismo enunciado en las dos formas.

    u_md.txt     492 B  →  195 tokens
    u_json.txt   495 B  →  221 tokens      +13,3 % contra el Markdown
    u_yaml.txt   418 B  →  186 tokens      −4,6 %
    u_tsv.txt    274 B  →  130 tokens      −33,3 %, pero el formato no se puede parsear:
                                           el registro usa «|» y un campo contiene «dict | None»

El estimador `bytes/4` habría dicho 123 contra 124, un empate; la medición real dice **+13,3 %
a favor del Markdown**. La conclusión aguanta y es más fuerte que como la escribí, pero por una
razón distinta de la que publiqué: no son 6 bytes, son 26 tokens, y el Markdown son 492 B y no
489.

---

## M6 · El catálogo

`PLAN-CONSISTENCIA-MODELOS.md` (`ed8a660`, **264** líneas) sigue en pie; verificados hoy sus
seis items, **ninguno aplicado**. Lo que cambia:

**Los UUID completos, que no estaban en ningún archivo del repo** y sin los cuales ninguna
huella es auditable:

    db434179-823e-4af4-a0bd-5dea248881a5   Qwen3.6 27B                     mml 262144
    23528908-548a-4f5d-8f83-f7fa85212985   Qwen3.6-35B-A3B-NVFP4           mml 262144
    92c80a55-5107-466b-8025-956f42b1dcfb   R6 · gpt-oss-20b                mml 126357
    f76be157-076b-48ec-9229-a5309ad67704   R6 · Qwen3 Coder 30B-A3B AWQ    mml  35221
    6b2d9e40-1c7a-4f3b-8e5d-9a0b1c2d3e02   Inkling 2 Mini                  mml  32768

**P0** (Devstral 4000 → 90000, real 98816): correcto y urgente. El dry-run de `sync_limits.py`
imprime 2 líneas `→` y `correr-todo.sh:72-79` hace ese mismo grep con `exit 1`: **ninguna tanda
arranca hoy.** El commit es parte del item, porque la config versionada ensucia el tronco y
`correr-todo.sh:87-96` también aborta por eso.

**P1**: la huella del movimiento de los cuatro es **`9e13e37`** — pero ese número vale sólo con
los ids de arriba, y **el plan no debe transcribir la tabla de estado**: se corre
`sync_limits.py`, que ya hace el cruce (`:57 catalogo()`, `:67 sincronizar()`). La mejora es que
además **informe los `resident` que no declaramos**, sin declararlos solo.

**P2 queda sin premisa.** Inkling 2 Mini sirve hoy **32768**, no 4096. Con el `output` por
omisión la regla da `ctx 29000 / out 3750`; **con el `output: 1024` que P2 propone da
`30000/1024`** — la v1 calculó con una entrada distinta de la que proponía. Y lo medido hoy
decide el papel sin discusión:

    inkling2mini   200   38 s   256 tokens   TODOS en `reasoning`   content: 0 B   fin: length

Quemó el presupuesto entero en cadena de pensamiento y no emitió **un solo carácter** de
respuesta, en un pedido de tres renglones. Es lo que advierte su tarjeta —«stuck in long
reasoning loops», «very little controllability over its chain of thought»— y es **peor que un
modelo lento para nosotros**: `dos_fases` funciona delimitando la respuesta con marcadores
dentro de `content`, y acá la deliberación no pasa por `content` pero sí consume el
presupuesto. No hay dónde poner la marca. **Declarable sí; papel, ninguno.**

**Y una medición más, de hoy, sobre si el presupuesto declarado lo saca del pozo.** Le mandé a
los dos el mismo pedido de tres renglones con el arreglo que el repo ya inventó adentro —«YOUR
BUDGET: 10 lines», «Do NOT think out loud», «your FIRST character must be the # of the title»—:

    ink   200    11 s   400 tokens   TODOS en `reasoning`   content: 0 B   fin: length
    arq   200   600 s   cero trozos recibidos con el stream abierto   ⊘

**Para Inkling, declarar el presupuesto no cambia de especie**: con la prohibición explícita de
pensar en voz alta gastó **más** tokens de cadena de pensamiento que sin ella (400 contra 256) y
siguió sin emitir un carácter. Para el arquitecto es **⊘**: no llegó un solo trozo en 600 s, que
es el patrón que el repo ya había registrado para el A3B y por el que decidió no declararlo.
Hay que repetirlo con la réplica confirmada caliente antes de concluir nada.

**P3** (`dos_fases` en los replanificadores): confirmado, `planificar.sh` 4/5 y los tres
replanificadores **0/0**. Pero el par **ya está cruzado** para el invariante del presupuesto
por `TestLaFaseDeDecisionDeclaraSuPresupuesto` (`test_metodo.py:23450`), así que el canario
existe y lo que falta es el reparto.

**P5**: los dos defectos reproducen. `real=128 → ctx=-2000`; `real` entre 2048 y 3047 → `ctx=0`;
y `test_metodo.py:3256` hace `if not ctx or not out: continue`, así que un `ctx: 0` pasa. Hoy no
puede entrar porque el bucle itera **los declarados**.

**Dos cosas más:** `GLM-4.7-Flash` (`9465ae5a`) no aparece entre los 70 modelos de `/models` —
no se borra, es registro, pero la declaración apunta a algo que el gateway ya no lista; ⊘ por
qué, un solo `GET` no distingue baja de renombrado. Y el catálogo es **volátil en minutos**:
`db434179` apareció `resident` en una lectura y volvió con `max_model_len: null` minutos
después, con `sync_limits.py` dando 7 resident donde yo había contado 8.

**Y un conflicto que no resuelvo yo:** `AUDITORIA-20261126.md:269-272` declara «**El A3B no se
declara: no transmite.** Cuatro corridas, techos de 240 s y 600 s, cero trozos recibidos». P1
lo declara. Dos declaraciones del mismo repo en sentidos opuestos.

---

## M7 · La forma durable, que ya existe acá

**El contador está roto, y la magnitud sigue en duda.** «Van nueve» mezcla dos cantidades: el
ordinal corrido —que se reinició al menos tres veces: el 8 el 2026-10-21 (`b8da972`), el 10-24
(`e9af4ef`) y el 11-03 (`3937f62`)— y el censo de **abiertos** de `AUDITORIA-20261126.md:250`
(«ocho de los nueve abiertos»). El censo de 37/42 que publiqué **no es reproducible**: `git log
--grep` de la familia da 13 y el grep laxo 24, sobre 567 commits. Lo honesto: **la familia es
la dominante del repo y el número exacto es ⊘** hasta que alguien escriba el barrido.

**La forma que funciona ya está inventada acá y no hay que importar nada**: el canario de
barrido (`SCRIPTS.glob("*.sh")` + invariante), el cruce de N copias, y UNA copia en `_comun.sh`.

**Los pares que ningún test cruza** (los cuatro que sobrevivieron a la revisión, más uno que
ella encontró):

| par | por qué importa |
|---|---|
| `planificar.sh` + `correr-tarea.sh` | 0 tests |
| `planificar.sh` + `escribir-tests.sh` | 0 tests |
| `planificar.sh` + `correr-todo.sh` | 0 tests |
| `_aserciones.py` + `_imports.py` | 0 tests; el chequeo mudo |
| **`planificar.sh` + `brief_tarea.py`** | `brief_tarea.py` es la respuesta del método a «el arquitecto lee demasiado» —su docstring: «**la palanca no es que escriba menos**: es que tiene que **LEER menos** para decidir»—, lo llaman los dos replanificadores y **`planificar.sh` no lo llama**. Medimos 153 lecturas y cero escrituras, y la v1 dedicó su sección más larga al lado de la escritura |

**Y el hook de la v1 se cae.** `METODO.md:1079` nombra «**el mensaje del commit**» como la forma
más cara de arreglo falso, y `:1098-1101` descarta el nivel 1: «Afirmar que la variable, la
línea o el mensaje están. **No sirve**: es leer la prosa otra vez, con más pasos». Un
`commit-msg` que verifique que el mensaje nombra un test es exactamente eso, y la escapatoria
`Tests: ninguno` que yo mismo le agregaba lo vuelve contestable con una palabra.

**Y hay una razón operativa independiente, que es peor:** el método se commitea a sí mismo en
**nueve** lugares, y los nueve **silencian el rechazo** con `>/dev/null 2>&1` (`_comun.sh:147`,
`:1990`, `:2043`, `:2134`; `correr-todo.sh:370`; `congelar-banco.sh:163`, `:172`, `:252`;
`escribir-tests.sh:853`). El peor es el primero: `git commit -q -m "$id: gate verde" … && printf
'commiteado…'`. Si un hook rechaza, el `&&` no corre, no se escribe «commiteado», y
`git merge tarea/TNN` **no trae nada** — que es textualmente lo que el comentario de
`_comun.sh:142-143` dice que ese commit existe para evitar. La mitigación que yo declaraba no
aplica: **los nueve son código, no personas.** De la idea
externa —el changelog de JasonJS (`github.com/andycufari/jasonjs`, MIT, medido hoy por la API:
672 archivos, `skills/` 269.590 B en 28 archivos) que cierra cada entrada nombrando su test y
sus dos docs— **no sobrevive nada ejecutable**: su mecanismo es el nivel 1 que este repo
descarta por escrito, y su `skills/` son ~67.000 tokens de prosa para un agente que ya lee
demasiado. **Lo que queda es el canario, que es nuestro.**

No hay, eso sí, ninguna razón escrita en el repo contra los hooks: el barrido de
`hook|pre-commit|commit-msg|husky` sobre todos los `.md`, `scripts/`, `pruebas/` y los mensajes
de commit no devuelve ninguna decisión en contra, y `INVESTIGACION.md:241-242` dice lo
contrario: «**Para bloquear una acción hace falta un hook o un comando, no una regla.**» El
problema no es que haya hooks: es **qué** verifica el que yo propuse.

---

## M8 · Los pendientes, corregidos

1. ~~**`validar-plan.py:469` ancla y el gate no.**~~ **✓ cerrado el 2026-11-30, medido.**
   La regex de `plantillas/gate.sh` ya está anclada en los tres alternantes y los dos motores
   coinciden: sobre un juego de 10 rutas de prueba el gate atrapa 8 y el validador 8; las dos
   regex de los ejemplos (`^(tests/|scripts/)` y
   `^(backend/tests/|frontend/tests/|scripts/)`) también coinciden, 1 y 1, 2 y 2. El pendiente
   estaba vivo en esta lista y muerto en el código.
   Lo que SÍ faltaba, y es el arreglo de hoy: el canario
   `test_los_intocables_de_la_plantilla_se_leen_igual_anclados_y_no` mide **la regex de la
   plantilla** contra los árboles de los ejemplos, y la que corre en producción es **la de cada
   proyecto** —`validar-plan.py:457` abre `RAIZ / "scripts" / "gate.sh"`, nunca la plantilla—.
   O sea: el canario de la familia dominante tenía un hermano sin cubrir. Lo cubre ahora
   `test_cada_proyecto_lee_SUS_intocables_igual_que_el_gate`, con `grep -E` de verdad en vez de
   emular un motor con el otro, y con su control medido: con `(tests/|scripts/)` sin anclar, de
   cuatro rutas de prueba el gate atrapa 3 y el validador 1 —se le escapan un test bajo un
   directorio `backend/tests/` y un script bajo un `scripts/` anidado, las dos cosas que el
   gate sí reprueba—.
2. ~~**`escribir-tests.sh:447` ↔ `_ensayo_agente.sh:34`**~~ **✓ cerrado el 2026-11-30.**
   `TestElEnsayoDistingueLasDosFasesPorUnaFraseQueNadieVigilaba`, dos tests que **leen la frase
   del lector** en vez de escribirla en el test: uno exige que el emisor la contenga, el otro
   —el hermano, que es el que de verdad podía quedar sin cubrir— exige que los prompts de la
   fase que IMPLEMENTA (`correr-tarea.sh`, `comparar-modelos.sh`) **no** la contengan, porque
   si aparece en los dos lados las dos fases se clasifican igual y el ensayo vuelve a medir una
   sola cosa, del otro lado.
   Control medido sobre una copia, no sobre el repo: sin tocar, verde; renombrando la frase
   sólo en el lector, rojo; colándola en el prompt de implementación, rojo.
3. ~~**`plantillas/test_reservado.py:4-5` manda la suite reservada a `~/`**~~ **✓ la
   plantilla ya estaba arreglada** —hoy explica el defecto viejo en su propio docstring— así
   que este ítem también estaba vivo en el papel y muerto en el código. Lo que faltaba era el
   guardia: `TestLaSuiteReservadaSeGuardaDondeElGateLaBusca` cruza la plantilla, `EMPEZAR.md` y
   los tres `gate.sh`, y exige que nadie ancle la suite en `$HOME` y que todos nombren el mismo
   directorio. Importa porque el paso 6 informa «no hay suite reservada» como **⊘ y no como ✗**:
   cuando las rutas no coinciden el gate sigue y la única suite que el agente no pudo optimizar
   no corre nunca.
4. ~~**La config dice que Qwen3-8B está y la doc dice que salió.**~~ **✓ cerrado el
   2026-11-30, y era más grande de lo que decía este ítem.** La decisión estaba tomada, medida
   y escrita, y la config hacía lo contrario: `small_model` apuntaba a `a9aa41f2` (Qwen3-8B),
   el modelo que `OPENCODE.md` declara fuera *de ese papel exacto*, mientras `title` y `summary`
   ya usaban gpt-oss-20b. Tres papeles que hacen lo mismo con dos modelos, y el impar era el
   descartado: se estaba pagando el 12,8s contra 1,1s por título. Aplicado a las DOS copias de
   `opencode.json`, que siguen byte-idénticas; `a9aa41f2` **sigue declarado** como worker
   rápido. Chequeado antes de tocar: `huella_contextos` sólo hashea `mid=context`, así que esto
   **no** mueve la huella y las filas de `.metricas` siguen comparables.
   Y al cruzar la tabla entera apareció lo que el ítem no nombraba: `INFRAESTRUCTURA.md §2`
   estaba mal en **5 de sus 6 filas** —`plan` publicaba gpt-oss-20b y la config asigna
   Qwen3.8-27B FP8, o sea **otro modelo**; `build` y `tester` 204k contra 31000; `explore` 69k
   contra 120000— y el renglón siguiente decía «se corrige sola con `sync_limits.py`», que vale
   para la config y nunca para la tabla. Lo vigilan
   `test_la_tabla_de_papeles_dice_lo_que_la_config_hace` y
   `test_el_papel_de_titulos_no_usa_un_modelo_que_delibera`.
5. ~~**`OPENCODE.md:70` publica `context: 204000`**~~ **✓ cerrado el 2026-11-30.** Era 6,6× en
   contexto y 4× en salida (`16384` contra `4000`), con el mismo id de modelo y tres líneas
   arriba de su propia regla «`limit.context` tiene que ser menor al real. Si mentís para
   arriba, la sesión muere a mitad de camino». Sincronizado, y vigilado por
   `test_el_ejemplo_de_OPENCODE_md_no_miente_sobre_los_limites`, que cruza cada bloque ```json
   de la doc contra la config por nombre de modelo y tiene su propio control de no-vacuidad
   (`cruzados > 0`), porque un chequeo que no encuentra a su sujeto da verde sin medir.
6. ~~**La cuenta de pasos del gate**~~ **✓ cerrado el 2026-11-30.** Medido: los **tres**
   `gate.sh` del repo corren ocho pasos, y los encabezados de los dos ejemplos listaban tres y
   seis —se comían 4b (la mutación del diff) y 6 (la suite reservada), justo los dos que el
   propio repo declara como los que más atrapan, así que quien adaptara esos gates no sabía que
   existían—. Corregidos los cuatro lugares. Lo vigilan
   `test_cada_gate_lista_en_su_encabezado_los_pasos_que_corre`, que compara el encabezado de
   cada gate contra sus propios pasos, y
   `test_los_documentos_publican_la_cantidad_real_de_pasos_del_gate`, que CUENTA los pasos y los
   compara contra cada cantidad publicada en vez de traer el número escrito: el día que el gate
   gane un paso con razón, los rojos son los documentos que no lo nombran.
7. ~~**`EMPEZAR.md:49,76` dice «cuatro líneas ADAPTAR»**~~ **✓ cerrado el 2026-11-30, y el
   ítem tenía razón por una razón distinta.** Las líneas 50-51 ya acertaban archivo por archivo
   («son TRES líneas» en gate.sh, «DOS ADAPTAR» en correr-suite.sh); el que mentía era el
   párrafo de la 78, que decía «cuatro» y atribuía las cuatro a `gate.sh` cuando dos viven en
   el otro archivo —el que adaptaba buscaba en `gate.sh` dos marcadores que no están ahí—.
   Al contar los marcadores REALES apareció el defecto de fondo: `correr-suite.sh` dice en su
   encabezado «ADAPTAR DOS funciones» y sólo `correr_suite` tenía marcador; **`fallas` no
   tenía ninguno**, y es la mitad que falla CALLADA: su patrón pide el formato de `unittest` y
   con otro corredor devuelve lista vacía con tests rojos en el disco, lo que el gate lee como
   línea base limpia y absuelve todo lo que ya estaba roto. Marcador agregado, cuenta
   corregida a cinco nombrando los dos archivos, y vigilado por
   `test_la_guia_reparte_los_ADAPTAR_en_los_archivos_donde_estan`, que cuenta sólo los
   marcadores que son INSTRUCCIÓN y no las menciones en prosa.
8. ~~**`validar-plan.py:53`**~~ **✓ cerrado el 2026-11-30, medido.** El `\S+` exigía que el
   Estado fuera un solo token y `✅ hecha` tiene un espacio adentro: en `ejemplo-pacman/PLAN.md`
   el deduplicador veía **0 de 19** filas y en `ejemplo-clasificados/PLAN.md` 21 de 39. O sea
   que `--arreglar` no podía tocar ninguna fila cerrada, que son justo las que más se duplican
   —al reabrir una tarea se agrega la fila nueva y queda la vieja—: el rojo de «filas
   repetidas» salía igual, lo que no existía era el arreglo, y el usuario leía «corré
   --arreglar» sobre algo que no cambiaba nada. Vigilado por
   `test_arreglar_quita_la_fila_duplicada_YA_CERRADA`, el hermano del test que ya existía (ese
   duplicaba una fila `pendiente`, el token único que sí se veía).
9. **`_comun.sh:2123-2127`**: la guarda `len(celdas) < 5` vive **dentro** de un
   `re.sub(count=1)`, así que devuelve la fila sin tocar y la sustitución ya se gastó. Latente
   hoy (en `ejemplo-clasificados/PLAN.md` la tabla de tareas está en `:68` y la de tests en
   `:113`); muerde el día que se inviertan. Mismo patrón en `reabrir.sh:104`.
10. **`plantillas/PLAN.md` no tiene las secciones que dos lectores exigen**:
    `planificar.sh:368` pide `'Decisiones abiertas'` y `brief_tarea.py:52` declara
    `Decisiones cerradas en G0` como invariante, emitiendo ⊘ cuando falta. Todo proyecto nacido
    de la plantilla arranca con un ⊘ que es nuestro, no del plan.
11. ~~**`LEEME.md:76`** dice «son 12 plantillas»~~ **✓ la cuenta, cerrada el 2026-11-30**: son
    **13** según `git ls-files plantillas`, y lo vigila
    `test_la_cantidad_de_plantillas_publicada_es_la_que_hay`, que cuenta con git y no con `ls`
    porque `plantillas/__pycache__` está en el disco y no es una plantilla. **⊘ queda abierto**
    lo otro que decía el ítem: que la lista no nombra `OBJETIVO.md` ni `test_reservado.py`. Eso
    es prosa que hay que escribir, no una cuenta que se verifica, y no lo cubre ningún test.
12. ~~**El censo de `AUDITORIA-20261126.md:197-199`**~~ **✓ recorrido el 2026-11-30, con su ⊘
    delimitado.** «54 abiertos» era el **TOTAL** de hallazgos con letra —10+15+10+19, contados—
    escrito en el renglón de los abiertos. De los 54, **sólo 29 tienen columna `estado`** (las
    tablas C y D; A y B no la tienen en ninguna parte del repo), y esos 29 se reparten **19
    arreglados, 9 pendientes y 1 parcial** (D17). Los **25 de A y B quedan ⊘**: su estado no es
    abierto ni cerrado, es no registrado, y decidirlo pide 25 investigaciones contra el código,
    no una lectura. Por lo mismo quedan ⊘ el «44+16 hechos» —exigiría 25 cierres que nadie
    declara— y el «19 declarados abiertos que ya están hechos», que es una afirmación sobre el
    código y no sobre el texto.
    Y apareció **por qué** sobrevivió tanto: cuatro filas no las podía contar ningún lector
    mecánico. D1 y D12 tenían tuberías sin escapar dentro de un code span, D17 le faltaba una
    celda, y el canario nuevo encontró una cuarta que este ítem no nombraba —la fila 5 de
    `AUDITORIA-20261019.md`, con `.py|.ts|.tsx|.jsx` partiendo la fila en 8 celdas—. Un censo no
    se mantiene al día por disciplina: se mantiene cuando es barato de recalcular. Las cuatro
    arregladas y vigiladas por `test_toda_fila_de_hallazgo_con_estado_se_puede_contar`, más
    `test_el_censo_publicado_no_vuelve_a_llamar_abiertos_al_total`.

---

## Lo que necesita una decisión tuya

`ESTADO.md` reserva tres decisiones para una persona y **la v1 tomaba dos sin decirlo**:

1. **Aflojar la restricción de alcance del prompt del arquitecto**, de prohibición general a
   lista explícita de lo que sí puede leer. `ESTADO.md` dice por qué no la decide el agente:
   «es un cambio de MÉTODO, y la línea con "hacerle el trabajo al planificador" es exactamente
   lo que está en juego».
2. **Los dos defectos de contrato de los enunciados**: tarea por tarea, o la plantilla. Afecta
   a las 16 pendientes y a toda tarea futura. La v1 tomaba la rama «plantilla» y encima para
   **quitar**, cuando el pendiente abierto es que los enunciados **sub-declaran** su contrato.
3. El HUECO de T16.

Y una cuarta que sale de hoy: **si este arquitecto es el instrumento equivocado.** Medido, gasta
el presupuesto entero deliberando en un pedido sin ambigüedad, y el repo ya declaró que es
perfil de modelo y no configuración. Pero la comparación de rol está declarada **indecidible**
(36,5 % de falsos positivos con modelos idénticos, `experimentos/modelos-por-papel.md:222`) y el
comparador está roto hasta M3. O sea: **no se puede contestar antes de M3**, y conviene no
fingir que se puede.

## Orden de aplicación

Cada paso es un commit propio con sus tests, y la suite completa antes de cerrar.

1. **M1** — la sonda con `stream`. El arreglo está probado y desbloquea el guardia que frena
   corridas por una causa falsa.
2. **M2-A** y **M2-B2** — los dos jueces que acusan mal. Primero porque cambian qué significan
   los ✓ de todo lo demás. **M2-B1 va con ellos pero su rojo NO se le manda al planificador**:
   es falso y lo mandaría a crear un ciclo.
3. **M3** — el comparador, con el canario que distinga los ocho usos.
4. **M4 ítem 2** — el `.index("## Tests")`, que es precondición de M5-B.
5. **M5-A** y **M5-B** — una herramienta por fase en los cinco prompts, y el delta aplicado por
   el arnés. **Sin esto no hay corrida que escriba**: 7113 contra 4600.
6. **La corrida de medición**, y recién acá. La v1 la ponía antes de M5 y estaba programada
   para fracasar por aritmética; su fracaso se habría leído como evidencia sobre el delta.
   Sigue siendo n=1 y no decide nada sola.
7. **M6** — el catálogo: P0+P1 en un solo movimiento con su commit, después P2 con los números
   de hoy, P3 y P5. Va después de la corrida porque mueve `huella_contextos` y **las filas de
   `.metricas/*.csv` anteriores dejan de ser comparables**.
8. **M7** — los canarios de los cinco pares. Sin hook de mensaje.
9. **M8** — hecho el 2026-11-30 salvo tres ítems: **9** (la guarda dentro de
   `re.sub(count=1)`, latente hasta que se inviertan las tablas), la prosa del **11** (la lista
   de plantillas no nombra `OBJETIVO.md` ni `test_reservado.py`) y el **⊘ de los 25 hallazgos
   de A y B** que el censo delimitó. Los otros nueve quedaron cerrados con su canario, y tres
   de ellos —1, 3 y parte del 7— estaban **ya arreglados en el código y vivos en esta lista**:
   una lista de pendientes sin verificar es un instrumento más que miente.

## Lo que este plan NO hace

- No borra ninguna declaración de modelo, ningún enunciado, y **ninguna sección de
  `plantillas/TAREA.md`**.
- No arregla el plan de `ejemplo-clasificados`. Sus 3 rojos de `validar-plan.py` (T04, T26, T28)
  y sus 2 de `coherencia.py` (T16, T22) los escribe el planificador.
- No pasa nada a JSON ni a YAML.
- No verifica ningún arreglo por su rastro: ni por un mensaje de commit, ni por un encabezado,
  ni por la presencia de una palabra.
- No decide qué modelo planifica mejor, y dice por qué todavía no se puede.

## Lo que queda ⊘

- El `max_model_len` real de los 21 modelos que no lo publican, 6 de ellos declarados.
- Si el 32768 de Inkling es más permanente que su 4096 de ayer. Un día no es evidencia.
- El tok/s real del arquitecto. Lo de hoy incluye el arranque en frío y mi propio tope de
  900 s: **no es una tasa de decodificación**.
- El censo de la familia «el arreglo vive en un hermano»: dominante, cantidad exacta sin medir.
- El censo de los «54 abiertos».
- Los artefactos que producen las cifras de M5 —`minim.py`, `est.py`, los cuatro `u_*.txt`—
  viven hoy sólo en el scratchpad de la sesión, que un reboot borra. **Van al repo con el commit
  de M5 o las cifras no son reauditables**, que es exactamente lo que este plan le cobra al
  hermano.
- Lo que ya **no** es ⊘: la cuenta de tokens. La API devuelve `usage.prompt_tokens` con el
  tokenizador del modelo, así que las cifras centrales están medidas y no estimadas. Lo que
  sigue sin medir así es el payload completo de 8322, que es una proyección del factor 1,17
  sobre una suma de bytes.
