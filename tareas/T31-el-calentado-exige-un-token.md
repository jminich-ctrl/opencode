# T31 — El calentado exige un token

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `colabhive/scripts/warm.sh`, `pruebas/test_metodo.py`

## Objetivo

`warm.sh` decía «listo» si el pedido con streaming devolvía HTTP 200. Con streaming, el 200
llega con los encabezados, antes de cualquier token. En la criba del autor de tests del
2026-12-04, Qwen4-35B y Devstral-Small-2 dieron 200 y el stream se cerró a los ~1200 s sin un
solo dato. `warm.sh` imprimió «listo (arrancó en frío, 1205s)», y ninguno de los dos contestó
después un «hola» directo en 300 s.

## Alcance

- Un 200 cuyo cuerpo no trae ningún fragmento con `"choices"` es «FALLÓ (HTTP 200 sin ningún
  token)».
- Si algún modelo falló, `warm.sh` sale con 1. Antes salía con 0 siempre.

## Criterio de terminado

`TestElCalentadoExigeUnToken` en verde, y en rojo contra el `warm.sh` anterior.
