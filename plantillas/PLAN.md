# Plan — <proyecto>

**Estado del gate G0:** borrador | aprobado por <quién> el <fecha>

## Objetivo

Qué tiene que existir cuando esto termine, en 3 o 4 líneas. Y qué NO es parte.

## Decisiones tomadas

Las que el agente no debe volver a discutir. Una línea cada una, con el porqué.

- <decisión> — <por qué>

## Decisiones abiertas

**Las que el plan NO puede cerrar solo**, porque tienen un trade-off que decide una persona.
Una línea cada una, con las opciones y qué cambia según cuál se elija. Si no hay ninguna,
escribí «Ninguna» — la sección vacía y la sección ausente se leen igual y no son lo mismo.

- <decisión> — opción A: <qué implica> / opción B: <qué implica> — por omisión: <A o B>, porque <motivo>

El «por omisión» es la recomendación del arquitecto con su motivo, para que quien cierra pueda
vetarla rápido. **No cierra la decisión**: la sigue cerrando una persona (o quien hace su papel)
en `OBJETIVO.md`, y si nunca cambia ninguna, la revisión es decorativa — conviene contarlo.

Esta sección es la mitad del bucle que `OBJETIVO.md` describe: el plan las abre acá, la persona
las contesta en la sección «Decisiones cerradas» de `OBJETIVO.md`, y el plan se rehace con
ellas cerradas. Es la parte del método que **no se automatiza**.

## Diseño

Sólo si el encargo declara una interfaz que no es `ninguna` (FORMA.md, regla 17). Un rol por
línea; el valor sale del encargo, o es `por omisión` y va a «Decisiones abiertas».

- fondo: <valor o «por omisión»>
- superficie: <valor o «por omisión»>
- borde: <valor o «por omisión»>
- texto: <valor o «por omisión»>
- texto-secundario: <valor o «por omisión»>
- acento: <valor o «por omisión»>
- foco: <valor o «por omisión»>
- peligro: <valor o «por omisión»>
- deshabilitado: <valor o «por omisión»>
- tipo: <escala de tipo o «por omisión»>
- espacio: <escala de espacio o «por omisión»>

## Decisiones cerradas en G0

Vacío mientras el plan sea borrador. Acá baja lo que la persona cerró al firmar G0, con el
mismo texto que puso en `OBJETIVO.md`, para que una tarea pueda leerlo sin abrir otro archivo.

- <decisión> — <lo que se eligió, y por qué>

Las tres secciones de arriba —Arquitectura, Decisiones cerradas en G0, Decisiones tomadas— son
las que `brief_tarea.py` lleva TEXTUALES al brief de cada tarea: son invariantes del proyecto,
no inventario, y el que reescribe una tarea no puede inferirlas. Hasta el 2026-11-30 esta
plantilla no traía ni «Decisiones abiertas» ni «Decisiones cerradas en G0», así que **todo
proyecto nacido de acá arrancaba con un ⊘ que era nuestro y no del plan**, y la mitad del
método que no se automatiza no tenía dónde escribirse. Lo vigila
`test_la_plantilla_del_plan_trae_las_secciones_que_sus_lectores_exigen`.

## Arquitectura

Módulos, qué hace cada uno y quién depende de quién. Un diagrama de texto alcanza.

> **Si hay un montaje automático, declaralo acá.** Un cargador que recorre un directorio y
> monta lo que encuentre no lo nombra ninguna tarea, y **desde el plan no se ve**: sin la
> línea, el validador avisa que esas tareas entregan algo que nadie usa — con razón, porque
> es indistinguible de que falte la tarea que las junta (DESCOMPOSICION.md §5b). La línea,
> entera y lista para copiar:
>
> `**Montajes automáticos:** backend/app/rutas/*.py — los monta backend/app/main.py (T06b)`
>
> No la dejes a medias: va con el patrón real o no va. Y si no hay montaje automático, no
> hace falta — lo normal es que cada parte la junte otra tarea.

## Tareas

| # | Tarea | Depende de | Archivos | Estado |
|---|---|---|---|---|
| T01 | <título> | — | <rutas> | pendiente |
| T02 | <título> | T01 | <rutas> | pendiente |

**ETAPA 1:** T01
**ETAPA 2:** T02

> **El formato es exacto**: `ETAPA <n>:` en mayúsculas y después **sólo identificadores**.
> Nada de prosa en esa línea — las explicaciones van abajo. El runner lanza en paralelo todo
> lo que esté en la misma línea, así que un "T05, luego T06" se ejecutaría junto y no en
> serie. Si el formato no es exacto, el runner avisa y deduce las etapas de la tabla.
>
> **Si declarás etapas, tienen que cubrir TODA tarea pendiente de la tabla**, y no pueden
> nombrar ninguna que la tabla no tenga. El runner lo cruza: si falta alguna, avisa nombrándola
> y deduce el corte entero, porque una pendiente que ninguna etapa nombra no se lanza nunca y
> el informe final diría que el plan terminó. Esta plantilla repartía ese defecto en las dos
> direcciones hasta el 2026-11-29: declaraba una etapa con T03 y T04, que su tabla no tiene, y
> ponía T01 y T02 en la misma etapa teniendo T02 declarada como dependiente de T01 —el error
> exacto que el párrafo de arriba dice que no hay que cometer—.
>
> Si no declarás etapas, se deducen solas (dependencias + choques de archivo), que suele ser
> mejor. Verificá el corte antes de lanzar:
> `SOLO_ETAPAS=1 bash $AGENTES/scripts/correr-plan.sh`

## Tests que tenemos que escribir

| Tarea | Archivo de test | Clase |
|---|---|---|
| T01 | tests/test_login.py | TestLogin |
| T02 | tests/test_sesion.py | TestSesion |

> Los nombres de arriba son **ejemplos a reemplazar**, no placeholders con `<>`: el validador
> exige que la clase sea un identificador (`[A-Za-z_]\w*`), así que un `Test<LoQueSea>` hace
> que la tabla **no se lea** y el plan avise «ninguna tarea declara su test». Lo medí el
> 2026-10-25 escribiendo esta misma tabla con placeholders: la plantilla avisaba contra sí
> misma. Y un ejemplo concreto se copia mejor que un hueco, que es lo que este método dice
> de los modelos chicos en EMPEZAR.md.
>
> **Una fila por tarea, y no es opcional.** `escribir-tests.sh` usa esta tabla para saber qué
> archivo pedirle al agente; el gate juzga el que quedó en el disco; y los chequeos que cruzan
> test contra implementación —el brazo nulo por archivo, las aserciones que no pueden fallar,
> el contrato que el test obliga— **necesitan saber cuál es el test de cada tarea**.
>
> Una tarea sin fila acá no la audita nadie. Medido el 2026-10-25: `ejemplo-pacman` tiene 19
> tareas cerradas y ninguna declara su test, así que 17 de 19 quedaron fuera del alcance de
> todos los instrumentos — y su plan **pasa** el validador, porque hasta ese día el chequeo
> se activaba sólo si había al menos una fila. Declarar a medias salía caro y no declarar
> nada salía gratis.
>
> La ruta tiene que ser **la misma** que la del archivo de tarea (`Archivo: \`...\``). Cuando
> divergieron, el agente buscó el test donde le dijeron, no lo encontró, y la tarea se cayó
> por una razón que no era la suya: pasó con 23 de 27 tareas de clasificados.

## Gates

- **G0** este plan aprobado
- **G1** por tarea: `scripts/gate.sh` verde
- **G2** revisión humana del diff (ver `plantillas/REVISION.md`)
- **G3** integración: gate completo sobre el tronco **+ prueba de uso**
- **G4** pre-deploy: `scripts/pre-deploy.sh` (secretos, deps, migraciones, build, smoke)
- **G5** deploy: `scripts/deploy.sh` — lo corre una persona, siempre

### G3 — prueba de uso (responsable: <quién>, <cuántos minutos>)

Lo que ningún comando puede medir. **Sin esto, el proyecto termina verde y malo.**

- [ ] ¿Se siente bien usarlo? (latencia, fluidez, pasos para lo más común)
- [ ] ¿Qué pasa cuando el usuario se equivoca?
- [ ] ¿Cubre los casos reales, o solo el mínimo que pedían las tareas?
- [ ] ¿Lo entiende alguien que no lo programó?
- [ ] <pregunta propia del proyecto>

## Riesgos

| Riesgo | Qué haríamos |
|---|---|
| <riesgo> | <mitigación> |
