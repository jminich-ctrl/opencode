# T35 — Cada ítem del contrato tiene un test

**Estado:** hecha
**Depende de:** T33
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `scripts/_trazabilidad.py`, `pruebas/test_metodo.py`

## Objetivo

En la tanda 5 del banco, el primer test de T04 aceptado y válido atrapaba 5 de 13 defectos.
No verificaba el reinicio, aunque el contrato lo pide y la persistencia es uno de los tres
requisitos del encargo.

El gate lo aceptó porque la mutación mide si el test nota cambios en la implementación que
escribió el mismo agente. Un requisito que esa implementación no tiene no deja mutantes, así
que su ausencia es invisible.

Levantamiento del congelamiento: igual que T34.

## Alcance

- `scripts/_trazabilidad.py` numera los ítems del contrato. Los ítems son las viñetas de
  primer nivel y los párrafos de prosa fuera de bloques de código. Solo aplica si la sección
  tiene dos viñetas o más: un contrato que es una firma ya lo cubren los chequeos de claves e
  imports.
- El pedido del autor de tests lleva los ítems numerados. Le pide un test por ítem, que cada
  test cite en su docstring el ítem que verifica, y que no escriba tests de algo que el
  contrato no pide.
- Un paso nuevo, `trazabilidad`, va después del cruce de contrato y antes de la mutación.
  Rechaza el test si un ítem no está citado o si se cita uno que no existe. El motivo nombra
  los ítems que faltan, para que el detector de punto muerto distinga el progreso.

Queda fuera: verificar que el test haga lo que dice su cita. Eso siguen cubriéndolo la
mutación y el cruce de contrato. Un test que inventa un requisito, como «campo extra → 400»,
no se detecta acá: el banco lo resolvió aclarando el enunciado (T04 v2).

## Criterio de terminado

`TestCadaItemDelContratoTieneUnTest` en verde (6 tests). Contra el código anterior fallan los
5 que exigen el comportamiento nuevo. El que acepta un test completo es guarda.
