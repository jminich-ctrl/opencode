# Pre-registro: banco de arquitectos, todos los modelos de NVIDIA

Escrito el 2026-12-13, antes de lanzar. Lo pidió Jose: «usá todos los modelos de NVIDIA, ya
decidilo».

## Por qué

En las olas 1 y 2 de la tanda 9, los dos brazos se detuvieron en T06a, y en los dos casos el
problema es el oráculo que escribe el arquitecto:

- **UU (Ultra):** el oráculo no verifica la forma del formulario, sobreviven mutantes y la vuelta al
  arquitecto lo deja igual.
- **US (Super VL):** no escribe el test, o cambia un test viejo sin anotarlo.

Hasta ahora sólo probamos tres arquitectos de NVIDIA (Ultra, Super VL y Mistral Large). Para
decidir cuál usar hay que medirlos todos desde el mismo punto.

## Diseño

- **Punto de partida, igual para todos:** el proyecto de la ola 1 UU de la tanda 9 en el commit
  `121ff89`. Ahí el plan ya pasó el G0 adversarial y T05 está integrada. Sigue T06a.
- **Lo que varía:** el modelo del arquitecto (`MODELO_ARQ`). Son los 10 que sirve la config de
  NVIDIA:
  - Ultra 550B;
  - Super VL 120B;
  - Kimi K3.1 Pro;
  - Step 5 preview;
  - MiniMax M3.1 flash;
  - Inkling 2 small;
  - Laguna XS 2.1;
  - Nano Omni 30B;
  - Lightning 30B;
  - Mistral Large 4. La tanda 5 lo midió lento, y queda con el mismo tope que los demás.
- **Fijo:**
  - ejecutor: Lightning;
  - método: congelado en `ae9bee6`, el mismo de la tanda 9;
  - config: la de la tanda 3;
  - juez: v2 (sha256 `c374228dce641c33…`).
- **Corrida:** k = 2 por modelo, 20 corridas. Van en dos tandas de 10 en paralelo, con un tope de
  4 h por corrida. El pipeline (`correr-todo.sh`) sigue desde T06a hasta donde llegue, y al final
  corre el juez.

## Medidas

1. **Primaria:** ¿T06a quedó integrada? Es binaria por corrida.
2. **Secundaria:** el puntaje del juez sobre 16.
3. **Lo que se registra:** el motivo de cada detención, con la clasificación (a), (b) o (c) de la
   tanda 9. Si un modelo no corre por la plataforma (⊘), se cuenta aparte.

## Regla de decisión

- **Un ganador:** el arquitecto por omisión pasa a ser el modelo que integre T06a en 2 de 2
  corridas y tenga el mejor puntaje mediano. Si empatan, el más rápido. Si ese modelo no es Ultra,
  se re-mide con una tanda completa (k = 3, plan desde la fase 3) antes de escribirlo en METODO.md.
- **Ningún ganador:** si ninguno integra T06a en 2 de 2, el cuello no es el modelo, es el método o
  el plan. En ese caso:
  - si hay que aflojar la mutación sobre HTML, se hace como está pre-registrado en el veto U1;
  - si no, se mira el contrato de T06a.

  No se cambia de modelo.
- **Platform:** si un modelo da ⊘ en las 2 corridas, queda «sin medir», no «malo».

## Lo que esto no puede decir

Mide al arquitecto en una sola tarea difícil y en un solo proyecto. Con k = 2 no se distingue a
dos modelos que integran 1 de 2.
