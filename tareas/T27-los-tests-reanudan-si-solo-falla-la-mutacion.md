# T27 — Los tests también reanudan cuando el único rojo fue la mutación

**Estado:** hecha
**Depende de:** T16, T26
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `scripts/_comun.sh`, `pruebas/test_metodo.py`

## Objetivo

T16 hizo que `correr-tarea.sh` parta del código del intento anterior cuando sólo
sobrevivieron mutantes. `escribir-tests.sh` no lo hacía. En el piloto 7 del
2026-12-03, los tests de T05 bajaron de 2 mutantes vivos a 1 entre el intento 2 y el 3.
El intento 4 empezó de cero y retrocedió a un error de importación, cuando al test del
intento 3 le faltaba una sola aserción.

## Alcance

- `parche_de_tests_reanudable wt raiz rojos`: devuelve un parche si el intento tuvo un
  solo rojo, de mutantes vivos, y la `.base-ref` es el `HEAD` de hoy. `REANUDAR=0` lo
  apaga.
- Se calcula antes de borrar el worktree y se aplica después de la línea base y de la
  foto del alcance, para que el código reanudado se juzgue como del agente.
- El pedido le avisa al agente que parte de su intento anterior.

## Criterio de terminado

Con un solo rojo de mutantes y la misma base, reanuda. Con otro rojo además, con un
rojo distinto, con la base movida o con `REANUDAR=0`, arranca de cero.
