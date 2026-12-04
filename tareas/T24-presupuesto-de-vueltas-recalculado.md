# T24 — El presupuesto de vueltas de G0 se recalcula después de cada vuelta

**Estado:** hecha
**Depende de:** T20
**Archivos que podés tocar:** `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

Cada vuelta de G0 le pide al arquitecto un solo arreglo. El presupuesto se ajustaba a
la cantidad de defectos una sola vez, antes del bucle, cuando el plan todavía no existe.
En el piloto 5 del 2026-12-03, Luna escribió en la vuelta 1 un plan con 3 defectos, y
G0 salió rojo en la vuelta 3 con dos defectos a los que nunca les tocó una vuelta.

## Alcance

- `presupuesto_de_vueltas vuelta actual defectos tope` devuelve
  `max(actual, min(vuelta + defectos, tope))`.
- Se llama al final de cada vuelta, después del corte por punto muerto, salvo que la
  persona haya fijado `INTENTOS=`. `TOPE_VUELTAS` vale 8 por omisión.

## Criterio de terminado

Con 3 defectos después de la vuelta 1, el presupuesto pasa de 3 a 4. Nunca baja ni pasa
del tope, y un `INTENTOS=` explícito se respeta.
