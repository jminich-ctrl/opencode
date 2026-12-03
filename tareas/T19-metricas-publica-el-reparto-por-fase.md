# T19 — `metricas.sh` publica de quién son los fallos de cada fase

**Estado:** hecha
**Depende de:** T18
**Archivos que podés tocar:** `scripts/metricas.sh`, `scripts/_atribucion.py`, `pruebas/test_metodo.py`

## Objetivo

`HANDOFF.md` §2.1: el informe publicaba la cuenta de la fase de tests —«75
intentos: 5 VERDE, 58 ROJO, 12 ERROR»— y nunca su reparto por causa.

## Alcance

- Debajo de la cuenta de cada fase, el reparto de sus no verdes por la categoría
  de `_atribucion.py`, con las mismas etiquetas que el bloque de cortes.
- `_atribucion.py` nombra `linea_de_herramienta` para los motivos viejos
  `✗ Read <ruta> failed`: no es del modelo ni nuestro, es un motivo sin causa.

## Criterio de terminado

Sobre un registro con fallos de `escribir-tests`, el informe dice cuántos son de
cada categoría.
