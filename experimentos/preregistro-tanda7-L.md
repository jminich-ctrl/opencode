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
