# T12 — Restaurar el código al interrumpir el mutador

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/mutar.py`, `pruebas/test_metodo.py`

## Objetivo

Conservar el código del ejecutor cuando se cancela el gate durante la mutación.

## Alcance

- Restaurar el archivo original si el mutador recibe SIGTERM o SIGINT mientras
  está aplicado un mutante o un centinela.
- Terminar la suite hija y devolver el código de la interrupción.
- Conservar los operadores y veredictos de una corrida que llega a término.

## Criterio de terminado

Una prueba de proceso interrumpe ambas pasadas y verifica la restauración
exacta del archivo, el cierre de la suite hija y el veredicto de la interrupción.
