# Pre-registro: tanda 13 (2026-12-14)

Escrito antes de lanzar. Método congelado en `f1ad59e` o posterior.

## Qué cambia respecto de la tanda 12

1. **`[C5v]`:** en la vuelta por mutantes, un intento que no cambia ni el test ni el
   enunciado es un rojo del intento. Le devuelve al arquitecto el camino y gasta los intentos
   que antes se perdían.
2. **Objetor v2** (`objetor-kimi-reintento2.sh`): tope de 1100 s por intento y
   `LIMITE_OBJETOR=3600`, para que los tres intentos entren en el plazo.

Lo demás, igual: Ultra replicado (U1, U2), Lightning de ejecutor, Kimi de objetor, juez v2
(`c374228dce641c33`) sobre HEAD, la base `fase3` y 3 olas.

## Predicciones

1. Ninguna detención por «la vuelta al arquitecto no dejó un oráculo nuevo» (fueron 3 de 6 en
   la tanda 12).
2. En las vueltas por mutantes, Ultra agrega una aserción o una línea «Sobra:» en al menos la
   mitad de los casos.
3. El objetor corre en ≥ 5 de 6.
4. Mediana de las 6 corridas ≥ 3/16, y T06b integrada en ≥ 2 de 6 (en la tanda 12, en 1 de 6).

## Regla

- **Si se cumplen 1 y 4:** se sube el alcance (T07a, la búsqueda).
- **Si `[C5v]` dispara y Ultra igual no usa ninguno de los dos caminos en ≥ 2/3 de los casos:**
  es (c) de Ultra en ese paso, y se mide otro arquitecto sólo para la vuelta por mutantes.
- **Si la detención más frecuente pasa a ser de Lightning:** banco de ejecutores.

## Durante la corrida

- **Ola 1, objetor ⊘ en U1 y U2:** el v2 agotó los tres intentos (un 503 y después el tope de
  1100 s). Entre las tandas 12 y 13, Kimi K3.1 Pro en NVIDIA quedó ⊘ en 4 de 8 corridas. **Más
  reintentos no lo arreglan:** el próximo paso es medir otro objetor de otra familia que Ultra.
