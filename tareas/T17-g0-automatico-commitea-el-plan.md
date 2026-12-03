# T17 — El modo autónomo commitea el plan validado

**Estado:** hecha
**Depende de:** T02
**Archivos que podés tocar:** `scripts/correr-todo.sh`, `pruebas/test_metodo.py`

## Objetivo

`planificar.sh` deja el plan escrito y sin commitear, y `correr-todo.sh` rechaza
un tronco sucio. En `AUTONOMO_LOCAL=1` eso exigía una persona para el commit
entre G0 y G1, y el piloto «sin intervención» no podía correr de punta a punta.

## Alcance

- Con `AUTONOMO_LOCAL=1`, si los únicos archivos rastreados cambiados son
  `PLAN.md` y `tareas/*.md` del proyecto, no frenar por tronco sucio.
- Commitear el plan y los enunciados nuevos después de que forma, coherencia y
  cobertura validen, con un mensaje que diga «G0 automático».
- Cualquier otro archivo cambiado sigue frenando. Sin la variable no cambia nada.

## Criterio de terminado

Con sólo el plan cambiado, la corrida autónoma lo commitea y sigue. Con código
cambiado junto al plan, o sin modo autónomo, frena como antes.
