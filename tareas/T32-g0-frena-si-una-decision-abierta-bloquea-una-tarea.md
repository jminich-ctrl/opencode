# T32 — G0 frena si una decisión abierta bloquea una tarea

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/correr-todo.sh`, `scripts/decisiones_abiertas.py`, `pruebas/test_metodo.py`

## Objetivo

En modo autónomo nadie firma G0, así que nadie cierra las decisiones abiertas del plan. En
el piloto 8, el G0 automático (`5908e27`) commiteó un `PLAN.md` con esta decisión abierta:

> ¿Las filas SQLite existentes reciben la categoría `otros` durante la migración (sí/no)? Si
> no, indicar el slug de categoría por defecto antes de lanzar T05.

El plan mismo dice que T05 no se lanza sin la respuesta, y el método lo lanzó. En la criba
del autor de tests del 2026-12-04, gpt-6-luna contestó `IMPOSIBLE` por eso; los otros
modelos asumieron `otros` sin decirlo. Un modelo chico frente a una decisión abierta elige
una y sigue (`plantillas/OBJETIVO.md`): es lo que el método existe para evitar.

## Alcance

- En modo autónomo (`AUTONOMO_LOCAL=1`, con o sin `SOLO_VER`), `correr-todo.sh` lee la sección
  «Decisiones abiertas» de `PLAN.md`. Si un ítem nombra una tarea que **no** está hecha en la
  tabla de tareas, frena con rojo antes de lanzar ninguna etapa y antes del commit del G0
  automático, y nombra la decisión y la tarea.
- Una decisión abierta que no nombra ninguna tarea pendiente no frena: se lista, porque
  sigue abierta.
- Sin modo autónomo no cambia nada: ahí G0 lo firma una persona.

## Criterio de terminado

`TestG0FrenaSiUnaDecisionAbiertaBloqueaUnaTarea` en verde, y en rojo contra el
`correr-todo.sh` anterior.
