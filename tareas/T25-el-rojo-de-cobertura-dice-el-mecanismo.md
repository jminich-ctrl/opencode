# T25 — El rojo de cobertura dice cuál es el mecanismo

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/cobertura.py`, `pruebas/test_metodo.py`

## Objetivo

`cobertura.py` da un requisito por cubierto sólo si su clave aparece en una fila de la
tabla de tareas. El rojo, sin embargo, decía «sin ninguna tarea que los cubra». En el
piloto 6 del 2026-12-03, `buscar` estaba cubierto por T08–T10, que hablaban de
«búsqueda» y «filtros». Luna tuvo una vuelta dedicada a ese rojo, vio que las tareas
existían, no cambió nada, y G0 terminó en punto muerto.

## Alcance

- La línea del ✗ —lo único que `planificar.sh` le pasa al arquitecto— dice que la clave
  tiene que aparecer tal cual en una fila de la tabla de tareas y qué hacer si una tarea
  ya lo cubre.
- No cambia el juicio, sólo su texto.

## Criterio de terminado

El ✗ habla de la fila y del título, y no afirma que ninguna tarea cubre el requisito.
