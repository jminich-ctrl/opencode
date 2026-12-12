# Pre-registro de la tanda 7: el brazo de techo (L)

Escrito el 2026-12-10, antes de lanzar y antes de conocer los resultados de la tanda 6. Sale de
`investigacion-por-que-cuesta-2026-12-10.md`: el brazo L estaba pre-registrado desde el 3 de
diciembre y nunca se corrió, y cuatro de cinco modelos del enjambre lo piden primero.

## Diseño

- `experimentos/arnes_minimo.sh` (95 líneas: suite verde, compila, alcance; hasta 2 reintentos) con
  `MODELO=` un modelo grande que escribe implementación **y** tests de cada tarea.
- Brazos: **LU** (Nemotron 3 Ultra 550B) y **LS** (Nemotron 3.5 Super VL 120B), por NVIDIA.
- Mismo plan que la tanda 6 (`origin/fase3`, c264414), mismo juez v2 (sha256 `c374228dce641c33…`),
  y `revisar_entregable.sh` aparte. k = 3 olas en serie, dos brazos en paralelo.
- `tanda7-20261210/lanzar.sh`, con `caffeinate`, al terminar la tanda 6.

## Comparación

Contra la tanda 6 (TA: el grande escribe los tests, Lightning implementa), brazo a brazo con el mismo
modelo grande: LU contra TAU, LS contra TAS.

## Predicciones

1. LU y LS sacan al menos lo mismo que TAU y TAS en el juez v2 (el ejecutor grande no puede ser
   peor en lo que el juez mide).
2. LU o LS superan a su par TA por ≥ 2/16 en mediana, sobre todo en `precio_en_pesos`,
   `diseno_coherente_y_minimo` y `formulario_conserva_lo_escrito`.
3. El brazo L tarda menos por ola que el TA (una sola corrida por tarea en vez de arquitecto +
   ejecutor).
4. Algún proyecto L integra tests propios débiles que el juez reprueba (la falla de A en la fase 2).

## Regla de decisión

- Si L ≤ TA + 1/16 en mediana con el mismo modelo grande: el método se queda con TA + Lightning
  (el ejecutor chico no es el cuello) y la siguiente inversión va a la especificación (H3).
- Si L ≥ TA + 2/16: el ejecutor chico es el cuello; el siguiente brazo es H1 (el arquitecto entrega
  la forma y el ejecutor transcribe) para ver si se recupera esa diferencia sin pagar un ejecutor
  grande.
- Una ola con tareas ⊘ por la plataforma no cuenta; con más de una, se repite.

## Resultados (2026-12-12)

Juez v2. El brazo L es un modelo grande que hace cada tarea entera con el arnés mínimo.

| ola | LU | LS | integradas (LU / LS) |
|---|---|---|---|
| 1 | 4/16 | 4/16 | 6 de 7 / 7 de 7 |
| 2 | 3/16 | 14/16 | 6 de 7 / 7 de 7 |
| 3 | 4/16 | 2/16 | 5 de 7 / 7 de 7 |
| **mediana** | **4/16** | **4/16** | |

Ninguna ola tiene tareas ⊘ por la plataforma. En la ola 2 LU tuvo cortes 429, pero el arnés los
repitió sin contarlos.

**La regla no se puede aplicar como se escribió.** Compara contra la tanda 6 (TAU y TAS), y la
tanda 6 se cortó el 2026-12-10 sin puntaje del juez. No hay contra qué medir «L ≤ TA + 1» ni
«L ≥ TA + 2», así que no se elige ni H3 ni H1 con esta regla.

Lo que sí dicen los números, sin regla:

- **LS integra las 7 tareas en las tres olas y saca 4, 14 y 2.** Con el arnés mínimo, «todo
  integrado» no predice el puntaje: la varianza entre olas es de 12/16 con el mismo modelo y el
  mismo plan.
- **El techo existe.** Una ola de LS llega a 14/16. Es el mejor puntaje con el juez v2 de las
  tandas 7 y 8.
- **Contra la tanda 8** (método unificado, mismos modelos de arquitecto), las medianas de L, 4/16
  en los dos brazos, son mayores que las de la tanda 8 (2/16 con la ola 4, ver su pre-registro).
  Pero la tanda 8 se detuvo en el gate antes de terminar el plan, y L no tiene gate que la
  detenga. La comparación mide sobre todo cuánto plan llega a correr, no la calidad por tarea. No
  sustituye la regla.

**Predicciones:** la 1 no se puede evaluar (falta TA); la 2 tampoco; la 3 no se midió; la 4 no se
revisó.
