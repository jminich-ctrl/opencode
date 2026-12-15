# Pre-registro: tanda 15 (2026-12-15)

Escrito antes de lanzar. Método congelado en el commit que trae este archivo.

## Qué cambia respecto de la tanda 14

Los dos arreglos que dejó la tanda 14, nada más:

1. **[C4b]:** las decisiones que el arquitecto de tests suma adentro de la sección «##
   Decisiones del arquitecto» que el plan dejó en el medio del enunciado se mueven al final y
   se aceptan. Cambiar una línea del plan sigue siendo rojo.
2. **`pruebas-de-uso/`:** una tarea que la declara recibe un rojo que dice que es la aceptación
   de la persona; el pedido del objetor dice lo mismo.

Igual que la 14: MiniMax de objetor y de arquitecto en la vuelta por mutantes, Ultra replicado
(U1, U2) en el resto, Lightning de ejecutor, juez v2 (`c374228dce641c33`) sobre HEAD, base
`fase3` en `019ba7c`, 3 olas.

## Predicciones

Las de la tanda 14, que quedaron sin cerrar:

1. El objetor deja objeciones en ≥ 5 de 6 corridas.
2. En las vueltas por mutantes, MiniMax agrega una aserción o una línea «Sobra:» en ≥ 2/3.
3. Ninguna detención (c) del arquitecto en la vuelta por mutantes.
4. Mediana ≥ 3/16, y T06b integrada en ≥ 2 de 6.

Y una nueva:

5. Ninguna detención por [C4b] en una sección de decisiones que dejó el plan, ni por
   `pruebas-de-uso/` declarada en una tarea.

## Regla

- **Si se cumplen 1 y 4:** MiniMax queda de objetor y se sube el alcance (T07a, la búsqueda).
- **Si 2 no tiene casos otra vez:** la vuelta por mutantes ya no es el cuello; MiniMax queda
  en ese papel por el banco, y no se espera más evidencia de la tanda.
- **Si la detención más frecuente es (c) de Ultra en la primera pasada de tests** (como en
  T07a, ola 2 de la tanda 14): banco de arquitectos para la primera pasada, con los casos
  reales, igual que el de la vuelta.
- **Si es de Lightning:** el experimento de pass@k del ejecutor (1, 2 y 4 en paralelo).

## Durante la corrida
