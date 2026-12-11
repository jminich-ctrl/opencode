# Plan — unificar el método (2026-12-11)

**Estado del gate G0:** cerrado por Claude haciendo de Jose (encargo: `OBJETIVO.md`).

## Objetivo

Un pipeline: arquitecto escribe tests → oráculo validado con el corredor del proyecto → ejecutor en
worktree → `gate.sh` → `integrar.sh`. Lo abierto del 2026-12-11, cerrado. Y que corra.

## Decisiones tomadas

- El gate de este plan es la suite del método (`pruebas/`), comparada contra la línea base de
  `main` (`scratchpad/base/fallas-base.txt`: 3 fallas conocidas).
- Documento primero (U01): el código se alinea a la regla escrita.
- Cada tarea nueva trae su test que falla contra el código anterior (brazo nulo).

**Sobre G0:** `validar-plan.py` lee ids `TNN` y este plan usa `UNN` para no confundirse con las
tareas de los proyectos; el validador no lo cubre (revisión G0 de Codex). La factibilidad la
auditó Codex; sus correcciones están en U02 ([C4]g, [C4bis]), U03 y U05.

## Arquitectura

```
correr-todo.sh ─ etapa n ─► (1) escribir-tests.sh, autor = arquitecto  [METODO_TESTS=autor-chico: autor chico]
                           (2) correr-plan.sh ─► correr-tarea.sh ─► gate.sh
                           (3) integrar.sh
```

## Tareas

| # | Tarea | Depende de | Archivos | Estado |
|---|---|---|---|---|
| U01 | METODO.md: un pipeline | — | METODO.md, HUMANO.md, README.md, LEEME.md, EMPEZAR.md | pendiente |
| U02 | escribir-tests.sh con el arquitecto como autor | U01 | scripts/escribir-tests.sh, scripts/_comun.sh, pruebas/test_autor_arquitecto.py, pruebas/test_metodo.py | pendiente |
| U03 | correr-todo.sh: un pipeline; fuera ta-tarea.sh | U02 | scripts/correr-todo.sh, scripts/ensayo.sh, scripts/_ensayo_agente.sh, scripts/ta-tarea.sh, scripts/_ta_implementar.sh, pruebas/test_camino_por_omision.py, pruebas/test_ta_tarea.py | pendiente |
| U04 | lo abierto del 2026-12-11 | — | scripts/_comun.sh, scripts/coherencia.py, scripts/validar-plan.py, plantillas/gate.sh, ejemplo-pacman/OBJETIVO.md, pruebas/test_abiertos_20261211.py | pendiente |
| U05 | corrida real chica | U03 | (ninguno del repo: un proyecto en el scratchpad) | pendiente |
| U06 | validar los expertos E1–E5 | — | experimentos/preregistro-expertos-20261211.md, experimentos/validacion-expertos-20261211.md | pendiente |

**ETAPA 1:** U01 U04 U06
**ETAPA 2:** U02
**ETAPA 3:** U03
**ETAPA 4:** U05
