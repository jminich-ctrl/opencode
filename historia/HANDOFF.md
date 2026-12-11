# Handoff — leelo entero antes de tocar nada

Escrito el **2026-12-01**, y revisado el mismo día por otro agente, por el agente que trabajó
la sesión del 30-11 y el 01-12, a pedido
del dueño del repo, que dijo dos cosas que hay que tomar literales: **«estamos un poco
sesgados»** y **«hemos estado en la rueda de hámster todo este tiempo»**. Las dos son ciertas y
este documento existe para que no las heredes.

> **No me creas, y hay prueba de que conviene no creerme.** Este documento lo auditó un agente
> que nunca vio el repo, y **me corrigió ocho cifras, el encuadre del número que organizaba todo
> el diagnóstico, y la primera acción que recomendaba** (§10 lista qué corrigió). Las
> correcciones ya están aplicadas acá. Cada afirmación trae el comando que la verifica; si un
> número no trae cómo rehacerlo, trátalo como ⊘. Yo mismo publiqué ayer una conclusión y la
> retracté el mismo día (§4). Esa cultura de autorrefutación es el mejor activo del repo: **no
> la rompas creyéndome.**

---

## 1. Qué es esto y qué NO logró

Un método para que **modelos chicos open-weight** hagan trabajo de software real, con un gate
mecánico de 8 pasos que emite veredictos, y dos proyectos de ejemplo.

**Lo que NO logró, y es lo primero que tenés que saber:** el proyecto de referencia
(`ejemplo-clasificados`, una app full-stack) **no sirve un solo endpoint propio**. Arranca y
publica `/salud`. Nada más.

```bash
cd ejemplo-clasificados
ls backend/app/rutas/                 # sólo __init__.py: NI UN archivo de ruta
PYTHONPATH=$PWD ./.venv/bin/python -c \
  'from backend.app.main import app; print(sorted({r.path for r in app.routes}))'
```

Estado medido: **18 tareas hechas, 25 pendientes** (de 43). **Ojo con el denominador:**
`METODO.md:797` y `DESCOMPOSICION.md:160` dicen «19 de 34» y `ESTADO.md:27` dice «18 de 34».
Los tres están mal y dos son de los que este handoff te manda leer. Lo verificado es 18 de 43.

Y el dato que más ordena todo:

```bash
python3 -I -c "
import re, collections
cap = collections.Counter(); sin = []
for l in open('ejemplo-clasificados/PLAN.md'):
    m = re.match(r'^\| (T\d+[a-z]?) \|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|', l)
    if not m or '✅' not in m.group(5): continue
    capas = set(re.findall(r'datos|servicios|rutas|frontend', m.group(4)))
    (cap.update(capas) if capas else sin.append(m.group(1)))
print(dict(cap), 'sin capa legible:', sin)"
#   {'frontend': 9, 'datos': 3, 'servicios': 2}   sin capa legible: ['T03','T06a','T06b','T06c']
#   rutas: 0
```

**La capa de rutas nunca cerró una sola tarea.** Y las rutas son lo único que convierte código
en entregable. Por eso la app arranca y no publica nada.

> **Leé ese conteo con cuidado, porque mi primera versión estaba inflada.** Usaba `grep -oE`,
> que cuenta coincidencias y no tareas, y publicaba «20 frontend»: son **9**. Y tiraba en
> silencio cuatro tareas cuyos archivos no nombran una capa (T03 en `migraciones/`, T06a/b/c en
> `main.py`) — y **T06b es «Montaje automático de routers»**, o sea el mecanismo de la capa de
> rutas, cerrado. El denominador honesto del 0 no son las 18 hechas: son las **6 tareas de
> rutas que hay entre las 25 pendientes** (`PLAN.md:80,84,91,97,106,110`). O sea **0 de 6
> intentadas**, no 0 de 18. El contraste sigue en pie y es más chico de lo que yo lo conté.

Está a **una tarea** del primer endpoint que funcione: T14 (datos de favoritos) ✅,
T15 (servicio) ✅, **T16 (rutas) pendiente**.

---

## 2. Los errores que tuvimos — y son de MÉTODO, no de código

Esto es lo que el dueño pidió que quedara claro. No son los defectos del gate (esos están
arreglados y listados en §3): son las formas de trabajar que costaron los meses.

### 2.1 Se midió cada intento en detalle y NUNCA se agregó

`.metricas/intentos.csv` tiene 166 filas desde hace meses. **La primera vez que alguien las
agrupó por causa fue el 2026-12-01, y fue un comando.** El informe de métricas publica la
cuenta de los fallos de la fase que escribe los tests —«75 intentos: 5 VERDE, 58 ROJO, 12
ERROR»— y **nunca su reparto por causa**.

```bash
PROYECTO=ejemplo-clasificados bash scripts/metricas.sh | tail -12   # la cuenta, sin causas
python3 -I -c "
import csv, collections
r=[x for x in csv.DictReader(open('.metricas/intentos.csv')) if x['etapa']=='escribir-tests']
print(collections.Counter(x['motivo'][:60] for x in r if x['veredicto']!='VERDE').most_common(8))"
```

El repo tiene **1.277 tests sobre sí mismo** (`pytest --collect-only`) y ninguno que mire la
distribución de sus propios motivos de fallo. **Si arreglás una sola cosa de método, que sea
ésta.**

### 2.1bis El número que organizaba todo estaba mal encuadrado — y lo descubrió el revisor

Vas a leer en varios lados —y en la primera versión de este documento— que «la fase que escribe
los tests funciona **5 de 75**». **Ese denominador es de reintentos, no de trabajo.**

```bash
python3 -I -c "
import csv, collections
r=[x for x in csv.DictReader(open('.metricas/intentos.csv')) if x['etapa']=='escribir-tests']
print(collections.Counter(x['tarea'] for x in r))
print(sorted({x['tarea'] for x in r if x['veredicto']=='VERDE'}))
print('instrumentos distintos:', len({x['instrumento'] for x in r}))"
```

Son **9 tareas**, con `REINTENTOS_TESTS=3` fijado **por diseño** (`escribir-tests.sh:57`), y
**5 llegaron a verde: 5 de 9, 56%**. Y esas 75 filas mezclan **7 instrumentos distintos**, así
que por la regla §5 del propio repo no son una medición: son siete.

Lo que sí es brutal es la **distribución**: las 4 tareas que nunca cerraron se comieron **62 de
los 75 intentos** — T16 (rutas), T04 y T26 (tres capas en un solo enunciado) y T33. Las 5 que
cerraron son de datos y de frontend. Eso sostiene la historia de las capas, con los números
correctos: **no es que la fase no funcione; es que no funciona en rutas ni en tareas
multi-capa.**

### 2.2 El instrumento guardaba el síntoma y tiraba la causa

El motivo registrado en 23 de 70 fallos es `✗ la suite está en rojo`, que se lee como culpa del
test. En el transcript real, ocho líneas más arriba:

```
collecting ... collected 0 items / 1 error
E   ModuleNotFoundError: No module named 'fastapi'
Interrupted: 1 error during collection
✗ la suite está en rojo
```

`No module named 'fastapi'` **era nuestro bug**: el agente corría `pytest` a mano y tomaba el
intérprete del sistema porque nadie ponía el venv del proyecto en el `PATH`. Arreglado el
2026-12-01 (`interprete_del_proyecto` en `scripts/_comun.sh`). Verificalo:

```bash
sed 's/\x1b\[[0-9;]*m//g' ~/fallidos-T16/intento-20261130T221927Z.log \
  | sed -n '70,95p'          # el síntoma y la causa, juntos
```

**El agente, en ese mismo transcript, diagnosticó nuestro bug como un problema de su propio
diseño y siguió adelante.** Se lo cobramos como incapacidad. Medido sobre 138 logs: **1.892
errores de entorno, 13,7 por corrida.**

> **Y acá está el límite de esta historia, que el revisor me marcó:** `fastapi` y
> `ModuleNotFound` aparecen en **0 de 166 motivos** del registro. O sea que este bug es cierto
> para ese transcript y **NO es la causa dominante** de los fallos, aunque yo lo conté casi
> así. Agrupando los 70 fallos por motivo: **33 son `✗ Read/Edit <archivo> failed`** (la clase
> mayor, que nadie entendió todavía y no está arreglada), 23 «suite en rojo», 9 de plataforma,
> 3 del arnés. **Entender los 33 es una pregunta abierta y es tuya.**
>
> ```bash
> python3 -I -c "
> import csv, collections
> r=[x for x in csv.DictReader(open('.metricas/intentos.csv')) if x['etapa']=='escribir-tests']
> print(collections.Counter((x['motivo'] or '')[:46] for x in r if x['veredicto']!='VERDE').most_common(6))"
> ```

### 2.3 Cada investigación fue más profunda, nunca más ancha

Ejemplo del 2026-11-30: cuatro intervenciones sobre las *entradas* de T16 en un día —prompt,
contrato, extractor, protocolo— y ninguna preguntó qué tienen en común los 70 fallos. La
respuesta estaba en un `Counter`.

### 2.4 «El arreglo vive en un hermano y no en el otro» — incluso al arreglarlo

Es la familia dominante del repo (42 defectos en 37 eventos, ⊘ no reproducible: ver
`PLAN-MEJORAS.md`). Lo que importa es que **se sigue cometiendo al prevenirla**:

- El 2026-11-30 corregí la tabla de papeles de `INFRAESTRUCTURA.md` (mal en 5 de 6 filas) y le
  escribí su canario mirando **sólo ese archivo**. La misma tabla existe en `README.md` y
  seguía mal. La encontró una auditoría externa, no yo.
- El mismo día cerré el ítem 1 de `PLAN-MEJORAS.md` §M8 verificando que dos motores leen la
  misma regex igual, y **nunca pregunté si la regex cubre algún stack más allá de estos dos**.
  No los cubría: el paso 0 bendecía los tests de Go, Java, Ruby y Elixir.
- Corregí `README.md:54` («six things» → ocho) y dejé `README.md:87` diciendo «six checks».

### 2.5 La portada vendía lo que el interior declaraba indecidible

`README.md` publicaba una tabla de «qué modelo va en qué papel» con una columna «Why» por
fila, cuando `experimentos/modelos-por-papel.md:222` declara esa pregunta **indecidible**: 36,5%
de falsos positivos entre dos corridas del **mismo** modelo. Dos planes internos lo decían
bien; la portada no llevaba un solo ⊘. Arreglado el 2026-12-01.

### 2.6 Números ajenos presentados como propios

«El reward hacking baja de 54% a 9% y de 23,6% a 5,3%» son **estudios externos**
(ImpossibleBench y otro), citados correctamente en `INVESTIGACION.md:368` y reproducidos en
`PLAN-MEJORAS.md` como «su propia medición». **Sin réplica local.** Corregido el 2026-12-01, y
también en el documento que ya había salido para otro equipo.

### 2.7 Diecinueve versiones del instrumento

Por la regla del propio repo (`MEDICION.md` §5: huellas distintas no se comparan), **ningún
agregado publicado hasta hoy sirve para decidir**. El informe lo dice él mismo:

```bash
PROYECTO=ejemplo-clasificados bash scripts/metricas.sh | grep '19 instrumentos'
```

### 2.8 Se auditó la regla en vez de construir con ella

11.000 líneas de documentación en la raíz repartidas en 21 archivos, 135 `.md` en el repo,
1.277 tests sobre el método —
contra **6 archivos de implementación** en el proyecto de referencia. La disciplina que hace
confiables los números es la misma que consumió el tiempo. Nombrarlo no es despreciarla: el
rigor es real y es lo que permite escribir este documento con números. Pero se aplicó al
instrumento y no a un entregable.

### 2.9 El proyecto de referencia es demasiado grande para ser el primer entregable

43 tareas, full-stack (FastAPI + MySQL + React + vitest + SCSS), MySQL por worktree. A 3,69
intentos por tarea medidos, × 2 corridas (tests e implementación) × 8 pasos de gate, son
centenares de corridas para una app entera.

---

## 3. Lo que se arregló el 2026-12-01 (y lo que NO era un defecto)

Todo con canario y control. `git log --oneline e42cae5~1..HEAD`.

| Defecto | Cómo se encontró |
|---|---|
| El `PATH` del intérprete: 13,7 errores de entorno por corrida cobrados al modelo | agregando los motivos |
| El paso 6 daba `✓ Ran 0 tests` sobre una suite reservada que debía fallar | corriendo el gate, no leyéndolo |
| `INTOCABLES` bendecía tests de Go/Java/Ruby/Elixir; no estaba marcada `ADAPTAR` | auditoría externa |
| `coherencia.py` tenía las dependencias de los dos ejemplos escritas a mano | auditoría externa |
| La sonda confundía «no atiende» con «contestó basura» (mismo `if`, dos causas) | al fallar un relanzamiento |
| Dos modelos razonan inline y estaban declarados `reasoning: false` | midiendo los 11 declarados |
| El motivo que llega al arquitecto incluía errores NUESTROS | leyendo el pedido real |

**Dos cosas que investigué y NO eran defectos** —esto importa para que no las «arregles»:

1. El auditor informó que `scripts/_imports.py` imprime un ⊘ y devuelve 0, dejando un ⊘ sin
   contar. **Devuelve 2**, que el `case` ya atendía. Parché los tres gates y después lo
   verifiqué; revertido. Un parche para un defecto inexistente se lee como un guardia.
2. El auditor propuso fail-fast en el gate porque «los pasos 4 y 4b no miden nada con la suite
   roja». **Miden**: el 4 pregunta si falla *por los tests de esta tarea* (`gate.sh:926`) y el
   4b corre sólo la clase de la tarea (`plantillas/gate.sh:926`, no `scripts/`). Era mala lectura. Y el 95% que sigue ejecutando después
   del primer ✗ es una decisión declarada del repo, con su motivo escrito.

---

## 4. Mis sesgos — distrustá esto en particular

- **Publiqué una conclusión y la retracté el mismo día.** Dije que la bandera `reasoning` mal
  declarada era «la causa raíz candidata» de que el arquitecto no escriba. El test directo la
  refutó: con la bandera arreglada, T16 se fue 1200 s con el socket abierto sin emitir un
  carácter. Me equivoqué en el mecanismo —esa bandera cambia cómo se **parsea** la salida, no
  cómo se comporta el modelo—. Retractado en `INFRAESTRUCTURA.md`, en el script de medición y
  en el docstring del test. Commit `5a1af62`.
- **Acepté un informe de auditoría sin verificar** y parché un defecto inexistente (§3).
- **Escribí tres canarios demasiado anchos** que acusaban al uso correcto, incluido uno
  escrito *contra* esa misma familia. Los tres los cazó correr las cosas, no leerlas.
- **Mis conclusiones sobre «qué funciona» salen del mismo registro contaminado** que acabo de
  describir. Si el `5 de 75` era nuestro bug, mi recomendación de §6 cambia.
- **Encontrar y arreglar defectos se siente productivo y es la rueda de hámster.** Hoy arreglé
  siete defectos del instrumento y el proyecto de referencia sigue sin publicar un endpoint.

---

## 5. Qué está medido y qué es ⊘

**Confiable:**
- `MEDICION.md` §26: FPR del juez **28%, IC [14%·43%]** —el intervalo CORREGIDO en §28; §26
  publica [19%·39%] y **dos líneas más abajo, en `MEDICION.md:2383`, se desdice él mismo**
  porque sus IC suponen independencia que 147 registros de 15 tareas no tienen. Yo cité el
  superado— con **pre-registro verificable en git** —
  la predicción commiteada en `c0c9e46` cinco horas antes del resultado en `556e1b7`, y el
  resultado *contradijo* la predicción y se publicó así. Es el único número del repo con
  pre-registro. **Ese es el estándar; copialo.**
- La capa de rutas nunca cerró: contado arriba.
- 18/25, sin archivo de ruta, sólo `/salud`: verificado corriendo.
- Dónde razona cada modelo: `python3 -I colabhive/scripts/medir_razonamiento.py` (⊘ n=1 por
  modelo; alcanza para una bandera booleana, no para nada cuantitativo).

**⊘ — no lo trates como dato:**
- `5 de 75` de la fase de tests: **mal encuadrado**, son 5 de 9 tareas (§2.1bis). Y la
  contaminación por el bug de `PATH` está ⊘: `fastapi` no aparece en ningún motivo.
- Todo agregado anterior al 2026-12-01: 19 instrumentos mezclados.
- `0/4 → 3/4` de `LEEME.md`: n=4, p≈0,14, tres intervenciones simultáneas. Lleva su ⊘ desde hoy.
- Los tres umbrales de `DESCOMPOSICION.md:475`: sin n, sin fuente, sin artefacto.
- `bytes/4` subestima 17% (`PLAN-MEJORAS.md:240`) **contra** 1,92×
  (`experimentos/plan-robustez.md:366`): 1,17× contra 1,92×, y el ×1,17 se propaga a la tabla
  de M5. (Yo dije que «no se citaban entre sí» y el revisor mostró que `PLAN-MEJORAS.md` ya
  nombraba a `plan-robustez`: la contradicción es real, mi explicación de por qué sobrevivió
  no.)
- Los 25 hallazgos de las tablas A y B de `AUDITORIA-20261020.md`: no tienen columna de estado
  en ninguna parte. Su estado no es «abierto», es **no registrado**.
- `.metricas/` está gitignoreado y su copia versionada es del 2026-11-23: **ningún número
  posterior se puede recorrer en el repo.**
- `9465ae5a` está declarado en la config y la plataforma dice que **está dado de baja**.

---

## 6. Qué haría yo ahora, en orden — y por qué

**Primero, lo que no gasta un token de modelo y tiene n=70.** Reprocesá los 138 logs de
`~/fallidos-*/` y las 70 filas fallidas del registro con `scripts/_atribucion.py`, que ya es el
único lugar del repo que clasifica un motivo por su dueño, y agrupá por causa. Empezá por los
**33 `Read/Edit <archivo> failed`**, que son la clase mayor y nadie entendió. Eso contesta
«cuánto de los fallos era nuestro» con n=70, y es el arreglo de método de §2.1.

> **Mi primera versión de este documento recomendaba otra cosa y el revisor me mostró por qué
> era peor:** correr `bash scripts/escribir-tests.sh T16` es **n=1 sobre la tarea peor
> condicionada del repo** —26 de los 75 intentos y cuatro intervenciones sobre sus entradas el
> 30-11—. Un verde no distingue «era el `PATH`» de «pegó la quinta intervención», y un rojo no
> distingue nada. Un documento que marca ⊘ un n=4 no puede proponer un n=1 como experimento
> decisivo. Si querés medir al modelo escribiendo tests de ruta, hacelo sobre una tarea de ruta
> **sin historia** —T26d o T28d, cuyo test `test_search_rutas.py` ya existe— con el criterio
> commiteado antes, al estilo de §26.

**Después, el primer entregable:**
cerrar **T16** y tener favoritos de punta a punta: un endpoint que responde. Si el agente no
puede escribir ese test, escribilo a mano y que el agente implemente — la medición dice que el
agente cierra `datos` y `servicios` y nunca cerró una ruta. Usar al agente donde está medido
que funciona no es renunciar al método: es dejar de pedirle el único paso que está medido que
no hace.

**Después, el agregado que faltaba** (§2.1): que `scripts/metricas.sh` publique el reparto por
causa de los fallos, usando `scripts/_atribucion.py`, que ya existe y ya es el único lugar que
clasifica. Sin eso, el próximo defecto nuestro vuelve a tardar meses.

**Y recién después, el experimento que decide el método**: dos brazos sobre las pendientes, el
método completo contra `pytest` + `ruff` + alcance por `git diff --name-only`, con una suite
reservada escrita por una persona **fuera del repo** como juez del resultado, y los criterios
pre-registrados en git ANTES de correr. **No está escrito todavía: es el pendiente más
importante que te dejo.** El diseño está en la conversación y el precedente de cómo hacerlo
bien es `MEDICION.md` §26.

> Por qué ese experimento y no otro: el propio 2×2 del repo (`MEDICION.md:1061`) concluye que
> el único arreglo con señal repetida **fue del plan, no de ningún chequeo**. Convergente:
> pacman pasó de 0/4 a 3/4 al partir tareas, y T06 partida en tres dio tres verdes al primer
> intento. **Lo que paga es partir en pedazos chicos con contrato explícito. El aparato todavía
> no mostró su delta, y nadie lo midió contra un arnés desnudo.**

---

## 7. Decisiones que NO son tuyas ni mías

`ESTADO.md` reserva tres para una persona. Se suman éstas, que salieron de medir:

1. **Achicar el proyecto de referencia.** 43 tareas full-stack como primer entregable fue una
   apuesta y salió mal. Un endpoint que funciona vale más que media app.
2. **Si la fase de tests sigue tirando la implementación de referencia.** Hoy el agente escribe
   el test Y una implementación que se descarta, y después otra corrida la vuelve a escribir:
   **2× en el renglón más caro** (14,13 h medidas, 77% sin cerrar nada). El motivo declarado es
   bueno —un test escrito por quien escribió la implementación queda ajustado a sus bugs— pero
   **nadie midió si comprar eso vale el doble**. Se prueba barato: conservar la implementación
   como candidata y ver si el gate la rechaza más seguido que a la del implementador.
3. **Quién escribe los tests de las capas de ruta.**

---

## 8. Mapa de la documentación

**Vivos, leelos:**

| Archivo | Para qué |
|---|---|
| `HANDOFF.md` | este |
| `EMPEZAR.md` | arrancar un proyecto nuevo. Trae las seis líneas `ADAPTAR` y dónde están |
| `METODO.md` | principios, roles, los ocho pasos del gate, integración |
| `DESCOMPOSICION.md` | cómo partir tareas. **Lo que está medido que paga** (ver el ⊘ de sus umbrales) |
| `MEDICION.md` | el registro de mediciones. §26 es el estándar de rigor; §5 la regla de comparabilidad |
| `HUMANO.md` | qué no se automatiza y quién firma |
| `INFRAESTRUCTURA.md` / `OPENCODE.md` | modelos, papeles, config |
| `PLAN-MEJORAS.md` | los pendientes del instrumento, con 9 de 12 de M8 cerrados el 30-11 |
| `PIPELINE.md` | los gates G0–G5 y el vocabulario de etapas. **El revisor marcó que faltaba de este mapa** y es el que define el vocabulario que §1 mezcla con «los 8 pasos del gate» |
| `ESTADO.md` | las tres decisiones reservadas a una persona. **No es bitácora**: §7 se apoya en él |
| `AGENTS.md` | las reglas duras que el gate castiga |

**Históricos — NO son el estado actual, son la bitácora de cómo se llegó:**
`AUDITORIA-20261019.md`, `AUDITORIA-20261020.md`, `AUDITORIA-20261026.md`,
`AUDITORIA-20261126.md`, `PLAN-CONSISTENCIA-MODELOS.md`, `INVESTIGACION.md`
(estado del arte externo), `PRUEBAS.md`.

**Contradicción que tenés que arreglar o declarar:** `METODO.md:797` y
`DESCOMPOSICION.md:160` dicen «19 de 34» tareas cerradas y `ESTADO.md:27` dice «18 de 34, 16
pendientes». Lo verificado es **18 de 43**. Dos de esos tres están entre los que este mapa te
manda leer.

**Portadas:** `README.md` (inglés) y `LEEME.md` (español). **Las dos tuvieron números que no
aguantaban hasta hoy** (§2.5, §2.6). Si publicás algo ahí, llevá el ⊘.

---

## 9. Cómo verificar este documento en diez comandos

```bash
git log --oneline -12                                   # lo de hoy
python3 -m pytest pruebas/test_metodo.py -q             # ~39 min; 1277 colectados
PROYECTO=ejemplo-clasificados bash scripts/metricas.sh  # y leé sus propios ⊘
cd ejemplo-clasificados && PLAN=PLAN.md python3 ../scripts/validar-plan.py
cd ejemplo-clasificados && python3 ../scripts/coherencia.py
ls ejemplo-clasificados/backend/app/rutas/              # el hecho central
git ls-files '*.md' | wc -l                             # 135
grep -c . .metricas/intentos.csv                        # 167 con encabezado = 166 filas
python3 -I colabhive/scripts/medir_razonamiento.py      # pide la clave en el entorno
bash scripts/correr-todo.sh                             # SOLO_VER=1 primero, siempre
```

**Si algo de acá no se verifica, el documento está mal y el documento es el que cede.**

---

## 10. Qué corrigió el revisor — la prueba de que no me creas

Este documento lo auditó un agente sin historia en el repo, con la consigna de decir qué le
vendía. Encontró, y verifiqué todo:

| Lo que yo escribí | Lo real |
|---|---|
| «20 frontend contra 0 rutas» | **9** frontend; el `grep -oE` contaba coincidencias y tiraba 4 tareas |
| «en cuatro meses» | **2,3 meses**: primer commit 2026-09-21 |
| «la fase funciona 5 de 75» | **5 de 9 tareas (56%)**; 75 son reintentos, con tope 3 por diseño, y 7 instrumentos |
| el bug de `PATH` como la causa de los meses | `fastapi` en **0 de 166** motivos; la clase mayor son 33 `Read/Edit failed` |
| §26 «FPR 28% [19%·39%], el estándar» | §26 **se desdice dos líneas abajo**; §28 lo corrige a [14%·43%] |
| «27 autorrefutaciones registradas» | **sin comando y sin fuente**: mi propia regla lo condena a ⊘. Retirado |
| «11.672 líneas en la raíz» | **11.000** en 21 archivos |
| «1267 tests» | **1277** colectados |
| «dos números que no se citaban» (bytes/4) | `PLAN-MEJORAS.md` ya citaba a `plan-robustez` |
| primera acción: `escribir-tests.sh T16` | n=1 sobre la tarea peor condicionada; mejor el reprocesado gratis con n=70 |
| el mapa de §8 | faltaba `PIPELINE.md`; `ESTADO.md` estaba mal como histórico |

Y encontró una contradicción del repo que yo no vi: el «19 de 34» de `METODO.md` y
`DESCOMPOSICION.md`.

**Lo que resistió la verificación:** que `rutas/` está vacío y la app sólo publica `/salud`;
que son 18 hechas y 25 pendientes; que §26 tiene pre-registro real en git 5 h 12 min antes del
resultado; y que el registro tiene 166 filas con 75 de la fase de tests y 5 verdes.

Su veredicto, textual: **«¿Puedo continuar con este documento? Sí — es el mejor punto de entrada
que hay y sus tres hechos estructurales resisten la verificación — pero le cambiaría el encuadre
del número que lo gobierna.»** Ese cambio de encuadre está aplicado arriba.
