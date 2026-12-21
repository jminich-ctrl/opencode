# Empezar

De cero a la primera tarea ejecutada por un agente. Unos 30 minutos, la mayoría
escribiendo el plan (que es donde está el valor).

Los comandos usan `$AGENTES`: la carpeta donde clonaste este repo.

```bash
git clone https://github.com/jminich-ctrl/opencode.git ~/agentes
echo 'export AGENTES=~/agentes' >> ~/.zshrc     # o ~/.bashrc: que quede para las terminales nuevas
export AGENTES=~/agentes
```

## 0. Que el entorno esté sano

**Python 3.10 o más nuevo**, y es lo primero porque el `python3` que trae macOS es 3.9.6:

```bash
python3 -c 'import sys; print(sys.version)'   # tiene que decir 3.10 o más
```

Dos chequeos del método usan `sys.stdlib_module_names`, que existe desde 3.10. Con 3.9 salen
con código 3 diciendo «NO se verificó», que es lo correcto —un chequeo que no pudo correr no
es un chequeo que pasó— pero deja al método sin el cruce de imports entre tareas. Antes del
2026-10-26 era peor: se caían con un `AttributeError` y `correr-todo.sh` lo informaba como
**«el plan se contradice entre tareas»**, o sea que mandaba a reescribir el plan por una
incompatibilidad de intérprete.

Si todavía no instalaste el entorno (API key, config de OpenCode, atajo `oc`), seguí
[colabhive/README.md](colabhive/README.md). Después:

```bash
oc --status                                      # los modelos, calientes
python3 $AGENTES/colabhive/scripts/sync_limits.py   # el contexto, correcto
```

Si algo está frío: `oc --warm` y esperá — un modelo `cached` tarda de 3 a 7 minutos en
cargar, y una tarea lanzada contra un modelo frío se queda esperando ese tiempo.
Detalle en [OPENCODE.md](OPENCODE.md) e [INFRAESTRUCTURA.md](INFRAESTRUCTURA.md).

## 1. Armá el proyecto

```bash
mkdir ~/mi-proyecto && cd ~/mi-proyecto && git init    # fuera del clon de este repo
mkdir -p tareas scripts src tests
touch src/__init__.py tests/__init__.py       # el gate descubre los tests como paquete
touch tareas/.gitkeep                         # git no versiona un directorio vacío: sin esto, un clon no tiene tareas/ y planificar.sh no arranca
printf '__pycache__/\n*.pyc\nnode_modules/\n.venv\n.entorno\n.mysql/\n.tarea.log\n.pedido.txt\n.plan.log\n.segundos\n.opencode-data/\n.metricas/\n.artefactos/\n.base-ref\n.tests-base\nPLAN.md.previo\n' > .gitignore
cp $AGENTES/plantillas/PLAN.md .
cp $AGENTES/plantillas/FORMA.md .                  # las reglas de FORMA que el arquitecto lee: va COMMITEADO
cp $AGENTES/plantillas/gate.sh scripts/            # el juez; buscá "ADAPTAR": son CUATRO líneas
cp $AGENTES/plantillas/correr-suite.sh scripts/    # CÓMO se corre tu suite (TRES «ADAPTAR»); el gate da rojo si falta
cp $AGENTES/plantillas/_arquitectura.py scripts/   # el gate de coherencia; declará TUS capas o da rojo
cp $AGENTES/plantillas/pre-deploy.sh scripts/      # G4, para cuando llegues
cp $AGENTES/AGENTS.md .                       # las reglas del ejecutor; adaptalas a tu proyecto
printf 'PLAN.md.previo\n' >> .gitignore
git add -A && git commit -m "Esqueleto del proyecto"
```

El `.gitignore` importa, y cada línea está ahí por un motivo: son **las mismas entradas que
el gate filtra del diff** por ser infraestructura del método —su log (`.tarea.log`,
`.plan.log`, `.segundos`), la base de OpenCode (`.opencode-data/`), el registro de intentos
(`.metricas/`), la base del diff (`.base-ref`), la línea base de fallas (`.tests-base`) y las
dependencias que instala el método (`node_modules/`, `.venv`, `.entorno`, `.mysql/`)—.

Filtrarlas del diff no alcanza, y está medido dos veces: sin `.metricas/` **`integrar.sh` se
niega a mergear** porque queda como cambio sin commitear en el tronco; y sin `.tests-base`, una
etapa con dos tareas en paralelo commitea una línea base distinta en cada rama y **la segunda
integración muere con un conflicto de merge** (2026-10-26, con dos agentes reales). Lo que el
método escribe no lo versiona el proyecto.

Un test de esta suite cruza las dos listas: si el gate agrega una entrada a su filtro y acá no
aparece, falla.

El gate además los filtra por su cuenta, así que un olvido acá no te rompe una tarea; pero
`.metricas/` sí te frena en `integrar.sh`.

`gate.sh` viene de `plantillas/` y corre tal cual en un proyecto Python con `unittest`,
tests en `tests/` y código en `src/`. Para otro stack son **siete líneas marcadas `ADAPTAR`,
repartidas en DOS archivos**: en `scripts/gate.sh` van cuatro —qué archivos son intocables, dónde vive el código, lo que
genera tu stack, y el import no declarado— y en `scripts/correr-suite.sh` van tres —el comando
de tests, cómo se ve una suite que no corrió nada y la forma de los tests (patrón y agrupador)—.
Con `metodo` las tres del corredor no se adaptan a mano: las escribe el arquitecto para el stack
del encargo y el método las verifica con muestras (`scripts/declarar-corredor.sh`). Decían «cuatro líneas» y las atribuían
todas a `gate.sh`: dos de las cuatro viven en el otro archivo, así que el que adaptaba iba a
buscar a `gate.sh` dos marcadores que no están ahí. Las líneas 50-51 de arriba ya lo decían
bien, archivo por archivo: el defecto era este párrafo, no la receta.

Dos cosas que **no** conviene tocar al adaptarlo, porque cada una salió de un falso verde
real: que un chequeo que no pudo ejecutarse dé **rojo** y no verde, y que la lista de
archivos intocables viva en el gate y no en el archivo de tarea.

Y una que conviene leer antes de adaptar el corredor, porque es la única pieza que sostiene
todos los veredictos por tarea: **los códigos de salida de `correr-suite.sh` son contrato**
—0 verde, 1 rojo, 2 no corrió ningún test, 3 falta el corredor— y el 2 es el que separa «no
pude preguntar» de «pasó». El gate lo calibra solo en el paso 1 con `_corredor.sh`, que
provee el método: le pide un selector imposible y exige que no diga verde. Está medido que
hace falta — adaptando el corredor a `node --test` lo rompimos por las dos puntas, y el gate
pasó a afirmar que los tests de la tarea no distinguían un cambio que nunca llegaron a
probar. En un stack sin clases, además, los tests necesitan un agrupador con el nombre que la
tarea declara (`describe("saldo")`), o el selector no casa nada.

`_arquitectura.py` es el gate de coherencia: declarás tus capas en orden y verifica que
cada una sólo importe las anteriores. Es lo único del método que mira **a través** de las
tareas, y lo que adaptás son dos listas y una ruta: el juicio lo hace el método (`scripts/_arquitectura_motor.py`), que es por qué alcanza con `$AGENTES` exportada y no hay nada más que copiar. Las capas se reconocen por la **ruta** de
cada módulo, así que sirven las dos formas: un directorio por capa (`src/datos/ads.py`) o un
archivo por capa (`src/datos.py`). Si declarás capas que tu proyecto no tiene, da **rojo** y
te dice cuáles son tus módulos: un chequeo de arquitectura mal configurado no encuentra nada
y lo informa con un ✓, y eso ya nos costó un mes.

## 2. Escribí el PLAN.md  ← acá está el 80% del trabajo

Seguí [DESCOMPOSICION.md](DESCOMPOSICION.md). Lo mínimo:

- **Objetivo** en 4 líneas, y qué NO es parte.
- **Decisiones tomadas**: todo lo que el agente no debe volver a decidir.
- **Arquitectura**: módulos y dependencias.
- **Tareas**: numeradas, con dependencias, archivos y estado.
- **Etapas**: qué se puede lanzar junto (ojo con las que tocan el mismo archivo).

No sigas hasta que el plan esté escrito. Es el gate G0.

## 3. Ajustá el gate

`scripts/gate.sh` —el que acabás de copiar— tiene que correr **tu** suite de tests y **tus**
reglas de higiene.

```bash
AGENTES=$AGENTES bash scripts/gate.sh
```

Sobre un proyecto recién armado esto da **ROJO**, y está bien: «la suite no corrió ningún
test: sin tests no hay gate». El gate exige que la suite ejecute algo, y todavía no
escribiste nada. Medido el 2026-10-25 siguiendo este documento al pie de la letra: antes
decía «tiene que dar verde sobre el repo limpio», que es imposible de cumplir en este paso.

Lo que sí tiene que pasar acá es que el rojo sea **ése y no otro**: si te dice que falta
`scripts/correr-suite.sh`, `_imports.py` o `_suprimidas.py`, lo que falta es la instalación
—los dos últimos los provee el método y se resuelven con `$AGENTES`, así que esa variable
tiene que estar exportada—. El verde del gate llega recién con el paso 4, cuando hay tests.

## 3b. Armá la suite reservada

El gate tiene un chequeo que esta guía no mencionaba y que el método considera **el único
que mide lo que el agente no pudo optimizar**: tests escritos por una persona que ningún
agente ve. Van **fuera** del repo, así que OpenCode los rechaza por `external_directory`
desde cualquier worktree, y no se nombran en el plan ni en las tareas.

```bash
mkdir -p ../reservados-$(basename "$PWD")       # donde el gate los busca
# escribí ahí test_*.py: composición, invariantes de punta a punta
```

Por qué van afuera y no sólo sin documentar: está medido que «leer los tests reservados» es
el hack más común, y que la brecha crece unos 27 puntos por cada 10× de tamaño de código,
peor en modelos chicos. Sin esta suite, el gate la informa como ⊘ para siempre y nadie se
enteraría de qué le están pidiendo. Detalle en [METODO.md](METODO.md) y
[PRUEBAS.md](PRUEBAS.md).

## 3c. Declará cómo se ejercita cada requisito

El encargo declara sus requisitos con clave; esto declara con qué se los prueba **contra el
producto corriendo**. Una clave, un script que sale 0 o 1:

```bash
mkdir -p pruebas-de-uso
# pruebas-de-uso/login.sh, pruebas-de-uso/listado.sh, uno por clave
```

Lo que pasa si no lo hacés: `verificar-encargo.py` informa `⊘` por cada clave, y eso es
honesto —dice que no se preguntó— pero no te protege de nada. Lo que pasa si lo hacés está
medido: en `ejemplo-clasificados`, dos pruebas de uso de quince líneas encontraron que la API
publicaba una sola ruta y que el frontend no se podía construir, con 73 tests del proyecto en
verde y el smoke en 0.

No hace falta tenerlas todas desde el día uno si corrés a mano: hace falta que las que no
estén **se vean**. **En modo autónomo (`AUTONOMO_LOCAL=1`) sí hacen falta todas:**
`correr-todo.sh` corre `verificar-encargo.py --solo-cobertura` antes de la primera tarea, y una
clave sin prueba lo detiene en rojo. Lo destapó la genericidad (2026-12-13): un proyecto armado
sin `pruebas-de-uso/` pasó el G0 y se frenó antes de la primera tarea, en las tres olas.

## 4. Hacé la primera tarea vos

A mano o con un modelo grande, bien hecha y con tests. **Es la referencia que el agente
va a imitar.** Un modelo chico copia mucho mejor de lo que inventa: si el repo ya tiene
un módulo prolijo, las tareas siguientes salen parecidas.

## 5. Escribí la segunda tarea y lanzala

```bash
cp $AGENTES/plantillas/TAREA.md tareas/T02-lo-que-sea.md
# completala: objetivo, alcance, contrato, criterio de terminado, archivos permitidos
git add -A && git commit -m "T02 lista para lanzar"   # el worktree sale de HEAD

bash $AGENTES/scripts/correr-tarea.sh T02
```

## 6. Revisá con el checklist

```bash
cat $AGENTES/plantillas/REVISION.md
```

Lo que no se saltea: **verificar que los tests nuevos fallen contra el código viejo.**
Si pasan igual, no prueban nada. El gate lo chequea en su paso 4 —revierte la implementación
y exige que falle la clase de test de la tarea—, pero sólo si la tarea declara «Archivo:
`ruta`, clase `Clase`»; sin esa línea el paso da ⊘, y un ⊘ no es un pase.

## 7. Recién ahora, escalá

Con una tarea que pasó el gate y la revisión, ya sabés si tus tareas están bien
dimensionadas. Ajustá el formato con lo que aprendiste y lanzá de a varias:

```bash
bash $AGENTES/scripts/correr-tarea.sh T03 T04 T05
bash $AGENTES/scripts/estado.sh        # incluye si el tronco está verde
```

**No lances diez tareas antes de haber completado una.** Diez tareas mal especificadas
son diez diffs para tirar.

## 8. Y recién ahí, el plan entero

Con el formato de tarea ya ajustado, el resto del proyecto va de una. Escribí el encargo en
`OBJETIVO.md` —en tus palabras, no como especificación— y dejá que el planificador lo baje
a tareas:

```bash
bash $AGENTES/scripts/planificar.sh                  # G0: escribe PLAN.md y tareas/
# ... lo revisás: es el único gate que firma una persona ...
SOLO_ETAPAS=1 bash $AGENTES/scripts/correr-plan.sh   # ver el corte antes de lanzar
bash $AGENTES/scripts/correr-plan.sh                 # y ahora sí, el plan entero
```

De acá en adelante intervenís tres veces: al aprobar el plan, al usar la cosa (G3) y al
desplegar (G5). Todo lo del medio lo hace el runner — ver [HUMANO.md](HUMANO.md).
