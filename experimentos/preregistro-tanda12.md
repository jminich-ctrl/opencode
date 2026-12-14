# Pre-registro: tanda 12 (2026-12-14)

Escrito antes de lanzar. Método congelado en el commit que cierra la genericidad m4, el primero
con los tres arreglos de abajo.

## Qué cambia respecto de la tanda 11

1. **El método:**
   - los tests sin anotar van en un solo rechazo (`4679538`);
   - el dict de ida y vuelta no es contrato;
   - con el campo vacío, el rojo de la lista no se tapa con un falso «no coinciden».
2. **El objetor reintenta** (`objetor-kimi-reintento.sh`: 3 intentos, con esperas de 60 s y
   180 s). En las tandas 10 y 11 quedó ⊘ en 3 de 6 olas de UU.
3. **Sin Super:** la regla de la tanda 11 lo descartó como arquitecto de tareas que corrigen
   tests viejos. Los dos brazos son **Ultra replicado** (U1 y U2), para medir la varianza de
   Ultra con n = 6 en vez de 3. Las dos réplicas corren sobre la misma base, con el mismo
   método, al mismo tiempo.

Lo demás, igual: Lightning de ejecutor, Kimi de objetor, juez v2 (`c374228dce641c33`) sobre
HEAD, la base `fase3` y 3 olas.

## Predicciones

1. El objetor corre (no da ⊘) en ≥ 5 de 6 corridas.
2. G0 verde en ≥ 4 de 6.
3. T06a integrada en ≥ 2 de 6 (en la tanda 11 fue 1 de 3 con Ultra).
4. Mediana de requisitos de las 6 corridas ≥ 3/16 (en la 11, la de Ultra fue 2/16).

## Regla

- **Si se cumplen 3 y 4:** el próximo paso es subir el alcance: T07a, la búsqueda.
- **Si no:** la detención más frecuente decide el próximo arreglo.
  - Si es (c) de Lightning, se mide otro ejecutor en un banco aparte.
  - Si es (c) de Ultra, se mide la guía de la vuelta por mutantes.
- Cada detención se clasifica (a), (b) o (c) antes de mirar el puntaje.

## Durante la corrida

- **Ola 1, U1: 2/16.** El objetor dio ⊘ (código 142): el primer intento contra Kimi se colgó
  hasta el tope de `nvs.py` (300 s por lectura) y el reintento se comió el resto de
  `LIMITE_OBJETOR=2400`. **El reintento no lo salvó.** G0 sin objeciones. Detención en T05,
  (c) del ejecutor: señales suprimidas (`except sqlite3.OperationalError`) y tests rojos.
- **Ola 1, U2: 2/16.** G0 verde con objetor.
  - **T06a, (c) de Ultra.** El primer rechazo fue por un test viejo sin anotar, y lo arregló al
    intento siguiente: el rechazo único funcionó. Después, en la vuelta por mutantes, reescribió
    sólo `src/vistas.py` y el oráculo quedó idéntico. Es la segunda vez (la primera fue en la
    tanda 11, ola 3, T07a).
  - **Parte del método:** ese intento se aceptaba y la tarea quedaba roja sin gastar los otros
    2 intentos.
  - **Arreglo `[C5v]`, en main:** en la vuelta, un intento que no cambia ni el test ni el
    enunciado es un rojo del intento, con el camino («agregá la aserción o anotá Sobra:»).
  - **Pruebas:**
    - par: una vuelta que anota «Sobra:» se acepta;
    - brazo nulo: fallan los dos casos;
    - el test que esperaba «quedó idéntico» ahora espera el rojo nuevo, porque cambia la
      conducta especificada y no es un test retocado para que pase;
    - G2 de Ultra: 5 hallazgos, ninguno cierto.
- **Ola 2, U1: 6/16, el máximo medido.** G0 verde con objetor. Integró T05, T06a y T06b.
  Detención en T07a, (c) de Ultra: en la vuelta por mutantes dejó el oráculo idéntico. Es la
  tercera vez, y es el caso que `[C5v]` (`f1ad59e`) convierte en rojo del intento; esta tanda
  no lo tiene porque corre congelada en `51343d0`.
- **Ola 2, U2: 3/16, G0 verde con objetor.** Integró T05 y T06a. Detención en T06b, (c) de
  Lightning: el enunciado (`[C6]`) pide 400 ante una categoría inválida y su implementación
  devolvió 303 dos veces.
- **Ola 3, U1: 4/16.** G0 verde con objetor. Integró T05 y T06a. Detención en T06b, (c) de
  Ultra: en la vuelta por mutantes dejó el oráculo idéntico. Es la cuarta vez, y otra vez el
  caso de `[C5v]`.
- **Ola 3, U2: 2/16.** Objetor ⊘: agotó los tres intentos (el tercero, tras esperar 180 s).
  Integró T05. Detención en los tests de T06a, (c) de Ultra: cambió `test_vistas.py` y
  `test_web_avisos.py` sin anotarlos dos veces, aunque el rechazo único los nombraba a los
  dos. En el medio, dos cortes 429 de NVIDIA, que no cuentan contra la tarea.

## Resultado (2026-12-14)

| ola | U1 | U2 |
|---|---|---|
| 1 | 2/16 · objetor ⊘ · (c) Lightning en T05 | 2/16 · T05 · (c) Ultra en la vuelta de T06a |
| 2 | **6/16** · T05, T06a, T06b · (c) Ultra en la vuelta de T07a | 3/16 · T05, T06a · (c) Lightning en T06b |
| 3 | 4/16 · T05, T06a · (c) Ultra en la vuelta de T06b | 2/16 · objetor ⊘ · T05 · (c) Ultra sin anotar |

**Predicciones:**

1. Objetor en ≥ 5 de 6: **no**. Corrió en 4 de 6; el reintento no salvó los cuelgues largos.
2. G0 verde en ≥ 4 de 6: **sí**. 4 de 6, las 4 corridas con objetor.
3. T06a en ≥ 2 de 6: **sí**. 3 de 6.
4. Mediana ≥ 3/16: **no**. Las seis corridas dieron 2, 2, 2, 3, 4 y 6, así que la mediana es
   2,5. La de Ultra sube de 2 a 2,5 y el máximo de 5 a 6.

**Regla:** no se cumplen 3 y 4 juntas. La detención más frecuente es (c) de Ultra, en 4 de 6
corridas; de esas, 3 son la vuelta por mutantes con el oráculo idéntico. Lightning suma 2.
Ninguna detención fue (a).

La regla manda medir la guía de la vuelta por mutantes, y esa guía ya existe: `[C5v]`
(`f1ad59e`), escrita durante esta tanda. La tanda 13 la mide junto con el objetor v2, que
tiene tope por intento.
