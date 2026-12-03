# T16 — Reanudar el reintento cuando el único rojo fue la mutación

**Estado:** hecha
**Depende de:** T12, T13
**Archivos que podés tocar:** `scripts/correr-tarea.sh`, `scripts/_comun.sh`, `pruebas/test_metodo.py`

## Objetivo

En T07 del piloto de catálogo, cuatro reintentos abrieron un worktree nuevo
desde la base y tiraron un código que ya pasaba la suite y el alcance: sólo
sobrevivía un mutante. El cierre necesitó que una persona le pasara a mano el
diff del intento anterior al siguiente. El runner tiene que hacerlo solo, y
sólo cuando se trata del mismo problema.

## Alcance

- En un reintento (`MOTIVO` presente), reaplicar el parche del intento anterior
  en el worktree nuevo si la base fijada del intento es el `HEAD` de hoy y el
  gate de ese intento dio rojo sólo en el paso 4b, con tantos ✗ como fallos.
- El parche es el mismo que guarda `conservar_intento`, de una sola función.
- La línea base de tests se toma antes de aplicar el parche.
- El pedido le dice al agente que parte de su código anterior.
- `REANUDAR=0` lo apaga.

## Criterio de terminado

Con la misma base y sólo la mutación en rojo, el segundo intento arranca con el
código del primero. Con la base movida, con otro rojo además de la mutación o
sin `MOTIVO`, arranca de cero.
