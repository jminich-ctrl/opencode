# Pre-registro: un producto entero con el método de hoy

Escrito el 2026-12-27, antes de planificar y antes de lanzar ningún agente.

## Por qué esto y no comparar ejecutores

El plan decía comparar Lightning con Qwen4 35B sobre tests ya aceptados. Antes de correrlo se contó
el archivo (`experimentos/techo_del_ejecutor.py`): de 146 tareas que llegaron al gate, 101 cerraron,
27 quedaron en mutantes vivos y 14 porque el código no pasa los tests. Escribir tests llevó 139 h e
implementar 39 h.

- **Potencia:** con un rival perfecto en esas 14 y sin una sola regresión, la prueba de signo (5 a 0,
  un lado, 5 %) lo detecta el 7 % de las veces con 24 pares, el 49 % con 48 y el 96 % con 96.
  Por eso no se corre. No quiere decir que Lightning sea el mejor.
- **Límites de la cuenta:** los 14 no están atribuidos (alguno puede ser un test mal escrito); 30 tareas
  no llegaron al ejecutor y no están en los 146; el archivo es sobre todo de arquitectos que ya se cambiaron,
  así que no dice cómo anda el método de hoy. Eso es lo que falta saber.

## Qué se corre

Un proyecto nuevo, de cero, con el encargo congelado (el de clasificados-v2 más el requisito `validar`,
la interfaz web y el aspecto): `metodo planificar` y `metodo correr` con los valores por omisión,
por NVIDIA, desde un worktree congelado de main. clasificados-v2 no se toca. Los papeles de «persona»
los hace Claude; no escribe plan, tests ni código, y cada intervención se anota.

## Cómo se juzga

`juez_uso.py`, escrito, calibrado (una referencia sana pasa entera; 13 roturas, cada una hace caer su
chequeo) y congelado antes de correr. Usa el sitio por HTTP, sin mirar tests ni gate. Decide sobre 12
chequeos; el de la ruta inexistente es informativo porque el encargo no lo pide. Aparte, capturas en
1280 y 390 px, en los dos temas, que mira Claude: es una opinión y se informa como tal.

Hashes (sha256): `8d6ddbd0508b` juez_uso.py · `a24d2678a5f1` calibrar.py · `b46d33a1fa79` sano/src/servidor.py · `c53e0559faf5` ../OBJETIVO.md.

## Qué se anota por tarea

Horas en tests y en implementación, cortes por tiempo con la máquina despierta, vueltas, y cada rojo sólo
por mutantes de la tarea que sirve la página, juzgado además con el juez de uso.

## Qué se hace con cada resultado (fijado ahora)

- **Termina y pasa los 12:** el paso siguiente es un segundo producto distinto (usuario-1).
- **Termina y falla alguno:** es un verde falso. Se busca qué etapa lo dejó pasar.
- **Se frena:** se clasifica la causa. Se arregla sólo si el arreglo vale para cualquier proyecto; si
  no, se informa. Un relanzamiento por arreglo, y dos en total.
- **Cortes en 1 de cada 4 intentos de tests o más:** se define qué pasa al llegar al tope por tarea
  antes de seguir.
- **Dos rojos o más sólo por mutantes sobre un producto que pasa el juez:** se pre-registra un cambio
  a la mutación. No se cambia con esto.
- **Tope:** 12 h de reloj con la máquina despierta. Al llegar, se informa como «no terminó».

Es un solo producto: describe, no compara, y ningún valor por omisión cambia por esta corrida.

## Revisión de otra familia

Qwen4 35B, 2026-12-27: aceptó con cambios. Se tomaron la potencia calculada para este diseño, los
límites de la cuenta y los criterios escritos antes. No es cierto que los números se contradigan (31
rechazos de 66 contra 27 de 146): unos cuentan implementaciones y los otros tareas. No se recalcula el
techo por arquitecto vigente: casi no hay datos.

## Qué pasó

**Primera corrida (2026-12-27, 03:05 a 03:22, `baf5962`): frenada en el primer paso.** El arquitecto no
declaró el corredor de tests en 3 intentos; no hubo plan ni código.

- Primera hipótesis, el pedido contradecía al verificador («no toques ningún otro archivo»). Medida con 3 y
  3 corridas: 2 de 3 con el pedido viejo y 2 de 3 con el nuevo. No era toda la causa. El arreglo se queda.
- El paso entero salió 4 de 7 veces, entre 9 y 18 minutos. Arreglo general: el arquitecto elige primero de una
  biblioteca de corredores ya resueltos, o «ninguno», y el elegido pasa por el mismo verificador.
- Elección con el modelo real, 12 encargos con la respuesta fijada antes: 12 de 12, ninguna equivocada (5 en
  la biblioteca, 7 «ninguno»). Encargos cortos y una corrida de cada uno: no dice cómo anda con uno ambiguo.
- G2 de Qwen: rechazo. Confirmado con su test y arreglado: el paso borraba lo que la persona tenía sin
  commitear fuera de scripts/ y tests/ (estaba en main), y también el log. De ahí salió otro: con el proyecto en
  un subdirectorio el corredor no se commiteaba. No aplican: tests sin seguir de la persona (el paso exige
  tests/ limpio), el corredor que se cuelga (ya corrió con límite) y árboles que copian afuera (lo fija un test).

Es el primero de los dos relanzamientos.

**Desvío, escrito antes de relanzar:** la segunda corrida planifica desde `d8685b5` mientras corre la suite
completa sobre ese mismo commit, en vez de esperar a que esté en main. Si la suite da un rojo que no es de los
tres conocidos, la corrida se anula.

**Segunda corrida (04:10 a 04:40, `d8685b5`): plan rojo después de 8 vueltas; no hubo código.** El corredor de
tests salió a la primera. Los tres rojos finales eran falsos y de una sola causa: el método leía una sola letra en
el identificador, y el arquitecto había partido T01c en T01ca, T01cb y T01cc. Antes, siete vueltas mostraron «no lo
declara el contrato de ninguna tarea» por una `app` WSGI, que no tiene `def`. Arreglado en `7c8c0ae`. El mismo
plan, juzgado de nuevo sin tocarlo, da un solo rojo y es verdadero: tres tareas comparten archivo de test.

**Antes del segundo y último relanzamiento**, tres planes de otros encargos (regla escrita antes en
`producto-hoy-20261227/planes/regla.md`): se relanza cuando ninguno termina rojo por un rojo falso.

- **Ronda 1** (`7c8c0ae`): recetas verde; gastos rojo por un falso (un orden que era un ciclo); turnos murió por una
  ruta mal tipeada. Cinco arreglos en `a94e18b`.
- **Ronda 2** (`a94e18b`): ningún plan. Los lancé de a tres y NVIDIA cortó por exceso de pedidos; el método cobraba
  el corte como intento. Arreglo en `a0c769d`. Cuenta como gastada.
- **Ronda 3** (`2dae69d`, de a uno): los tres verdes, con 5 objeciones respondidas cada uno, las 15 aceptadas. Se cumple
  la regla. gastos 66 min (32 de ellos esperando a dos objetores que no contestaron), recetas 47, turnos 64.

Que terminen verdes no quiere decir que no hubo rojos falsos: gastos cargó uno tres vueltas seguidas. Un servicio que
parte de otro servicio «no usaba datos», y el arquitecto lo resolvió mudando el cálculo a la capa de datos: verde, con
peor diseño. El motor que juzga el código acepta llegar a través de otro módulo; el chequeo del plan, no. Se
arregla para después; esta corrida va con `2dae69d` congelado.

**Tercera corrida (2026-12-27, 09:06 a 09:20, `2dae69d`): plan rojo después de 4 vueltas; no hubo código.** Era el
segundo y último relanzamiento. Quedaron dos rojos:

- «Plantillas sin completar» por `<title>`, `<meta charset>` y `<html lang>`: falso y nuestro. El pedido de diseño
  del método trae esas etiquetas sin comillas; el arquitecto las copió al contrato, como se le pide, y el
  validador las leyó como marcadores.
- La clave `persistencia`, que no está en la tabla: verdadero. Se imprimió en las cuatro vueltas y no se pidió
  nunca: el planificador insiste con el primero de la lista, y si no cede se rinde con los demás sin pedir.

Los tres planes previos no lo vieron. El de turnos también es web y recibió el mismo pedido, pero en la única
ronda que sirvió su arquitecto no copió las etiquetas al contrato (o sea que tampoco cumplió el pedido, y ningún juez lo
notó). Un plan verde de cada encargo no alcanza para decir que el rojo falso no está.

## Resultado

**Se frenó, tres veces de tres, antes de escribir código.** El método de hoy no entregó este producto. La causa
fue distinta cada vez —declarar el corredor, identificadores de varias letras, el pedido de diseño contra el
validador— y las tres son del método, no del modelo. El juez de uso no llegó a correr: de los tests, la
implementación, la mutación y los cortes por tarea, que es lo que se quería mirar, esto no dice nada.

Se agotaron los dos relanzamientos y no se agrega otro acá. Lo que siga lleva su propio pre-registro.
