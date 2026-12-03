# T03 — Verificar el contexto de la configuración activa

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** colabhive/scripts/sync_limits.py, scripts/correr-todo.sh, pruebas/test_metodo.py

## Contrato

`sync_limits.py --activa` consulta sólo la primera configuración efectiva,
respetando la prioridad de `CONFIG_OC`. El preflight del runner usa esa opción.
Por omisión, la herramienta de mantenimiento conserva la sincronización de
todas las copias.
