# T28 — El autor de tests se puede medir con otro modelo

**Estado:** hecha
**Depende de:** T21
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `pruebas/test_metodo.py`

## Objetivo

El equipo de modelos se eligió por costumbre. `experimentos/modelos-por-papel.md` diseñó
cómo elegirlo y nunca corrió. Los pilotos 7 y 8 muestran que el cuello es el autor de
tests: en el piloto 8, Qwen3-Coder escribió para T05 tests que no prueban la migración
que el enunciado exige, y el defecto llegó hasta la integración.

Para comparar candidatos a ese papel hacía falta editar la config global de OpenCode.
`MODELO=` ya lo resolvía para el arquitecto (T21); el autor de tests no tenía nada
equivalente.

## Alcance

- `MODELO_TESTS=<modelo>` suma `--model` al agente del papel y no lo reemplaza. Sin
  proveedor, el modelo es de ColabHive (`modelo_con_proveedor`).
- El registro (`veredictos.jsonl` e `intentos.csv`) nombra al modelo que corrió, no al
  de la config.
- La llamada al agente lee `< /dev/null`: sin TTY, `opencode run` espera la entrada
  estándar y termina con 0 bytes, como pasó en los pilotos 2 y 3.

## Criterio de terminado

`TestElAutorDeTestsPuedeSerOtroModelo` en verde, y la suite completa también.
