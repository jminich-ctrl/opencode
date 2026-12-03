# T11 — Conservar el proveedor de cada modelo en la sonda

**Estado:** hecha
**Depende de:** T10
**Archivos que podés tocar:** `scripts/_comun.sh`, `scripts/planificar.sh`, `scripts/replanificar.sh`, `pruebas/test_metodo.py`

## Objetivo

Identificar a los modelos de los agentes por proveedor al decidir qué sonda se
puede ejecutar.

## Alcance

- Sondear los modelos de ColabHive con el ID que recibe su API.
- Informar explícitamente cuando la sonda de ColabHive no puede medir un
  proveedor externo. La ejecución de OpenCode comprueba esa conexión.
- Mantener separados los agentes con modelos de igual ID en distintos proveedores.
- Conservar el formato de ID que se usa para las métricas.

## Criterio de terminado

La sonda admite un plan con modelos de otro proveedor sin adjudicarles errores
de ColabHive y sigue deteniendo un plan si falla su modelo de ColabHive.
