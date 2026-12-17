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

### Ola 1, U1: 0/16, se frenó en T05 durante la vuelta por mutantes (58 min)

- G0: MiniMax dejó 5 objeciones y Ultra aceptó las 5. El plan validó en una vuelta (396 s).
- T05: Ultra escribió los tests en la primera pasada. Lightning implementó dos veces y el gate
  dio rojo las dos por lo mismo: sobreviven mutantes en `src/datos.py`, en el `UPDATE avisos
  SET categoria = 'otros'` de la migración. Es la primera vuelta por mutantes que corre con
  MiniMax como arquitecto.
- La vuelta falló dos veces con [C5v]: MiniMax no tocó el test ni agregó «Sobra:». Sus dos
  transcripts muestran sólo lecturas (AGENTS.md, la tarea, el test, `scripts/gate.sh`) y
  ninguna edición ni respuesta final. El log de opencode del segundo intento tiene un
  `AI_APICallError: Too Many Requests` a los 58 s, y su último stream empieza a las 18:18:43
  y no devuelve nada antes del fin del intento (18:23:55). U2 corría en paralelo con la misma
  clave.
- Clase: (c) del arquitecto de la vuelta, con la plataforma como causa probable, sin poder
  separarlas con estos logs. Cuenta contra la predicción 3 tal como está escrita.
- Lo que muestra del método: el mensaje de [C5v] («no cambiaste…») acusa al modelo de no
  hacer el trabajo, cuando el agente no llegó a responder. Es un rojo que acusa al sujeto
  equivocado. Candidato para después de la tanda, no ahora (el método está congelado): que
  un intento sin respuesta final o con error de la API se informe como «no respondió» y pase
  al modelo siguiente, en vez de contar para el punto muerto.

### Ola 1, U2: 2/16 en el juez, T05 integrada; se frenó en T06a durante la vuelta (5,5 h)

- G0: MiniMax dejó 5 objeciones y Ultra aceptó las 5.
- T05: los tests de Ultra pasaron, el gate de Lightning dio verde y T05 se integró sin vuelta.
  El juez da 2/16 porque T05 es la capa de datos, sin ningún requisito visible.
- T06a: Ultra escribió los tests y Lightning implementó dos veces. El gate dio rojo las dos
  por mutantes vivos y la tarea pasó a la vuelta con MiniMax. Hubo 11 intentos:
  - cortes por tiempo y tres 504 de la plataforma, que el método ya clasifica como cortes y
    que no cuentan contra la tarea;
  - en el log de opencode, `Too Many Requests` y `content safety screening is temporarily
    unavailable`;
  - de los intentos que llegaron a correr, uno no escribió la referencia y dos dieron [C5v]
    sin cambios. El segundo [C5v] cortó la tarea como ciclo.
- Clase: (c) de la vuelta con la plataforma degradada. Todas las vueltas de la ola se
  hicieron con un solo modelo, y la mayoría de sus intentos no llegaron a una respuesta.
- La ola 2 sigue corriendo con el método congelado. El arreglo (detectar el error de la API
  en el log propio de opencode y pasar al modelo de respaldo) se hace aparte, en `main`, y
  no entra en esta tanda.

### Ola 2: la Mac se durmió con la tapa cerrada (dato de entorno, no de los modelos)

`pmset -g log` registra «Clamshell Sleep» del 15/12 21:19 al 16/12 07:24 y del 16/12 13:42 al
21:53. `caffeinate -i` no impide ese sueño. La ola 1 (15/12, 14:24–20:15) no tuvo ninguno,
así que sus 429 y 504 son de la plataforma.

- Ola 2, U1: G0 rojo a las 20:42, antes de dormir, así que es válido. En las dos vueltas
  Ultra escribió T05, T06a, T06b, T07a, T07b y otras sin las líneas **Estado:**,
  **Depende de:** ni **Archivos que podés tocar:**. Clase (c) del planificador. El objetor
  dejó 5 objeciones.
- Ola 2, U2: integró T05, T06a y T06b sin vuelta, la mejor corrida de las dos tandas hasta
  acá. Lightning implementó T07a y el gate dio rojo dos veces por mutantes vivos. La vuelta
  con MiniMax tuvo cortes por tiempo y «Cannot connect to API»: 12 cortes de plataforma de
  12. Los que caen en las ventanas de sueño no son de la plataforma ni del modelo. Esta
  vuelta NO cuenta para las predicciones 2 y 3.
- Para el método, después de la tanda: un corte cuyo intento cruza un sueño de la máquina
  no debería gastar el presupuesto de cortes. Se puede detectar comparando el reloj de
  pared con el tiempo de proceso, o leyendo `pmset -g log` en macOS.

## Cierre (2026-12-16)

La tanda se cortó después de la ola 2. La ola 3 había arrancado y se anuló sin que llegara a
nada (`anuladas/ola3`). Motivos: el método congelado no tiene respaldo para la vuelta, en las
cuatro corridas no hubo ninguna vuelta en que MiniMax llegara a responder, y el arreglo
(1c3881e) ya está en `main`. Una ola más con el método viejo sólo repetía el mismo cuello.

| corrida | juez | integradas | se frenó en | clase |
|---|---|---|---|---|
| ola 1 U1 | 2/16 | — | T05, vuelta (MiniMax, 429) | (c) vuelta, plataforma |
| ola 1 U2 | 2/16 | T05 | T06a, vuelta (MiniMax, 11 intentos: tiempo, 504, 429) | (c) vuelta, plataforma |
| ola 2 U1 | 2/16 | — | G0: tareas sin cabeceras (Ultra) | (c) planificador |
| ola 2 U2 | 5/16 | T05, T06a, T06b | T07a, vuelta (MiniMax, 13 cortes; dos sueños de la Mac) | (c) vuelta, plataforma y entorno |

Predicciones:

1. Objeciones en ≥ 5 de 6: hubo objeciones en 4 de 4 corridas, 5 en cada una. **Se cumple en
   lo que corrió**, con 4 corridas y no 6.
2. MiniMax resuelve ≥ 2/3 de las vueltas: **no evaluable.** En ninguna de las 3 vueltas
   llegó a responder. Como papel dentro del pipeline, MiniMax por NVIDIA no anduvo.
3. Ninguna (c) del arquitecto en la vuelta: **refutada**, 3 de 3 vueltas, por la plataforma
   (y en una, también por el entorno).
4. Mediana ≥ 3/16 y T06b en ≥ 2: **refutada.** Mediana 2/16 y T06b integrada en 1 de 4.
5. Ningún frenazo por [C4b] en la sección del plan ni por `pruebas-de-uso/`: **se cumple**
   (0 de 4).

Regla: como 1 y 4 no se cumplen juntas, no se sube el alcance. La detención más frecuente no
fue Ultra en la primera pasada ni Lightning: fue la vuelta que no llega al modelo, 3 de 4.
Ninguna de las dos ramas de la regla dispara. Lo que corresponde es medir el respaldo
(1c3881e): tanda 16, `experimentos/preregistro-tanda16.md`.

Datos sueltos para después: ola 2 U2 integró T06a y T06b sin vuelta, y es la primera corrida
con «enlace Publicar», CSS y precio formateado en el juez. El G0 rojo de ola 2 U1 (tareas sin
cabeceras después de dos vueltas) es un modo de falla de Ultra planificador que no había
aparecido desde la tanda 11.
