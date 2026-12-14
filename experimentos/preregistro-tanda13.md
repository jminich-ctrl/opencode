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
- **Ola 1, U1: 2/16.** T05 integrada. En T06a los tests se aceptaron y Lightning no los hizo
  pasar dos veces (`test_con_valores_formulario_…`): (c) de Lightning.
- **Ola 1, U2: 2/16.** T05 integrada. En T06a Ultra dejó tests viejos sin anotar, lo arregló
  al intento siguiente y los tests se aceptaron. Después Lightning falló dos veces, con fallas
  distintas (`test_categoria_aviso_escapada` y `test_cada_aviso_es_article`): (c) de
  Lightning. En esta ola no hubo vueltas por mutantes, así que `[C5v]` no tuvo ocasión.
- **Ola 2:** objetor ⊘ otra vez en las dos réplicas. Kimi lleva 4 de 4 en esta tanda.
- **Ola 2, U1: 2/16.** T05 integrada. En la vuelta por mutantes de T06a, **`[C5v]` disparó por
  primera vez**: Ultra recibió el rojo con el camino («agregá la aserción o anotá Sobra:»), y en
  los dos intentos siguientes dejó otra vez el test y el enunciado sin cambios. Punto muerto por
  el mismo motivo. **El método hizo lo suyo** (gastó los intentos y dio el motivo); Ultra no usa
  ninguno de los dos caminos: (c) de Ultra en ese paso.
- **Ola 2, U2: 2/16.** Detención en T05, (c) de Lightning: señales suprimidas
  (`except sqlite3.OperationalError`) y tests rojos. Es la misma falla que en la tanda 12, ola
  1, U1.
- **Ola 3:** objetor ⊘ en las dos réplicas, 6 de 6 en la tanda.
- **Ola 3, U1:** T05 llegó a la vuelta por mutantes y **`[C5v]` disparó otra vez**: dos intentos
  de Ultra sin cambiar ni el test ni el enunciado, y la tarea terminó en ciclo. Hubo además dos
  cortes de plataforma (ERROR). Es el **segundo caso de 2** en que Ultra, con el camino escrito
  en el rojo, no usa ninguno de los dos: **se dispara la regla.** Se mide otro arquitecto sólo
  para la vuelta por mutantes.
- **Ola 3, U1: 2/16.** Ya registrada arriba (`[C5v]` en T05, ciclo).
- **Ola 3, U2: 6/16, igual al máximo.** T05, T06a y T06b integradas. En la vuelta por mutantes
  de T07a, **`[C5v]` disparó por tercera vez** y Ultra no cambió nada en sus dos intentos.

## Resultado (2026-12-14)

| ola | U1 | U2 |
|---|---|---|
| 1 | 2/16 · (c) Lightning en T06a | 2/16 · (c) Lightning en T06a |
| 2 | 2/16 · `[C5v]` en la vuelta de T06a: (c) Ultra | 2/16 · (c) Lightning en T05 |
| 3 | 2/16 · `[C5v]` en la vuelta de T05: (c) Ultra | **6/16** · `[C5v]` en la vuelta de T07a: (c) Ultra |

**Predicciones:**

1. Ninguna detención por «la vuelta no dejó un oráculo nuevo»: **no** en sustancia. Las tres
   vueltas terminaron rojas. Ahora el motivo es el rojo de `[C5v]` con el camino escrito, y los
   intentos se gastaron, pero la tarea queda igual.
2. Ultra usa una de las dos salidas en ≥ 1/2 de las vueltas: **no**. 0 de 3.
3. Objetor en ≥ 5 de 6: **no**. 0 de 6: el v2 agotó los tres intentos en todas las corridas.
4. Mediana ≥ 3/16 y T06b en ≥ 2 de 6: **no**. Mediana 2; T06b en 1 de 6.

**Ninguna detención fue (a).** (c) de Ultra en 3, todas en la vuelta por mutantes, y (c) de
Lightning en 3.

**Reglas que se disparan:**

- **`[C5v]` disparó y Ultra no usó ninguno de los dos caminos en 3 de 3:** banco de
  arquitectos para la vuelta por mutantes (pre-registrado), sobre los tres casos reales.
- **El objetor:** banco de objetores (pre-registrado), porque Kimi no respondió en 6 de 6.
- **Lightning,** en 3 de 6, empata como detención más frecuente: banco de ejecutores,
  después de los dos de arriba.
