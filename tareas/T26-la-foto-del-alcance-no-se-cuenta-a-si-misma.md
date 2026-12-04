# T26 — La foto del alcance no se cuenta a sí misma

**Estado:** hecha
**Depende de:** T16
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `scripts/_comun.sh`, `pruebas/test_metodo.py`

## Objetivo

`escribir-tests.sh` crea `.sucio-antes` con una redirección antes de que corra
`git ls-files --others`, así que la foto se lista a sí misma. En el piloto 7 del
2026-12-03 pasaron dos cosas:

- con el worktree limpio, el log decía «el worktree ya traía 1 archivo(s) cambiado(s)»;
- cada `parche-*.diff` conservado traía `.sucio-antes` como si lo hubiera escrito el
  agente.

## Alcance

- El aviso de archivos heredados no cuenta la propia foto.
- `archivos_del_agente` la trata como archivo del arnés, igual que `.pedido.txt`.
- La foto sigue incluyéndose a sí misma, para que el chequeo de alcance la reste.

## Criterio de terminado

Una foto que sólo se lista a sí misma no produce aviso, y `.sucio-antes` no aparece en
`archivos_del_agente`.
