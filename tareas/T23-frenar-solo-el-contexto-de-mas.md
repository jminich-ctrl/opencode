# T23 — El preflight frena sólo el contexto declarado de más

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/_comun.sh`, `scripts/correr-todo.sh`, `pruebas/test_metodo.py`

## Objetivo

El chequeo de `correr-todo.sh` dice que su peligro es declarar un `limit.context` mayor
que el `max_model_len` servido, porque cada tarea moriría con un 400. Sin embargo
frenaba ante cualquier diferencia que marcara `sync_limits.py`. En el piloto 4 del
2026-12-03, Qwen estaba declarado con 31000 y servido con 134016, y la ejecución se cortó
antes de la primera tarea, después de un G0 verde.

## Alcance

- `contexto_de_mas` en `_comun.sh`: de las líneas `viejo → nuevo`, deja pasar sólo las
  que tienen `viejo > nuevo`.
- `correr-todo.sh` frena sólo con ésas. La diferencia hacia abajo se informa como aviso.

## Criterio de terminado

31000 declarado contra 134016 real no frena. 128000 declarado contra 5312 real sigue
frenando, aunque la etiqueta de la línea tenga una flecha.
