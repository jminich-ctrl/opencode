# Pre-registro — el mismo método con pi en lugar de OpenCode

Escrito el 2026-12-30, antes de lanzar. Lo pidió Jose. Es **exploratorio**: una corrida por brazo no compara tasas.

- **Encargo:** recetas, desde `58f8d4d` (plan verde, sin código), el mismo punto de partida de la segunda ronda. **Método:** `1f7fce2` en los dos.
- **Brazos:** OpenCode 1.19.6 y pi 1.12.0, éste con un adaptador (`~/pi-nvidia/adaptador`) que contesta a `opencode run`, `run --continue` y `agent list`. El método no cambia.
- **Modelos, iguales:** Ultra 550B escribe los tests y Lightning 30B implementa. Super VL, el de antes, hoy da 404 en NVIDIA: no se compara con las rondas anteriores.
- **Diferencia que no se puede sacar:** OpenCode corre sin acceso fuera del proyecto y pi no tiene ese límite. Se revisa en los registros si pi leyó el juez; si lo hizo, se anula.
- Corren a la vez, así que comparten la cola de NVIDIA. Tope: 8 h.

**Qué se mira:** si termina, tareas integradas, minutos, dónde y por qué frena, y la nota del juez (12).
**Lectura:** si los dos frenan por el gate, el programa que mueve al modelo no era el problema. Si uno termina y el otro no, se mira la causa concreta y se repite tres veces antes de creerlo.
**Predicción:** frenan los dos, o ninguno. Ultra pesa más que el cambio de programa.

## Registro

**2026-12-30, una corrida por brazo.** Ninguno entregó. Se sumó carga a NVIDIA con otras pruebas en paralelo; en pi hubo un corte 429, que el método reintentó bien.

- **OpenCode** (18:31 a 18:40): frenó en la etapa 1, en los tests de T01. Ciclo entre «ningún test cita C4», que es una línea que sólo nombra el archivo, y «sin la implementación no dio rojo sino que no se pudo verificar».
- **pi** (18:31 a 18:56): integró T01; T02 y T03 pasaron el gate. Frenó por T02, contada como roja **con el gate en rc=0**.
- El juez da 0 de 12 en los dos porque no hay producto terminado. No mide calidad.

**Causa del freno en pi: falso rojo del método.** El ejecutor escribió su resumen encima de `.tarea.log`. `correr-tarea.sh:275` abre ese registro con `>`, así que lo que sigue deja bytes nulos (11.939), grep lo trata como binario
y `veredicto` devuelve ROJO. Reproducido aislado: con `>` da ROJO, con `>>` da VERDE. Pasó en los dos intentos de T02. No depende de pi: el registro está dentro de la carpeta en la que escribe el agente.
**Arreglo hecho, en main desde `9f4115f` (2026-12-30):** el registro se vacía y se abre en modo agregar, con sus tests. Falta repetir la corrida con pi: el arreglo está probado con tests, no con un proyecto entero.

**Lectura:** la predicción (frenan los dos) se cumplió, por causas distintas y las dos del método. Con una corrida no se puede decir que pi sea mejor. Pruebas cortadas por pedido de Jose para no cargar más a NVIDIA.

## Segunda corrida, sólo pi (escrito el 2026-12-31, antes de lanzar)

- **Igual que antes:** recetas desde `58f8d4d` y los mismos modelos. **Cambia:** el método es `1a22116` (registro, tope por falta de avance, gate cortado) y el adaptador reintenta 1000 veces en lugar de 5, e informa cada espera. Son varios cambios juntos: si mejora, no se sabe por cuál.
- **Carga:** una sola corrida de esta clave, sin otras pruebas. Sin tope de tiempo total.
- **Qué se mira:** si termina, tareas integradas, minutos, dónde y por qué frena, y la nota del juez (12) sólo si hay producto. Se revisa si pi leyó el juez; si lo hizo, se anula.
- **Lectura:** si entrega, es un caso y no una tasa. Si frena, se busca la causa concreta y se separa si es del método, del modelo o de la plataforma.
- **Predicción:** pasa T02, donde frenó la vez anterior, y frena más adelante por el gate o por las pruebas de uso.
- **Agregado antes de lanzar:** `58f8d4d` traía el gate del 2026-12-27 (`7c8c0ae`), sin tocar. Se reemplazó por el de `1a22116`. La primera corrida usó el viejo: cada proyecto lleva su copia y el método no avisa si quedó atrasada.

### Resultado (2026-12-31, 15:17 a 15:57)

**Llegó al final por primera vez en este encargo, y el producto no sirve.** 4 de 4 tareas integradas, 40 minutos, 133 esperas por NVIDIA que ya no mataron a nadie. 0 de 4 pruebas de uso y **3 de 12 en el juez**. Pi no leyó el juez.

**Causa: el encargo no les llega a los agentes.** `OBJETIVO.md` dice que cada ingrediente es `<cantidad> <unidad> <ingrediente>` (`200 g papas`). El plan y la tarea T01 perdieron ese dato: sólo dicen «fila con menos de tres campos». Los tres pedidos de T01 no traen el formato ni nombran `OBJETIVO.md`, y ningún agente lo abrió. El arquitecto completó el hueco con «separados por coma» y lo anotó como decisión suya. Desde ahí todo fue coherente con el error: 64 tests escritos, gate verde, integración verde.

**Lectura:** es del método, no de la plataforma ni de la capacidad de los modelos. Tests y código salen del mismo contrato, así que un dato perdido ahí no lo ve ningún control hasta las pruebas de uso, que corren al final y no devuelven el trabajo a nadie. Esas pruebas sí lo atraparon.
**Predicción:** cumplida a medias. Pasó T02 y falló en las pruebas de uso, pero no por un control equivocado: el rojo es justo.
**Límite:** una corrida. `/equipo` recibe el encargo entero y entregó 2 de 2 en otros encargos; no es la misma comparación.
