# Pre-registro: banco de arquitectos para la vuelta por mutantes (2026-12-14)

Escrito antes de lanzar. Lo dispara la regla de la tanda 13: con `[C5v]`, Ultra recibió el camino
escrito («agregá la aserción o anotá Sobra:») y en 2 de 2 casos no usó ninguno.

## Diseño

- **Casos, reales, de la tanda 13:** (A) ola 2, U1, T06a; (B) ola 3, U1, T05; (C) ola 3, U2, T07a.
  El C se sumó antes de lanzar, cuando terminó la tanda: es el tercer caso de 3. Para cada uno se
  clona el proyecto en el estado en que entró la vuelta: el oráculo en el tronco y la
  implementación del ejecutor con mutantes vivos. Se arma `MOTIVO_EXTERNO_TESTS` con el bloque
  4b del gate de ese intento, igual que `correr-todo.sh`.
- **Se corre** `escribir-tests.sh <tarea>` con `REESCRIBIR_TESTS=1`, del método `d25053d` (con
  `[C5v]`), con cada arquitecto (`MODELO_ARQ`). El ejecutor no corre.
- **Arquitectos:** Ultra (control), Kimi K3.1 Pro, Super VL, MiniMax M3.1 flash, Step 5
  preview, Inkling 2 small y Laguna XS 2.1. Mistral Large 4 queda afuera: medido en la tanda 5,
  tarda cerca de una hora por tarea.
- **Corridas:** k = 1 por caso, así que 21 en total, de a 4 en paralelo. Va después del banco
  de objetores.

## Qué se mide

**Éxito** = la vuelta termina con «commiteado en el tronco», y el cambio respecto del tronco
agrega al menos una aserción al test (`assert`/`self.assert…` nuevas) o al menos una línea
«- Sobra:» en las decisiones. El conteo es un script sobre el diff.

Un ⊘ de plataforma (el modelo no responde) se cuenta aparte, no como fracaso.

## Regla

- **Hay reemplazo para ese paso** si un modelo tiene éxito en al menos 2 de 3. Si varios, gana el que
  agrega más aserciones. Pasa a ser el arquitecto de la vuelta por mutantes (una variable
  nueva, `MODELO_ARQ_VUELTA`), y Ultra sigue con el resto.
- **Si Ultra, el control, tiene éxito acá** (fuera de la corrida): la diferencia es de
  contexto, y se compara el pedido.
- **Si ninguno tiene éxito:** la vuelta por mutantes no la resuelve ningún modelo gratuito de
  NVIDIA. Se evalúa sacarla: los mutantes vivos pasan a ser un aviso, no un rojo, para tareas
  con oráculo del arquitecto. Decidirlo requiere su propio pre-registro.

## Enmienda (2026-12-14, antes de medir): brazo Lightning

Misma pregunta que la enmienda 2 del banco de objetores: si Lightning sirve como arquitecto
en la vuelta por mutantes. Mismos tres casos, misma regla (commit más aserciones o «Sobra:»
en ≥ 2 de 3). Lanzador: `banco-vuelta-20261214/lanzar-lightning.sh`. Antecedente: en el banco
de arquitectos del 2026-12-13, Lightning en T06a dio (c) y (b), sin oráculo válido.

Predicción: ≤ 1 de 3 (70 %).

### Resultado del brazo Lightning

| caso | resultado |
|---|---|
| A (T06a) | ✓ commit, +1 aserción (3 cortes de plataforma) |
| B (T05) | ✗ [C5v] ×5: no cambió ni el test ni las decisiones (7 cortes de plataforma) |
| C (T07a) | ✗ commit **sin** aserciones ni «Sobra:»: ver abajo |

**1 de 3: no califica.** Se cumplió la predicción (≤ 1 de 3, 70 %).

**(a) Un verde falso de [C5v], encontrado por el caso C.** Lightning agregó a las decisiones
«- Mutantes del gate resueltas: las líneas src/vistas.py:113-114 … ahora forman parte del
for», sin tocar el test. [C5v] la dejó pasar porque miraba si el enunciado había cambiado, no
si se había agregado una línea «- Sobra:». El oráculo quedó idéntico y se commiteó. Arreglado
en el commit que trae este resultado: del lado del enunciado sólo cuenta un «- Sobra:» nuevo.
Test nuevo `test_la_vuelta_que_solo_anota_una_nota_en_las_decisiones_se_rechaza` (falla sin
el arreglo, pasa con él); su par, `test_la_vuelta_que_anota_sobra_no_da_ese_rojo`, sigue
verde. G2 de Ultra: aceptados el mensaje (decía «no cambiaste las decisiones» cuando sí las
cambió) y `[+]` en lugar de `\+` en la ERE; descartado pedir el par, que ya existía.

## Resultado del banco (cerrado 2026-12-15)

Éxito = commit más al menos una aserción nueva o un «- Sobra:» nuevo. Entre paréntesis, los
cortes de plataforma.

| arquitecto | A (T06a) | B (T05) | C (T07a) | éxitos |
|---|---|---|---|---|
| Ultra (control) | ✗ [C5v] ×5 (3) | ✗ [C5v] ×4 (4) | ✗ [C5v] ×5 (1) | 0 de 3 |
| MiniMax M3.1 flash | ✓ +3, 2 Sobra | ✓ +9 | ✓ +16 | **3 de 3** |
| Super VL | ✓ +7 | ✗ [C5v] ×4 | ✓ +16 | **2 de 3** |
| Kimi K3.1 Pro | ✓ +1 (5) | ⊘ 12 cortes | ⊘ 12 cortes | 1 de 1 válido |
| Step 5 preview | ✗ [C5v] ×5 | ✗ [C5v] ×2 (3), 7 h | ✓ +28 | 1 de 3 |
| Inkling 2 small | ✓ +1 | ✗ 13 cuelgues | ✗ 13 cuelgues | 1 de 3 |
| Laguna XS 2.1 | ✓ +3 | ✗ [C5v] ×4 | ✗ [C5v] ×4 | 1 de 3 |
| Lightning (enmienda) | ✓ +1 (3) | ✗ [C5v] ×5 (7) | ✗ sin oráculo | 1 de 3 |

**Califican MiniMax (3 de 3, 28 aserciones y 2 «Sobra:») y Super VL (2 de 3, 23 aserciones).
Por la regla gana el que agrega más aserciones: MiniMax pasa a ser `MODELO_ARQ_VUELTA`.** Ultra
sigue con el resto del papel de arquitecto.

Cómo se contaron los casos dudosos:

- **Inkling B y C** cerraron con «13 cortes por cuelgue seguidos, con la plataforma
  respondiendo»: el modelo no terminó la sesión en el tiempo dado, no se cayó el servicio.
  Se cuentan como fracaso del modelo. Aunque se anularan, Inkling quedaría con 1 de 1 válido
  y no llegaría al 2 de 3 de la regla.
- **Kimi B y C** son ⊘ de plataforma (12 cortes cada uno) y no cuentan. Con 1 de 1 válido
  tampoco llega a 2 éxitos.

Lectura:

- Ultra 0 de 3 dentro del banco descarta que su falla en la tanda 13 fuera de contexto: la
  diferencia es del modelo.
- El caso B (T05, migración de la base) es el más difícil. Sólo MiniMax lo resolvió; de los demás,
  seis no cambiaron el oráculo o se colgaron, y Kimi no tuvo plataforma.
- [C5v] disparó 42 veces en el banco. No revisé una por una que cada rechazo fuera justo; su
  verde falso (una nota que no es «Sobra:») apareció una vez y ya está cerrado.
