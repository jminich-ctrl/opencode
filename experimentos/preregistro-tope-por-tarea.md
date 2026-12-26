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

## Resultado (2026-12-26)

`tope_por_tarea.py` leyó 234 registros: 387 tareas con pipeline, 126 cerradas, 295,6 h de agente.

| tope | cerradas que conserva | horas que ahorra |
|---|---|---|
| 1 h | 117/126 (93 %) | 143,5 |
| 2 h | 119/126 (94 %) | 109,3 |
| 4 h | 121/126 (96 %) | 65,4 |

**Por la regla: 1 h.** Lo que hay que leer con ese número:

- 35,4 h de las ahorradas son de bancos que sólo miden una etapa y no podían cerrar ninguna tarea.
  Sin ellos, el ahorro es de unas 108 h.
- **Un tope que sólo corta no entrega nada.** En clasificados-v2 conserva 1 de 3 tareas cerradas: T01
  tardó 7,8 h, y de ella dependían las demás. El promedio lo dominan proyectos chicos que cierran
  rápido. Lo que falta definir y medir es qué pasa al llegar al tope (cambiar de modelo, partir la
  tarea, volver al plan).
- Casi todas las tareas son de un solo producto, el catálogo, repetido en tandas y bancos.
- La simulación no dice cómo se habrían portado los agentes con el tope puesto.

El tope no se implementa con esto. Entra como variable del A/B que siga.
