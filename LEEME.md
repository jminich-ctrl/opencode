# Agentes de código sobre modelos open-weight — el método

*[English](README.md)*

> **Dónde está todo hoy: [`ESTADO.md`](ESTADO.md)** — qué está trabado, qué hace falta decidir.

Cómo llevar un proyecto grande adelante con agentes que corren sobre modelos chicos
open-weight (27B–30B), en OpenCode contra ColabHive o contra modelos locales.

## Usar el método conversando

```bash
ln -s "$PWD/scripts/metodo" ~/bin/metodo     # una vez
mkdir ~/mi-proyecto && cd ~/mi-proyecto
metodo                                       # abre OpenCode con el agente «metodo»
```

Le decís qué querés y él pregunta lo que falta, escribe el encargo y las pruebas de uso, lanza al
planificador, te cuenta el plan y, con tu sí, lanza la ejecución. Las corridas van en segundo plano
y avisan cada hito con una notificación y adentro de OpenCode. Por omisión usa NVIDIA;
`METODO_PROVEEDOR=colabhive metodo` usa tu config de ColabHive, con el calentamiento de los
modelos. Adentro: `/planificar`, `/correr`, `/estado`; para retomar otro día, `metodo -c`.

## En cinco minutos: un modelo en OpenCode

```bash
pip install -U colabhive
export COLABHIVE_API_KEY=hive_...   # se crea en console.colabhive.com → Settings → API keys
colabhive agents init               # elige un modelo, lo prueba con un tool call real y lo escribe
opencode
```

Guía: [docs.colabhive.com/guides/agents/quickstart](https://docs.colabhive.com/guides/agents/quickstart).
Lo que sigue es para cuando un modelo no alcanza: el equipo completo y el método para
proyectos grandes.

La idea en tres líneas:

> La descomposición la hace un humano (o un modelo grande). El agente ejecuta.
> Ninguna tarea se da por terminada porque el agente lo diga: la decide un comando.
> Reintentar es barato: lanzá varias en paralelo y descartá las que salieron mal.

## Los documentos

| Archivo | Qué contesta |
|---|---|
| **[EMPEZAR.md](EMPEZAR.md)** | De cero a la primera tarea ejecutada. Empezá por acá |
| **[PRUEBAS.md](PRUEBAS.md)** | Quién verifica a los verificadores: la clase de falla que más nos mordió, y la suite del método |
| **[MEDICION.md](MEDICION.md)** | Validación de instrumentos: el instrumento que mide limpio y mide otra cosa. Las ocho preguntas antes de correr |
| **[METODO.md](METODO.md)** | Principios, roles, los ocho pasos del gate, integrar, cómo se ejecuta y qué medir |
| **[DESCOMPOSICION.md](DESCOMPOSICION.md)** | Cómo bajar un proyecto enorme a tareas ejecutables |
| **[HUMANO.md](HUMANO.md)** | El rol humano: qué decidimos, aprobamos y juzgamos, y cómo intervenir poco |
| **[PIPELINE.md](PIPELINE.md)** | La otra mitad: arquitecto, pre-deploy (G4) y deploy (G5) |
| **[INVESTIGACION.md](INVESTIGACION.md)** | Qué dice el trabajo publicado, qué robar, y dónde estamos expuestos |
| **[experimentos/](experimentos/)** | Lo medido y lo que todavía no sabemos. Ejecutado: los tests los escribe el arquitecto (brazo TA), que es el método medido — 7/10 contra 5/10 del método viejo y del arnés mínimo (2026-12-08). Pendientes: dos diseños bloqueados |
| **[INFRAESTRUCTURA.md](INFRAESTRUCTURA.md)** | Modelos, contexto, caching, paralelismo, trampas |
| **[OPENCODE.md](OPENCODE.md)** | La config de OpenCode campo por campo, y los principios de warm |
| **[colabhive/](colabhive/)** | Los archivos reales: config, prompts, scripts y mediciones |
| **[ejemplo-pacman/](ejemplo-pacman/)** | Un proyecto entero hecho con el método, con la bitácora de lo que salió mal |
| **[AGENTS.md](AGENTS.md)** | Reglas que el agente lee solo (lo carga OpenCode) |
| **historia/AUDITORIA-\*.md** | Las auditorías del método contra sí mismo, con su fecha (retiradas a `historia/`): [19-10](historia/AUDITORIA-20261019.md) las formas de defecto, [20-10](historia/AUDITORIA-20261020.md) la genericidad, [26-10](historia/AUDITORIA-20261026.md) el instrumento en un proyecto que no es ninguno de los ejemplos |

## El entorno de ejecución

[`colabhive/`](colabhive/) tiene todo lo necesario para correrlo: la config de OpenCode
(provider, 11 modelos declarados, un agente por rol), los prompts, los scripts de setup y medición, y todas
las mediciones en `research/findings.md`. Instalación de punta a punta en su README.

## Las herramientas

```
plantillas/gate.sh        el juez: ocho pasos, decide si una tarea terminó
plantillas/correr-suite.sh  cómo se corre TU suite (dos funciones que saben del corredor)
plantillas/correr-suite-sin-declarar.sh  el corredor neutro: lo declara el arquitecto para tu stack
plantillas/corredores/     corredores ya resueltos: el arquitecto elige uno o escribe el suyo
plantillas/PLAN.md        plan de proyecto
plantillas/TAREA.md       una tarea
plantillas/AGENTS.md      las reglas que el agente lee
plantillas/_arquitectura.py  el gate de coherencia: capas y dependencias requeridas
plantillas/pre-deploy.sh  G4, lo que rompe en producción y no en local
plantillas/smoke.sh       que la aplicación ARRANQUE (o que declare que no hay nada que levantar)
plantillas/deploy.sh      G5, con el comando de deploy declarado
plantillas/REVISION.md    checklist del gate humano
plantillas/opencode-metodo.json  la config de OpenCode que genera `scripts/metodo`
plantillas/agente-metodo.md  el prompt del agente «metodo», el que conversa
plantillas/opencode-avisos.js  el plugin que pasa los hitos de la corrida a la conversación
plantillas/diseno/tokens.json  el diseño por roles (color, tipo, espacio): la única fuente
plantillas/diseno/base.css  la hoja base sin clases: todo valor sale de los tokens
scripts/metodo            la puerta conversacional: abre OpenCode y lanza cada paso
scripts/declarar-corredor.sh  el arquitecto declara el corredor del stack; el método lo verifica
scripts/correr-tarea.sh   lanza tareas, cada una en su worktree y en paralelo
scripts/correr-plan.sh    lanza una etapa entera; saltea lo que ya está hecho
scripts/auditar-muerta.sh  un auditor diagnostica la tarea en punto muerto antes de la persona
scripts/estado.sh         en qué anda cada tarea
scripts/auditar-cerradas.sh  pasa lo ya cerrado por los instrumentos de hoy
scripts/ensayo.sh         ensaya el pipeline ENTERO con un agente determinista, sin gastar modelos
```

> La lista tenía cinco entradas y **no incluía `gate.sh`**, que es la pieza que la idea en tres
> líneas de arriba nombra: «la decide un comando». Son 31 plantillas, no 3 (12 son los corredores ya resueltos).

## El ejemplo

[`ejemplo-pacman/`](ejemplo-pacman/) es un proyecto entero llevado con el método:
19 tareas en varias vueltas, gate ejecutable, 103 tests, y T01 hecha a mano como referencia de
calidad. En la primera vuelta el gate dio verde al primer intento **0 de 4** veces; con las
lecciones aplicadas, la segunda dio **3 de 4**.

> **⊘ Eso no es un resultado y conviene leerlo como lo que es.** n=4 contra n=4, sin brazo de
> control, con TRES intervenciones a la vez —nombrar los tests, contratos explícitos, y el gate
> humano declarado— y un cambio de modelo ejecutor entre vueltas. Un Fisher exacto da p≈0,14.
> Lo que sí está medido y apunta en la misma dirección es más chico y más firme: T06, que falló
> tres veces como una sola tarea, partida en T06a/T06b/T06c dio tres verdes al primer intento.
> El repo exige IC y n a todo lo demás; acá no los declaraba.

Lo que conviene mirar, en orden:

1. `ejemplo-pacman/PLAN.md` — la descomposición completa, con etapas y choques de archivo
2. `ejemplo-pacman/tareas/T04-fantasmas.md` — cómo se le cierra la puerta a que el modelo improvise
3. `ejemplo-pacman/scripts/gate.sh` — el juez: tests, alcance, higiene
4. `ejemplo-pacman/BITACORA.md` — qué se rompió de verdad al usarlo, y cómo se arregló

## De punta a punta

1. **Instalás el entorno** — [`colabhive/README.md`](colabhive/README.md): API key, config, atajo `oc`.
2. **Entendés el método** — [METODO.md](METODO.md), 10 minutos.
3. **Descomponés tu proyecto** — [DESCOMPOSICION.md](DESCOMPOSICION.md) + `plantillas/`.
4. **Lanzás el plan** — `scripts/correr-todo.sh`, el punto de entrada. Un pipeline, etapa por
   etapa ([METODO.md](METODO.md) §P2): el arquitecto escribe los tests de aceptación y una máquina
   valida el oráculo (`scripts/escribir-tests.sh`), el ejecutor implementa en su worktree y
   `gate.sh` juzga (`scripts/correr-plan.sh`), y `scripts/integrar.sh` integra.
   `METODO_TESTS=autor-chico` sólo cambia quién escribe los tests, para reproducir mediciones
   viejas; `scripts/correr-tarea.sh` sigue sirviendo para una tarea suelta.
5. **Revisás y mergeás** — `plantillas/REVISION.md`.

El ejemplo completo está en [`ejemplo-pacman/`](ejemplo-pacman/): plan, **19 tareas** (las
mismas que nombra la sección «El ejemplo» — decía 12 acá y 19 allá), gate, el juego terminado y
la bitácora de lo que salió mal.

## Por qué existe esto

Con Claude o Codex le das un objetivo y se las arregla. Con un modelo de 27B eso no
funciona: hay que darle tareas acotadas, con límites explícitos y verificación mecánica.
A cambio, cada tarea se paga por tiempo de GPU en vez de por token, y podés correr
muchas a la vez.

Este repo es el manual de cómo hacer ese cambio de forma de trabajo.
