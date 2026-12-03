# T08 — Validar los archivos que deja el arquitecto tras un corte

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

Evitar que G0 apruebe el borrador parcial que queda en disco tras un corte de OpenCode.

## Alcance

- Al salir del bucle por un error del agente o por una fase partida que no escribió, validar el estado actual antes de emitir el veredicto.
- Preservar los diagnósticos del corte y la política de reintentos existente.

## Criterio de terminado

Un intento que cambia la tabla del plan y se corta antes de guardar su enunciado termina con código distinto de cero y muestra el defecto del plan.
