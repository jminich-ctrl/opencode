# U03 — correr-todo.sh: un pipeline

**Estado:** hecha (C5 y las correcciones de la revisión G2 de Codex, hechas por el arquitecto)
**Depende de:** U02
**Archivos que podés tocar:** scripts/correr-todo.sh, scripts/escribir-tests.sh (C5: la vuelta), scripts/_comun.sh (C5: `solo_mutantes_vivos`; la sonda apagable), pruebas/test_autor_arquitecto.py (C5), scripts/ensayo.sh, scripts/_ensayo_agente.sh, scripts/ta-tarea.sh, scripts/_ta_implementar.sh, scripts/_ta_extraer_fallas.py, scripts/_plataforma.sh, pruebas/test_camino_por_omision.py, pruebas/test_ta_tarea.py, pruebas/test_metodo.py (tests que nombran ta-tarea.sh o el bloque TA, y los del ensayo que piden rechazo por mutación del oráculo —`tests_flojo`—, que tienen que pedir `METODO_TESTS=autor-chico` explícito: se dice cuáles)

## Contrato

- [C1] `correr-todo.sh` corre UN pipeline por etapas: (1) `escribir-tests.sh` (2) `correr-plan.sh`
  (3) `integrar.sh`. `METODO_TESTS` se traduce a `AUTOR_TESTS` (ta→arquitecto,
  autor-chico→chico) y no cambia nada más. Su primera línea dice el autor.
- [C2] El bloque TA de `correr-todo.sh` y `scripts/ta-tarea.sh`, `scripts/_ta_implementar.sh`
  salen. `_ta_extraer_fallas.py` y `_plataforma.sh` salen si nada más los usa (grep). El brazo
  experimental sigue en `experimentos/` sin tocar.
- [C3] `ensayo.sh` corre por omisión el pipeline unificado: el agente falso
  (`_ensayo_agente.sh`) contesta también el pedido del arquitecto (`ARQ_MOTOR=opencode`): escribe
  el test con las claves del ensayo, una referencia, y no agrega decisiones.
  `GRUPOS=1` cumple → cierra las 3; `COMPORTAMIENTO=miente` → se detiene sin cerrar, y lo
  detiene un juez (el gate o la validación del oráculo): si el pipeline para antes —la plataforma
  caída—, el ensayo da rojo, no ✓. El ensayo apaga la sonda de plataforma (`SONDA_PLATAFORMA=0`) y
  pone dobles de `claude` y `oc` primeros en el PATH, verificados.
- [C5] Con autor arquitecto, una tarea que queda roja en la etapa SÓLO por mutantes vivos del paso
  4b (huella repetida, punto muerto) vuelve UNA vez al arquitecto: `escribir-tests.sh` se relanza
  para esa tarea con el motivo (los mutantes vivos, del log del gate) y la consigna «si el contrato
  pide esa conducta, agregá la aserción; si no, decilo en tus decisiones», y después el ejecutor
  otra vez. Si vuelve a quedar roja, la etapa para con ese diagnóstico. (METODO.md §G1, «El paso 4
  es grueso; mutar es fino».)
- [C4] `pruebas/test_ta_tarea.py` sale o se reescribe para el pipeline; `test_camino_por_omision.py`
  verifica que por omisión `escribir-tests.sh` recibe `AUTOR_TESTS=arquitecto` y con
  `METODO_TESTS=autor-chico`, `chico`.
