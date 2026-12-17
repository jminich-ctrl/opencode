# Pre-registro: tanda 16 (2026-12-16)

Escrito antes de lanzar. Método congelado en el commit que trae este archivo.

## Qué cambia respecto de la tanda 15

Un arreglo, el de 1c3881e:

- En la vuelta por mutantes, un intento del arquitecto que no cambió nada y trae
  `AI_APICallError` en el log propio de opencode cuenta como corte de plataforma, no como
  [C5v].
- Después de un corte de plataforma o por tiempo, la vuelta alterna entre MiniMax y Super VL
  (`MODELO_ARQ_VUELTA_RESPALDO`).

Todo lo demás, igual que en la 15: MiniMax de objetor, Ultra replicado (U1, U2), Lightning de
ejecutor, juez v2 (`c374228dce641c33`), base `fase3` en `019ba7c`, 3 olas.

## Entorno

La tanda 15 perdió horas porque la Mac se durmió con la tapa cerrada (`pmset -g log`,
«Clamshell Sleep»). Regla: una corrida cuyo intervalo se cruza con un «Sleep» de `pmset -g
log` se anota como contaminada por el entorno. Cuenta para lo que pasó fuera del sueño, pero
no para las predicciones de la vuelta si la vuelta cayó adentro.

## Predicciones

1. En ≥ 2 de cada 3 vueltas por mutantes, algún intento llega a una respuesta del modelo
   (edita el test, o agrega «Sobra:» o una nota).
2. Ninguna vuelta termina en [C5v] con un `AI_APICallError` en el log de opencode de ese
   intento.
3. De las vueltas que llegan a una respuesta, ≥ 1/2 dejan un oráculo nuevo aceptado.
4. Mediana ≥ 3/16, y T07a integrada en ≥ 1 de 6.
5. Objeciones en ≥ 5 de 6 corridas.

## Regla

- **Si se cumplen 1 y 3:** el cuello deja de ser la vuelta. El próximo paso lo decide la
  detención más frecuente: Ultra planificador o primera pasada, banco con los casos reales;
  Lightning, pass@k.
- **Si 1 falla también con Super VL:** NVIDIA no sirve para la vuelta dentro del pipeline.
  Banco de la vuelta con un modelo local (Lightning en 2×3090, cuando haya máquina) o con
  `ARQ_MOTOR=claude` como control, decidido con los datos de esta tanda.
- **Si 4 se cumple:** se sube el alcance a T07b.

## Durante la corrida
