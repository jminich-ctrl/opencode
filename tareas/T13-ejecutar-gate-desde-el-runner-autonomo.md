# T13 — Ejecutar el gate completo desde el runner autónomo

**Estado:** hecha
**Depende de:** T12
**Archivos que podés tocar:** `scripts/correr-tarea.sh`, `pruebas/test_metodo.py`

## Objetivo

Evitar que una segunda ejecución del gate dentro de OpenCode agote el tiempo de
la herramienta durante una corrida autónoma.

## Alcance

- Pedir al ejecutor autónomo que corra la suite del proyecto durante su trabajo.
- Dejar la ejecución de `bash scripts/gate.sh` al runner tras la salida del ejecutor.

## Criterio de terminado

El pedido autónomo delega el gate y el runner conserva el veredicto mecánico.
