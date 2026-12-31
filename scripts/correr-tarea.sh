#!/usr/bin/env bash
# Lanza una o varias tareas, cada una en su propio worktree de git.
#
# Se corre desde adentro del repo de tu proyecto (el que tiene tareas/):
#   bash $AGENTES/scripts/correr-tarea.sh T03              una tarea
#   bash $AGENTES/scripts/correr-tarea.sh T03 T04 T05      varias en paralelo
#   PARALELAS=4 bash $AGENTES/scripts/correr-tarea.sh T02 T03 T04    baja el tope
# El ejemplo de este repo, desde su raíz:
#   PROYECTO=ejemplo-pacman bash scripts/correr-tarea.sh T02
#
# Corren hasta PARALELAS a la vez (8 por defecto). Medido el 2026-09-21: una réplica
# admite 8 pedidos a la vez y el resto espera turno, así que pasado 8 el throughput ya
# no sube. Con la misma key, además, todas comparten su tope de pedidos por minuto.
# Ver INFRAESTRUCTURA.md.
#
# Cada tarea corre en ../trabajo-TNN sobre la rama tarea/TNN, con contexto limpio.
# Cuando el agente termina, el runner corre el gate y deja todo en ../trabajo-TNN/.tarea.log.
set -uo pipefail

PARALELAS="${PARALELAS:-8}"
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto   # RAIZ, PROYECTO, BASE: ver _comun.sh
cargar_entorno_colabhive
[ $# -gt 0 ] || { echo "uso: $0 T01 [T02 ...]" >&2; exit 1; }
[ $# -gt "$PARALELAS" ] && echo "· $# tareas, de a $PARALELAS por vez"

lanzar() {
  local id="$1"
  local archivo
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  [ -n "$archivo" ] || { echo "✗ $id: no existe tareas/${id}-*.md"; return 1; }
  # Absoluta DENTRO DEL WORKTREE, que es la única de las tres formas que anda:
  #   · absoluta del repo ORIGINAL -> OpenCode la ve como `external_directory` y la rechaza
  #     por permisos (es lo que decía el comentario que estaba acá, y es cierto);
  #   · relativa (`tareas/X.md`)   -> OpenCode la resuelve contra la RAÍZ DEL WORKTREE y no
  #     contra el `cd` del bloque que lanza al agente, y ahí no hay `tareas/`: el proyecto
  #     vive en `$wt/$PROYECTO`. Mató un intento de T05a el 2026-10-21 con «File not found»
  #     sobre `/Users/jose/tests-T05a/tareas/T05a-avisos-datos.md`, con el archivo presente
  #     en `/Users/jose/tests-T05a/ejemplo-clasificados/tareas/`.
  #   · absoluta del worktree      -> se lee. Lo prueba ese mismo log: falló con «File not
  #     found», no con un rechazo de permisos.
  # Se arma abajo, cuando `$wt` ya existe.
  local nombre_tarea
  nombre_tarea="$(basename "$archivo")"

  # El worktree se crea desde HEAD: los cambios sin commitear (al gate, por ejemplo)
  # NO viajan. Commiteá antes de lanzar.
  local wt; wt="$(ruta_limpia "$RAIZ/../trabajo-$id")"
  archivo="$(ruta_limpia "$wt/$PROYECTO/tareas/$nombre_tarea")"
  # En un reintento cuyo único rojo fue la mutación, el código del intento anterior se
  # reaplica en el worktree nuevo en vez de tirarse. Ver `parche_reanudable` en _comun.sh:
  # exige la misma base fijada que el HEAD de hoy. Se lee ANTES de borrar el worktree.
  local reanudar=""
  if [ -n "${MOTIVO:-}" ] && [ "${REANUDAR:-1}" = "1" ]; then
    reanudar="$(parche_reanudable "$wt" "$RAIZ" "$id")" || reanudar=""
  fi
  # El transcript del intento anterior, ANTES de borrar el worktree. Es el único lugar
  # donde está escrito por qué falló. Lo agregué primero a escribir-tests.sh y no acá, y
  # volví a perder un log en este camino: arreglar un lado y no el otro es el patrón que
  # este repo repite.
  # Transcript Y PARCHE. Guardaba sólo el transcript, y el código del intento se iba con el
  # worktree: de un intento que el gate reprobó no quedaba nada ejecutable.
  conservar_intento "$wt" "${id:-${TAREA:-tarea}}"
  # La base ANTES del `rm -rf`: `tirar_base_del_worktree` lee el `.entorno` del worktree para
  # saber cómo se llama la base, y el `rm -rf` se lo lleva. Es el mismo defecto que tenía
  # `escribir-tests.sh`, y el comentario de arriba lo anticipaba: «arreglar un lado y no el
  # otro es el patrón que este repo repite». Lo arreglé de un lado y no del otro el
  # 2026-10-25, y lo cantó el aviso nuevo en su primera corrida real —T15— porque la función
  # dejó de callarse cuando no puede saber qué tirar.
  tirar_base_del_worktree "$wt"
  rm -rf "$wt"
  git -C "$RAIZ" worktree remove --force "$wt" 2>/dev/null
  git -C "$RAIZ" branch -D "tarea/$id" 2>/dev/null
  # El worktree sale del árbol COMMITEADO. Un arreglo del contrato o del test que esté sin
  # commitear NO llega al agente, y no se entera nadie: el agente trabaja contra la versión
  # vieja, el gate lo juzga contra la vieja, y el rojo que sale no habla de lo que arreglaste.
  #
  # Pasó con T04: reescribí su contrato y su test —tres contradicciones, una de ellas un test
  # que sólo pasaba con un hash falso— y el agente implementó exactamente el contrato viejo,
  # con razón, porque es el que vio. Una corrida entera por una declaración que el lector no
  # recibe, que es la forma de falla que este repo repite.
  tarea_sin_commitear "$id" || return 1
  git -C "$RAIZ" worktree add -q -b "tarea/$id" "$wt" || { echo "✗ $id: no pude crear el worktree"; return 1; }

  # Base del diff FIJADA antes de que el agente toque nada. Sin esto, cualquier chequeo
  # de diff se vuelve ciego en cuanto el agente commitea: es el defecto más común de los
  # gates publicados. El gate la lee de acá y sólo deduce la base si el archivo no está.
  git -C "$wt" rev-parse HEAD > "$wt/.base-ref"

  local dir="$wt/$PROYECTO"
  # El venv del proyecto no viaja al worktree (está gitignorado), así que el gate Y EL
  # AGENTE correrían contra el intérprete del sistema y no verían las dependencias. Los dos:
  # ver `interprete_del_proyecto` en _comun.sh, que es la única casa de esto.
  interprete_del_proyecto "$BASE"

  # El entorno es responsabilidad del método, no de la tarea: el gate pone ROJO cuando
  # falta el corredor de tests —y hace bien— pero ese rojo no es del agente. Enlazamos
  # venv y node_modules del tronco antes de que empiece.
  bash "$AQUI/preparar-entorno.sh" "$dir" 2>&1 | sed 's/^/  /'

  # La línea base de tests, ANTES de que el agente toque nada. El método es tests-first: al
  # empezar la etapa el tronco tiene los tests de todas sus tareas y la implementación de
  # ninguna, así que la suite no puede estar verde. Sin esta lista, el gate de cada tarea la
  # vería roja por los tests de sus hermanas y ninguna podría cerrar.
  if [ -f "$dir/scripts/correr-suite.sh" ]; then
    ( cd "$dir" && bash scripts/correr-suite.sh --fallas > .tests-base 2>/dev/null ) || true
    # Sin `|| echo 0`: `grep -c` IMPRIME 0 y además sale 1 cuando no hay coincidencias, así
    # que el `||` agregaba un segundo cero y la variable valía «0\n0». Por eso el mensaje
    # salía partido en dos líneas —«· línea base: 0» / «0 test(s) ya fallando»— desde que se
    # escribió, y por eso el chequeo de abajo no disparaba nunca: comparaba contra «0». Es el
    # mismo `|| echo` que ya nos costó un «HTTP 000000» en la sonda.
    N_BASE="$(grep -c . "$dir/.tests-base" 2>/dev/null)"; N_BASE="${N_BASE:-0}"
    echo "  · línea base: ${N_BASE} test(s) ya fallando"
    # `fallas()` es un EXTRACTOR de la salida del corredor, o sea que sabe del stack igual que
    # `correr_suite`. Si la suite está ROJA y la lista salió vacía, el patrón no entiende a
    # este corredor — y «0 ya fallando» es lo que informa también un proyecto limpio, así que
    # el defecto no se ve. Con la línea base vacía el gate le cobra a esta tarea las fallas de
    # sus hermanas, que es justo lo que la línea base existe para evitar.
    #
    # Medido dos veces: en un proyecto JS (2026-10-26) `node --test` informa TAP
    # (`not ok 1 - ...`) y el patrón pedía el `FAIL: caso (Clase)` de unittest; y antes, en
    # clasificados, el patrón de vitest «no capturaba NINGUNA» — lo dice su propio comentario.
    #
    # El gate ya tiene su propia guarda para esto —«la suite da rojo y el extractor no
    # entendió su salida»— y está en los tres gates. Pero juzga al CERRAR y sólo si la suite
    # está roja en ese momento: no impide LANZAR con la línea base ya rota, que es una corrida
    # de agente gastada y un veredicto que después hay que explicar. Éste frena antes.
    ( cd "$dir" && bash scripts/correr-suite.sh >/dev/null 2>&1 ); RC_SUITE_BASE=$?
    if [ "$RC_SUITE_BASE" = "1" ] && [ "${N_BASE:-0}" = "0" ]; then
      echo "✗ la suite está en ROJO y la línea base salió VACÍA." >&2
      echo "  La función «fallas» de scripts/correr-suite.sh no entiende la salida de este" >&2
      echo "  corredor: es un EXTRACTOR y sabe del stack, igual que «correr_suite». Con la" >&2
      echo "  lista vacía el gate le va a cobrar a $id las fallas de sus hermanas." >&2
      echo "  Arreglá el patrón de «fallas» y volvé a lanzar." >&2
      exit 1
    fi
  fi

  # Después de la línea base, que es el estado ANTES del agente: el parche reanudado es
  # trabajo del agente y no entra en ella.
  local AVISO_REANUDADO=""
  if [ -n "$reanudar" ]; then
    if git -C "$wt" apply --binary "$reanudar" 2>/dev/null; then
      AVISO_REANUDADO="Tu intento anterior ya está aplicado en este worktree: pasó la suite y el alcance, y el gate sólo encontró mutantes vivos. Partí de ese código y no lo reescribas desde cero. "
      if [ -s "$reanudar.mutantes" ]; then
        AVISO_REANUDADO="${AVISO_REANUDADO}Los mutantes que quedaron vivos —sentencias que los tests ejecutan y no verifican— son éstos (archivo, cambio, sentencia; el número de línea puede haber cambiado): $(head -20 "$reanudar.mutantes" | tr '\n' ';') Para cada uno: si el contrato y las decisiones no piden esa conducta, sacala; si la piden, dejala y nombrala en tu resumen. No toques los tests. "
      fi
      echo "  · $id: reanuda sobre el parche del intento anterior cuyo único rojo fue la mutación (misma base)"
    else
      echo "  ⊘ $id: el parche del intento anterior no se pudo aplicar: arranca de cero"
    fi
    rm -f "$reanudar" "$reanudar.mutantes"
  fi

  # Modo manual: el método no depende de que haya una IA disponible. Preparamos el
  # worktree, mostramos la tarea, y la hace una persona; el gate decide igual.
  if [ "${MANUAL:-0}" = "1" ] || ! command -v opencode >/dev/null 2>&1; then
    [ "${MANUAL:-0}" = "1" ] || echo "· no encuentro opencode: modo manual"
    echo "▶ $id preparada para hacerla a mano"
    echo "    tarea:     $BASE/tareas/$(basename "$archivo")"
    echo "    trabajá en: $dir"
    echo "    al terminar: bash $AQUI/cerrar-tarea.sh $id"
    return 0
  fi

  # Antes de gastar una corrida de agente: ¿está arriba el modelo que va a usar? La sonda
  # existía y estaba cableada SÓLO en `correr-todo.sh`, así que esta puerta —la que usa la
  # guía, y la que `correr-plan.sh` llama por cada tarea— lanzaba a ciegas. Se escribió por
  # un incidente medido: el 27B tres horas caído mientras el ejecutor contestaba 200, y las
  # corridas muriendo con un rojo que nombraba la tarea en vez del modelo. Acá va la corta
  # —el ejecutor es el modelo que esta tarea usa— y de paso CALIENTA la réplica.
  if ! plataforma_responde; then
    echo "✗ $id no se lanza: el modelo del ejecutor no responde." >&2
    echo "  No es la tarea ni el agente. Esperá que la réplica vuelva y relanzá." >&2
    return 1
  fi

  echo "▶ $id lanzada en $dir"
  (
    cd "$dir" || exit 1
    # OpenCode guarda su estado en SQLite y dos procesos sobre la misma base
    # chocan con "database is locked": cada tarea necesita el suyo.
    # El gate endurece sus reglas cuando sabe que corre dentro de una tarea:
    # exige que haya cambios y aplica los límites de alcance.
    # Antes de gastar un intento: ¿sigue siendo el mismo instrumento? Editar un script con
    # una corrida en vuelo le hace ejecutar basura a bash, y el guardia de borde de etapa se
    # enteraba cuarenta minutos después. Ver `instrumento_se_movio` en _comun.sh.
    # `exit 1` y no `break`: esto corre dentro de la subshell `( ... ) &` de cada tarea, y
    # un `break` ahí no rompe el bucle de afuera — rompe nada y sigue como si el chequeo
    # hubiera pasado, que es la vacuidad de siempre. El código 1 lo lee el `wait` de abajo.
    if instrumento_se_movio; then
      echo "     No se lanza este intento. Relanzá la corrida desde cero." >&2
      exit 1
    fi
    export TAREA="$id"
    export XDG_DATA_HOME="$wt/.opencode-data"
    mkdir -p "$XDG_DATA_HOME"
    local log="$wt/.tarea.log" inicio
    inicio="$(date +%s)"
    # La concurrencia se mide ACÁ, antes de lanzar al agente, y viaja al registro en una
    # variable. `anotar_intento` la contaba sola, y corre DESPUÉS del agente y del gate: lo
    # que anotaba era «cuántas quedaban vivas cuando yo ya terminé». Medido en la tanda del
    # 2026-10-19: cuatro tareas arrancadas en 12 segundos, solapadas por completo, con
    # valores 1, 2, 2 y 0 que decrecen con el orden de finalización — y la que compitió con
    # tres durante sus 970 s enteros quedó anotada como 0, o sea como la única serializada.
    # La columna que existe para que el tiempo no mida la ocupación de la plataforma estaba
    # midiendo la ocupación de la plataforma.
    CONCURRENCIA_AL_ARRANCAR="$(pgrep -f "opencode run" 2>/dev/null | wc -l | tr -d ' ')"
    export CONCURRENCIA_AL_ARRANCAR
    # Igual que en escribir-tests.sh: lo que distingue un cuelgue de un agente lento es el
    # silencio, no el tiempo total.
    # El valor de INACTIVIDAD lo declara _comun.sh en un solo lugar. Acá decía 45,
  # que era el valor viejo: una tercera copia del mismo número, de las que quedan
  # viejas sin que nadie se entere.
  export LOG_VIGILADO="$log"
    # Se vacía y se abre para AGREGAR: el registro vive en la carpeta donde escribe el agente. Con
    # `>`, si lo pisa, lo que sigue va a la posición vieja y el hueco queda con bytes nulos: grep lo
    # toma por binario y `veredicto` decía ROJO con el gate en rc=0 (2026-12-30, T02 de recetas).
    : > "$log"
    {
      echo "=== $id · $(date -u +'%Y-%m-%d %H:%M:%S UTC')"
      # --agent ejecutor: primario con el harness mínimo (6 herramientas en vez de 10).
      # Medido: el cuerpo del request baja de 39.548 a 17.423 caracteres. Se puede cambiar
      # con AGENTE=build si hace falta delegar en subagentes desde la tarea.
      # La memoria de fallas verificadas sobre los archivos que esta tarea toca. Medido:
      # con memoria correcta 75% contra 25% sin ella, y memoria AJENA compra cero —así que
      # se entregan sólo los registros de tareas que comparten archivos, no todos—.
      MEM="$(memoria_para "$id" 2>/dev/null | head -c 4000)"
      # EL PEDIDO, A UNA VARIABLE Y AL DISCO. Es la ENTRADA del par de entrenamiento, y el
      # método guardaba la salida (el parche), la etiqueta (el veredicto) y no la entrada.
      # `conservar_intento` lo encuentra en `$wt/.pedido.txt` y lo copia con el mismo
      # timestamp y el mismo prefijo que el transcript, así el par se une por nombre.
      PEDIDO_DEL_AGENTE="${MEM:+Fallas YA verificadas en estos archivos, de corridas anteriores. No las repitas: $MEM }${MOTIVO:+Un intento anterior falló así: $MOTIVO. No repitas ese camino. }${AVISO_REANUDADO}Implementá la tarea descrita en $archivo. Leela completa antes de empezar. Respetá los archivos permitidos y prohibidos."
      if [ "${AUTONOMO_LOCAL:-0}" = "1" ]; then
        PEDIDO_DEL_AGENTE+=" Corré 'bash scripts/correr-suite.sh' y mostrá su salida real. Entregá el parche y el resultado de la suite: el runner ejecutará 'bash scripts/gate.sh' al salir el agente. Dejá el gate completo, incluida la mutación, al runner."
        PEDIDO_DEL_AGENTE="$(pedido_con_enunciado "$PEDIDO_DEL_AGENTE" "$archivo")" || exit 1
      else
        PEDIDO_DEL_AGENTE+=" Al terminar corré 'bash scripts/gate.sh' y mostrá su salida real."
      fi
      printf '%s' "$PEDIDO_DEL_AGENTE" > "$wt/.pedido.txt" 2>/dev/null || true
      # Lo que había antes de lanzarlo (con lo que escribe el runner), para el seguimiento. Por
      # CONTENIDO: con un parche reanudado el archivo ya está modificado, y `status --porcelain`
      # dice lo mismo antes y después de que el agente lo reescriba.
      huella_del_arbol() {
        { git -C "$wt" diff HEAD 2>/dev/null
          git -C "$wt" ls-files --others --exclude-standard 2>/dev/null \
            | while IFS= read -r f; do cksum "$wt/$f" 2>/dev/null; done; } | cksum
      }
      ANTES_EJE="$(huella_del_arbol)"
      # El gate que lance el agente muta con presupuesto (scripts/mutar.py); el del runner, entero.
      AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" env PRESUPUESTO_MUTACION="${PRESUPUESTO_MUTACION_EJE:-45}" \
        opencode run --agent "${AGENTE:-ejecutor}" \
        "$PEDIDO_DEL_AGENTE" 2>&1
      rc_eje=$?
      # LA MISMA SESIÓN, como el arquitecto (escribir-tests.sh). Con `opencode run`, una
      # respuesta que es sólo texto cierra la sesión. Medido el 2026-12-26 en T04 de
      # clasificados-v2: el ejecutor leyó el enunciado, los tests y las capas durante cuatro
      # minutos y terminó sin escribir nada, dos veces, hasta el punto muerto («no hay ningún
      # cambio»), y cada reintento volvió a leer todo de cero. Si salió bien, el worktree está
      # igual que como se lo dimos y no declaró IMPOSIBLE, se le dice «seguí» en SU sesión
      # (`--continue`; XDG_DATA_HOME es uno por worktree). Un parche reanudado ya es un cambio.
      seguir=0
      while [ "$rc_eje" = 0 ] && [ "$seguir" -lt "${SEGUIMIENTOS_EJE:-2}" ] \
            && [ "$(huella_del_arbol)" = "$ANTES_EJE" ] \
            && ! grep -qE '^ *IMPOSIBLE:' "$log" 2>/dev/null; do
        seguir=$((seguir+1))
        echo "  ↻ seguimiento $seguir: la sesión terminó sin cambiar ningún archivo; sigue la MISMA sesión"
        AVANCE_EN=. con_limite "${LIMITE_SEGUIMIENTO_EJE:-$SIN_AVANCE_S}" env PRESUPUESTO_MUTACION="${PRESUPUESTO_MUTACION_EJE:-45}" \
          opencode run --continue \
          --agent "${AGENTE:-ejecutor}" \
          "Seguí con la tarea $id: tu sesión terminó sin cambiar ningún archivo del proyecto. No vuelvas a leer lo que ya leíste. Escribí AHORA la implementación en los archivos que podés tocar (con la herramienta write o edit) y después corré 'bash scripts/correr-suite.sh'. Si la tarea no se puede hacer, escribí «IMPOSIBLE: <motivo>» y pará." 2>&1
        rc_eje=$?
      done
      # 142 = SIGALRM: cortado por tiempo. Se deja escrito en el log con la forma que
      # `error_del_agente` reconoce, así el intento queda como ERROR del agente y no como
      # "la tarea no se hizo", que es el diagnóstico equivocado.
      [ "$rc_eje" = "142" ] && echo "Error: el agente no respondió: $(motivo_del_corte "$log")"
    } >> "$log" 2>&1
    # El agente ya terminó. Recién ahora corre el gate, y el veredicto es su código de
    # salida: nunca lo que el agente escribió. Pasó de verdad: el modelo afirmó
    # "El gate.sh indica GATE VERDE" después de ver fallar el gate tres veces.
    # Otra vez, ahora que el agente ya escribió: una tarea de scaffolding CREA el
    # manifiesto (requirements.txt, package.json), y sin instalarlo el gate reprueba por
    # falta de corredor a la tarea que acaba de declararlo bien.
    echo "=== entorno ===" >> "$log"
    bash "$AQUI/preparar-entorno.sh" "$dir" >> "$log" 2>&1
    local error
    error="$(error_del_agente "$log")"
    registrar_defectos "$log" ejecutor "$id"
    cerrar_con_gate "$log" "$id"
    # El código del gate se captura ACÁ, pegado a la llamada. Estaba más abajo y en el medio
    # entró el bloque de memoria: `local rc=$?` pasó a leer el estado del `if`, que vale 0
    # cuando su condición es falsa, así que el runner imprimía «gate VERDE» SIEMPRE. El
    # método existe porque un agente dijo «GATE VERDE» con el gate rojo; esto era el arnés
    # haciendo lo mismo. Cualquier cosa que se inserte entre estas dos líneas lo repite.
    local rc=$?
    # Si llegó a verde DESPUÉS de haber fallado, el par (qué falló, qué lo arregló) es
    # memoria verificada: el veredicto lo dio un comando que puede reprobar. Es lo único
    # que el experimento A/B/C muestra que sirve, y lo estábamos tirando al log.
    if [ "$rc" -eq 0 ] && [ -n "${MOTIVO:-}" ]; then
      recordar_falla "$id" "$MOTIVO" \
        "$(git -C "$wt" diff --name-only HEAD~1 HEAD -- "$PROYECTO" 2>/dev/null \
           | grep -v '^$' | tr '\n' ' ' | cut -c1-200)"
    fi
    # Una línea por intento en el registro: las métricas leen datos, no adivinan del texto.
    #
    # El gate primero, SIEMPRE, también acá. El arreglo de abajo —«el ruido del log es una
    # nota, no un veredicto»— entró en el mensaje de consola y NO en el valor que se
    # escribe, así que el registro siguió contradiciendo al gate. Medido: T07, T27 y T06 del
    # 2026-10-04 tienen su commit `gate verde` al segundo exacto de una fila `ERROR`
    # —`cerrar_con_gate` commitea sólo con rc 0, así que el commit prueba el verde—, y
    # `metricas.sh` las informaba como «nunca llegaron a verde» y además las descontaba como
    # pérdida de plataforma. Un ⊘ tapando un sí, contra el modelo y contra la tarea a la vez.
    # La columna `modelo` se lee de la CONFIG, no se raspa del log. Raspar un UUID con un
    # regex sin anclar deja la columna vacía cuando el log no lo trae o trae otro hash hex
    # antes, y una columna vacía sin marca de que la medición falló es un dato que miente:
    # medido el 2026-11-29, hay 3 filas VERDE con `modelo` vacío (T17, T40 y T41 de pacman),
    # o sea tres éxitos que el dataset no puede atribuir a ningún modelo y que `de_un_modelo`
    # saca de la tasa entera. `escribir-tests.sh:208` ya lo hacía bien con el mismo campo:
    # dos resolvedores para el mismo hecho, y el que raspaba era el que mentía.
    anotar_intento "$id" "$(veredicto_registrado "$rc" "$error" "$log")" \
                   "$(( $(date +%s) - inicio ))" \
                   "$(modelo_del_agente "${AGENTE:-ejecutor}" 2>/dev/null | cut -c1-8)" \
                   "$log"
    # El gate primero, siempre. Antes esto miraba el error del agente ANTES del código del
    # gate, así que una tarea verde e integrada se informaba como «ERROR del agente» —y el
    # método predica que el juez es el comando—. El ruido del log es una nota, no un
    # veredicto.
    if [ "$rc" -eq 0 ]; then
      # Y no `echo "✓ $id gate VERDE"`. El gate puede salir 0 habiéndose ABSTENIDO en
      # chequeos: lo dice en su propia línea («con N chequeo/s que no pudieron correr») y
      # desde hoy los nombra, pero acá se mira sólo el código de salida —que es 0— y la
      # abstención se perdía en el límite. Quien monitorea una campaña lee ESTA línea, no
      # las novecientas del gate, así que un verde con agujeros se leía como un verde.
      linea_de_verde "$id" "$log"
      # El transcript del intento que SALIÓ BIEN. `conservar_intento` sólo se llamaba al
      # arrancar un reintento, así que de una tarea que cierra al primer intento no quedaba
      # NADA: la fábrica de dataset recogía los éxitos del camino de tests —`escribir-tests.sh`
      # conserva también cuando acepta— y cero del camino de implementación. Medido el
      # 2026-10-27 con el ensayo determinista: 21 tareas cerradas al primer intento dejaron 21
      # transcripts de escritura de tests y ninguno de implementación.
      #
      # Para entrenar hace falta el par: lo que falló y lo que anduvo. Con sólo fallas, el
      # dataset enseña a reconocer errores y no a escribir la implementación que cierra.
      conservar_intento "$wt" "$id" exito
      [ -n "$error" ] && echo "   (nota: la herramienta informó «${error}», y el gate pasó igual)"
    elif [ -n "$error" ]; then
      # ⊘ y no ✗. `veredicto_registrado` devuelve ERROR en cuanto hay falla de herramienta, así
      # que el registro ya dice ERROR mientras esta línea decía «gate ROJO»: dos nombres para la
      # misma fila, y el que yo leo cuando monitoreo una campaña era el equivocado. La corrida
      # f1793664018 informó «✗ T04c gate ROJO» por un permiso rechazado —83 segundos, el agente
      # no llegó a trabajar— y T04c cerró VERDE en el intento siguiente. Un rojo que no es del
      # agente, dicho con el símbolo del rojo del agente, es la clase de falso veredicto que
      # este método existe para no cometer.
      #
      # `ensayo.sh` ya excluía esta línea de su resumen con el filtro `gate ROJO`, así que el
      # lector no cambia de conducta; con ⊘ además deja de ser un `✗` y no vuelve a colarse si
      # alguien toca ese filtro.
      echo "⊘ $id: la herramienta falló y el gate no pudo juzgar: $error"
    else
      echo "✗ $id gate ROJO"
    fi
  ) &
}

LANZADAS=0
for id in "$@"; do
  # esperar a que se libere un lugar antes de lanzar la próxima
  while [ "$(jobs -rp | wc -l)" -ge "$PARALELAS" ]; do wait -n 2>/dev/null || sleep 1; done
  if lanzar "$id"; then LANZADAS=$((LANZADAS+1)); fi
done
wait
echo
PREF=""; [ "$PROYECTO" != "." ] && PREF="PROYECTO=$PROYECTO "
echo "Logs en $RAIZ/../trabajo-TNN/.tarea.log · resumen: ${PREF}bash $AQUI/estado.sh"

# El código de salida de este script nunca fue el canal del veredicto —el veredicto lo da el
# gate de cada tarea— pero si no se lanzó NINGUNA, salir 0 es decir que algo pasó. Pasa cuando
# el modelo del ejecutor no responde: la puerta se cierra bien y, sin esto, el que invocó se
# queda creyendo que la tarea está corriendo.
if [ "$#" -gt 0 ] && [ "$LANZADAS" -eq 0 ]; then
  echo "✗ no se lanzó ninguna de las $# tarea(s) pedidas: mirá el motivo arriba." >&2
  exit 1
fi
