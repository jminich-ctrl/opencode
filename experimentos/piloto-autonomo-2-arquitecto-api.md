# Pre-registro — piloto autónomo 2: el arquitecto por API

Escrito y commiteado **antes** de lanzar. El resultado va debajo de «Resultado», en un
commit posterior, aunque contradiga la predicción.

## Por qué hay un piloto 2

El piloto 1 (`piloto-autonomo-2026-12-03.md`) se cortó en G0. El arquitecto de ColabHive
agotó su tope de salida (`limit.output` = 4600 tokens) deliberando, dos veces. El dueño
del repo decidió el 2026-12-03: **el arquitecto va por API**, y el único papel que cambia
es ése. El tester y el ejecutor siguen en `colabhive/f5d76140` (Qwen3-Coder-30B).

## Qué modelos por API hay

No hay credenciales de pago en esta máquina (`opencode auth list`: 0). Los modelos
gratuitos de OpenCode (`opencode/*-free`, más `big-pickle`) no las necesitan. Los medí el
2026-12-03, en serie y con un pedido de 40 líneas:

| Modelo | Respondió | tok/s aprox. | `limit.output` |
|---|---|---:|---:|
| `opencode/nemotron-3.5-super-vl-free` | sí, 14 s | ~105 | 131072 |
| `opencode/hy4-flash-free` | sí, 15 s | ~97 | 65536 |
| `opencode/deepseek-v4.1-flash-free` | sí, 27 s | ~50 | 32000 |
| `opencode/big-pickle` | sí, 25 s | ~49 | 32000 |
| `opencode/mimo-v2.6-flash-free` | sí, 48 s | ~30 | 32000 |
| `opencode/flint-40b-free`, `seaglass-alpha-free` | no, 0 bytes en 150 s | — | — |
| `opencode/tidepool-alpha-free` | error a los 77 s | — | — |

`tok/s` sale de `bytes / 4 / segundos`, incluida la latencia: es una cota inferior. El
techo de salida de cualquiera de los candidatos es al menos 7 veces el del piloto 1.

**Hallazgo del instrumento:** `opencode run` sin `< /dev/null` se queda esperando la
entrada estándar cuando no tiene terminal. Seis llamadas en paralelo dieron 0 bytes en
180 s por eso, y no por los modelos.

## Diseño

1. **Competencia en G0.** Cuatro copias de `catalogo` en `d08764f`, una por candidato:
   nemotron-3.5-super, hy4-flash, deepseek-v4.1-flash y big-pickle. En cada una corre
   `MODELO=opencode/<id> planificar.sh`, en serie y con el presupuesto por omisión.
2. **Elección, fijada ahora:** gana el que deja G0 verde (forma, coherencia y cobertura)
   en menos vueltas, y si empatan, en menos segundos. Si ninguno queda verde, el
   resultado es «G0 rojo con los cuatro» y no hay fase 2.
3. **Ejecución.** En la copia del ganador corre `correr-todo.sh` con
   `AUTONOMO_LOCAL=1` y la suite reservada, sin tocar nada.

## Criterio de cierre

El mismo del piloto 1: plan válido, todas las tareas integradas, gate del tronco verde
con la reservada y `verificar-encargo.py --exigir` 6 de 6, sin edición humana.

## Lo que esto no mide

- Los modelos gratuitos pueden cambiar o desaparecer sin aviso, y el proveedor puede
  usar los pedidos. El proyecto es de juguete y no lleva datos privados.
- Es una corrida por candidato: la elección entre cuatro con k = 1 no ordena a los
  modelos entre sí, sólo elige con qué seguir.

## Predicción

Que **al menos uno** deja G0 verde (70 %): el techo que cortó al piloto 1 desaparece.
Que el piloto **cierra autónomo** completo: 15 %. El cuello pasa a la capa de rutas con
Qwen, que en el piloto anterior no cerró ninguna ruta sola.

## Resultado

Pendiente.
