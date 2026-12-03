# T22 — El enunciado padre de una tarea partida no es un rojo

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/validar-plan.py`, `pruebas/test_metodo.py`

## Objetivo

`FORMA.md` regla 15 le dice al arquitecto que el enunciado de una tarea no se borra,
porque no tiene herramienta para borrar, y que «dejarlo no bloquea nada».
`validar-plan.py` lo daba igual como error («archivos en tareas/ que la tabla no
menciona»). En el piloto 2 del 2026-12-03, tres de cuatro arquitectos partieron una
tarea en `a`/`b` y el padre quedó en disco. Big-pickle terminó en punto muerto con ese
como único rojo: ninguna acción permitida ponía G0 en verde.

## Alcance

- Un enunciado sin fila cuyas partes (`<id>a`, `<id>b`, …) sí están en la tabla es un
  aviso, no un error.
- Un enunciado sin fila y sin partes en la tabla sigue siendo error.

## Criterio de terminado

El plan real de big-pickle del piloto 2 pasa la validación de forma. El test
`test_archivo_de_tarea_huerfano_da_rojo` sigue en rojo, porque es el brazo nulo.
