# Pre-registro: ¿la exención de [C11] destraba la etapa de tests de T06a?

Escrito el 2026-12-20, antes de lanzar.

## De dónde sale

Con Super VL de arquitecto, la etapa de tests de T06a validó 2 de 8 en el banco de estados
(reposición `banco-estados-20261220-r1`). En 4 de las 6 rechazadas, el motivo es o incluye «el test
no cubre [C11]», y [C11] es una instrucción sobre otros tests que ningún método puede verificar. En
la fase 2 causó 12 rechazos. Se arregló en `_trazabilidad.py`: un ítem que nombra rutas de `tests/`
no exige cita.

## Diseño

- **Lo que corre:** `escribir-tests.sh T06a`, el pedido de siempre (sin `ORACULO_ESTADOS`). El AG es
  el commit del arreglo, congelado en un worktree. Arquitecto Super VL, con la misma config,
  el mismo punto de partida (`28a1145`) y el mismo arnés (`experimentos/banco-estados/lanzar.sh` y
  `evaluar.py`).
- **k = 4, de a 2.** Va un solo brazo. La comparación es contra las 8 corridas medidas de la
  reposición, que usaron el mismo arquitecto y el mismo punto de partida; P0 y P1 validaron 1 de 4
  cada uno y la oración no cambió la validación. Es una comparación con controles históricos, y se
  dice así.
- **Medida primaria:** corridas que validan, de 4. **Secundaria:** los motivos de rechazo, y si
  alguno sigue siendo [C11].

## Regla de decisión

| # | condición | veredicto |
|---|---|---|
| 0 | 0 corridas medidas | se aborta y se revisa el arnés |
| 1 | alguna corrida rechazada todavía por [C11] | el arreglo no llega: se revisa antes de seguir |
| 2 | validan 3 o 4 de 4 | la exención destraba la etapa; se pre-registra la tanda del gemelo (A contra `GATE_GEMELOS=1`) |
| 3 | validan 2 de 4 | mejora sin certeza; se leen los motivos que quedan antes de la tanda |
| 4 | validan 0 o 1 de 4 | la exención no alcanza: el freno está en otro lado y se leen los motivos |

**Poder, dicho de frente.** Con k = 4 contra una base de 25 %, 3 de 4 por azar tiene probabilidad
de ~5 %. Una fila 2 es una señal razonable. Una fila 3 no distingue.

## Predicción de quien escribe esto

Fila 3. Sacar [C11] destraba 4 de las 6 rechazadas, pero en las que siguieron reintentando
aparecieron otros motivos, como la anotación de decisiones y «faltan todas las citas» en el tercer
intento. Espero validan 2 de 4.

## Resultado, 2026-12-20 23:52 a 2026-12-21 00:40

`banco-validacion-20261221`, AG `5afa0ca`, de a 2. Hubo 0 respuestas 429 y las 4 corridas quedaron
medidas.

| corrida | validó | intentos | motivos de rechazo en el camino |
|---|---|---|---|
| P0-2 | sí | 1 | — |
| P0-3 | sí | 1 | — |
| P0-4 | sí | 2 | primer intento sin ninguna cita `[Cn]` |
| P0-1 | no | 3 (ciclo) | no escribió el archivo; le faltó citar `[C10]`, que es de conducta |

**Veredicto: fila 2.** Validan 3 de 4, contra 2 de 8 (25 %) en la reposición del banco de estados,
y ninguna corrida se rechazó por `[C11]`. La exención destraba la etapa. **Predicción ✗**: dije 2
de 4 y fueron 3. Es una comparación contra controles históricos con k = 4; por azar, 3 de 4 sale
alrededor del 5 % de las veces.

Lo que sigue, por la tabla: el pre-registro de la tanda del gemelo (método actual contra
`GATE_GEMELOS=1`).
