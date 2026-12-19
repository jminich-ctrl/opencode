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

### Ola 1: la Mac durmió la mayor parte de la corrida

`pmset -g log`: dormida el 17/12 de 00:02 a 11:00 (con un despertar breve a las 07:05) y del
17/12 16:26 al 18/12 09:10. Las dos corridas arrancaron el 17/12 a la mañana, así que las dos
quedan contaminadas por el entorno según la regla.

**U2: se frenó en T05 durante la vuelta (78 639 s, casi todos dormida).**
- 12 intentos en la vuelta. El respaldo funcionó como está escrito: después de cada corte
  alternó MiniMax ↔ Super VL (↻ en el log).
- El único intento con la máquina despierta y la API respondiendo fue el de Super VL a las
  16:16. **Llegó al modelo:** leyó el enunciado, el código, el test y el gate, y cerró con
  «Mi trabajo es escribir la implementación en `src/datos.py`». Entendió la vuelta como
  implementación, no tocó el test y dio [C5v]: es un rojo correcto del modelo.
- El último intento (09:23) también llegó al modelo después del despertar y dio [C5v] otra
  vez. Eso cortó la tarea como ciclo.
- Para la predicción 1 cuenta 1 vuelta, que llegó al modelo; para la 3, el oráculo no se
  aceptó. La predicción 2 se cumple (ningún [C5v] con error de la API sin cambios).

**U1: sigue corriendo.** Integró T05, T06a y T06b. T05 necesitó la primera pasada de tests
con 5 rojos antes del verde; T06a y T06b salieron al primer intento. Está en la primera
pasada de T07a con Ultra; los cortes por «Cannot connect» caen en la ventana de sueño.

**U1 terminó: 5/16, frenada en T07a durante la vuelta (83 421 s, con los mismos sueños).**
Integró T05, T06a y T06b, y la primera pasada de T07a (búsqueda) se aceptó. En la vuelta,
MiniMax se cortó por tiempo y el respaldo pasó a Super VL. **Super VL llegó a responder las
dos veces** con la máquina despierta, no cambió el test ni agregó «Sobra:», y [C5v] cortó la
tarea como punto muerto. Van 2 de 2 vueltas que llegaron al modelo (predicción 1 por ahora
se cumple) y 0 de 2 que dejaron un oráculo nuevo (la predicción 3 va 0/2).

**U1: 5/16 en el juez; se frenó en T07a durante la vuelta (83 421 s; la Mac despertó a las 09:10).**
- Integró T05, T06a y T06b. En T07a, Ultra pasó la primera pasada de tests (corrigió
  `tests/test_web_catalogo.py` y lo anotó en sus decisiones), y es la primera vez que pasa en
  T07a. Lightning implementó, el gate dio rojo por mutantes vivos en `src/vistas.py` (las
  `<option>` del filtro) y vino la vuelta.
- Vuelta con la máquina despierta: MiniMax de 09:20 a 10:19, cortado por tiempo. Después dos
  intentos de Super VL (10:26 y 10:43): leyeron el enunciado, los tests, el código y el gate,
  corrieron `git status` y la suite, y terminaron sin editar nada y sin respuesta final. El
  log de opencode no tiene ningún ERROR: el último stream empieza 9 s antes del fin. Es
  el modelo que corta su turno, no la plataforma: [C5v] dos veces, punto muerto.
- Comparación con el banco: es el mismo `escribir-tests.sh` con `REESCRIBIR_TESTS=1`. Ahí
  MiniMax también se cortó por tiempo dos veces en A y resolvió en el tercer intento. Dentro
  de la tanda nunca tuvo un intento limpio. Super VL en el pipeline: 4 intentos que llegaron
  al modelo (U2 16:16, U2 09:23, U1 10:26 y 10:43); ninguno tocó el test.

### Ola 2

**U2: se frenó en T05, en la etapa del ejecutor (18 500 s, de 11:00 a 15:53; sin sueño: el último fue de 08:54 a 09:10).**
- El arquitecto (Ultra) se cortó por tiempo cinco veces seguidas antes de pasar la primera pasada
  de tests de T05. Esa tarde Ultra también se cortó dos veces en la G2 del plan de
  reconsideración (~960 s de lectura): lentitud de NVIDIA con Ultra, no del método.
- Lightning implementó; el primer gate dio rojo, y en el último reintento Lightning no respondió
  en el límite total de 1200 s: `⊘ la herramienta falló y el gate no pudo juzgar`. Se acabaron
  los reintentos y la etapa se detuvo. No hubo vuelta al arquitecto: la predicción 1 no suma ni
  resta en esta corrida.
- Freno de plataforma con la máquina despierta: la corrida es válida para la regla de entorno y
  cuenta como freno (c) de modelo/plataforma, no del método.

**U1: se frenó en T06a, en la vuelta al arquitecto por mutantes (31 725 s, de 10:45 a 19:33; sin sueño).**
- T05 pasó primero por cinco cortes de Ultra y después por la vuelta 1 (MiniMax): quedó integrada,
  la primera vez en esta tanda que la vuelta por mutantes deja pasar una tarea.
- T06a: Lightning implementó, el gate la frenó dos veces por lo mismo (sólo mutantes vivos) →
  punto muerto → vuelta al arquitecto. En esa vuelta, 7 intentos no llegaron al modelo (↻ alterna
  MiniMax / Super VL) y los que sí llegaron —Super VL— no cambiaron el test ni anotaron «Sobra:»
  (5 rojos «no cambiaste»). Se detuvo con «decide una persona».
- Juez sobre lo integrado: 2/16, el mismo de U2 y el piso del plan. T05 no tiene requisitos
  propios en el mapa (`mapa-final.json`), así que integrarla no mueve el juez.
- Lectura: es exactamente la unidad que la fase 0 encontró (T06a frenada sólo por la mutación) y
  la que la fase 2 pone a prueba. El freno mezcla dos cosas: plataforma (los 7 intentos que no
  llegaron) y el arquitecto que llegó sin cambiar nada. Cuenta como freno del método en la vuelta,
  con la plataforma anotada.

### Ola 3 (sin sueño: el último fue el 18/12 de 08:54 a 09:10)

**G0:** en las dos corridas el objetor no devolvió nada (MiniMax y su respaldo Kimi, «no devolvió
nada»), `objetar rc=2`: ⊘ y el plan siguió sin objeciones. Plataforma.

**U1: 9/16, se frenó en T08b, la última tarea, durante la vuelta (20 348 s).** Integró T05, T06a,
T06b, T07a, T07b y T08a, todas con gate VERDE sin vuelta: la primera corrida de la serie que llega
a T08b. En T08b, mutantes vivos → vuelta: varios intentos no llegaron al modelo (cortes por
inactividad, ↻ MiniMax / Super VL) y los que llegaron no cambiaron `tests/test_web_ficha.py` ni
anotaron «Sobra:» → punto muerto.

**U2: 3/16, se frenó en T06b durante la vuelta (18 421 s).** Integró T05 y T06a; en T06b, el mismo
cierre: la vuelta llegó al modelo y no cambió el test.

## Cierre de la tanda 16 (2026-12-19)

Juez sobre lo integrado: 5, 2 · 2, 2 · 9, 3 (ola · U1, U2). La ola 1 está contaminada por el sueño
(regla de entorno); sin ella las conclusiones no cambian y se dan las dos cuentas donde difieren.

| # | predicción | resultado | |
|---|---|---|---|
| 1 | ≥ 2/3 de las vueltas llegan a una respuesta del modelo | 6 de 6 vueltas (4 de 4 sin la ola 1); el último intento de cada una llegó | ✓ |
| 2 | ninguna vuelta cierra en [C5v] con `AI_APICallError` | 0 en los logs de las vueltas | ✓ |
| 3 | de las que llegan, ≥ 1/2 dejan un oráculo nuevo aceptado | 1 de 6 (T05 de ola 2 U1); 1 de 4 sin la ola 1 | ✗ |
| 4 | mediana ≥ 3/16 y T07a integrada en ≥ 1 de 6 | mediana 2,5 (2,5 sin la ola 1); T07a en 1 (ola 3 U1) | ✗ |
| 5 | objeciones en ≥ 5 de 6 | 4 de 6 (la ola 3, ⊘ de plataforma en las dos) | ✗ |

**Regla:** se cumple 1 y no 3, así que ninguna fila escrita dispara: no es «el cuello deja de ser
la vuelta» ni «NVIDIA no sirve para la vuelta». La lectura que queda es la tercera, que la regla no
había previsto: **la vuelta llega al modelo y el modelo no cambia el test.** En 5 de las 6 vueltas el
arquitecto respondió sin tocar el oráculo, y cada una terminó en punto muerto con la tarea afuera.
Todas las detenciones de la serie con la máquina despierta, menos una de plataforma (ola 2 U2), son
la vuelta por mutantes.

Eso no se arregla con otro modelo en la vuelta dentro de esta tanda: es la pregunta de la fase 2
del plan de reconsideración (`preregistro-fase2.md`), que pone a prueba exactamente quitarle a la
mutación el poder de frenar. La fase 2 arrancó al cerrar esta tanda (ola 1, A en U1, método
`ccb07ff`).
