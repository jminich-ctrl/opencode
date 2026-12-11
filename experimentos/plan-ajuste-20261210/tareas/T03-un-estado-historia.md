# T03 — poda de documentos: un solo estado, lo retirado a historia/

**Estado:** pendiente
**Depende de:** T01
**Archivos que podés tocar:** ESTADO.md, historia/, pruebas/test_metodo.py (sólo rutas de los archivos movidos), HANDOFF.md, HANDOFF-CONTINUACION-2026-12-03.md, AUDITORIA-20261019.md, AUDITORIA-20261020.md, AUDITORIA-20261026.md, AUDITORIA-20261126.md, PLAN-MEJORAS.md, PLAN-CONSISTENCIA-MODELOS.md, experimentos/fase2-ta-ESTADO.md
**Prohibido tocar:** METODO.md, scripts/, pruebas/, plantillas/

## Objetivo

Un solo documento de estado al día, y lo histórico separado de lo vigente sin perder nada.

## Contrato

- [C1] `git mv` de HANDOFF*.md, AUDITORIA-*.md, PLAN-MEJORAS.md, PLAN-CONSISTENCIA-MODELOS.md a `historia/`; `historia/LEEME.md` lista cada uno con una línea de qué era y por qué se retiró.
- [C2] ESTADO.md queda fechado 2026-12-10 y absorbe experimentos/fase2-ta-ESTADO.md (que pasa a historia/): dónde está el método (TA medido; plan de ajuste en curso), los resultados de las tandas 3–6 en una tabla, y los pendientes.
- [C3] Ningún enlace roto: todo enlace Markdown del repo a un archivo movido apunta a su nueva ruta (`grep -rn` lo verifica).

## Criterio de terminado

- [ ] La raíz no tiene HANDOFF*, AUDITORIA-*, PLAN-MEJORAS ni PLAN-CONSISTENCIA; `historia/` sí.
- [ ] `grep -rnE '\]\((HANDOFF|AUDITORIA|PLAN-MEJORAS|PLAN-CONSISTENCIA)' --include=*.md .` sin resultados fuera de historia/.
- [ ] `python3 -m pytest -q pruebas/` verde (si un test lee un archivo movido, se corrige la ruta en el test y se dice).
