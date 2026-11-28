# Plan: consistencia del catálogo de modelos

**Fecha:** 2026-11-28 · **Estado:** propuesto, sin aplicar · **Revisión:** pendiente

Tres investigaciones en paralelo produjeron la evidencia. Todo lo de acá tiene su fuente. Lo
que no se pudo determinar está dicho como tal y no se actúa sobre eso.

## La restricción que gobierna todo el plan

**No se borra ninguna declaración de modelo.** Todas se corrieron alguna vez y son registro
de lo que se probó. Esa es la razón, y es suficiente.

**Corrijo el mecanismo con el que la primera versión de este plan la justificaba**, porque la
revisión mostró que estaba mal citado y, en el caso que usaba de ejemplo, invertido:

- `scripts/_comun.sh:549-572` es `modelo_declarado`, y sólo contesta «¿este id está en
  `provider.*.models`?». **No menciona `/v1/models` ni «desalojado».** Su ⊘ significa «no pude
  leer la config», no «el modelo no está servido».
- En el vocabulario del repo, **«desalojado» es evictado de VRAM** —tarda ~253 s en levantar—
  no «ausente del catálogo». GLM-4.7-Flash no está desalojado: no está en el catálogo. Son dos
  cosas distintas que se arreglan distinto.
- Y el signo estaba al revés: para un modelo **con papel** ausente de `/v1/models`, **la
  declaración es lo que silencia el guardia**. Sin declarar, el método imprime «es un defecto
  de configuración, no del modelo». Para el caso del ejemplo, borrar daría *mejor*
  diagnóstico.

La conclusión no cambia —no se borra nada— pero se sostiene en que es registro, no en un
mecanismo de ejecución que no dice lo que yo decía.

### Y declarar un modelo NO es gratis

La primera versión afirmaba que «la heterogeneidad del catálogo es gratis». **Es falso**, y lo
verifiqué: `huella_contextos` (`scripts/_comun.sh:1571-1573`) itera **`provider.*.models`**,
no `agent.*`. Declarar un modelo con `limit.context` **mueve la huella del instrumento** aunque
ningún agente lo toque, y las filas de `.metricas/*.csv` anteriores dejan de ser comparables.

Y el bucle de `colabhive/scripts/sync_limits.py:81` itera lo mismo, así que **cada modelo
declarado y `resident` es una superficie de aborto duro** de `correr-todo.sh:72-79`: si su
réplica rota, aparece una línea `→` y ninguna tanda arranca. Hoy hay 4 así; este plan las
lleva a 7, una de ellas de 262144 tokens, y el repo ya midió que esta familia rota (176128 →
35221 en horas, `experimentos/plan-robustez.md:384-386`).

Lo que **sí** es cierto, verificado leyendo los cuatro: un modelo sin agente **no entra al
preflight, no se calienta y no se ancla** — `warm.sh`, `anclar.sh`, `modelos_de_la_corrida` y
`plataforma_responde_la_corrida` construyen su lista desde `cfg["agent"]` y usan
`provider.*.models` sólo para resolver el nombre que imprimen.

**Consecuencia para el orden:** todas las declaraciones van en UN movimiento, para que la
huella se mueva una sola vez.

## Estado medido

| | |
|---|---|
Las dos copias de `opencode.json` | **byte-idénticas** (`diff -q` sin salida) |
Modelos servidos por ColabHive | **70** · 49 publican `max_model_len`, **8** de ellos `resident` (41 `configured`) |
Modelos declarados | **11** · 10 servidos hoy, 1 **ausente del catálogo** (GLM-4.7-Flash) |
Agentes | **15**, corriendo sobre **3** de los 11 modelos |
`huella_contextos` | `0af98a4` |
Modelos `resident` **sin** declarar | **4**: los dos `R6 ·`, el A3B de 35B y Inkling 2 Mini |

**Y el runner está bloqueado hoy.** `correr-todo.sh:71-79` grepea `^  →` sobre el dry-run de
`sync_limits.py`; la línea de Devstral matchea y hace `exit 1`. **Ninguna tanda arranca.**

---

## P0 — Desbloquear el runner: Devstral 4000 → 90000

Declara `context: 4000` contra **98816** servidos: **24,7× menos**. Es el único cambio que
`sync_limits.py --write` haría hoy, en las dos copias, verificado con un dry-run real.

La aritmética es del script y no mía: `int(98816 × 0,92) // 1000 × 1000 = 90000`;
`salida = min(2048, max(11250, 2048)) = 2048`; `90000 + 2048 = 92048 ≤ 98816` ✓.

**El output NO se toca.** Subirlo exige medir `tok_s` primero: el `output: 4600` del 27B no se
eligió, se derivó del reloj con `tok_s_min 4.1` (ver su `nota_tope` en la config).

**Costo declarado:** mueve `huella_contextos`. Sólo P0 daría `d59a3f1`; **P0 y P1 juntos, que
es lo que este plan propone, dan `0b4705d`** — la primera versión declaró el hash del
movimiento equivocado. Las filas de
`.metricas/*.csv` anteriores dejan de ser comparables con las posteriores. Eso **es correcto y
deseado**: el contexto declarado es parte del instrumento, y esa columna existe justamente
para decirlo (`scripts/_comun.sh:1549-1562`).

**Y P0 no desbloquea el runner por sí solo.** `colabhive/config/opencode.json` está
versionado, así que después del `--write` el tronco queda sucio y `correr-todo.sh:87-96`
aborta con «✗ El tronco tiene cambios sin commitear». **El commit es parte de P0**, no un paso
posterior. Verificado: después del write quedan **0** líneas `→`, así que el guardia de deriva
sí se apaga.

---

## P1 — Declarar los **cuatro** `resident` que faltan

Corrijo el conteo: la primera versión decía «los únicos tres» y hay **cuatro**. De los 49 que
publican `max_model_len`, **8 son `resident`**; 4 ya están declarados y 4 no — los tres de
abajo más Inkling 2 Mini, que la primera versión discutía dos secciones más adelante como si
fuera otra categoría. El reparto 6+43 de la primera versión era un error de suma.

| id | modelo | ctx | out | de dónde sale el número |
|---|---|---|---|---|
| `92c80a55…` | R6 · gpt-oss-20b | 116000 | 8625 | **identidad, no analogía**: mismo `model_config_id e08ea079…` y mismo `max_model_len` 126357 que `5d21e32a`, ya declarado |
| `f76be157…` | R6 · Qwen3 Coder 30B-A3B | 31000 | 4000 | idem: `da003b52…` y 35221, como `f5d76140` |
| `23528908…` | Qwen3.6-35B-A3B-NVFP4 | 241000 | 4000 | ctx por la regla; out del **único otro A3B** del archivo |
| `6b2d9e40…` | Inkling 2 Mini | **3000** | **1024** | ver P2: es la única combinación legal para un techo de 4096 |

**Se escriben a mano, no con `sync_limits.py --write`.** El script sólo sincroniza modelos ya
declarados, nunca agrega; y si se agregaran sin `limit`, su valor por omisión de 8192
(`sync_limits.py:91`) le daría a `92c80a55` y a `23528908` un tope que el guardia del reloj
rechaza: 8192 / 6,1 tok/s = 1343 s > los 1200 s del gateway. Verificado: los cuatro pares de
la tabla son **puntos fijos** de la regla, así que el script los marca `=` y no los toca.

**Lo que esto compra y lo que cuesta, sin adornos.** Compra registro y consistencia: el
catálogo declarado deja de estar incompleto respecto de lo que la plataforma sirve. Cuesta un
movimiento de huella —compartido, porque van todos juntos— y tres superficies nuevas de aborto
del runner si sus réplicas rotan.

**Y ninguno recibe papel.** Declarar un modelo es una cosa; darle un papel es otra, y ésa sí
bloquea todas las corridas si el modelo no responde. En particular:

- `23528908` **no es un candidato hoy**: el repo ya lo midió cuatro veces sin que transmitiera
  un solo trozo (3×240 s + 1×600 s, `colabhive/modelos-nuevos-feedback.md:135`). La revisión
  marcó con razón que declararlo tiene **costo > 0 y beneficio 0** —`medir-tps.py` no puede
  derivar tok/s de un stream que no gotea— así que entra como registro y nada más.
- Y su 241000 sale de **una** lectura, lo que roza la regla que este mismo plan cita para
  excluir a los `configured` («una lectura no es un estado»). Se vuelve a leer el endpoint
  antes de escribirlo.

## P2 — Inkling 2 Mini: **se declara, pero no puede jugar ningún papel con herramientas**

Servido desde hoy (`created 2026-11-28T10:48Z`), `max_model_len = 4096`, `source: resident`.

**Me corrijo: sí hay una declaración legal.** La primera versión afirmaba que «ningún modelo
de 4096 puede declararse legalmente» y que declararlo pone la suite en rojo. **Es falso**, y lo
verifiqué ejecutando la regla con el `output` como variable:

| `output` declarado | ctx que da la regla | ¿legal? |
|---|---|---|
| 512 · 1024 · 1096 | **3000** | **sí** |
| 1097 – 2047 | 2000 | sí |
| 2048 y más | 2000 | **no** (`out ≥ ctx`) |

Con `output: 1024` queda **ctx 3000 / out 1024**: pasa el test de
`pruebas/test_metodo.py:3258` y es punto fijo de la regla, así que no genera deriva. Mi error
fue probar sólo el `output` por omisión (8192) y concluir del único caso que miré — el mismo
defecto que el método persigue.

**Lo que sigue en pie es que no alcanza para ningún papel que llame herramientas**, y acá
también corrijo la magnitud. La primera versión dijo «9379 tokens, 2,3× el techo» y presentó
eso como «medido con el tokenizador real». La revisión mostró que el término más grande —5536
por los dos `AGENTS.md`— es **el tamaño de los archivos en disco**, no lo que el proxy del repo
vio: `OPENCODE.md:382-383` les atribuye 1250 + 1745 **caracteres** dentro de un system prompt
de 4613.

Con la medición en vivo que el repo ya tiene (`OPENCODE.md:363-372`), el cuerpo del request
del ejecutor son **17.424 caracteres ≈ 4750 tokens: 1,16× el techo de 4096.** La conclusión no
cambia —no entra, con el pedido vacío y sin abrir un archivo— pero el número honesto es 1,16×
y no 2,3×, y mis cifras no son reauditables porque no quedaron en ningún artefacto.

**Qué hacer:** declararlo como registro con ctx 3000 / out 1024, sin papel. El 4096 es de
**esta réplica** —el model card dice 1M— y las réplicas rotan; se vuelve a leer el endpoint más
adelante. Lo que no se puede es declarar 1M porque el fabricante lo diga.

## P3 — `dos_fases` falta en el camino que corre cuando una tarea falla

Verificado:

```
planificar.sh            dos_fases:4   hablo_sin_escribir:5
replanificar.sh          dos_fases:0   hablo_sin_escribir:0
replanificar-relevo.sh   dos_fases:0   hablo_sin_escribir:0
```

El partido decidir/escribir es **el único arreglo que el repo midió como efectivo** contra
«delibera y no escribe» (`METODO.md:748-784`), y no está en `replanificar.sh`. Es «el arreglo
vive en un hermano», y van nueve.

Importa más que cualquier cambio de modelo: el repo **refutó dos veces** que el problema del
arquitecto esté en lo que recibe, y concluyó que «es un perfil de modelo, no una
configuración» (`experimentos/plan-robustez.md:255-256`).

---

## P4 — `comparar-modelos.sh` le da 0 archivos al brazo que ganó

Verificado: `cerrar_con_gate` commitea cuando el gate da 0 (`scripts/_comun.sh:144-149`) y
`ARCHIVOS` se mide con `git diff --name-only HEAD` (`scripts/comparar-modelos.sh:144-146`).
El brazo que cerró verde queda con el diff vacío.

**Invierte el signo de la métrica que más importa** («¿escribió archivos?»). Es el ítem 28 de
`AUDITORIA-20261126.md:229-234` y sigue abierto. **Hay que arreglarlo antes de cualquier
comparación de modelos**, o la tabla se lee al revés.

El arreglo hermano ya existe —diff contra `.base-ref` en lugar de HEAD,
`scripts/_comun.sh:884-903`, «octava vez que el arreglo vivía en el hermano»— y no llegó acá.

---

## P5 — Dos defectos de la regla de `sync_limits.py` (eran tres; uno era mío)

| | qué pasa |
|---|---|
**A** | el camino corregido da **contexto 0** con `real` entre 2048 y 3047, y **negativo** con `real ≤ 2047` (Cohort Memory Tiny GPT-2, real 128 → **−2000**). Falta un piso en la línea 112. **Corrijo el umbral**: la primera versión dijo «negativo con real ≤ ~2900», y a 2900 da **0**, no negativo. Y el **0 es el peor caso**, porque el test de `pruebas/test_metodo.py:3256-3257` hace `if not ctx: continue` y **no lo ve**: un `ctx: 0` entra a la config sin que nada chille |
**C** | el `output` es un **trinquete de una sola dirección**: el `min` de la línea 91 lo baja y nunca lo sube. Devstral queda en 2048 cuando `ctx/8` serían 11250, y arreglar su contexto no le devuelve salida |

**El defecto B que la primera versión declaraba —«ningún modelo de 4096 puede declararse
legalmente»— era falso y queda retirado.** Ver P2: con `output ≤ 1096` la regla da una
declaración legal y estable. No fue un defecto de la regla sino mío, por concluir del único
caso que probé.

## Lo que este plan NO hace, y por qué

| | |
|---|---|
**No borra el GLM-4.7-Flash** ni ninguna otra declaración | ⊘ ≠ «no», y el código documenta lo que cuesta confundirlos |
**No declara los 43 `configured`** | «configured» no es «la réplica que corre», y una lectura no es un estado |
**No declara los 26 de la familia `277e8aa9…`** | son fine-tunes de otro proyecto, sin precedente de clase |
**No declara los 4 sin `tool_calling`** | no pueden ser el modelo de un papel (`OPENCODE.md:398`) |
**No mide «qué modelo planifica mejor»** | el repo lo declara indecidible: 36,5% de falso positivo con modelos idénticos (`experimentos/modelos-por-papel.md:222`) |
**No crea agentes nuevos** | su modelo entra al preflight de todas las corridas y bloquea todo si no responde |

---

## Orden de aplicación

Corregido respecto de la primera versión: **P4 va antes que P1**. El plan mismo declara que
`comparar-modelos.sh` es prerrequisito de cualquier comparación de modelos, y la primera
versión lo mandaba al final, después de la sección cuya única utilidad es habilitar
mediciones. Era una dependencia invertida.

1. **Nada con una corrida de agente activa.** OpenCode lee la config al arrancar cada
   `opencode run`; cambiarla a mitad de tanda hace que dos intentos de la misma etapa corran
   con configs distintas, y **`instrumento_se_movio` no lo ve** porque la config vive afuera
   del repo.
2. **P4 y P5-A** primero: son del método, van con sus tests y su commit. Sin P4, cualquier
   comparación posterior lee invertida la métrica «¿escribió archivos?».
3. **P0 + P1 en un solo movimiento**, a las dos copias, **y con su commit adentro**: la config
   del repo está versionada y sin commitear el runner sigue abortando. Un solo movimiento para
   que `huella_contextos` se mueva una sola vez (a `0b4705d`).
4. Chequeo rápido: `pytest -k "TestElCalentadorSigueALaConfig or TestLaConfigVersionadaDiceLaVerdad or la_config_declarada_entra_en_el_techo"`. **Son 4 tests en 0,19 s** — la primera
   versión decía 6 en 0,35 s.
5. Suite completa antes de integrar.
6. **P3** con sus tests, aparte.

### Dos invariantes de la suite, no uno

La primera versión decía que el test de las dos copias iguales era «el único invariante que la
suite protege acá». Son **dos**: ése (`pruebas/test_metodo.py:2777-2804`) y el de
`output < context` (el método está en **3244-3260**, la prohibición en la **3258** — la
primera versión citó el rango corrido en los dos extremos).

## Lo que quedó sin determinar

- El `max_model_len` real de **21 modelos** que no lo publican, entre ellos **6** declarados
  (`Qwen3-8B`, `gpt-oss-120b`, los tres CodeScout, `openhands-lm-32b`). Haría falta una sonda
  de contexto contra `/chat/completions`.
- Si `title` y `summary` entran en 4096: nadie midió el cuerpo de un request de esos papeles.
- ~~Qué significa el prefijo «R6 ·»~~ — **resuelto, y mi «no aparece en ningún archivo del
  repo» era falso**: está en `colabhive/scripts/_status.py:77`, y la docstring de `puente()`
  explica que «un modelo del catálogo puede tener varios despliegues… todos los despliegues de
  un mismo modelo comparten estado». Era exactamente la inferencia que declaré sin fuente, ya
  escrita y ya medida contra la API. Además `created` de los dos es 2026-09-11: no son nuevos.
- El `tok_s` de `23528908` y de Devstral.
- Si el 4096 de Inkling 2 Mini es permanente.
