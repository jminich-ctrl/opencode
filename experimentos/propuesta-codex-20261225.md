# Propuesta Codex: autonomía de punta a punta

Revisión del repo en `codex/trabajo`, HEAD `2262d95`; investigación web consultada el 2026-12-25. El trabajo local de auditoría aparece aparte en el diff porque el `.git` de este entorno no permite escribir el índice.

## Fases Groovinads (tipo: Técnico y producto)

1. **Objetivo.** Acercar el pipeline a cerrar proyectos reales sin persona, manteniendo al modelo como parámetro y decisiones finales basadas en evidencia ejecutable.
2. **Contexto y supuestos.** El objetivo no es maximizar un benchmark aislado: cuenta llegar desde requisitos a integración correcta bajo cuotas y cortes. La corrida T04 descrita por el usuario se toma como evidencia aportada, no como medición repetida por Codex. Los resultados de experimentos archivados se atribuyen a sus registros. No asumo GPUs propias disponibles.
3. **Plan.** Leer código, estado, pilotos, pre-registro e informes anteriores; delegar cinco áreas sin solapamiento; buscar evidencia externa que no repita los informes; cruzar resultados y ejecutar un cambio chico con prueba discriminante.
4. **Ejecución.** Se revisaron runner/reintentos, gate/juez, pruebas, pilotos/pre-registros, documentos e informes previos. La evidencia citada abajo distingue leído, medido según registro, inferido y aportado por usuario.
5. **Objeciones al plan.** Un piloto aislado no estima tasa de éxito; una tasa de mutantes no equivale a corrección; y el dato T04 no se puede usar como confirmación independiente del arreglo que el usuario acaba de describir. En consecuencia, no recomiendo cambiar ahora la regla de mutación ni afirmar que la reanudación actual ya resolvió la continuidad.
6. **Contraste.** Se comparó la evidencia interna con trabajos recientes de selección, reuso de trayectorias y evaluación de horizonte largo. Los resultados publicados dependen de sus modelos, harnesses y tareas.
7. **Propuesta.** Priorizar integración reproducible, checkpoints tipados y política de presupuesto/cuota. El detalle y los experimentos mínimos están abajo.
8. **Cierre.** Se aplicó y verificó un ajuste acotado del contador/veredicto de unittest del gate. No modifica la estrategia de arquitectura; su commit y el de este informe quedan pendientes porque el filesystem bloquea escritura en `.git`.

## 1. Qué es el sistema en diez líneas

1. **Leído:** `scripts/metodo` expone planificar, correr y consultar estado; arma roles y permite seleccionar modelos por configuración (`scripts/metodo:76-150`).
2. **Leído:** el planificador produce etapas y tareas; el arquitecto escribe tests de aceptación y el ejecutor trabaja en cada tarea (`scripts/correr-todo.sh`, `scripts/escribir-tests.sh`, `scripts/correr-plan.sh`).
3. **Leído:** cada tarea corre en un worktree creado desde una base registrada (`scripts/correr-tarea.sh:47-89`).
4. **Leído:** el baseline de tests se registra antes de la implementación (`scripts/correr-tarea.sh:102-137`).
5. **Leído:** el ejecutor tiene un límite por llamada configurable, 1200 segundos por omisión (`scripts/correr-tarea.sh:227-240`).
6. **Leído:** el gate combina tests, alcance e higiene con mutación; su código de salida determina si el cambio se conserva (`scripts/correr-tarea.sh:242-258`, `scripts/_comun.sh:145-174`).
7. **Leído:** hay reintentos con tratamiento separado de cuota, cortes y fallas repetidas; el máximo por omisión es dos (`scripts/correr-plan.sh:307-357`, `:48`).
8. **Leído:** el método retiene parches elegibles de mutación y puede volver al arquitecto si quedan mutantes (`scripts/_comun.sh:1635-1690`, `scripts/correr-todo.sh:525-570`).
9. **Medido según pilotos:** hubo una corrida de tres tareas con 3/3 verdes; pilotos más largos llegaron a G0, pero varios no cerraron en integración (`ESTADO.md:24-49`; `piloto-autonomo-7-luna.md:14-35`; `piloto-autonomo-8-luna.md:16-50`).
10. **Inferido:** hoy hay autonomía local por tarea, pero no autonomía confiable de punta a punta: la integración puede encontrar defectos que el gate local no observa y el flujo deriva rojos de integración a una persona (`scripts/correr-plan.sh:385-420`; piloto 8). La corrida T04 que el usuario relató refuerza el riesgo de regresión al reanudar, pero no la reejecuté.

## 2. Qué hace hoy la industria y la academia

Consulta del 2026-12-25. Las afirmaciones de resultados son de los autores de cada trabajo, no réplicas propias. No son evidencia de rendimiento en este repo.

- **Pipelines acotados siguen siendo un baseline serio.** Agentless propone localizar, reparar y validar con flujo fijo, evitando que el modelo decida cada paso; reporta 32% en SWE-bench Lite y USD 0,70 por issue con GPT-4o. Aporta una alternativa para comparar complejidad, no una prueba de autonomía multi-etapa ni una transferencia directa a modelos chicos. [Agentless (2024)](https://arxiv.org/abs/2407.01489).
- **Verificar de forma selectiva puede ahorrar inferencia.** SWE-VERIFIER (preprint del 21-oct-2026) usa un verifier de Qwen3.5-4B para disparar candidatos extra en menos del 4% de pasos; reporta mejoras pequeñas de resolución con 1,09–1,13× costo en dos modelos ejecutores. La señal novedosa es gastar más sólo donde el estado lo justifica; no demuestra que un juez chico pueda validar aceptación contractual acá. [SWE-VERIFIER](https://arxiv.org/abs/2610.30284).
- **Reusar intentos tiene evidencia más directa que reiniciar siempre.** SWE-Replay reutiliza trayectorias previas y ramifica desde pasos intermedios; reporta hasta 17,4% menos costo y hasta +3,8 puntos de resolución frente a escalado ingenuo en sus benchmarks. Está alineado con preservar progreso, aunque el mecanismo no equivale a copiar un diff completo ni se validó en este pipeline. [SWE-Replay](https://arxiv.org/abs/2601.22129).
- **La memoria mal seleccionada puede empeorar.** SWE Context Bench encuentra que contexto previo resumido y recuperado correctamente puede mejorar resolución y bajar tokens/tiempo; el contexto sin filtrar o incorrecto da beneficios limitados o negativos. La implicación es medir relevancia, no agregar memoria indiscriminadamente. [SWE Context Bench](https://arxiv.org/abs/2602.08316).
- **Los benchmarks de issue no sostienen por sí solos la promesa de proyectos largos.** RoadmapBench reporta 39,1% como máximo entre 13 modelos frontera en upgrades multiobjetivo de largo horizonte; sus autores advierten que el pass/fail de arreglos aislados no representa trabajo coordinado a escala de proyecto. No es comparación causal con este repo, pero sí contradice inferir autonomía de proyecto desde un benchmark de bugs. [RoadmapBench](https://arxiv.org/abs/2605.15846).
- **SWE-bench Verified quedó refutado como métrica limpia de progreso actual de modelos frontera.** OpenAI reporta defectos en al menos 59,4% de los casos auditados de un subconjunto de tareas difíciles y evidencia de exposición a fixes de entrenamiento. Es un análisis de OpenAI, con interés propio y un subconjunto sesgado por dificultad; refuta la lectura ingenua de su score, no el valor de tests independientes escritos para una tarea concreta. [OpenAI, 23-feb-2026](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/).
- **Un benchmark revisado tampoco elimina la necesidad de control del entorno.** SWE-Bench Pro V2 dice que reparó o retiró 480 de 731 tareas y endureció ejecución en contenedores limpios; su split completo llega a 99,4% para sistemas frontera, mientras su split difícil separa de 52,9% a 98%. La diferencia y el trabajo de auditoría muestran cuánto importa el grader y el split; el techo alto del set completo no demuestra autonomía general. [SWE-Bench Pro V2](https://arxiv.org/abs/2610.24206).
- **Industria:** mini-SWE-agent conserva un arnés deliberadamente pequeño y shell-first para que sea un baseline simple y reproducible. Es una decisión de diseño, no evidencia suficiente de que su configuración resuelva proyectos completos con modelos open-weight chicos. [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent).

## 3. Tres cuellos de botella

### 1. El veredicto local no equivale a integración correcta

**Medido según el piloto 8:** la tarea pasó el gate local, pero integración halló una migración ausente. El rojo dependió de una base SQLite heredada; con estado limpio el defecto habría entrado. La etapa terminó esperando intervención humana (`experimentos/piloto-autonomo-8-luna.md:16-50`). El pipeline deriva integración a etapas posteriores y el código del flujo conserva explícitamente el paso humano (`scripts/correr-plan.sh:385-420`).

**Inferencia:** el instrumento final no es independiente del estado persistente del proyecto y no cubre el ciclo de integración como un trabajo reparable, observable y repetible. Es el hueco más directo frente a “punta a punta”.

### 2. Se preserva una clase estrecha de progreso, no una trayectoria auditable

**Leído:** la reanudación guarda/aplica parches elegibles con la misma base, y la devolución al arquitecto se centra en mutantes (`scripts/_comun.sh:1635-1690`, `scripts/correr-todo.sh:525-570`). El plan existente registra que reintentos de autoría de tests arrancaron de cero y perdieron progreso útil (piloto 7, `:16-35`). **Aportado por el usuario:** en la corrida T04 actual hubo timeout, una reanudación empeoró el estado y hoy se arregló para retomar el mejor intento guardado. No confirmé esa corrida ni el alcance completo del arreglo.

**Inferencia:** la recuperación todavía se entiende como parche elegible y no como un checkpoint tipado que incluya base, tests, estado de gate, diagnóstico, etapa y presupuesto. Es frágil ante progreso que no sea “solo mutantes”.

### 3. La autoría del oráculo y los límites de inferencia pueden atascar el flujo

**Medido según pilotos:** piloto 7 superó G0 sin persona, pero cuatro intentos de autoría de tests terminaron en timeout, mutantes restantes y error de import. Piloto 8 pasó los tests en el primer intento y aun así omitió una migración necesaria. Los experimentos 7 y 8 muestran fallas en etapas distintas, no una causa única (`piloto-autonomo-7-luna.md:14-35`, `piloto-autonomo-8-luna.md:16-50`).

**Medido, exploratorio:** el pre-registro del 18/12 reporta 14/18 unidades E1 que pasaban tests visibles, 8/18 que ganaban requisitos sin regresiones y 16/18 frenadas sólo por mutación. El propio documento limita esta lectura: no demuestra que continuar no rompa tareas posteriores, y no cubre ciertos requisitos aguas abajo (`experimentos/plan-reconsideracion-20261218.md:279-330`). El A/B de mutación como bloqueo frente a señal ya está preregistrado; no duplicarlo como idea nueva.

**Inferencia:** mutación puede bloquear progreso útil, pero bajar esa barrera antes del A/B puede crear falsos verdes. Más importante para el largo plazo, el gate no puede descubrir una obligación ausente del contrato del arquitecto.

## 4. Mejoras propuestas, por impacto/costo

El costo es esfuerzo de ingeniería relativo; “alto impacto” quiere decir acercar cierres autónomos correctos, no mejorar un puntaje aislado.

### A. Integración autónoma en entorno limpio — impacto muy alto / costo medio

- **Qué cambiar:** convertir integración en etapa ejecutable y recuperable: checkout limpio del tronco, estado de datos declarado, migraciones desde estado vacío y previo, suite completa, registro de fallo, reparación acotada o reversión automática. Mantener el historial de cada decisión en `scripts/integrar.sh` y `scripts/correr-todo.sh`; no depender de un archivo residual del proyecto.
- **Experimento mínimo pre-registrado:** congelar una muestra de tareas integradas y un mapa de requisitos antes de correr. Ejecutar cada parche en dos estados iniciales fijados (limpio y con datos de versión previa). **Brazo nulo:** integrar sin reparación automática. **Intervención:** diagnóstico determinístico + ciclo limitado de reparación/revalidación. Incluir pares discriminantes: implementación con omisión sembrada debe fallar en ambos estados; implementación correcta debe pasar en ambos. Registrar cierre sin humano, falsos verdes, regresiones, reversiones y tiempo.
- **Regla de decisión:** no adoptar si sube cualquier falso verde; adoptar sólo si mejora la tasa de cierre integrado sin persona en las dos clases de estado y no rompe el control correcto. Si queda inconcluso, más tareas y mismo protocolo, no excepciones por repositorio.
- **Riesgo de overfitting:** sembrar sólo fallas de migración o SQLite. Contrarrestar usando más de un tipo de estado persistente y tareas nuevas congeladas antes de ejecutar.

### B. Checkpoints tipados y ramificación de reintentos — impacto alto / costo bajo-medio

- **Qué cambiar:** modelar cada intento como artefacto inmutable con base, diff, tests añadidos/cambiados, salida del gate por sección, causa de corte, etapa, modelo/proveedor y presupuesto consumido. Reanudar desde el checkpoint con más evidencia de progreso compatible con la base; validar antes de promover y conservar la ruta para volver atrás. Evitar mezclar diffs de bases distintas. Esto amplía la recuperación actual sin fijar modelo.
- **Experimento mínimo pre-registrado:** pares de tareas con checkpoints donde el último intento regresa y uno anterior conserva progreso, más controles donde sólo el último es válido. **Brazo nulo:** repetir con la política actual o reinicio limpio, presupuesto igual. **Intervención:** selección/checkpoint y ramificación. Par discriminante: un checkpoint con test/alcance regresivo no debe promoverse; el checkpoint anterior con test/alcance en verde debe poder retomarse. Medir gate final, regresiones, tiempo y llamadas por cierre.
- **Regla de decisión:** incorporar si mejora cierres finales en casos con progreso no monotónico y no aumenta promociones de checkpoint inválido; parar si el ahorro de llamadas aparece a costa de más rojos o falsos verdes.
- **Riesgo de overfitting:** diseñar sólo para timeouts de ejecutor. Incluir fallas de cuota, interrupción de plataforma, rojo de tests y cambio de etapa; congelar el criterio de “mejor” antes de ver resultados.

### C. Presupuesto de inferencia y cuotas como estado recuperable — impacto medio-alto / costo medio

- **Qué cambiar:** reemplazar límites aislados por presupuesto de corrida/etapa (tiempo, tokens si el proveedor los informa, llamadas y cuota), registrar progreso verificable por intervalo y hacer pausa/reanudación idempotente cuando la cuota se agota. Mantener modelo y proveedor como parámetros; admitir pool compartido y calentamiento sin tratar latencia inicial como error del ejecutor.
- **Experimento mínimo pre-registrado:** comparar política actual de límite fijo con política por etapa bajo el mismo presupuesto máximo y mismas tareas. **Brazo nulo:** límite y reintento actual. **Intervención:** checkpoint + presupuesto repartido por etapa y pausa automática ante cuota. Par discriminante: una corrida lenta pero progresiva no debe perder trabajo al alcanzar el límite; un proceso congelado o sin progreso debe detenerse. Medir cierres correctos por unidad de cuota, llamadas repetidas, falsos verdes y tiempo total.
- **Regla de decisión:** aceptar sólo si aumenta cierres correctos por cuota sin más falsos verdes ni reejecuciones duplicadas; separar fallas de proveedor y de agente en el análisis.
- **Riesgo de overfitting:** calibrar a la latencia y forma de cuota de NVIDIA actual. Usar señales portables y repetir con al menos dos perfiles de proveedor cuando exista acceso; no fijar un modelo en el código.

### Orden sugerido

1. Correr la fase confirmatoria A/B de mutación ya preregistrada, incorporando un chequeo de requisitos al final de integración; no cambiar primero la barrera.
2. Probar integración limpia y reparable (A), porque cubre el último tramo que hoy pide intervención.
3. Probar checkpoints tipados (B), incluyendo la recuperación actual como baseline.
4. Medir presupuesto/cuotas (C) con instrumentación y datos de uso reales.
5. Recién después considerar k candidatos o un verifier chico selectivo; la literatura ofrece señal, pero no evidencia directa para esta cadena ni para sus modelos actuales.

## 5. Qué sacaría o simplificaría

- **No agregaría otro juez general de LLM antes de medir los jueces actuales.** Aumenta costo y abre otra superficie de desacuerdo; la verificación extra debe dispararse por evidencia observable y compararse con brazo nulo.
- **No duplicaría la fase A/B de mutación.** Ya existe un protocolo con brazos, anulaciones, mapa de requisitos, métricas de falsos verdes y regla de decisión en `experimentos/plan-reconsideracion-20261218.md:142-225`. Hay que ejecutarlo con la instrumentación corregida.
- **Revisaría los chequeos que convierten “no aplicable” en una larga lista de excepciones por lenguaje.** Un resultado tipado (“pasó”, “falló”, “no se pudo medir”) y un resumen de propiedades no observadas es más interpretable que seguir sumando casos especiales; no eliminar cobertura sin su par discriminante.
- **No implementaría búsqueda k=4 antes de cerrar el baseline simple y la integración.** El plan ya posterga la búsqueda con estado hasta comparar k independiente (`plan-reconsideracion-20261218.md:210-225`); respetaría ese orden.
- **No mantendría dos rutas que hagan la misma validación con semánticas distintas.** Alinearía gates de plantilla y ejemplos, dejando sólo diferencias declaradas y testeadas. La auditoría reciente de `corridos_de` ya mostró que un resumen de salida no siempre mide ejecuciones efectivas.

## 6. Cambio chico realizado y verificación

Se afinó el conteo/veredicto unittest del gate para no inferir “hubo una aserción aprobada” restando `skipped` de `Ran N tests`: subtests saltados se cuentan distinto a métodos enteros omitidos y `expectedFailure` puede devolver código cero sin un test aprobado. El ajuste quedó en la plantilla y copias unittest pertinentes; se agregaron pruebas de regresión.

- **Rojo discriminante:** el contador viejo rechazaba una suite con un subtest exitoso y otro omitido; la política de código cero daba verde a una suite formada sólo por `expectedFailure`.
- **Control:** métodos completamente omitidos siguen sin contar como aprobación; suites con test aprobado quedan verdes.
- **Verde medido:** `TMPDIR=/Users/jose/prueba-clasificados-metodo/herramientas/revisiones/codex-20261225T210104Z-8afd081/codex-tmp PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -s -q -p no:cacheprovider pruebas/test_metodo.py::TestElPaso6NoLlamaVerdeAHaberCorridoCero pruebas/test_copias_del_gate.py::TestCopiasDelGate` → `17 passed in 109.60s`.
- **Sintaxis e higiene medidas:** `bash -n plantillas/gate.sh ejemplo-pacman/scripts/gate.sh ejemplo-clasificados/scripts/gate.sh && git diff --check` → código 0, sin salida.
- **Estado:** cambios verificados, pero sin commit. La escritura en `.git` falló con `fatal: Unable to create .../.git/index.lock: Operation not permitted`; no hice push ni toqué otra rama.

## Fuentes web

Consultadas el 2026-12-25: [Agentless](https://arxiv.org/abs/2407.01489), [SWE-VERIFIER](https://arxiv.org/abs/2610.30284), [SWE-Replay](https://arxiv.org/abs/2601.22129), [SWE Context Bench](https://arxiv.org/abs/2602.08316), [RoadmapBench](https://arxiv.org/abs/2605.15846), [SWE-Bench Pro V2](https://arxiv.org/abs/2610.24206), [OpenAI sobre SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent).
