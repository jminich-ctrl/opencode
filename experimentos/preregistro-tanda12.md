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
