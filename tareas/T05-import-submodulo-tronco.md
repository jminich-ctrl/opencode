# T05 — Reconocer los submódulos que ya están en el tronco

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** scripts/coherencia.py, pruebas/test_metodo.py

## Contrato

El orden de un plan que amplía un proyecto reconoce `from paquete import modulo`
cuando `paquete/modulo.py` ya existe. Si el submódulo todavía falta, se conserva
el chequeo de dependencia entre la tarea que lo entrega y la que lo consume.
