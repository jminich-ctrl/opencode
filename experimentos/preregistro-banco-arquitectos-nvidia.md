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

## Resultado (2026-12-13)

**T06a integrada: 0 de 20 corridas** (las 20 terminaron; Kimi e Inkling k = 2 cerraron después
de la decisión y no la cambian). El juez dio 2/16 en todas, que es la línea de
base del punto de partida.

| modelo | k1 | k2 |
|---|---|---|
| MiniMax M3.1, Mistral Large 4, Step 5 | ⊘ plataforma (DEGRADED) | ⊘ plataforma (DEGRADED) |
| Ultra 550B | (c) la vuelta por mutantes no dejó un oráculo nuevo | (c) igual |
| Super VL 120B | (c) cambió un test viejo sin anotar, u oráculo sin contrato | (c) cambió `tests/test_vistas.py` sin anotarlo |
| Lightning 30B | (c) reescribió el enunciado | (b) su referencia rompe `tests/test_vistas.py` |
| Nano Omni 30B | (c) reescribió el enunciado | (a) de diagnóstico, y después (c): ver abajo |
| Laguna XS 2.1 | (c) oráculo | (a) decisiones en el medio del enunciado, rechazadas como texto cambiado |
| Kimi K3.1 Pro | (c) tras 12 cortes de plataforma, 11119 s | (c) tras 13 cortes seguidos, el último de plataforma, 6289 s |
| Inkling 2 small | cortado por tiempo, 14401 s | cortado por tiempo, 14402 s |

MiniMax, Mistral y Step quedan **sin medir**, no malos.

**Decisión, por la regla: ningún ganador.** El cuello no es el modelo, y el arquitecto por
omisión sigue siendo Ultra. Mirado el contrato de T06a, como pide la regla:

- **(b) La causa de fondo.** El plan de partida (ola 1 UU, `121ff89`, línea 94) aceptó la
  objeción «T06a rompe `tests/test_vistas.py` y `tests/test_web_avisos.py`» y la respondió con
  «la persona mantenedora debe actualizarlos antes de T06a». En modo autónomo nadie lo hace. Por
  eso T06a sólo se integra si el arquitecto corrige esos tests y lo anota, y ninguno lo hizo
  bien. Pasa en 4 de los 6 planes de la tanda 9; en los 8 de la tanda 8 y los 3 de genericidad,
  no. **Arreglado:** `validar-plan.py` da rojo cuando el plan le deja a una persona cambiar un
  test o código. Hay un par en `test_metodo.py`: delegar las pruebas de uso, que sí son de la
  persona, sigue en verde. El brazo nulo da rojo.
- **(a) Dos rojos falsos o mudos de `escribir-tests.sh`:**
  - **Laguna k2:** insertó «## Decisiones del arquitecto» en el medio, con el texto del plan
    intacto, y se rechazó como texto cambiado. Ahora el método mueve el bloque al final. El par
    con el texto realmente cambiado sigue en rojo.
  - **Nano k2:** escribió su test en la raíz, y el rojo le dijo «no es el test de ninguna
    tarea». Ahora le dice la ruta donde va.
- **(c), atacados antes del banco:** la línea literal de anotación y la vuelta por mutantes con
  formato. El banco corrió con el método congelado en `ae9bee6`, sin ninguno de los dos.

**Lo que sigue:** re-medir la tanda con todos estos arreglos en un worktree congelado nuevo, con
un pre-registro antes.
