# Pre-registro: de un plan verde al producto

Escrito el 2026-12-27, antes de correr ninguna tarea.

## Por qué

El producto entero se frenó tres veces de tres antes de escribir código
([su registro](preregistro-producto-hoy.md)), así que lo que se quería mirar —tests, implementación, gate e
integración con el método de hoy— sigue sin verse. Hay tres planes que el método ya hizo solo y terminaron verdes.
Esto los lleva hasta el final. **No reemplaza al producto que no se entregó ni lo da por bueno:** parte de planes que
salieron verdes, o sea que saltea justo la etapa que falló, y no dice con qué frecuencia el método entrega
desde un encargo.

## Qué se corre

`turnos` (web, Python, SQLite), `recetas` (terminal, Node) y `gastos` (terminal, Python), en ese orden y de a uno, desde
los planes de la ronda 3, con el método congelado en un solo commit y los modelos por omisión, por NVIDIA.

G0 lo hace Claude en el papel de Jose, sin escribir plan, tests ni código: cierra decisiones abiertas en `OBJETIVO.md` y
devuelve con una instrucción, **una sola vez por plan**, lo que un lector del encargo echaría en falta. Las
instrucciones se copian en este registro. Reparos vistos al leer los planes, antes de correr:

- turnos: el encargo pide letra grande, que se lea desde un metro, y la tarea de la página no lo dice ni nombra
  las hojas de estilo del proyecto.
- recetas: tres decisiones abiertas. Se cierran con la opción por omisión del arquitecto (A en las tres).
- gastos: un gasto no guarda entre quiénes se reparte, y sin eso no salen los saldos; quedan dos enunciados viejos
  (T04 y T07) que el método deja a la persona para borrar.

Las tres necesitaron instrucción. Son éstas, congeladas con su huella antes de correr:

> turnos: El encargo pide letra grande y clara, que se lea desde un metro, y la tarea que sirve la página no lo dice ni
> nombra las hojas de estilo del proyecto. Agregalo al contrato de esa tarea.

> recetas: Las decisiones D-01, D-02 y D-03 ya están cerradas en OBJETIVO.md. Bajalas al contrato de las tareas que las
> usan y dejá «Decisiones abiertas» del plan en Ninguna.

> gastos: Un gasto no guarda entre quiénes se reparte, y sin ese dato no se pueden calcular los saldos ni
> recuperarlos al volver a cargar el archivo. Completá los contratos que lo necesitan, para que el dato llegue de punta
> a punta.

Si un plan no vuelve verde de esa única instrucción, no se corre y se cuenta como frenado en el plan: la
instrucción no se reescribe.

## Cómo se juzga

Un juez de uso por proyecto, que usa el producto como una persona, sin mirar tests ni gate. Los de turnos (11
chequeos) y recetas (12) se escribieron para esto; cada uno pasa sus referencias sanas, dos de ellas con otra
forma, y cae con cada rotura sembrada (14 y 14). El de gastos (21) es el de genericidad, sin tocarlo:
calibrado otra vez hoy, da 21 de 21 con la referencia, 19 y 20 con las dos roturas y 0 con el directorio vacío. Está
menos probado que los otros dos. Las huellas de
los tres quedan en `congelado.sha256` antes de correr. El de recetas acepta cualquier formato que ponga cantidad,
unidad e ingrediente en una línea, porque el encargo no lo fija.

El veredicto del método y el del juez se informan por separado. Además, por tarea: horas en tests y en
implementación, vueltas, cortes por tiempo y motivo de cada rojo.

## Qué se hace con cada resultado (fijado ahora)

- **Cierra y pasa el juez:** producto entregado desde un plan verde. Con los tres, se pre-registra otra vez el producto
  desde el encargo. Ninguno sirve para decir una frecuencia.
- **Cierra y falla algún chequeo:** verde falso. Se busca qué etapa lo dejó pasar.
- **Se frena:** se clasifica la causa —método, plan, modelo o plataforma— leyendo los intentos, y se pasa al
  siguiente proyecto. No se relanza ninguno en este registro. El tronco a medias se pasa por el juez sólo para describir
  hasta dónde llegó; nunca cuenta como verde falso ni como entregado.
- **Una causa del método** se arregla sólo si vale para cualquier proyecto, con su test y su mutante, y no se aplica a
  los proyectos que ya corrieron. Los que faltan siguen con el commit congelado.
- **Tope:** 8 h de reloj por proyecto con la máquina despierta. Al llegar se corta y se informa «no terminó».

Un corte de la plataforma que el método no absorbe solo permite seguir desde donde quedó (`metodo correr` de nuevo),
hasta tres veces por proyecto y anotando la hora. Cuenta como corte sólo lo que reconoce `corte_pasajero`
(`scripts/_comun.sh`: 5xx, 429 o conexión caída) y que la máquina se haya dormido o apagado según `pmset -g log`. Un agente
que no respondió a tiempo no es un corte. Seguir no es relanzar: no se rehace ninguna tarea cerrada.

**La suite del commit congelado** corre a la par. Si da un rojo que no es de los tres conocidos y toca algo que estas
corridas usan, lo corrido se anula.

## Revisión de otra familia

Qwen4 35B, 2026-12-27: aceptó con cambios. Se tomaron cuatro: instrucciones congeladas, calibración del juez de gastos,
qué vale un tronco a medias y qué es un corte. No se tomó que firme otro lector: el papel de Jose es de Claude, y
queda dicho. De las dos de código, `grep -F` sí toma varias líneas como varios patrones (hay test y mutante), y el
recorrido entre capas es el mismo con el que juzga el gate.

## Desvíos

**1 (2026-12-27, 10:06, antes de la primera tarea).** `metodo correr` frenó turnos a los segundos: exige una prueba de uso por
requisito y no hay ninguna. En el uso real las escribe el agente `metodo` conversando, antes de planificar; al armar los
proyectos sueltos se salteó ese paso. Se le piden ahora a ese mismo agente, con el modelo por omisión y un pedido igual para los
tres. No cuenta como frenada de turnos: no se lanzó ninguna tarea. Consecuencias: las pruebas se escriben con el plan ya hecho, al revés que en el
uso real, y no pueden cambiar el encargo. Si alguna no pasa la calibración del método después de dos pedidos, el proyecto cuenta como
frenado en las pruebas de uso. El pedido, congelado:

> El encargo ya está en OBJETIVO.md y el plan ya está hecho y aprobado: no los cambies. Falta tu paso 3, una prueba de uso por
> clave en pruebas-de-uso/. Si el programa guarda datos y el contrato no dice cómo elegir dónde, la prueba usa una copia del proyecto en su
> carpeta temporal. Escribilas, corré la verificación, dejalas todas en ✓ y commitealas. No planifiques ni lances nada más.

**Predicción sobre las pruebas de uso de turnos (10:15, antes de la primera tarea).** El agente las escribió en 7 minutos y un
pedido; las 5 pasan la calibración sin producto. Contra el producto sano del juez de turnos, 3 de 5 dan rojo: `cancelar` busca
la ruta `/cancelar/<id>`, que el plan sí fija; `reservar` no sigue la redirección después del POST y `choques` exige la palabra «choque», que ni
el encargo ni el plan piden. Esas dos pueden dar rojo con el producto bien hecho. No se corrigen: quien usa el método no lee ese
bash, y el veredicto del producto lo da el juez aparte. La calibración sin producto sólo ve que la prueba falle, no que un
producto correcto la pueda pasar.

**2 (2026-12-27, 10:32, antes de la primera tarea de gastos).** El juez de gastos ponía siempre `--datos` antes del comando y el
contrato no dice dónde va: habría dado 0 a un producto correcto. Ahora prueba las dos posiciones y juzga con la que ande.
Recalibrado: referencia 21/21, la misma con la opción sólo al final 21/21, rota1 19, rota2 20, vacío 0. Las 6 pruebas de uso de
gastos la ponen al final y pasan contra esa variante; contra la referencia, que la pide adelante, dan rojo las 6. Las 4 de
recetas pasan contra su producto sano.

**3 (10:35).** Los productos sanos de los jueces los escribió quien escribió los jueces. Se piden dos por encargo a un agente que no los vio. Si un
juez reprueba uno que cumple el encargo, se corrige el juez, con motivo y recalibración, sólo si todavía no
juzgó al proyecto.

**Resultado del desvío 3 (10:48, turnos en su primera tarea, sin juzgar todavía).** De los seis productos a ciegas, los jueces
de recetas (12/12 los dos) y gastos (21/21 los dos) no reprueban ninguno. El de turnos reprobaba uno en `cancelar`: tenía un solo formulario con un botón
por turno (`formaction`), y el juez miraba el formulario y no el botón. Corregido; recalibrado: los 5 sanos pasan 11/11, las 14 roturas se detectan, y
dos roturas nuevas sobre ese producto (cancelar que no borra, cancelar que borra los otros) también. Límite: ninguno de los
productos representa la lectura en que «todos» incluye a quien entró después del gasto.

## Resultado

**turnos: no entregado.** 10:14 a 15:42, 5 h 28 min, sin sueño de la máquina ni cortes de plataforma. Frenó en T03 de 4.

| tarea | reloj | arquitecto | ejecutor |
|---|---|---|---|
| T01 | 44 min | aceptado | rojo sólo por mutación · límite de 1200 s · verde |
| T02 | 37 min | aceptado | verde al primero |
| T03 | 4 h 6 min | seis pasadas: tres aceptadas, tres rechazadas | cuatro intentos: rojo por mutación, límite de tiempo, rojo por mutación, límite de tiempo |

El juez, sólo para describir: 0 de 11. Sin T03 ni T04 no hay sitio que arranque.

Causa: **el método**, por dos vías.

1. *El último veredicto de T03 se emitió sobre código que nadie escribió.* Al cortar al ejecutor, el gate que éste había lanzado quedó
   huérfano (OpenCode le da un grupo de procesos propio) y siguió mutando `src/rutas/agenda.py` mientras el runner juzgaba. Visto en vivo:
   gate con ppid 1 desde las 15:40, veredicto a las 15:42, archivo todavía cambiando a las 15:47. El código repuesto pasa sus 17 tests; el juzgado
   daba 404 en los estilos. Arreglado en metodo-dev (933d7f9), no aplicado a estas corridas.
2. *Sin ese defecto también era rojo.* El gate completo sobre el código repuesto, en un clon aparte: todo ✓ menos la mutación (404 de
   rutas desconocidas que ningún test pide, aritmética del CSS). Tardó 11 min 38 s con 57 s de CPU: es espera, no cálculo. El shell del agente corta
   a los 2 o 3 minutos, así que el ejecutor no puede ver terminar ese gate: 14 cortes en los intentos de T03.

Lo que el gate no vio y el producto tiene: la página no ofrece cómo cancelar un turno (ni un botón ni un formulario), porque ni el contrato
ni los tests dicen que tenga que verse; y `hoy_iso` no existe en `_post_reservar`, que falla si se reserva sin fecha.

**recetas: no entregado.** 15:43 a 16:23, 40 min. Frenó en T01 de 4, con el código terminado. El juez, sólo para describir: 0 de 12.

Causa: **el método**, y nada más. El plan escribió `` `Archivo: tests/datos_recetas.test.js` `` con el rótulo adentro de las comillas. El control del plan
lo pasó con un aviso, y el gate leyó como ruta «Archivo:». Fue el único rojo del segundo intento. Las cuatro tareas tienen esa forma, así que ninguna
podía cerrar. Par discriminante, sobre el mismo código en un clon: gate congelado, rojo; gate de 5fab2de, verde con 12 tests.

En el primer intento el ejecutor quiso corregir el enunciado, quedó fuera de alcance y **se agregó el permiso en su propio «Archivos que podés tocar»**.
El paso 2 lo aprobó («todo dentro del alcance declarado»), porque leía el campo del árbol. Lo frenó de rebote el paso 4. Es un verde falso
del alcance que existía desde siempre; arreglado en 5fab2de.

Un arreglo más que salió de turnos (8410156): el cruce del contrato rechazó un test correcto por claves de un dict del propio test.

**Carga de la máquina:** durante recetas corrió otro programa del usuario (carga 17 a 31 en 8 núcleos). No cambió ningún veredicto de recetas; los
topes de tiempo no llegaron a cortar.

**gastos: no entregado.** 16:24 a 16:56, 32 min. Frenó escribiendo los tests de T04a, en la etapa 1 de 5; T01 tenía los suyos aceptados y ninguna tarea llegó
al ejecutor. El producto no existe: no hay nada que juzgar.

Causa: **el método**. El pedido al arquitecto dice que su implementación de referencia «es sólo para validarte: no se entrega», y dos veces seguidas la
escribió, probó con ella (12 tests en verde) y la borró, citando esa frase. El método la necesita para validar los tests. Además informó otro motivo,
«importa paquetes que los requirements no declaran: src», porque sin ella no existe `src/`: el reintento no podía saber qué corregir. El primer rechazo
había sido por crear dos `__init__.py`. Las dos cosas ya habían pasado en turnos T03.

## Cierre

**0 de 3 entregados, y los tres frenaron por el método.** Ninguno por el plan ni por falta de capacidad del modelo, y ninguno por la plataforma. No hubo verdes falsos de
producto, porque no hubo producto terminado: esta medición no dice nada de la calidad de lo que el método entregaría.

| proyecto | dónde frenó | causa |
|---|---|---|
| turnos | T03 de 4, ejecutor | gate huérfano que mutaba lo juzgado; mutación que el ejecutor no llega a ver |
| recetas | T01 de 4, ejecutor | dos lectores de la misma línea que no coinciden |
| gastos | T04a de 9, arquitecto | instrucción que pide borrar lo que después se exige |

La etapa que preocupaba (planes que no salían) está resuelta para estos tres; lo que sigue son defectos de la ejecución que ningún test
del método había visto, porque los tests usan agentes falsos que hacen lo que el autor del test esperaba.
