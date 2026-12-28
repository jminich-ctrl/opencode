# Pre-registro — un modelo solo contra los mismos jueces

Escrito el 2026-12-28, antes de la primera corrida. Pausa a [lineas-del-contrato](preregistro-lineas-del-contrato.md), que no llegó a escribir ningún test.

## Por qué

El método entregó 0 de 5 proyectos en las dos rondas de plan a producto. Nunca se midió qué entrega el mismo modelo sin método en esos encargos. Si entrega más,
la etapa de ejecución se rehace partiendo de ahí y cada pieza del método tiene que ganarse el lugar.

## Diseño

- **Encargos y jueces:** gastos (21 chequeos), recetas (12) y turnos, los de la segunda ronda, sin tocar.
- **Modelos:** Lightning 30B y Super VL 120B, por NVIDIA. Tres corridas por modelo y encargo: 18.
- **Corrida:** carpeta con sólo `OBJETIVO.md`. Sesión 1, construir (25 min). Sesión 2, nueva, repasar el encargo frase por frase (20 min). Se juzga después de cada una.
  Sin plan, sin tareas, sin gate, sin tests ajenos. Las dos instrucciones son iguales para los tres encargos.
- **Plataforma:** una sesión que no produjo nada por un error de la API se repite, hasta dos veces, y se informa. Lo demás cuenta como salió.
- Se revisa en los registros que ningún agente haya leído los jueces ni otras corridas. Si pasó, la corrida se anula.

## Lectura, con la nota después de la sesión 2

Se mira la mediana de cada modelo en cada encargo, como parte de los chequeos del juez.

- **90 % o más en dos de tres encargos, con algún modelo:** la ejecución se rehace desde un modelo solo.
- **Menos de 60 % en dos de tres, con los dos modelos:** hace falta partir el trabajo; se conserva la división en tareas.
- **Lo demás:** se rehace alrededor de construir y repasar, y se agrega sólo lo que ataque las fallas que se vean.
- **Modelo:** si Super supera a Lightning por 20 puntos o más en dos encargos, el tamaño del modelo pesa.
- **Repaso:** ayuda si sube la nota en más corridas de las que baja.

## Límites

Son encargos chicos, de una sola persona, y los jueces los escribió Claude. No dice nada de proyectos grandes ni de código que ya existe. Tres corridas muestran sólo
diferencias grandes. Y no es un A/B: el método se corrió una o dos veces por encargo, y su 0 es por no terminar, no por la nota del producto.

## Predicción

Super llega a 90 % en recetas y gastos; Lightning queda entre 60 y 90 %. turnos es el más flojo. El repaso sube la nota en la mitad.

## Registro
- **2026-12-28 07:40.** Arrancan dos tandas a la vez, una por modelo. Cerca de las 08:20 se cortaron: la máquina quedó sin memoria de intercambio y con 400 MB de disco,
  por otro trabajo ajeno a esto.
- **Anuladas por ese corte y se repiten:** lightning-turnos-1, super-gastos-2 (el juez no llegó a dar nota) y super-turnos-2. Ninguna tenía nota.
- **Desvío:** desde acá va una sola corrida a la vez, y cada una espera 1000 MB de disco y 20 % de memoria libre. Las primeras corrieron con la máquina muy cargada: los
  tiempos no se comparan.
- **2026-12-28, con 8 corridas completas: entregar no es tener calidad.** Lo marcó Jose y es cierto: el juez mide si hace lo pedido. Mirando por dentro, sin que cambie ninguna
  nota: turnos de Super (11 de 11) escapa el HTML, avisa el choque y trae 13 tests en verde, pero se ve pelado y deja de contestar con una conexión muda, igual que
  el del método. Lightning no dejó tests en ninguna de las tres que se miraron, y Super tampoco en gastos-1, aunque la instrucción los pide.
  La regla de lectura de arriba no se toca y decide sólo sobre entregar. La calidad necesita su propia medida, escrita antes de comparar.

## Pausa del 2026-12-28, 10:28: sin cerrar

Jose pidió cerrar la sesión. Hay 10 corridas completas de 18. **La regla de lectura no se aplica**: faltan corridas y apareció un defecto del experimento.

| encargo | Super 120B, construir → repasar | Lightning 30B, construir → repasar |
|---|---|---|
| recetas (12) | 12 → 12 · 11 → 12 | 9 → 9 · 11 → 12 |
| gastos (21) | 15 → 15 · 21 → 21 | 17 → 17 · 6 → 12 (las dos sesiones, cortadas por tiempo) |
| turnos (11) | 10 → 11 | 3 → 3 |

**Defecto del experimento, encontrado al cerrar.** La configuración tiene `external_directory: ask`. Cuando el agente quiso usar `/tmp`, OpenCode lo rechazó y, en muchas sesiones, ahí se
terminó, con código 0. La columna `plataforma=ok` no lo ve. En 11 de las 20 sesiones de las corridas completas el rechazo está entre las últimas líneas, y en **8 de los 10 repasos**.
- No se puede decir si el repaso ayuda. Lo que se le dijo a Jose («ayuda poco») queda retirado.
- Las notas de construir también pueden estar por debajo de lo que el modelo haría. No se midió cuánto.
- Antes de seguir: que un rechazo no termine la sesión (carpeta temporal dentro del proyecto o permiso para ella), probado con una sesión corta, y que el
  lanzador marque las sesiones que terminan así. Es un cambio de protocolo: las 18 se corren de nuevo; las de ahora quedan como exploratorias.

**Segundo defecto:** un agente puede dejar su servidor prendido. El de lightning-turnos-1 quedó en el puerto 8081 y lightning-turnos-2 usó el mismo puerto: **lightning-turnos-2 se anula**
(construir dio 1 de 11, el repaso se cortó con la pausa). El lanzador tiene que cerrar lo que quede vivo de cada corrida.

**Dónde está todo:** `../modelo-solo-20261228/` (`corridas/`, `anuladas/`, `resultados.txt`, `resto.sh`). No se borró ninguna corrida.
