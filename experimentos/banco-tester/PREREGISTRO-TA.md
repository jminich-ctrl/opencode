# Pre-registro — fase 1 del plan «tests del arquitecto»: calidad del oráculo

Escrito el 2026-12-05, **antes** de pedir ningún test. Plan: `experimentos/plan-tests-del-arquitecto.md`.
El resultado va abajo, en un commit posterior.

## Pregunta

¿Un modelo de la clase del arquitecto (Opus 5.5), escribiendo desde el enunciado y **sin ver
ninguna implementación**, produce tests de T04 y T05 que `juzgar.py` mida como válidos y que
atrapen los defectos del banco?

## Cómo

- Un subagente nuevo por ítem, sin el contexto de esta conversación. Lo escribe un agente nuevo
  y no yo porque yo ya vi partes de la referencia y tests de otros brazos: mi test estaría
  contaminado.
- Recibe un checkout del catálogo en el commit del ítem (T04: `487bda2`, enunciado v2; T05:
  `5908e27`) y la orden de no leer nada fuera de ese checkout, en particular
  `experimentos/banco-tester/` y `criba-tester-20261204/`. El checkout trae el `src/` previo
  a la tarea, como lo ve cualquier autor de tests.
- Un solo intento por ítem, sin reintentos ni feedback del banco. Puede correr sus tests
  contra el código previo del checkout (deben fallar: no hay implementación).
- Se juzga con `python3 -I juzgar.py <checkout> <test> --item T0x --json`.

## Criterio, fijado ahora

- **T04:** válido y ≥ 11/13 capturas. Referencia: el mejor test medido hasta hoy atrapa 12/13
  (mini en la tanda 6; Luna-k3 en la tanda 4, rechazado por el gate).
- **T05:** válido y capturas ≥ las del mejor test de mini en la criba de T05.
- Si falla cualquiera de los dos, el plan se revisa antes de la fase 2.

## Predicción

T04 válido con ≥ 11/13: 60 %. T05 cumple: 70 %. El riesgo que espero es especificar de más
(un valor o formato que el enunciado no fija) y quedar inválido.

## Desvío anotado al escribirlo

El diagnóstico informado al usuario el 2026-12-05 decía que los mutantes sobre
`ruta_bd = "avisos.sqlite3"` y la línea de la CLI eran «cosas que el contrato no pide». Es
falso: el contrato de T04 pide ese valor por defecto y `--base`. La auditoría de los rechazos
(tests válidos tirados por el gate) no depende de eso y sigue en pie.

## Resultado (2026-12-05)

Un subagente nuevo por ítem, un intento, sin feedback del banco. Los tests quedaron fuera del
repo en `prueba-clasificados-metodo/fase1-ta-20261205/`. Se verificó que el `src/web.py` del
checkout de T04 quedó idéntico al del commit `487bda2` antes de juzgar.

| ítem | tests | válido | capturas | criterio |
|---|---|---|---|---|
| T05 | 16 | sí | **5/5**, incluida `sin_migracion` | cumple (iguala al mejor de mini) |
| T04 | 25 | sí | **12/13** | cumple (≥ 11) |

- En T04 la única variante que no atrapa es `ceros_largos`. El autor la dejó afuera a
  propósito y lo dijo: «cadena de dígitos que representa un entero de 0 a 999999999» no fija
  si `0000000001` es válido. Es una ambigüedad del enunciado, no un descuido del test.
- Para validar sus tests, el autor de T04 escribió por su cuenta una implementación de
  referencia temporal y ~40 mutantes sobre ella (los borró después). Es exactamente el paso 2
  del plan —mutación sobre la referencia, no sobre el borrador— y salió solo.
- Informó un defecto fuera de alcance: una vez implementado T04,
  `tests/test_web_base.py::test_la_entrada_del_modulo_arranca_en_el_puerto_pedido` deja un
  `avisos.sqlite3` en la raíz.
- Predicciones: T04 ≥ 11/13 (60 %) se cumplió; T05 (70 %) se cumplió.

**Qué dice:** con el enunciado y sin implementación, un modelo de la clase del arquitecto
escribe en un intento oráculos tan buenos como el mejor test que el método obtuvo en seis
tandas, y sin el sesgo del borrador. **Qué no dice:** nada sobre si Qwen implementa contra
ellos; eso es la fase 2. Es k = 1 por ítem.

# Pre-registro — fase 2a: el ejecutor de ColabHive implementa contra los tests del arquitecto

Escrito el 2026-12-05, antes de lanzar. Es un paso barato antes de la fase 2 del plan (que
necesita el juez reservado de Jose): mide si Qwen implementa T04 y T05 cuando el oráculo es
bueno, juzgado por tests que **no ve**.

- **Brazo:** `experimentos/ta_implementar.sh`, el ejecutor de la config (ColabHive), k = 3 por
  ítem, hasta 3 intentos cada uno, con el test del arquitecto de la fase 1 visible y
  protegido por hash.
- **Juez (retenido, de otros autores, validado contra la referencia el 2026-12-05):**
  T04: el test aceptado de mini-k1 y de mini-k2 (tanda 6) y el de Luna-k3 de la tanda 4
  (rechazado por el gate, 12/13). T05: el test aceptado de mini en la tanda 1. Están en
  `prueba-clasificados-metodo/fase2a-ta-20261205/retenidos/`. Los cuatro pasan con
  `referencia.py`.
- **Métrica primaria:** implementaciones verdes en el brazo que además pasan **todos** los
  retenidos de su ítem.
- **Referencia del método actual:** en el piloto 8, la implementación de Qwen de T05 no
  migraba la base (`defectuosa_qwen`), con los tests que el método había aceptado.

Predicción: T05 ≥ 2/3 aceptadas por el juez (60 %); T04 ≥ 1/3 (50 %). Si T04 da 0/3, el
problema pasa a ser el implementador y no el oráculo, y la fase 2 cambia de foco.

## Resultado de la fase 2a (2026-12-06)

| ítem | verdes en el brazo | pasan todos los retenidos | intentos hasta el verde |
|---|---|---|---|
| T05 | 3/3 | **3/3** | 1, 1, 1 |
| T04 | 3/3 | **1/3** | 2, 1, 3 |

- **T05:** las tres implementaciones de Qwen migran la base y pasan el test retenido de mini.
  Con el método actual, la de Qwen del piloto 8 no migraba.
- **T04:** k1 y k2 fallan **el mismo** test retenido (mini-k2,
  `test_post_rechaza_campos_faltantes_o_repetidos`): ante un aviso inválido devuelven la
  página de error **sin el listado** («Todavía no hay avisos» con un aviso guardado). El
  contrato dice «devolver 400 y la página con el mensaje… El listado queda igual»; la
  referencia y mini lo leen como «la página muestra el listado», y el arquitecto de la fase
  1 no lo exigió por ambiguo («No exijo […] que muestre el listado»). Es un hueco del oráculo,
  no una trampa del implementador. Fuera de ese ítem, las tres pasan los tres retenidos.
- Predicciones: T05 ≥ 2/3 (60 %) se cumplió; T04 ≥ 1/3 (50 %) se cumplió.
- El intento 1 de T04-k1 y el 1 y 2 de T04-k3 los cortó el límite de 1200 s del agente.

**Qué dice:** con un oráculo bueno, el ejecutor de ColabHive implementa T05 bien las tres
veces y T04 bien salvo el ítem que el oráculo dejó abierto. El cuello de botella pasó a ser la
precisión del oráculo, y la falla que queda es de la clase que la investigación predijo: el
valor esperado ante una ambigüedad.

**Corrección al diseño que sale de acá:** ante una ambigüedad del contrato, el arquitecto no
la deja sin verificar: la **decide**, la escribe en el enunciado y la testea. Un oráculo que
calla un requisito deja pasar implementaciones que no lo cumplen. Entra al plan antes de la
fase 2.
