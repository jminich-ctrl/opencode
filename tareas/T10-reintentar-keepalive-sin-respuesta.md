# T10 — Reintentar una sonda que recibe sólo keep-alive

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/_comun.sh`, `pruebas/test_metodo.py`

## Objetivo

Usar el presupuesto de reintentos cuando el gateway abre el stream de la
sonda pero sólo entrega mensajes de conexión activa.

## Alcance

- Reintentar ante HTTP 200 con sólo comentarios SSE `keep-alive`, en la
  sonda chica y en la de tamaño real.
- Mantener el presupuesto de tres intentos y el rechazo de errores explícitos.
- Exigir una respuesta del modelo para habilitar la corrida.

## Criterio de terminado

La sonda se recupera si el siguiente intento trae una respuesta válida, y
termina en rojo tras tres intentos si persiste el `keep-alive`.
