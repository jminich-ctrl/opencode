# T01 — Entregar al agente la ruta del enunciado en el worktree

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** scripts/escribir-tests.sh, pruebas/test_metodo.py

## Objetivo

La etapa de escritura de tests entrega a OpenCode la ruta absoluta y legible
del enunciado en el worktree, también cuando la ruta contiene espacios.

## Criterios de terminado

- El argumento real de `opencode run` contiene la ruta del enunciado del
  proyecto anidado, delimitada sin añadir caracteres al nombre.
- La regresión distingue el runner anterior y pasa con la corrección.
- Se ejecuta `python3 -m pytest pruebas/test_metodo.py -q` desde la raíz.
