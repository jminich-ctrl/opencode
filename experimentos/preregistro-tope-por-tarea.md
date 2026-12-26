# Pre-registro — ¿qué tope de tiempo por tarea conserva lo que se cerró?

Escrito el 2026-12-26 antes de correr la simulación. Sin modelos: relee los `intentos.csv`.

**Se sabía:** T01 de clasificados-v2 gastó 7,8 h en sus tests y cerró; T04 gastó 24,4 h y no cerró.
No se había sumado el tiempo por tarea en los demás proyectos.

**Unidad:** una tarea de un registro. Su costo es la suma de segundos de agente (tests más
implementación) desde el primer intento hasta su primer VERDE de implementación. Filas repetidas
entre copias de un registro (misma fecha, tarea, etapa y segundos) cuentan una vez. Se excluyen las
filas `humano` y los registros donde ninguna tarea tiene etapa de tests, porque no pasaron por el
pipeline actual; se cuentan aparte.

**Simulación:** topes de 1, 2 y 4 h. Una tarea cerrada se conserva si su costo entra en el tope. Lo
ahorrado es lo gastado por encima del tope en todas las tareas, cerradas o no.

**Regla:** el menor tope que conserve ≥ 90 % de las cerradas. Si ninguno, no hay tope. Con menos de
20 cerradas, **inconcluso**. Se informa también por proyecto.

**Límites:** los segundos registrados pueden incluir sueño de la Mac, y eso infla el costo. Con tope,
el arquitecto y el ejecutor podrían haberse comportado distinto: esto no lo simula.
