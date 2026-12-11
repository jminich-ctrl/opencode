# Handoff del método y del piloto de clasificados

**2026-12-03. Para el agente que escribió `HANDOFF.md`.** Leé ese archivo completo antes de cambiar código. Su §6 conserva el trabajo sobre el proyecto de referencia y el §10 registra las correcciones del revisor. Esta continuación documenta un piloto independiente, los defectos del método que el piloto expuso y el trabajo que queda para medir autonomía. [Handoff original](HANDOFF.md)

## Estado al entregar

- **El catálogo funciona.** El checkout canónico es `/Users/jose/prueba-clasificados-metodo/arquitecto-api-gj8z_88p/catalogo`, commit `0639dba`, árbol limpio. Tiene publicación, listado, búsqueda por texto y categoría, ficha individual y persistencia SQLite. El gate de integración volvió a pasar con **55 tests del proyecto y 4 reservados**. La aceptación independiente ejercitó **6 de 6 requisitos por HTTP**. [Gate de integración](../../prueba-clasificados-metodo/evidencia-catalogo/catalogo-principal-t07-independiente-gate.log) · [Aceptación del encargo](../../prueba-clasificados-metodo/evidencia-catalogo/aceptacion-final.log)
- **Una implementación independiente de rutas pasó el gate de tarea.** T07 partió de `7015551`, con sus tests ya fijados. El quinto intento llegó a `5f817b9`. Su árbol coincide con el `0639dba` integrado y el gate de tarea confirmó alcance de un archivo, reversión detectada y cero mutantes vivos. Hubo guía humana entre intentos y correcciones en G0. El resultado acredita rutas en este piloto con asistencia. La corrida autónoma completa sigue por ejecutar. [Reintento final](../../prueba-clasificados-metodo/evidencia-catalogo/reintento-t07-longitud-n7oy7s7m-ejecucion.log) · [Gate de tarea](../../prueba-clasificados-metodo/evidencia-catalogo/gate-t07-mutador-interrumpible.log)
- **El método sigue con tres fallos reproducidos de su suite.** `metodo-agentes` quedó en `5a1af62`, con cambios locales de varias etapas y tareas sin integrar en un commit. La referencia histórica `ejemplo-clasificados` conserva su propio estado y sus mediciones. Sus endpoints y tasas de cierre se cuentan por separado del piloto. [Suite focalizada](../../prueba-clasificados-metodo/evidencia-catalogo/metodo-mutador-interrumpible-tests.log) · [Handoff original, §1 y §10](HANDOFF.md)

## Reproducir y abrir el catálogo

En la máquina del proyecto, el checkout de integración ya tiene `.base-ref` apuntando a su `HEAD`. Conservá esa base para el gate de integración. La base de tarea para mutación es `7015551` en el checkout independiente.

```bash
METODO=/Users/jose/metodo-agentes
PILOTO=/Users/jose/prueba-clasificados-metodo
CATALOGO="$PILOTO/arquitecto-api-gj8z_88p/catalogo"
INDEPENDIENTE="$PILOTO/reintento-t07-longitud-n7oy7s7m/catalogo"

cd "$CATALOGO" || exit 1
git show -s --format='%h %s' HEAD 0cf5751 d08764f 7015551
git status --short
test "$(git rev-parse HEAD)" = "$(cat .base-ref)" || exit 1
test "$(git rev-parse 'HEAD^{tree}')" = \
  "$(git -C "$INDEPENDIENTE" rev-parse 'HEAD^{tree}')" || exit 1
AGENTES="$METODO" RESERVADOS="$PILOTO/reservados-catalogo-respaldo" \
  PYTHONDONTWRITEBYTECODE=1 bash scripts/gate.sh
PYTHONDONTWRITEBYTECODE=1 python3 -B "$METODO/scripts/verificar-encargo.py" --exigir
```

Para verlo en el navegador, ejecutá esto desde la raíz del catálogo con un puerto local libre. Abrí `http://127.0.0.1:8002/`, publicá un aviso y probá buscarlo y abrir su ficha. La base temporal evita mezclar la demostración con avisos de otras corridas.

```bash
directorio_demo=$(mktemp -d "${TMPDIR:-/tmp}/catalogo-demo.XXXXXX") || exit 1
python3 -B -m src.web --puerto 8002 --base "$directorio_demo/avisos.sqlite3"
```

## Cómo se cerró el piloto

1. **Encargo y plan.** Se fijó la aceptación HTTP en git antes de convocar al arquitecto. `openai/gpt-6-luna` propuso la descomposición. G0 detectó un documento huérfano y dos enunciados para T05b. Se archivaron los borradores descartados fuera del catálogo, se validaron forma, coherencia, cobertura y etapas y se integró el plan en `8590c87`. Se mantuvieron T01–T04 del piloto. Las etapas nuevas fueron T05a, luego T05b y T06, y por último T07. [Revalidación de G0](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-g0-revalidado.log)
2. **Roles y modelos.** Luna trabajó como arquitecto y autor de los tests aceptados de las tareas nuevas. `Qwen3-Coder-30B-A3B` por ColabHive cerró T05a, migración y persistencia. En T05b quedó rojo en búsqueda sin distinción de mayúsculas con acentos. Luna cerró T05b con `casefold` y también T06, catálogo y ficha. Los perfiles locales `arquitecto.json` y `ejecucion.json` están junto al checkout. Este último conserva Qwen para `ejecutor` y `tester` como configuración base. Las corridas por API usaron cambios de rol por corrida. [T05a con Qwen](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-plan-tras-test-t05a.log) · [T05b con Qwen](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-ejecutar-t05b-qwen.log) · [T05b con Luna](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-ejecutar-t05b-api.log) · [T06 con Luna](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-ejecutar-t06-api.log)
3. **Corte durante T07.** OpenCode agotó el tiempo de su herramienta Bash mientras el ejecutor corría el gate dentro de la sesión. El mutador escribía sobre el archivo y quedó un centinela en `src/web.py`. La implementación recuperada pasó la suite funcional pero quedó roja en mutación. `ba43dfe` dejó un catálogo verificable utilizando una implementación de respaldo. Ese commit sirve para rastrear el primer cierre y el código vigente está en `0639dba`. [Recuperación del intento](../../prueba-clasificados-metodo/evidencia-catalogo/catalogo-cierre-t07-hop244s0-cierre.log) · [Cierre con respaldo](../../prueba-clasificados-metodo/evidencia-catalogo/arquitecto-api-gj8z_88p-cierre-referencia-t07.log)
4. **Cierre independiente.** Se ejecutaron cinco intentos con Luna desde el mismo commit de tests `7015551`. El primer intento arrancó con ese árbol. Los siguientes recibieron código del ejecutor anterior y el diagnóstico de los mutantes vivos, sin cambios a los tests fijados. En el cuarto quedó un mutante que rechazaba títulos de un carácter. Un control HTTP mostró que el mutante respondía `400` donde correspondía `303`. En el quinto, el runner hizo el gate tras salir OpenCode, devolvió `rc=0` y el árbol resultante se integró en `0639dba`. El único archivo que cambió respecto al respaldo fue `src/web.py`. [Primer reintento](../../prueba-clasificados-metodo/evidencia-catalogo/reintento-independiente-t07-okyrehc8-ejecucion.log) · [Cuarto reintento](../../prueba-clasificados-metodo/evidencia-catalogo/reintento-t07-puntual-piestnrh-ejecucion.log) · [Quinto reintento](../../prueba-clasificados-metodo/evidencia-catalogo/reintento-t07-longitud-n7oy7s7m-ejecucion.log)

Antes de esta descomposición hubo dos comprobaciones útiles para elegir equipo. En un ensayo supervisado se revalidó código de rutas escrito por `gpt-oss-20b` tras ampliar la cobertura. En un checkout de ese contrato anterior, Luna por API cerró T07 y pasó los seis controles HTTP. Las suites de esos ensayos eran distintas de la suite de 55 tests fijada para el cierre actual. [Revalidación de gpt-oss-20b](../../prueba-clasificados-metodo/evidencia-catalogo/gate-revalidacion-20b.log) · [Cierre anterior de Luna por API](../../prueba-clasificados-metodo/evidencia-catalogo/t07-api-chico-m_6ahy5z-cierre.log)

## Qué cambió en el método

| Tareas | Cambio y motivo |
|---|---|
| T01–T04 | Ruta del enunciado en el worktree, contexto de la configuración activa, contrato en el pedido y veredicto de uso en modo local. Los enunciados siguen marcados `pendiente`. Conciliá su estado con el diff y sus criterios antes de darlos por cerrados. |
| T05–T07 | Reconocimiento de imports de submódulos ya presentes, respeto del autor de tests primario y mutación del nodo AST exacto cuando hay llamadas anidadas. Los tres enunciados también figuran `pendiente`. |
| T08–T09 | G0 valida los archivos que quedaron tras un corte. El listado de agentes primarios se recoge completo en un archivo temporal antes de leerlo, para evitar truncarlo. |
| T10–T11 | La sonda reintenta una conexión SSE que devuelve sólo `: keep-alive`. Conserva el identificador con proveedor en el preflight y la etiqueta corta en métricas. La sonda específica de ColabHive se aplica a sus modelos. OpenCode ejerce la llamada real en los roles de API externa. |
| T12 | `scripts/mutar.py` restaura los bytes originales, incluidos finales de línea, al recibir `SIGINT` o `SIGTERM`. Termina el grupo de procesos de la suite y propaga la interrupción (`130` o `143`). La prueba cubre el mutante y el centinela. `SIGKILL` queda fuera de esa recuperación. |
| T13 | Con `AUTONOMO_LOCAL=1` el ejecutor corre la suite del proyecto y el runner ejecuta el gate después de que salga OpenCode. Así el chequeo definitivo queda fuera del tiempo límite de la herramienta del modelo. |

T08–T13 figuran `hecha` en [las tareas locales](../tareas). La sonda de Qwen que motivó T10 recibía HTTP `200` con SSE de keep-alive y sin contenido. La causa interna del proveedor quedó indeterminada. La sonda corregida recibió fragmentos de respuesta tanto para el pedido chico como para uno de 20 KB con seis herramientas. El modelo de ColabHive era `colabhive/f5d76140-5b4d-41c0-88da-dad6d11f341a`. [Sonda real](../../prueba-clasificados-metodo/evidencia-catalogo/sonda-qwen-y-roles-corregida.log) · [T12](../tareas/T12-restaurar-al-interrumpir-mutacion.md) · [T13](../tareas/T13-ejecutar-gate-desde-el-runner-autonomo.md)

## Rojos reproducidos del método

La última suite general registrada corrió 1.287 tests y dio seis fallos y tres salteados. En la repetición de esos seis, pasaron el de texto del aviso (tras restaurar `respuesta intermitente`) y los dos que necesitan escribir `.pyc` (con Python normal en una copia descartable). Después de T12 y T13, la suite focalizada corrió **25 tests, con 22 aprobados y los mismos tres fallos**. La suite general todavía requiere una corrida sobre el árbol final del método. Ejecutala en una copia que incluya el diff local, con `python3 -m unittest -v pruebas.test_metodo` y `PYTHONDONTWRITEBYTECODE` desactivado. [Suite general](../../prueba-clasificados-metodo/evidencia-catalogo/metodo-suite-keepalive-o7efz3au.log) · [Repetición de los seis](../../prueba-clasificados-metodo/evidencia-catalogo/metodo-repeticion-seis-fallos.log) · [Suite focalizada](../../prueba-clasificados-metodo/evidencia-catalogo/metodo-mutador-interrumpible-tests.log)

| Test | Qué se comprobó y cómo conservar su cobertura |
|---|---|
| `test_la_lista_de_agentes_se_lee_una_vez_por_intento` | Cuenta el texto `$(opencode agent list` en `planificar.sh`. Ahora lo recoge `primarios_opencode`. Un espía de OpenCode contó una llamada y recuperó ambos roles. La prueba debería contar llamadas y verificar los roles. |
| `test_la_extraccion_lee_el_log_real_de_T04` | Depende de `/Users/jose/tests-T04/.tests.log`. El archivo actual no contiene el evento de permiso que espera. Usá una muestra versionada en el propio test y ejercitá el extractor real con el formato de denegación capturado. |
| `test_el_test_correcto_no_queda_acusado` | Espera `rc=2` como si la mutación no cambiara nada. Su fixture ahora produce una mutación aritmética efectiva que los tests matan, por eso da `rc=0`. Conservá un control para la mutación efectiva y otro para el caso verificado sin mutantes efectivos que da `rc=2`. |

Esas tres pruebas quedaron intactas. Se pidió autorización para una tarea separada que corrija sus supuestos y preserve la cobertura. Al retomar, verificá si llegó esa autorización y aplicá `AGENTS.md`. La raíz del método carece de `scripts/gate.sh`; al probarlo devolvió `127` con `bash: scripts/gate.sh: No such file or directory`. El gate de proyecto que corresponde a este piloto se ejecuta dentro del catálogo.

## Orden para retomar

1. **Preservá el estado y cerrá la verificación del método.** Revisá `git status --short`, el diff y las tareas T01–T13. El árbol del método mezcla cambios en scripts, pruebas, documentación y `colabhive/scripts/sync_limits.py`, además de `HANDOFF.md`, `scripts/_motivo_del_modelo.py` y las tareas sin seguimiento. Integrá por tarea declarada. Si se autoriza el arreglo de las tres pruebas, hacelo en una tarea propia y corré la suite general en la copia aislada antes de comunicar un verde.
2. **Convertí en pruebas los dos problemas que todavía provocaron intervención.** `correr-plan.sh` entrega `MOTIVO` al reintento y abre un worktree nuevo. El cierre guiado conservó el diff del último ejecutor. Probá una reanudación nativa que reutilice ese diff sólo cuando coincidan tarea, base y tests fijados, el gate de alcance y la suite común ya hayan pasado, y el único rojo sea mutación. Añadí un control negativo de base cambiada. En otra tarea, reproducí el falso positivo de `scripts/_contrato.py` sobre atributos del parser HTML y `kwargs` de la infraestructura de test. El control debe aceptar esos datos internos y seguir rechazando campos de producto sin contrato.
3. **Medí autonomía con un piloto limpio.** Usá el encargo y la aceptación congelados como en `0cf5751` y `d08764f`, en un árbol sin la implementación que se quiere evaluar. Registrá de antemano roles y presupuesto de intentos. Desde el nuevo proyecto, `bash "$METODO/scripts/planificar.sh"` genera el plan y `AUTONOMO_LOCAL=1 bash "$METODO/scripts/correr-todo.sh"` lo valida y ejecuta, con el gate a cargo del runner. Configurá la suite reservada fuera del repo. El criterio de cierre es plan válido, tareas integradas, gate verde con sus controles y 6/6 por HTTP sin edición intermedia de prompts, contratos, código ni tests por una persona. Registrá por separado errores de herramienta o proveedor, rojos del plan, del autor de tests y del ejecutor. Este ensayo mide autonomía local. El despliegue sigue el flujo G5 del proyecto. [Pipeline y permisos de rol](../PIPELINE.md)
4. **Volvé a la pregunta del proyecto original.** Retomá el §6 en su orden. Reprocesá los 138 logs y las 70 filas fallidas históricas con `scripts/_atribucion.py`, empezando por los 33 `Read/Edit … failed`. Cerrá favoritos T16 en `ejemplo-clasificados` con evidencia HTTP propia. Publicá el reparto por causa y pre-registrá el experimento que compara el método completo con el arnés mínimo y un juez reservado externo. El catálogo es evidencia de producto y de fallos del método encontrados durante su construcción. El experimento comparativo sigue siendo necesario para medir el aporte del gate. [Plan original y precedentes](HANDOFF.md)

## Salida real del gate del catálogo al entregar

```text
base del diff: 0639dba2de0d — fijada por el runner
── 1. Tests
  ✓ Ran 55 tests in 0.462s
     · inspeccionó: scripts/correr-suite.sh, el mismo comando que valida los tests
── 2. Alcance
  ✓ árbol limpio (modo integración)
── 3. Higiene
  ✓ todo lo importado está declarado o es de la biblioteca estándar
     · inspeccionó: 4 archivo(s) .py contra los requirements*.txt,
       y los imports internos contra lo que cada módulo define
  ✓ sin archivos generados
  ✓ sin señales suprimidas
     · inspeccionó: 4 archivo(s), texto y árbol sintáctico
  ✓ ningún test clava una ruta absoluta
  ✓ sin TODO sueltos
── 5. Coherencia
  ✓ dependencias en una sola dirección: datos → vistas → web (2 arista/s entre capas)
  · costo de propagación: 55.6% sobre 3 módulos — con tan pocos módulos no se compara con nada; sirve la serie
  · sin ciclos entre módulos
── 6. Suite reservada
  ✓ Ran 4 tests in 0.088s de composición
     · inspeccionó: 1 archivo(s) reservado(s) en /Users/jose/prueba-clasificados-metodo/reservados-catalogo-respaldo

GATE VERDE
```
