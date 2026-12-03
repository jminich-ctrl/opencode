# T02 — Veredicto autónomo del encargo local

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** scripts/correr-todo.sh, scripts/verificar-encargo.py, pruebas/test_metodo.py

## Objetivo

Permitir que `AUTONOMO_LOCAL=1` ejecute un plan local sin firma manual y
devuelva el veredicto estricto de sus pruebas de uso, incluso al retomar
un plan cuyas tareas ya están cerradas.

## Criterios

- La estructura del plan, la coherencia y la cobertura se siguen verificando.
- La falta de una prueba de uso se detecta antes de llamar a modelos.
- Cada prueba de uso se ejecuta al final y un fallo produce salida no cero.
- El modo de simulación no ejecuta pruebas de uso ni llama a los modelos.
- El comando por omisión conserva el flujo con revisión humana.
