# T30 — La etapa de tests escucha un IMPOSIBLE

**Estado:** hecha
**Depende de:** T28, T29
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `pruebas/test_metodo.py`, `pruebas/registros/luna-imposible-en-tests.txt`

## Objetivo

En la tanda 2 de la criba del autor de tests (2026-12-04), Luna contestó:

> IMPOSIBLE: `PLAN.md` deja sin resolver la categoría para filas existentes y el alcance
> prohíbe tocar `tests/`, aunque el pedido exige crear ahí los tests.

Las dos cosas son ciertas. `AGENTS.md` (regla 7) le ofrece esa salida al agente y
`correr-tarea.sh` la trata como veredicto. `escribir-tests.sh` no la leía: informó «no
escribió el test», reintentó con ese motivo y cerró en punto muerto.

## Alcance

- Si el agente no escribió el test y declaró `IMPOSIBLE:`, el rojo nombra su motivo, no se
  reintenta y el registro lo anota como `IMPOSIBLE`, no como `ROJO`.
- El pedido aclara que «Prohibido tocar: tests/» es la regla de quien implementa: en esta
  etapa el archivo de test es del agente.
- Queda fuera de esta tarea: que G0 apruebe un plan con una decisión abierta que bloquea
  una tarea. Ver `experimentos/banco-tester/PREREGISTRO.md`.

## Criterio de terminado

`TestLaEtapaDeTestsEscuchaUnImposible` en verde, con el transcript real como fixture, y la
suite completa también.
