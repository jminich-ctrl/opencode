# Pre-registro: tanda 14 (2026-12-15)

Escrito antes de lanzar. Método congelado en `825ea9b`.

## Qué cambia respecto de la tanda 13

1. **Objetor del G0:** el de omisión del método, MiniMax M3.1 flash por NVIDIA con Kimi de
   respaldo (`objetor-nvidia.sh`), con 1800 s por llamada y 3700 s en total. En la tanda 13 el
   objetor (Kimi) quedó ⊘ en 6 de 6, así que **esta es la primera tanda en que el arquitecto
   responde objeciones de verdad**. Es un cambio en el plan, no sólo en el objetor.
2. **Arquitecto de la vuelta por mutantes:** MiniMax (`MODELO_ARQ_VUELTA`, por omisión). Ultra
   sigue con el plan, los tests y las respuestas a las objeciones.

Lo demás, igual: Ultra replicado (U1, U2), Lightning de ejecutor, juez v2 (`c374228dce641c33`)
sobre HEAD, la base `fase3`, 3 olas.

## Predicciones

1. El objetor deja objeciones en ≥ 5 de 6 corridas.
2. En las vueltas por mutantes, MiniMax agrega una aserción o una línea «Sobra:» en ≥ 2/3 de
   los casos (en el banco, 3 de 3).
3. Ninguna detención (c) del arquitecto en la vuelta por mutantes (en la tanda 13, 3 de 6).
4. Mediana de las 6 corridas ≥ 3/16, y T06b integrada en ≥ 2 de 6 (en la tanda 13, mediana 2
   y T06b en 1 de 6).

## Regla

- **Si se cumplen 1, 2 y 3:** MiniMax queda en los dos papeles.
- **Si se cumple 2 y no 4:** la vuelta por mutantes dejó de ser el cuello; la detención que
  quede es la siguiente a atacar. Si es Lightning, va el experimento de pass@k del ejecutor
  (1, 2 y 4 intentos en paralelo).
- **Si el objetor no corre en ≥ 2 de 6:** se mira el plazo y la plataforma antes de cambiar de
  modelo (en la prueba real del 2026-12-15, con 1100 s se cortó y con 1800 s respondió en 9,6
  min).
- **Si responder las objeciones empeora el plan** (una detención (b) que cite un cambio
  aceptado de una objeción): se registra caso por caso; con ≥ 2 casos, banco aparte.

## Durante la corrida

- **Ola 1, objetor:** respondió en U1 y U2 (5 objeciones cada uno).
- **Ola 1, U2: 0/16, rojo en la etapa 0.** Una objeción de MiniMax es **un defecto real de la
  base**, no del plan: `pruebas-de-uso/catalogo.py::comprobar_formulario` publica `precio`
  (`"1250.50"`) y espera `"1250.50"` en la página, y el encargo fija `precio_centavos` y
  `$ 1.250,50`. Está así desde `0cf5751`, el commit que fijó la aceptación. Ultra aceptó la
  objeción declarando `pruebas-de-uso/catalogo.py` en T07b; `validar-plan.py` lo rechazó con «T07b
  está pendiente pero su código ya está commiteado» y, tras tres vueltas, punto muerto.
  - El rechazo es correcto: la aceptación es de la persona, no de una tarea. **El mensaje no**:
    habla de tests-first y de revertir una implementación, y el arquitecto no puede saber por él
    que el archivo no es de ninguna tarea. Es «el rojo que acusa al sujeto equivocado».
  - Clase: (b) en la forma, pero la causa es de la base del experimento, que escribió la persona
    (Claude haciendo de Jose). Cuenta para la regla «responder las objeciones empeora el plan»
    (caso 1).
  - No se toca la base durante la tanda, para que las olas sigan comparables. Al cerrar: se
    arregla la aceptación (como Jose) y el mensaje del validador para un archivo que ninguna
    tarea creó.
- **Ola 1, U1: 2/16.** T05 integrada. En T06a, Ultra había aceptado la misma objeción ordenando
  «corregir `pruebas-de-uso/catalogo.py` al escribir los tests de T06a»; el arquitecto de tests
  lo tocó y el gate lo rechazó dos veces («tocó archivos que no le corresponden»): punto muerto.
  **Caso 2 de la regla, con la misma causa que el 1.**

## Enmienda (2026-12-15 13:10, antes de seguir): la ola 1 se anula y se corre otra

Las dos réplicas de la ola 1 se detuvieron por el mismo defecto de la base, no del método ni de
los modelos, y el defecto iba a repetirse en cada ola. Se detuvo la tanda al empezar la ola 2
(se anuló sin resultado: estaba en el objetor y en T05) y, como Jose, se corrigió la aceptación
en la base: `fase3` pasa a `019ba7c` (`precio_centavos`, `$ 1.250,50`). El juez reservado no usa
`pruebas-de-uso/`, así que su puntaje sigue comparable con la tanda 13.

La tanda 14 son las olas 2, 3 y 4, sobre `019ba7c`, con el mismo método congelado (`825ea9b`) y
las mismas predicciones y regla. La ola 1 queda como registro: el objetor encontró en 2 de 2 un
defecto real que nadie había visto en trece tandas.

Lo que queda para después de la tanda, sin tocar el método durante ella:

- `validar-plan.py`: para un archivo que existe y no declara ninguna tarea, el mensaje tiene que
  decir que no es de ninguna tarea (es de la persona o de la base), no hablar de tests-first.
- El pedido del objetor y la respuesta del arquitecto: un defecto en `pruebas-de-uso/` (la
  aceptación de la persona) no lo arregla una tarea. Va a la persona, igual que lo que
  contradice el encargo.
- **Ola 2 (base `019ba7c`), objetor:** respondió en U1 y U2 (4 de 4 en la tanda, contando la
  ola 1 anulada).
- **Ola 2, U2: 2/16, rojo del método (a) en T05.** Al responder las objeciones, el plan dejó
  «## Decisiones del arquitecto» en el medio de `tareas/T05-catalogo-datos.md` (antes de
  «## Tests»). El arquitecto de tests sumó sus decisiones adentro de esa sección, que es lo que
  corresponde, y [C4b] lo rechazó dos veces como «cambiaste el texto del enunciado»: punto
  muerto sin que nadie cambiara una línea del plan. El mover de `decisiones_al_final` sólo
  conocía la sección insertada por el arquitecto, no la que ya traía el plan. Es nuevo porque
  hasta esta tanda el objetor no corría y el plan no respondía objeciones.
- **Ola 2, U1: 5/16.** T05, T06a y T06b integradas (T06b: 1 de 2 en la tanda 13). En T06a el
  mismo rojo de [C4b] costó un intento y al segundo pasó. Detención en T07a: Ultra cambió
  `tests/test_web_catalogo.py` sin anotarlo en sus decisiones, dos veces, con el rojo diciendo
  qué agregar: (c) de Ultra en la primera pasada. **No hubo ninguna vuelta por mutantes**: el
  papel de MiniMax como arquitecto de esa vuelta no se ejercitó.
- **Se corta al terminar la ola 2** (la ola 3 se anuló al arrancar): el rojo de [C4b] es del
  método, va a repetirse cada vez que el plan responda una objeción con decisiones, y se
  arregla antes de seguir midiendo. Las olas que faltan van en la tanda 15, con el método
  arreglado.

## Resultado (2026-12-15)

| ola | U1 | U2 |
|---|---|---|
| 1 (anulada: defecto de la base) | 2/16 · T06a: el arquitecto tocó `pruebas-de-uso/` | 0/16 · etapa 0: el plan declaró `pruebas-de-uso/` |
| 2 | **5/16** · T05, T06a, T06b; (c) Ultra en T07a | 2/16 · (a) [C4b] en T05 |

**Predicciones** (sobre una sola ola válida, así que ninguna se cierra):

1. Objetor en ≥ 5 de 6: respondió en 4 de 4. Sin refutar.
2. MiniMax en la vuelta por mutantes: sin casos.
3. Ninguna (c) del arquitecto en la vuelta: sin casos.
4. Mediana ≥ 3/16: 2 corridas válidas, 5 y 2. T06b integrada en 1 de 2.

**Lo que dejó la tanda**, más que un número:

- El objetor de MiniMax corre y encuentra defectos reales: uno de la base que nadie había visto
  en trece tandas (`pruebas-de-uso/catalogo.py` contra el encargo).
- Responder objeciones abrió dos caminos que el método no tenía cubiertos, los dos con su rojo
  mal dirigido: la aceptación de la persona dentro de una tarea, y las decisiones del plan en el
  medio del enunciado. Arreglados en el commit que trae este resultado, con su test y su par.
