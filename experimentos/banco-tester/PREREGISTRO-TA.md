# Pre-registro — fase 1 del plan «tests del arquitecto»: calidad del oráculo

Escrito el 2026-12-05, **antes** de pedir ningún test. Plan: `experimentos/plan-tests-del-arquitecto.md`.
El resultado va abajo, en un commit posterior.

## Pregunta

¿Un modelo de la clase del arquitecto (Opus 5.5), escribiendo desde el enunciado y **sin ver
ninguna implementación**, produce tests de T04 y T05 que `juzgar.py` mida como válidos y que
atrapen los defectos del banco?

## Cómo

- Un subagente nuevo por ítem, sin el contexto de esta conversación. Lo escribe un agente nuevo
  y no yo porque yo ya vi partes de la referencia y tests de otros brazos: mi test estaría
  contaminado.
- Recibe un checkout del catálogo en el commit del ítem (T04: `487bda2`, enunciado v2; T05:
  `5908e27`) y la orden de no leer nada fuera de ese checkout, en particular
  `experimentos/banco-tester/` y `criba-tester-20261204/`. El checkout trae el `src/` previo
  a la tarea, como lo ve cualquier autor de tests.
- Un solo intento por ítem, sin reintentos ni feedback del banco. Puede correr sus tests
  contra el código previo del checkout (deben fallar: no hay implementación).
- Se juzga con `python3 -I juzgar.py <checkout> <test> --item T0x --json`.

## Criterio, fijado ahora

- **T04:** válido y ≥ 11/13 capturas. Referencia: el mejor test medido hasta hoy atrapa 12/13
  (mini en la tanda 6; Luna-k3 en la tanda 4, rechazado por el gate).
- **T05:** válido y capturas ≥ las del mejor test de mini en la criba de T05.
- Si falla cualquiera de los dos, el plan se revisa antes de la fase 2.

## Predicción

T04 válido con ≥ 11/13: 60 %. T05 cumple: 70 %. El riesgo que espero es especificar de más
(un valor o formato que el enunciado no fija) y quedar inválido.

## Desvío anotado al escribirlo

El diagnóstico informado al usuario el 2026-12-05 decía que los mutantes sobre
`ruta_bd = "avisos.sqlite3"` y la línea de la CLI eran «cosas que el contrato no pide». Es
falso: el contrato de T04 pide ese valor por defecto y `--base`. La auditoría de los rechazos
(tests válidos tirados por el gate) no depende de eso y sigue en pie.
