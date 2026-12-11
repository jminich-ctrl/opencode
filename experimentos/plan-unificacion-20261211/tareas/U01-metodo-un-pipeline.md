# U01 — METODO.md: un pipeline

**Estado:** pendiente
**Archivos que podés tocar:** METODO.md, HUMANO.md, README.md, LEEME.md, EMPEZAR.md, ESTADO.md

## Contrato

- [C1] §P2 y §5 describen un pipeline: el arquitecto escribe los tests de la etapa
  (`scripts/escribir-tests.sh` con `AUTOR_TESTS=arquitecto`), el ejecutor implementa en su worktree y `gate.sh` juzga,
  `integrar.sh` integra. `METODO_TESTS=autor-chico` sólo cambia quién escribe los tests.
- [C2] Ninguna sección describe en presente al autor chico como el que escribe los tests.
- [C3] El tronco rojo de tests-first: se dice una regla (línea base de fallas), no dos.
- [C4] La tabla «Qué está medido» dice que el juez del ejecutor pasó a ser `gate.sh` y que eso no
  está medido.
