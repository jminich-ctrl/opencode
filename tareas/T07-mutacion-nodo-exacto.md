# T07 — Mutar el nodo exacto cuando hay llamadas anidadas

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** scripts/mutar.py, pruebas/test_metodo.py

## Contrato

Después de volver a parsear el archivo, el mutador identifica el candidato
por tipo y posición completa. Una expresión con llamadas anidadas en la misma
línea se muta sin confundir los argumentos de una llamada con los de otra.
