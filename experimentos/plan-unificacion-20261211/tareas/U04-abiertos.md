# U04 — lo abierto del 2026-12-11

**Estado:** pendiente
**Depende de:** —
**Archivos que podés tocar:** scripts/_comun.sh, scripts/coherencia.py, scripts/validar-plan.py, plantillas/gate.sh, ejemplo-clasificados/scripts/gate.sh, ejemplo-pacman/scripts/gate.sh, ejemplo-pacman/OBJETIVO.md, pruebas/test_abiertos_20261211.py, pruebas/test_metodo.py (sólo si un test viejo fija la conducta que este contrato cambia: se dice cuál y por qué)

## Contrato

- [C1] `con_limite N` corta a los N segundos (±2 s), no redondeado a tramos de 15 s.
- [C2] Cuando el paso de coherencia del gate imprime k violaciones (k ✗), el contador de fallos
  del gate sube k, no 1; el veredicto final nombra la cuenta real.
- [C3] Una suite reservada que existe y corre 0 tests da rojo con su motivo (hoy es la regla,
  pero ningún test la fija).
- [C4] `validar-plan.py` no acusa a una tarea de «pedir escribir» un archivo que el enunciado
  sólo nombra para citarlo (leerlo, importarlo, mencionarlo como existente). Reproducí el rojo
  falso primero con un plan mínimo; si no se reproduce, decilo y fijá con un test la conducta.
- [C5] `ejemplo-pacman/OBJETIVO.md` tiene `## Decisiones cerradas` con decisiones que el plan de
  pacman ya tomó (sacadas de su PLAN.md, citando de dónde), y `decisiones_abiertas.py` lo acepta.
- [C6] Las copias de gate.sh siguen idénticas a la plantilla fuera de sus bloques
  (`pruebas/test_copias_del_gate.py` verde): un cambio en la plantilla se trae a las copias.

## Tests

`pruebas/test_abiertos_20261211.py`, una clase por ítem. Cada test falla contra `main` (brazo nulo:
mostralo).
