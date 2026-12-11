# T08 — gate-unico: un test cruza las copias de gate.sh contra la plantilla

**Estado:** pendiente
**Depende de:** T04
**Archivos que podés tocar:** ejemplo-clasificados/scripts/gate.sh, ejemplo-pacman/scripts/gate.sh
**Prohibido tocar:** plantillas/gate.sh, scripts/

## Objetivo

Que una copia del gate no pueda divergir de la plantilla en silencio.

## Contrato

- [C1] Cada copia declara al principio sus diferencias permitidas, una por línea: `# DIFERENCIA: <motivo>` seguida del bloque que difiere entre `# DIFERENCIA-INICIO` y `# DIFERENCIA-FIN`.
- [C2] Fuera de esos bloques, las líneas de lógica (sin comentarios ni blancos) de la copia son iguales a las de `plantillas/gate.sh`.
- [C3] Las copias se ponen al día con la plantilla (incluido T04) salvo sus diferencias declaradas.

## Tests

Archivo: `pruebas/test_copias_del_gate.py`, clase `TestCopiasDelGate`: compara cada copia contra la plantilla según [C2]; y un caso sembrado (una línea de lógica cambiada fuera de bloque) da rojo nombrando la línea.

## Criterio de terminado

- [ ] Verde con las copias reales; rojo con la siembra; `python3 -m pytest -q pruebas/` verde.
