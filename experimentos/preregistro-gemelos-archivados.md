# Pre-registro — los gemelos de estado sobre los parches archivados

Escrito el 2026-12-26, antes de correrlos sobre estas unidades. Sin modelos.

El paso 4c del gate (`scripts/_gemelos.py`, `GATE_GEMELOS=1`) repite con elementos lo que el test del
arquitecto pide con la lista vacía. Está apagado: en su tanda (2026-12-21) el defecto no apareció y no
se pudo decidir. Acá hay 14 productos con ese defecto. No es un chequeo nuevo.

**Unidades y verdad:** las 66 de `preregistro-uso-contra-mutacion.md`, sin tocar. Se corre `_gemelos.py
--correr` con la tarea y el test del arquitecto que están en el commit base de cada una, una vez por
unidad y otra para repetir.

**Decide sin la fase 2,** porque el mecanismo se diseñó y calibró con ella. Se informa aparte.

| condición, en tandas 8 a 16 | lectura |
|---|---|
| menos de 8 rotas o menos de 8 sanas | inconcluso |
| rojo en ≥ 50 % de las rotas y en ≤ 5 % de las sanas | a favor de encenderlo por omisión, previa G2 y suite completa |
| otra cosa | sigue apagado |

El 50 % es menor que en los estudios anteriores porque el gemelo no reemplaza a nadie: se suma, y su
costo son los rojos falsos. Donde no hay gemelo que armar cuenta como verde y se informa cuántas veces.

**Predicción:** a favor, con entre 50 y 80 % de las rotas y 0 o 1 sana en rojo.

## Primera corrida, 2026-12-26: no vale, y el arnés tenía un defecto

Dio 8/13 rotas y 1/38 sanas en las tandas 8 a 16, que por la tabla era «a favor», y 0/4 en la fase 2.
Ese 0 contradecía lo medido el 2026-12-20 y por eso lo revisé: el arnés tomaba el primer `tests/…` que nombra
la tarea y no el declarado en `Archivo:`. En 20 de 66 unidades (6 rotas, 14 sanas, todas T06a) corrió
`tests/test_vistas.py`. Se corrige para que use el declarado, como el gate, y se corre todo de nuevo.
**La corrección es posterior a haber visto resultados;** la tabla y las unidades no cambian.

La sana rechazada (tanda 13, ola 3, U2) es un rojo falso del test: su expresión regular ve «anidado»
cualquier página con dos enlaces seguidos.
