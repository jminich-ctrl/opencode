# Encargo — unificar el método y que funcione de punta a punta

**Pedido (Jose, 2026-12-11):** «no dejes abiertos, unificá el método y hacé que funcione».

## Qué hay hoy (relevado el 2026-12-11 sobre `main` be449b2)

Dos caminos con dos jueces. El por omisión (`ta-tarea.sh` + `_ta_implementar.sh`) tiene clavado
`python3 -m unittest discover -s tests` y su propio veredicto (hash del test, suite, alcance): no
usa `scripts/correr-suite.sh` del proyecto —así que en un proyecto pytest como clasificados no
corre— ni `gate.sh` —así que no ve higiene, TODO, generados, señales suprimidas, mocks ni
mutación—. El otro (`METODO_TESTS=autor-chico`) usa worktree + gate + `integrar.sh`, con
reintentos, reanudación e IMPOSIBLE, pero hace escribir los tests al modelo chico, que es lo
que la medición retiró.

## Requisitos

- R1. Un solo pipeline: etapa por etapa, (1) el arquitecto escribe los tests y una máquina valida
  el oráculo, (2) el ejecutor implementa en su worktree y `gate.sh` juzga, (3) `integrar.sh`.
  Lo único que cambia con `METODO_TESTS=autor-chico` es quién escribe los tests en (1).
- R2. La validación del oráculo corre dentro de `escribir-tests.sh` (que ya arma worktree, venv y base propios), y corre la suite con `scripts/correr-suite.sh` del proyecto (su
  contrato de códigos 0/1/2/3 y `--fallas`), así que anda con cualquier corredor.
- R3. `METODO.md` describe ese pipeline y nada más en presente; lo retirado, en pasado o en
  `historia/`. Dice qué pasa con el tronco rojo de tests-first (línea base, no «tronco verde»).
- R4. Lo que el reporte del 2026-12-11 dejó abierto queda cerrado o con un test que lo fija:
  granularidad de `con_limite`, coherencia que cuenta un solo rojo, suite reservada con 0 tests,
  falso rojo de `validar-plan.py`, `ejemplo-pacman/OBJETIVO.md` sin decisiones cerradas.
- R5. Funciona: el ensayo determinista (`ensayo.sh`) cierra todas las tareas por el pipeline
  unificado con agentes falsos, y una corrida real chica (arquitecto real + ejecutor real)
  cierra un plan de punta a punta.
- R6. Los expertos pre-registrados (E1–E5) se validan con su protocolo o se declaran no adoptados.

## Decisiones cerradas

- El juez del ejecutor es `gate.sh`, también bajo los tests del arquitecto: un juez, no dos.
  Lo medido (tandas 3–5) usó otro veredicto; el cambio se nombra como no medido en METODO.md.
- El arquitecto entra como AUTOR de `escribir-tests.sh` (no un script aparte). `ta-tarea.sh` y `_ta_implementar.sh` salen de `scripts/`: su ejecutor lo reemplaza
  `correr-tarea.sh`; el brazo experimental sigue en `experimentos/` para reproducir tandas.
- El oráculo se valida contra la línea base: con la referencia no aparecen fallas nuevas en la
  suite (las de tests hermanos de la etapa ya están), y el test de la tarea pasa con la
  referencia y falla sin ella.
- El arquitecto por omisión es `claude -p` (Opus); `ARQ_MOTOR=opencode` lo cambia (el ensayo lo
  usa con su agente falso).
- La corrida real es chica (≤3 tareas) y se hace una vez: es la prueba de que funciona, no una
  medición comparativa.
