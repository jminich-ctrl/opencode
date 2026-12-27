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

## Resultado, segunda corrida, 2026-12-26

| grupo | detecta rotas | rechaza sanas |
|---|---|---|
| **tandas 8 a 16 (decide)** | **10/13 = 77 % [50, 92]** | **1/38 = 3 % [0, 13]** |
| fase 2 (calibración) | 4/4 | 0/11 |

Sin inestables. **A favor de encenderlo por omisión, previa G2 y suite completa.** La predicción acertó.
La fase 2 ahora coincide con lo medido el 2026-12-20.

**Límites.**

- Ve un solo defecto: 14 de 14 `acceso_a_publicar`, de 11 corridas distintas (7 en las tandas que deciden). De las
  otras 3 rotas, todas T06b, no ve ninguna: ahí no hay gemelo que armar.
- Sólo se arma en T06a y en tests de Python. Donde se armó, rechaza 1 de 16 sanas; las otras 33 cuentan
  como verdes porque no hubo nada que correr.
- El único rojo falso es un test con una expresión regular mal hecha. El ejecutor no puede arreglarlo: le
  queda decirlo en el resumen (regla 16).
- La corrección del arnés fue posterior a ver resultados. Es la regla del gate y subió la detección.
- Es un solo producto. Que ayude a terminar más productos no está medido.

## G2 de Qwen (2026-12-26) y lo que cambió

- **1, el interruptor:** ya estaba en el código. `GATE_GEMELOS=0` lo apaga.
- **2, aceptado:** un test que no carga con este corredor queda «no juzgado» y no traba. Un error del
  programa sale con 4 y sigue siendo rojo. En las 66 unidades no pasó ninguno de los dos.
- **3, aceptado como lectura:** sobre las sanas donde sí se armó un gemelo es 1 de 16 (en las tandas que
  deciden, 1 de 14 = 7 %), por encima del 5 %. La tabla se fijó sobre todas las sanas, que es lo que paga
  el gate, y así se lee.
- **4, aceptado:** que no se arme fuera de T06a es observado, no garantizado. Medido después en copias de
  otros proyectos (`gemelos_otros_proyectos.py`: pacman, clasificados-v2, usuario-1 y los gastos de
  genericidad, con árboles repetidos): 39 tareas con test, ningún gemelo armado, ningún rojo. Ahí no
  molesta y **tampoco aporta**; su tasa de rojos falsos en otro producto sigue sin medirse.
- **5, rechazado:** el gate ya exige un solo enunciado por tarea.
- **6, aceptado:** cada parámetro recibe una lista que el test ya le pasa a esa función; si no hay, no se
  arma. Tercera corrida con ese cambio: los mismos números en los dos grupos.

**Decisión:** prendido por omisión, sujeto a la suite completa.
