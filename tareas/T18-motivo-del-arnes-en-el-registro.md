# T18 — El registro guarda el veredicto del arnés, no la línea de herramienta

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/_comun.sh`, `scripts/escribir-tests.sh`, `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

33 de los 70 fallos de `escribir-tests` quedaron registrados como
`✗ Read <ruta> failed`, una línea con la que OpenCode avisa que una herramienta
del agente falló y de la que el agente se recupera. La causa real estaba en el
transcript y en el veredicto del arnés (`experimentos/reparto-por-causa-2026-12-03.md`).

## Alcance

- `huella_de_falla` quita los colores y descarta las líneas
  `✗ <Herramienta> <ruta> failed` de OpenCode antes de buscar el primer `✗`.
- `anotar_intento` usa `MOTIVO_DEL_ARNES` cuando viene, y `escribir-tests.sh`
  le pasa el veredicto de ese intento en cada fila ROJO.
- `planificar.sh` no imprime el error de `wc` sobre `.plan.log` en la primera
  vuelta.

## Criterio de terminado

La huella de un transcript con una línea de herramienta seguida de un rojo del
gate es el rojo del gate. La fila de un rechazo de `escribir-tests` lleva el
veredicto del arnés.
