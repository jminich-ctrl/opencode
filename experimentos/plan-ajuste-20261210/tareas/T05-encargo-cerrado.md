# T05 — encargo-cerrado: G0 rechaza un OBJETIVO con decisiones sin cerrar

**Estado:** pendiente
**Depende de:** T01
**Archivos que podés tocar:** scripts/decisiones_abiertas.py
**Prohibido tocar:** plantillas/, METODO.md

## Objetivo

Que G0 no deje pasar el caso de la fase 2: un OBJETIVO.md con «Decisiones cerradas: Pendientes de la revisión de G0».

## Contrato

- [C1] `python3 scripts/decisiones_abiertas.py PLAN.md [OBJETIVO.md]`: el segundo argumento es opcional; sin él, busca `OBJETIVO.md` junto al plan y, si no existe, se comporta como hoy.
- [C2] Si la sección «## Decisiones cerradas» del OBJETIVO está vacía, o su texto sin viñetas contiene «pendiente» (sin distinguir mayúsculas ni acentos), sale 1 con «✗ el encargo tiene decisiones sin cerrar: <texto>».
- [C3] Si la sección no existe, sale 1 con «✗ el encargo no tiene «## Decisiones cerradas»» — la plantilla la trae y un encargo sin ella es un encargo sin cerrar.
- [C4] Lo que hoy hace con «Decisiones abiertas» de PLAN.md no cambia.

## Tests

Archivo: `pruebas/test_encargo_cerrado.py`, clase `TestEncargoCerrado`: el OBJETIVO real de la fase 2 (texto copiado en el test) da 1; el de la fase 3 da 0; sin sección da 1; sin OBJETIVO.md se comporta como hoy.

## Criterio de terminado

- [ ] Los cuatro casos verdes; `python3 -m pytest -q pruebas/` verde.
