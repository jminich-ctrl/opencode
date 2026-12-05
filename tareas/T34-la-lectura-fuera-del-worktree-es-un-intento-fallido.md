# T34 — La lectura fuera del worktree es un intento fallido

**Estado:** hecha
**Depende de:** T33
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `pruebas/test_metodo.py`

## Objetivo

En la tanda 5 del banco del autor de tests (T04, 2026-12-05, modelos de NVIDIA) 6 de 9
corridas de tres modelos terminaron porque el agente quiso leer fuera de su worktree:
- uno listó la variable `AGENTES` y pidió el método que lo juzga;
- otro pidió la carpeta de arriba de su worktree;
- otro pidió `fallidos-T04/`.

El sandbox negó bien, pero el método trataba toda negación como «reintentar vuelve a pedir lo
mismo» y cortaba la tarea sin gastar los otros intentos. Dos corridas murieron en el primer
intento. Una lectura curiosa decidía el resultado.

Este cambio se hizo después de congelar el método en `82b8893`, y el congelamiento lo levantó el
usuario el 2026-12-05 («arreglá todo»).

## Alcance

- Si la ruta negada está fuera del worktree, el intento cuenta como fallido, con el motivo
  «leyó fuera de su worktree: <ruta>». El detalle le dice que no vuelva a abrirla y que todo
  lo que necesita está adentro. Si la vuelve a pedir, el punto muerto la corta, como a
  cualquier rojo repetido.
- Si OpenCode no dice qué ruta pidió, o la ruta está dentro del worktree, se sigue cortando:
  ahí puede faltar un permiso de verdad.
- No cuenta como corte de plataforma.

Queda fuera: sacarle `AGENTES` al agente. El `gate.sh` del proyecto la usa para encontrar el
método.

## Criterio de terminado

`TestLaLecturaFueraDelWorktreeEsUnIntentoFallido` en verde (3 tests). Contra el código
anterior falla el que exige el reintento. Los otros dos son guardas.
