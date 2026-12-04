# T29 — El agente recibe rutas sin `..` ni `.`

**Estado:** hecha
**Depende de:** T28
**Archivos que podés tocar:** `scripts/_comun.sh`, `scripts/escribir-tests.sh`, `scripts/correr-tarea.sh`, `scripts/comparar-modelos.sh`, `pruebas/test_metodo.py`

## Objetivo

En la criba del autor de tests del 2026-12-04, el pedido nombraba el enunciado como
`…/catalogo/../tests-T05/./tareas/T05-catalogo-datos.md`. Luna y gpt-oss-120b resolvieron
esa ruta a mano y les salió mal: uno pidió `…/catalogo/PLAN.md` y el otro `…/<brazo>/src/`.
El arnés les negó el permiso por estar fuera del worktree y la sesión terminó en 17 segundos.
Dos brazos de diez quedaron juzgados por cómo normalizan una ruta, no por cómo escriben tests.

## Alcance

- `ruta_limpia` en `_comun.sh`: la ruta sin `..` ni `.`, de forma léxica.
- Los worktrees de `escribir-tests.sh`, `correr-tarea.sh` y `comparar-modelos.sh` se arman
  con ella, y el pedido de los tests nombra el enunciado con ella.

## Criterio de terminado

`TestElAgenteRecibeRutasSinPuntos` en verde, y la suite completa también.
