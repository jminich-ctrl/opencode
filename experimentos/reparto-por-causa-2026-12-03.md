# Reparto por causa de los 70 fallos de la fase que escribe los tests

2026-12-03. Es el pendiente §6 de `HANDOFF.md`: reprocesar el registro y los transcripts
antes de gastar un token de modelo. Se rehace con un comando, desde la raíz del repo:

```bash
python3 -I experimentos/reparto_por_causa.py
```

Lee `.metricas/intentos.csv` (gitignoreado: el número vale para la copia de esta máquina,
166 filas) y los transcripts de `~/fallidos-*/`.

## Lo que decía el registro

El motivo guardado de los 70 intentos no verdes de `escribir-tests`:

| n | motivo registrado |
|---:|---|
| 33 | `✗ Read <archivo> failed` / `✗ Edit <archivo> failed` |
| 23 | `✗ la suite está en rojo` |
| 6 | un código HTTP a secas (ambiguo) |
| 4 | del instrumento (contexto excedido, permiso del arnés) |
| 2 | de la herramienta (`Tool call not allowed`) |
| 2 | vacío |

## Qué son los 33 `Read/Edit … failed`

**No son la causa de ningún fallo.** Son líneas que OpenCode imprime cuando una
herramienta del agente falla, y el agente sigue trabajando después. Las dos formas que
aparecen en los transcripts:

```
✗ Read backend/tests/test_favorites_rutas.py failed
Error: File not found: /Users/jose/tests-T16/ejemplo-clasificados/backend/tests/test_favorites_rutas.py
Voy a revisar el archivo de test para entender qué se espera:
```

El agente intenta leer un test que todavía no existe, porque lo está por escribir él, o
un módulo que no existe (`servicios/auth.py`). La otra forma es
`Edit … failed / Error: No changes to apply: oldString and newString are identical`.

El motivo es la huella de `huella_de_falla`: el primer `✗` después de `=== gate ===`. Los
transcripts de `escribir-tests` no tienen ese marcador, así que la función recorre el log
entero y se queda con la primera línea `✗` que encuentra, que es la de OpenCode. Además,
`escribir-tests.sh` registra esa huella del transcript en lugar del veredicto que él mismo
emitió (`MOTIVO_TESTS`). Es el defecto de §2.2 del handoff otra vez, con otra forma: el
instrumento guardaba el síntoma y tiraba la causa.

## Lo que dicen los transcripts

Para cada fila se busca su transcript (el primero con timestamp entre 30 s antes y 3 h
después de la fila) y, en el último gate que corrió el agente, por qué estaba roja la
suite:

| n | causa en el transcript | de quién |
|---:|---|---|
| 17 | tests en rojo por aserción | del modelo |
| 3 | el test no colecta (import o sintaxis) | del modelo |
| 16 | `No module named 'fastapi'` / `'pymysql'` | **nuestro**: el bug de `PATH` del intérprete, arreglado el 2026-12-01 |
| 18 | gate rojo, sin detalle legible en el tramo | ⊘ |
| 1 | sin gate en el transcript | ⊘ |
| 15 | sin transcript conservado | ⊘ |

Cruce de los 33 `Read/Edit`: 9 eran el bug de `PATH`, 8 tests en rojo por aserción, 1 el
test que no colecta, 6 sin detalle legible, 9 sin transcript.

**De los 55 fallos con transcript, 16 (29 %) eran nuestros y 20 (36 %) del modelo.** El
handoff decía que `fastapi` aparece en 0 de 166 motivos y que por eso el bug de `PATH` no
era la causa dominante. Lo primero es cierto del registro y lo segundo no se sostiene: el
registro no lo veía porque guardaba la línea de herramienta. En los transcripts es la
segunda causa, casi empatada con la primera.

## ⊘ Lo que esto no mide

- El emparejamiento fila ↔ transcript es por ventana de tiempo, no por un identificador
  común: un transcript puede quedar asignado al intento vecino de la misma tarea.
- La causa sale del último gate **que corrió el agente** dentro de su sesión, no del
  veredicto del arnés, que sólo existe en la consola de esa corrida y en `veredicto-*.txt`
  desde el 2026-11-10.
- 34 de 70 quedan ⊘ (18 + 1 + 15). Con eso, «29 % nuestro» es un piso sobre lo legible, no
  una tasa del total.
- Siete instrumentos distintos (`HANDOFF.md` §2.1bis): no es una medición, es un reparto
  de lo que hay.

## Qué se arregla

T18: `escribir-tests.sh` registra su propio veredicto como motivo, y `huella_de_falla`
ignora las líneas de herramienta de OpenCode (`✗ <Herramienta> <ruta> failed`). Se hace
después del piloto autónomo, porque editar `scripts/` con una corrida en vuelo la
invalida (`instrumento_se_movio`).
