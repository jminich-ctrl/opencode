# Pre-registro — ¿copiar el contrato de uso en cada tarea mejora los tests?

Es M1 de [plan-ejecucion-20261228.md](plan-ejecucion-20261228.md). Escrito el 2026-12-28, antes de tener ningún plan.

## Por qué

En los tres proyectos de punta a punta se perdió algo escrito en el encargo: `0,00` (gastos), el botón de cancelar (turnos) y el título (recetas; el
encargo lo nombra sólo en el formato del archivo). En turnos la línea entera falta en la tarea que hace la página. Son tres casos mirados a mano, no una tasa.

## Diseño

- **Encargos:** `prestamos` (terminal, Python), `planilla` (terminal, Node) y `votacion` (web, Python). Los escribió Claude para esto, con líneas de contrato
  fáciles de perder. Eso exagera el problema: el resultado dice si el remedio funciona, no cuánto pasa en la vida real.
- **Plan:** uno por encargo, con el método congelado en 1f7fce2, igual para los dos brazos. Si un plan no sale, se informa y ese encargo queda afuera; no se
  reescribe para que salga.
- **Brazo A:** las tareas como quedaron. **Brazo B:** las mismas, más una sección con las líneas del «Contrato de uso» que esa tarea entrega, copiadas
  textualmente. El reparto lo hace el planificador (Super VL) en una pasada; un script comprueba que cada línea esté idéntica en al menos una tarea.
- **Tareas:** las dos de cada encargo que más líneas reciben en B. Se eligen por ese número, antes de escribir ningún test.
- **Muestras:** cuatro juegos de tests por tarea y brazo, con el arquitecto de siempre. Los brazos se alternan.
- **Productos:** por tarea, uno sano y uno roto por cada línea copiada. Los escribe Claude desde el encargo y el contrato, antes de ver ningún test, y el
  sano se comprueba a mano contra cada línea.

## Medidas y regla

- **Detección:** de los productos rotos, qué parte pone en rojo cada juego de tests. **Rechazo:** juegos que ponen en rojo el sano.
- Un juego que rechaza el sano no cuenta como que detecta. Uno que el método descarta por inválido cuenta como cero detección, y se informa aparte.
- **Sirve** si B detecta al menos 20 puntos más, mejora en 5 de 6 tareas y rechaza a lo sumo un sano más que A.
- **No sirve** si la diferencia es menor que 5 puntos o rechaza cuatro sanos más. En el medio: **no se sabe**. Con menos de cinco tareas, también.
- Las corridas cortadas por la plataforma se repiten, hasta dos veces, sin mirar el brazo.

## Predicción

B detecta más, entre 15 y 30 puntos, y rechaza algún sano más. La mayor diferencia va a estar en `votacion`.

## Registro

- **2026-12-28: en pausa, sin resultado.** Sólo se planificó `planilla`; `prestamos` y `votacion` no arrancaron. Al detener el lanzador, ese plan siguió solo y terminó 08:17: escrito
  y válido, sin aprobar. No se escribió ningún test ni producto. Está en `../lineas-del-contrato-20261228/`.
