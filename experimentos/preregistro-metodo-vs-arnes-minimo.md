# Pre-registro — el método completo contra un arnés mínimo

Escrito el 2026-12-03. Es el pendiente que `HANDOFF.md` §6 llama «el más importante»: el
único arreglo con señal repetida fue partir el plan (`MEDICION.md:1061`), y el aparato del
gate todavía no mostró su delta contra un arnés desnudo. Este archivo fija el diseño
**antes** de construir el brazo mínimo y antes de correr nada. Lo que cambie después de
este commit se escribe como desvío, con fecha y motivo.

## Estado

**No se puede correr todavía.** Le faltan tres cosas, y la primera no la puede hacer un
agente:

1. **El juez reservado, escrito por una persona y fuera del repo.** Si lo escribe un
   agente del método, el juez comparte sesgos con uno de los brazos. Hoy existe
   `reservados-catalogo-respaldo` (4 tests de composición) y las pruebas de uso HTTP del
   encargo, pero las dos se escribieron dentro del mismo proceso que se quiere medir.
2. El brazo mínimo como script (`experimentos/arnes_minimo.sh`), descrito abajo.
3. Presupuesto de cómputo aprobado: son 2 × k corridas completas.

## Pregunta

Con los mismos modelos, el mismo encargo y el mismo plan, ¿el gate completo del método
entrega más requisitos aceptados por un juez externo que un arnés de tres chequeos?

## Brazos

Los dos arrancan del mismo commit del proyecto, con el **mismo `PLAN.md` y los mismos
enunciados**, congelados antes de la primera corrida. Así se aísla el gate y no el plan.

| | Método completo (M) | Arnés mínimo (A) |
|---|---|---|
| Tests de cada tarea | `escribir-tests.sh` con sus chequeos | el mismo agente escribe tests e implementación en una corrida |
| Veredicto de la tarea | `scripts/gate.sh`, los 8 pasos | `pytest` verde + `ruff check` sin errores + `git diff --name-only` ⊆ archivos permitidos |
| Reintentos | `REINTENTOS=2`, con motivo | 2, con la salida del chequeo que falló |
| Integración | `correr-todo.sh` | merge de la rama si los tres chequeos dan verde |

Mismos roles y modelos en los dos brazos, los de `~/.config/opencode/opencode.json` al
momento de correr, registrados por su huella (`huella_instrumento`).

## Unidad, juez y métrica

- **Unidad:** una corrida completa del encargo, de la primera tarea pendiente al cierre.
- **Juez:** la suite reservada de la persona (punto 1 de «Estado») más
  `verificar-encargo.py --exigir`. Corre una sola vez por corrida, al final, sobre el
  tronco integrado, y ningún brazo la ve antes.
- **Métrica primaria:** requisitos del encargo aceptados por el juez, de 0 a R.
- **Secundarias:** horas de agente por requisito aceptado; tareas integradas que el juez
  después rechaza (el falso verde de cada brazo); intervenciones humanas (tiene que ser 0
  en los dos).

## Tamaño y decisión

El repo ya midió cuánto ruido hay entre corridas: una regla de decisión del arquitecto
(«+1 tarea de 4») da **36,5 % de falso positivo comparando un modelo consigo mismo**
(`experimentos/modelos-por-papel.md:222`). Por eso una corrida por brazo no decide
nada. Se fija **k = 5 corridas por brazo**, alternadas M, A, M, A… para que la deriva de
la plataforma caiga pareja.

Regla de decisión, fijada ahora:

- **El gate suma** si la mediana de requisitos aceptados de M supera a la de A en al
  menos 2 requisitos y una prueba de permutación exacta sobre las 10 corridas da
  p < 0,05.
- **El gate no suma** si la diferencia de medianas es ≤ 0 y las horas por requisito de M
  son mayores que las de A.
- **Cualquier otro resultado es ⊘**: se publica como tal, sin agrandar k para buscar
  significancia.

Con k = 5 la prueba sólo puede detectar efectos grandes: es un límite declarado, no un
defecto a esconder.

## Qué invalida una corrida

Una corrida se anula y se repite sólo por causas que no son de ningún brazo, y cada
anulación se publica: caída de la plataforma con la sonda en rojo, edición de `scripts/`
en vuelo (`instrumento_se_movio`), o intervención humana. Un rojo del modelo **no** anula
nada: es el dato.

## Predicción

Antes de construir nada: espero ⊘. M va a aceptar más requisitos en las tareas de
rutas, porque la mutación y el cruce de contrato atrapan tests flojos que el arnés mínimo
deja pasar, pero a un costo de horas que puede igualar el beneficio. Probabilidad que le
asigno a «el gate suma» con k = 5: 30 %.

## Desvío del 2026-12-05, antes de correr nada

Decidido por el usuario el 2026-12-05, después de una revisión con tres agentes
independientes: el método se congela en `82b8893` (T33) y esta comparación pasa a ser lo
siguiente.

1. **El brazo A existe:** `experimentos/arnes_minimo.sh`. Lo probé con un agente falso: una
   tarea verde se integra y se marca hecha, y una que toca un archivo de fuera queda sin
   integrar. Con modelos no se corrió todavía.
2. **`ruff` se reemplaza por `python3 -m compileall`.** `ruff` no está instalado, y agregar
   una dependencia para el brazo que se supone mínimo cambiaría lo que se mide. Lo que se
   pierde es el lint de estilo, que los dos brazos ignoran por igual en el juez.
3. **Un tercer brazo, de techo (L):** el arnés mínimo con `MODELO=openai/gpt-6-luna` como
   agente. Sin techo, un empate de M y A no distingue «el gate no suma» de «la tarea está
   fuera del alcance de los modelos chicos». L no entra en la regla de decisión M contra A:
   se publica al lado.
4. **El plan congelado necesita una decisión de una persona.** `5908e27` deja abierta «¿las
   filas existentes reciben la categoría `otros`?», que bloquea T05. Con T32 el brazo M
   frena ahí, como corresponde. Antes de la primera corrida, el usuario la cierra en
   `OBJETIVO.md` y el plan congelado pasa a ser ese commit.
5. **El juez reservado lo sigue escribiendo una persona,** fuera del repo y antes de la
   primera corrida. Sin eso, este pre-registro no se corre.

## Desvío del 2026-12-05, segundo, antes de correr nada

Las tandas 4 y 5 del banco del autor de tests encontraron tres defectos del método congelado.
El usuario levantó el congelamiento («arreglá todo»):

- **T34:** una lectura fuera del worktree pasa a ser un intento fallido con motivo; antes
  cortaba la tarea entera.
- **T35:** el pedido numera los ítems del contrato y el gate rechaza el test si un ítem queda
  sin un test que lo cite.
- **Ítem T04 del banco, v2:** el enunciado aclara el Content-Type, los campos de más y el
  reinicio.

El método que entra a esta comparación pasa a ser el commit de T34 y T35, no `82b8893`. La
regla de los desvíos no cambia: lo que se toque después de la primera corrida se escribe acá.
