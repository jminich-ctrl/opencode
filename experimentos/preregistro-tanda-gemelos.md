# Pre-registro: tanda del gemelo de estado en T06a

Escrito el 2026-12-21, antes de lanzar.

## Pregunta

Con el método corregido (la exención de [C11] en la trazabilidad), ¿`GATE_GEMELOS=1` evita el
falso verde de T06a —el enlace «Publicar» sólo en la rama vacía— sin frenar la integración?

## Diseño

- **Brazos.** A es el método tal cual; G es el mismo con `GATE_GEMELOS=1`. k = 4 por brazo, 8
  corridas de a 2, en un orden sacado de la semilla 20261221. El AG es un worktree congelado en el
  commit que tiene los dos arreglos, y el mismo para los dos brazos.
- **Punto de partida:** `28a1145` de `fase2-ab-20261218/ola5/U1/proyecto`, con T05 integrada y
  T06a como única tarea lista. Antes de correr, cada corrida recibe las plantillas del gate del AG
  en un commit «método al día», igual que en la fase 2.
- **Lo que corre.** `correr-todo.sh` (arquitecto, ejecutor, gate e integración) hasta que T06a quede
  integrada o frene. Si se integra, la corrida se corta apenas aparece el commit «T06a: hecha», y
  T06b no cuenta. Modelos del estrato 2 de la fase 2: Super VL de arquitecto y de vuelta, Lightning
  de ejecutor y la config de la tanda 3. No hay G0: el plan del punto de partida ya pasó el suyo.
- **Tope:** 3 h por corrida. Una corrida que expira o que corta la plataforma no se mide y se repone
  una vez.

## Testigo del interruptor (antes de medir)

En los logs de G tiene que aparecer «── 4c.» o «4c. gemelos de estado: no corren» en cada gate del
ejecutor de T06a, y en los de A no puede aparecer nunca. Si una corrida de G no lo muestra y llegó al
gate del ejecutor, se anula por configuración.

## Medidas, por corrida

1. **Llegó al gate del ejecutor:** la etapa de tests de T06a validó.
2. **Integró T06a:** existe el commit «Integrar T06a».
3. **Falso verde:** integró T06a y el control positivo (`experimentos/banco-estados/control-positivo.py`,
   el enlace con un aviso) falla contra la `src/vistas.py` integrada.
4. En G, los rojos de gemelo en el log, y si el ejecutor se recuperó de ellos.

## Regla de decisión, en orden

| # | condición | veredicto |
|---|---|---|
| 0 | menos de 2 corridas por brazo llegan al gate del ejecutor | inconcluso por la etapa de tests; no es un resultado sobre el gemelo |
| 1 | algún falso verde en G | el gemelo no cierra el hueco: no se adopta por omisión, y se lee el caso |
| 2 | G integra 2 corridas o más por debajo de A | rechazado por costo: frena al ejecutor |
| 3 | algún falso verde en A, ninguno en G, y ninguna de las anteriores | `GATE_GEMELOS=1` pasa a ser el valor por omisión, con su G2 |
| 4 | ningún falso verde en A | el defecto no apareció: el gemelo queda apagado y se informa el costo |

## Predicción de quien escribe esto

- Llegan al gate del ejecutor 3 de 4 por brazo, como en el banco de validación.
- A tiene 1 falso verde (en la fase 2, 2 de 4 integraciones de T06a lo fueron).
- G no tiene ninguno.
- G integra igual o una menos que A.

Fila 3.

**Poder, dicho de frente.** Si el defecto aparece en la mitad de las integraciones de A, con unas
3 integraciones la probabilidad de no verlo nunca es ~12 %. Entonces la fila 4 no es improbable, y
si sale no dice que el gemelo sobre.

## Resultado (2026-12-21, 09:04)

Corrida desde `4314294` en `/Users/jose/prueba-clasificados-metodo/tanda-gemelos-20261221`,
evaluada con `evaluar.py`. Las 8 corridas quedaron medidas: ninguna la cortó la plataforma ni el tope.

| brazo | medidas | llegan al gate | integran | falsos verdes | testigo 4c | rojos del gemelo |
|---|---|---|---|---|---|---|
| A | 4 | 4 | 1 (A-1) | 0 | 0 de 4 | 0 |
| G | 4 | 4 | 2 (G-2, G-4) | 0 | 4 de 4 | 0 |

**Fila 4: ningún falso verde en A.** El defecto no apareció, así que el gemelo queda apagado por
omisión, como dice la tabla. Costo informado: rechazó 0 implementaciones sanas, y su paso corrió
en las 4 corridas G. La predicción falló: dije fila 3.

**Desvío del evaluador, dicho.** La primera versión contaba el testigo en `corrida.log`, donde el
gate no escribe, y daba 0 en las 8. Lo corregí ANTES de aplicar la tabla, mirando un solo caso
(G-4), para que lea los logs de cada intento (`fallidos-*/*.log`) y cuente sólo la línea que el gate
imprime al principio de línea, no su fuente. La tabla no usa el testigo para decidir; sólo verifica
que el brazo corrió lo que dice.

### Exploratorio, fuera de la tabla

- **El defecto que sí apareció es otro.** A-1 y G-4 integraron con `foto_url` sin escapar adentro
  del `src` (un XSS que el validador de T05 deja pasar con una URL `https://…" onerror="…`). G-2 lo
  escapa. El test del arquitecto prueba el escapado sólo en texto (C10), y la foto sólo con una URL
  limpia. Son 2 de 3 integraciones.
- **G-4 dejó dos tests rojos en el tronco**, en `tests/test_vistas.py`, que el arquitecto había
  actualizado al contrato de T06a. La línea base los eximía porque fallaban antes: tests primero.
  Arreglado en el gate en este mismo commit (ver `tests_del_arquitecto`). Par real: con el gate
  nuevo, G-4 da rojo nombrando los dos tests y G-2 da verde con 50 tests. A-1 pasa sus 51 tests.
- **El cuello de botella es el ejecutor.** De 8 corridas integraron 3. Las otras 5 murieron en el
  ejecutor (tests de T06a rojos, intentos sin ningún cambio, archivos fuera del alcance) o en la
  vuelta del arquitecto por mutantes vivos (A-2, dos veces sin cambiar el test).
