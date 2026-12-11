# T06 — camino-ta e imposible: portar el brazo TA a scripts/ con detección de IMPOSIBLE

**Estado:** pendiente
**Depende de:** T01
**Archivos que podés tocar:** scripts/ta-tarea.sh, scripts/_ta_implementar.sh, scripts/_plataforma.sh, scripts/_ta_extraer_fallas.py
**Prohibido tocar:** experimentos/, plantillas/, METODO.md

## Objetivo

Que el brazo TA medido viva en `scripts/` con la misma conducta, más una: `IMPOSIBLE` del ejecutor para la tarea.

## Contrato

- [C1] `scripts/ta-tarea.sh <proyecto>` es `experimentos/ta_brazo.sh` (v6, ea8f5f3) con las rutas a `scripts/`: misma validación del oráculo, mismos reintentos, mismos ⊘ de plataforma, misma salida («✓ … integrada», «brazo TA: N integrada(s)…»).
- [C2] `scripts/_ta_implementar.sh` es `experimentos/ta_implementar.sh` con un cambio: si la salida del ejecutor tiene una línea que empieza con `IMPOSIBLE:`, escribe `imposible: <motivo>` en `veredicto.txt` y no reintenta; `ta-tarea.sh` lo informa como «⚑ <id>: el ejecutor dice IMPOSIBLE: <motivo>» y lo cuenta aparte de las fallidas.
- [C3] `_plataforma.sh` y `_ta_extraer_fallas.py` copiados sin cambios de conducta.
- [C4] `experimentos/` no se toca: el brazo experimental queda como estaba para poder reproducir las tandas.

## Tests

Archivo: `pruebas/test_ta_tarea.py`, clase `TestTaTarea`: el escenario de juguete con `claude` y `opencode` falsos en PATH (como en `scratchpad/prueba-ta6`): oráculo ok → integrada; test que calla una cláusula → «tu test no se hace cargo de todo el contrato»; ejecutor que imprime `IMPOSIBLE: x` → «⚑» y un solo intento.

## Criterio de terminado

- [ ] Los tres casos verdes; `diff <(sed 's#experimentos#scripts#' experimentos/ta_brazo.sh) scripts/ta-tarea.sh` sólo muestra las rutas y el conteo de ⚑.
- [ ] `python3 -m pytest -q pruebas/` verde.
