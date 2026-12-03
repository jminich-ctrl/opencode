# T06 — Respetar el autor de tests configurado

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** scripts/escribir-tests.sh, pruebas/test_metodo.py

## Contrato

Seleccionar el agente primario solicitado aunque `opencode agent list` emita
muchas líneas después de su nombre. Si la configuración lo declara primario
pero OpenCode no lo lista tras tres consultas, detener la etapa con el nombre
del agente. El fallback habitual sigue disponible para el rol subagente.
