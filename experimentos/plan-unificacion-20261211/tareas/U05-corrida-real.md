# U05 — corrida real chica

**Estado:** pendiente
**Depende de:** U03
**Archivos que podés tocar:** ninguno del repo; el proyecto vive en el scratchpad. Si la corrida
encuentra un defecto del método, se arregla en una tarea nueva con su test, no acá.

## Contrato

- [C1] Un proyecto chico nuevo (≤3 tareas, Python stdlib, `scripts/correr-suite.sh` de la
  plantilla), con OBJETIVO.md con «Decisiones cerradas», PLAN.md y tareas que pasan
  `validar-plan.py`.
- [C2] `correr-todo.sh` sin variables de método: el arquitecto real escribe los tests y el
  ejecutor real implementa; el gate juzga; `integrar.sh` integra.
- [C3] Verde = todas las tareas ✅ en PLAN.md, la suite del proyecto verde en el tronco, y la
  primera línea de la corrida dice «arquitecto». Se guarda el log completo.
- [C4] Si se detiene, el motivo se clasifica (método, plataforma, modelo, plan) con evidencia
  del log; un defecto del método se arregla y se repite la corrida, una vez.
