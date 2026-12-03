# T14 — Corregir el supuesto de tres pruebas sin perder su cobertura

**Estado:** hecha
**Depende de:** T09
**Archivos que podés tocar:** `pruebas/test_metodo.py`

## Objetivo

Tres pruebas del método quedaron rojas con el código correcto: lo que estaba mal
era su supuesto, no el comportamiento. Corregirlas sin bajar lo que verifican.
Autorizado por el dueño del repo el 2026-12-03 (regla 3 de `AGENTS.md`).

## Alcance

- `test_la_lista_de_agentes_se_lee_una_vez_por_intento` contaba el texto
  `$(opencode agent list` en `planificar.sh`; desde T09 la lectura pasa por
  `primarios_opencode`. Contar las lecturas por cualquiera de los dos caminos y
  verificar que `primarios_opencode` invoca al comando una sola vez. El test de
  los mensajes tiene que rechazar también una relectura por la función.
- `test_la_extraccion_lee_el_log_real_de_T04` dependía de un log fuera del repo
  que ya no trae el evento. Ejercitar el extractor real de `escribir-tests.sh`
  sobre una muestra con el formato capturado, con ruta inexistente y existente.
- `test_el_test_correcto_no_queda_acusado` esperaba `rc=2`; el mutador ya no
  propone cadenas, y en esa línea cambia la constante `1` → `2`, una mutación
  efectiva que el test mata. Un control para ese caso (`rc=0`, sin acusar);
  otro con la línea sin mutante con efecto (`rc=2`, sin acusar); y la guarda de
  `main` contra el mutante que no cambia nada (`rc=2`, «no cambiaban nada»),
  ejercitada entregándole el candidato del hallazgo, porque `candidatos` ya no
  lo propone.

## Criterio de terminado

Las tres pruebas pasan, cada reemplazo falla contra una variante rota del
sujeto que verifica, y la suite completa no tiene fallos nuevos.
