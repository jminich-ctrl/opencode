# T09 — Leer completos los agentes que anuncia OpenCode

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/_comun.sh`, `scripts/escribir-tests.sh`, `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

Evitar que la sustitución de comandos de Bash haga desaparecer roles primarios de un listado largo de OpenCode.

## Alcance

- Capturar el listado bruto en un archivo temporal y extraer de ahí los nombres de los primarios.
- Usar la misma lectura en la planificación y en la escritura de tests.
- Preservar los reintentos y el rechazo de un rol realmente ausente.

## Criterio de terminado

El runner confirma el autor solicitado cuando OpenCode entrega el final del listado a un archivo, aunque ese mismo listado salga truncado por una tubería.
