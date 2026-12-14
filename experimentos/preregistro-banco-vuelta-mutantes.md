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
