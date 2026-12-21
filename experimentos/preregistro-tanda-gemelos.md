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
