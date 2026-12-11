# Plan — ajuste del método según la investigación del 2026-12-10

**Estado del gate G0:** borrador (decisiones cerradas por Claude haciendo de Jose; falta que Jose lo lea)

## Objetivo

Que `METODO.md` y el camino por omisión de `scripts/` sean el método medido (el arquitecto escribe
los tests, se valida el oráculo, un ejecutor chico implementa), que lo que no tiene medición a favor
salga de ese camino sin borrarse, que el gate cumpla su propia regla sobre ⊘, y que G0 no deje pasar
un encargo con decisiones sin cerrar. **No es parte:** chequeos nuevos, el juez reservado, tandas
nuevas, cambiar modelos.

## Decisiones tomadas

- El gate de este plan es la suite del método (`python3 -m pytest -q pruebas/`) verde después de
  cada tarea — es lo único que ya existe y cubre `scripts/` (≈1.500 tests).
- Las tareas de documentos van antes que las de código: el código se alinea a una regla escrita,
  no al revés (así se evitó que «⊘ es rojo» quedara afirmado en un lado y negado en el otro).
- Portar es copiar y adaptar el brazo TA, no reescribirlo: es lo medido. Lo que cambia al portarlo
  (rutas, `IMPOSIBLE`) se nombra en el diff.
- Una tarea = un diff que se lee en 10 minutos. Si no, se corta.

## Decisiones abiertas

Ninguna. Las ocho del encargo están cerradas en `OBJETIVO.md` (por Claude haciendo de Jose).

## Decisiones cerradas en G0

Las de `OBJETIVO.md`, «Decisiones cerradas», sin cambios: ⊘ es rojo salvo lista explícita; el autor
de tests chico se desenchufa; sin mutación en el camino TA; Ultra + Lightning por configuración;
`METODO.md` y `ESTADO.md` únicos, el resto a `historia/`; un test cruza las copias del gate; las
mediciones son spikes fuera del plan; H1 espera al brazo de techo.

## Arquitectura

```
documentos:  METODO.md ──► HUMANO.md, PIPELINE.md, AGENTS.md, plantillas/AGENTS.md, README/LEEME/EMPEZAR
             ESTADO.md (absorbe fase2-ta-ESTADO.md) ; historia/ (lo retirado)
código:      correr-todo.sh ──► correr-plan.sh ──► [hoy] escribir-tests.sh + correr-tarea.sh + gate.sh
                                               └─► [después] scripts/ta-tarea.sh (portado de experimentos/ta_*)
             validar-plan.py / decisiones_abiertas.py  (G0)
             plantillas/gate.sh ──► copias en ejemplo-clasificados/, ejemplo-pacman/
```

## Tareas

| # | Tarea | Depende de | Archivos | Estado |
|---|---|---|---|---|
| T01 | una-verdad: METODO.md cuenta el método medido | — | METODO.md | pendiente |
| T02 | una-verdad: los demás documentos dicen lo mismo que METODO.md | T01 | HUMANO.md, PIPELINE.md, AGENTS.md, plantillas/AGENTS.md, EMPEZAR.md, LEEME.md, README.md, experimentos/README.md | pendiente |
| T03 | poda de documentos: un solo estado, lo retirado a historia/ | T01 | ESTADO.md, historia/, pruebas/test_metodo.py, HANDOFF.md, HANDOFF-CONTINUACION-2026-12-03.md, AUDITORIA-*.md, PLAN-MEJORAS.md, PLAN-CONSISTENCIA-MODELOS.md, experimentos/fase2-ta-ESTADO.md | pendiente |
| T04 | vacio-rojo: ⊘ es rojo salvo la lista de vacíos legítimos | T01 | plantillas/gate.sh | pendiente |
| T05 | encargo-cerrado: G0 rechaza un OBJETIVO con decisiones sin cerrar | T01 | scripts/decisiones_abiertas.py | pendiente |
| T06 | camino-ta e imposible: portar el brazo TA a scripts/ con detección de IMPOSIBLE | T01 | scripts/ta-tarea.sh, scripts/_ta_implementar.sh, scripts/_plataforma.sh | pendiente |
| T07 | ta-en-scripts y poda: el camino por omisión usa ta-tarea.sh; escribir-tests.sh desenchufado | T06 | scripts/correr-plan.sh, scripts/correr-todo.sh, scripts/_comun.sh | pendiente |
| T08 | gate-unico: un test cruza las copias de gate.sh contra la plantilla | T04 | ejemplo-clasificados/scripts/gate.sh, ejemplo-pacman/scripts/gate.sh | pendiente |

**ETAPA 1:** T01
**ETAPA 2:** T02 T03 T05 T06
**ETAPA 3:** T04 T07
**ETAPA 4:** T08

**Choques de archivo:** ninguno dentro de una etapa. Cada tarea de código trae su propio archivo
de test en `pruebas/` (G0 marcó que cinco tareas declarando `pruebas/test_metodo.py` se pisaban).
T04 y T08 tocan las dos `gate.sh` en serie (etapas 3 y 4). T02 y T03 no comparten archivos.

## Tests que tenemos que escribir

Las tareas de código agregan su clase a la suite del método; las de documentos (T01–T03) se
verifican con su criterio de terminado y con la suite entera, que ya lee varios documentos.

| Tarea | Archivo de test | Clase |
|---|---|---|
| T04 | pruebas/test_vacio_rojo.py | TestVacioEsRojo |
| T05 | pruebas/test_encargo_cerrado.py | TestEncargoCerrado |
| T06 | pruebas/test_ta_tarea.py | TestTaTarea |
| T07 | pruebas/test_camino_por_omision.py | TestCaminoPorOmision |
| T08 | pruebas/test_copias_del_gate.py | TestCopiasDelGate |

## Spikes (no son tareas: información, no código)

- **S1 — ¿quién más usa lo que T07 desenchufa?** Hecho el 2026-12-10: `escribir-tests.sh` lo nombran
  21 archivos; `_mocks`, `_imports`, `_contrato`, `_suprimidas` los usan también el gate y
  `coherencia.py`. Por eso T07 desenchufa y no mueve.
- **S2 — ¿qué chequea hoy G0 sobre el encargo?** Hecho: `decisiones_abiertas.py` sólo mira «Decisiones
  abiertas» de PLAN.md cuando nombran una tarea; el OBJETIVO de la fase 2 pasó G0 con «Decisiones
  cerradas: Pendientes de la revisión de G0». Por eso T05.
- **S3 — mediciones** (cuando Jose lo pida, después de T07): terminar la tanda 6 con `ta-tarea.sh`
  (tiene que reproducir lo del brazo experimental: es la prueba de que el porte no cambió nada) y el
  brazo de techo L (`preregistro-tanda7-L.md`).

## Gates

- G0. Jose lee este plan y el encargo; puede vetar cualquier decisión cerrada.
- G1. Por tarea: `python3 -m pytest -q pruebas/` verde, y el diff sólo toca los
  archivos de la tarea.
- G2. El diff se lee entero antes de commitear (una tarea = un commit).
- G3. Prueba de uso, abajo.

### G3 — prueba de uso (responsable: Claude haciendo de Jose, con un agente explorador sin contexto, 15 min)

El explorador lee sólo `METODO.md` y contesta; Claude cruza cada respuesta contra el código.

- [ ] ¿Quién escribe los tests de aceptación de una tarea, y coincide con lo que corre `correr-todo.sh` (sí/no)?
- [ ] ¿Qué pasa con un chequeo que no pudo correr, y el gate hace eso (sí/no)?
- [ ] ¿G0 deja pasar un OBJETIVO con «Decisiones cerradas: pendientes» (sí/no)?
- [ ] ¿Cada pieza del camino por omisión dice si está medida y dónde (sí/no)?

## Hallazgos de G0 sobre este mismo plan

- `validar-plan.py` acusa a T01 de «pedir escribir» `escribir-tests.sh`, `experimentos/ta_brazo.sh` y
  dos pre-registros: T01 los **nombra para citarlos**, no para escribirlos. Es un rojo falso del
  validador (una regla más ancha que el defecto); no se reescribe T01 para esquivarlo. Candidato a
  arreglo cuando se toque `validar-plan.py`.
- Avisa que T02 y T03 «no las usa nadie»: son documentos que lee una persona o un agente, no algo
  que otra tarea monte. Aviso correcto para código, irrelevante acá.
- Cinco tareas declaraban el mismo archivo de test (`pruebas/test_metodo.py`): hallazgo correcto,
  corregido con un archivo por tarea.
- T01–T03 no declaran test: son documentos; su criterio es un `grep` y la suite entera. Excepción
  consciente.
- T02–T08 no tienen archivo todavía: la receta (DESCOMPOSICION.md §10, paso 7) escribe entera la
  primera y ajusta el formato con lo que salga antes de escribir las demás.
