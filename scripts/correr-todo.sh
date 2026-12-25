#!/usr/bin/env bash
# El plan entero, etapa por etapa, sin intervención: tests → tareas → integrar → siguiente.
#
#   bash $AGENTES/scripts/correr-todo.sh            # desde la etapa 1
#   bash $AGENTES/scripts/correr-todo.sh 3          # retomar desde la 3
#   SOLO_VER=1 bash $AGENTES/scripts/correr-todo.sh # qué haría, sin tocar nada
#   AUTONOMO_LOCAL=1 bash $AGENTES/scripts/correr-todo.sh # G0 y pruebas de uso automáticos
#
# Es el encadenado que faltaba. Antes cada paso era un comando y el humano los unía; eso no
# es mínima interacción, es un humano de utilería. Acá el humano hace tres cosas y ninguna
# es trabajo mecánico: firmar el plan, usar la cosa (G3) y desplegar (G5).
#
# **Se detiene y explica** en cada caso en que haga falta una decisión:
#   · los tests de una tarea no pasan su propia validación dos veces
#   · una tarea agota sus reintentos o queda en punto muerto
#   · el agente declaró una tarea IMPOSIBLE
#   · un merge agrega fallas nuevas al tronco
#   · el gate del tronco queda rojo al cerrar una etapa
#
# El flujo habitual conserva la firma y la revisión de uso. El modo local exige pruebas
# de uso para todas las claves del encargo. El despliegue es un paso aparte.
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Quién escribe los tests, en la PRIMERA línea (T07 del plan de ajuste; U03 del plan de
# unificación, 2026-12-11). Hay UN pipeline —(1) `escribir-tests.sh` (2) `correr-plan.sh`
# (3) `integrar.sh`, etapa por etapa— y `METODO_TESTS` sólo elige el autor del paso 1: por
# omisión el arquitecto (el autor medido, METODO.md §P2); `autor-chico` vuelve al autor
# retirado para reproducir mediciones viejas. No cambia nada más: el juez del ejecutor es
# `gate.sh` con cualquiera de los dos.
METODO_TESTS="${METODO_TESTS:-ta}"
case "$METODO_TESTS" in
  ta) AUTOR_TESTS=arquitecto
      echo "tests: arquitecto — scripts/escribir-tests.sh con AUTOR_TESTS=arquitecto; METODO_TESTS=autor-chico cambia el autor" ;;
  autor-chico) AUTOR_TESTS=chico
      echo "tests: autor chico — scripts/escribir-tests.sh con AUTOR_TESTS=chico, el autor retirado (METODO.md §P2)" ;;
  *) echo "✗ METODO_TESTS=$METODO_TESTS: vale «ta» o «autor-chico»" >&2; exit 1 ;;
esac
export AUTOR_TESTS
. "$AQUI/_comun.sh"
cargar_entorno_colabhive
ubicar_proyecto
DESDE="${1:-1}"
SOLO_VER="${SOLO_VER:-0}"
AUTONOMO_LOCAL="${AUTONOMO_LOCAL:-0}"
PLAN="$BASE/PLAN.md"

[ -f "$PLAN" ] || { echo "✗ No hay $PLAN. El plan es G0: sin plan no se ejecuta." >&2; exit 1; }

verificar_encargo() {
  BASE="$BASE" ENCARGO="${ENCARGO_NOMBRE:-OBJETIVO.md}" python3 "$AQUI/verificar-encargo.py" "$@"
}

# En modo local autónomo, G0 se verifica con forma, coherencia y cobertura.
if [ "$AUTONOMO_LOCAL" != "1" ] && grep -qE '^\*\*Estado del gate G0:\*\*.*borrador' "$PLAN"; then
  echo "✗ El plan sigue marcado como «borrador»." >&2
  echo "  G0 lo firma una persona: es lo único que no se automatiza (HUMANO.md §1)." >&2
  echo "  Cuando lo hayas revisado, cambiá esa línea por: aprobado por <quién> el <fecha>" >&2
  exit 1
fi

# Y el gate humano G3 tiene que estar ESCRITO, con preguntas cerradas. Misma puerta y mismo
# criterio que la firma de G0: es algo que pone una persona, y lo que se puede saber antes se
# dice antes —gastar 21 corridas de agente para descubrir al final que nadie escribió las
# preguntas de lo que ningún comando puede medir es el peor orden posible.
#
# El Pacman es la evidencia: 8 tareas cerradas, 54 tests en verde, y cinco problemas en el
# primer minuto de juego —teclas que se perdían, un solo fantasma, personajes que se
# atravesaban—, ninguno roto según los tests porque ninguno era testeable y por eso ninguno
# estaba en el plan. Su PLAN.md no tenía la sección hasta el 2026-10-27.
if [ "$SOLO_VER" != "1" ] && [ "$AUTONOMO_LOCAL" != "1" ] && ! preguntas_de_g3 "$PLAN" >/dev/null 2>&1; then
  echo "✗ $PLAN no declara el gate humano G3 con preguntas cerradas." >&2
  preguntas_de_g3 "$PLAN" >&2 2>&1 || true
  echo "  Lo escribe una persona, igual que la firma de G0: la plantilla lo trae en" >&2
  echo "  plantillas/PLAN.md. Sin eso, esto termina verde y malo." >&2
  exit 1
fi

# El tronco tiene que estar limpio ANTES de arrancar, no al integrar. `integrar.sh` ya lo
# exige —mergear encima mezcla el trabajo de quien edita con el del agente— pero lo
# descubría al final: la etapa 1 de clasificados gastó 13 minutos y cuatro intentos, llegó
# a VERDE, y se detuvo ahí porque quien mira la corrida había editado un archivo mientras
# corría. Lo que se puede saber antes, se dice antes.
SUCIO="$(git -C "$RAIZ" status --porcelain | grep -v '^?? ' || true)"
# En el modo local autónomo nadie commitea el plan entre G0 y G1: `planificar.sh` lo deja
# escrito y sin commitear, y esta puerta lo rechazaba. Medido el 2026-12-03 al preparar el
# piloto limpio del catálogo: la corrida «sin intervención» necesitaba una persona para el
# `git commit`. Si lo único cambiado son el plan y los enunciados, se aceptan acá y se
# commitean DESPUÉS de que forma, coherencia y cobertura validen. Cualquier otro archivo
# rastreado y cambiado sigue frenando, y sin AUTONOMO_LOCAL no cambia nada.
PLAN_SIN_COMMIT=""
if [ "$AUTONOMO_LOCAL" = "1" ] && [ "$SOLO_VER" != "1" ]; then
  PREFIJO="$(cd "$BASE" && git rev-parse --show-prefix)"
  PATRON_PLAN="^$(printf '%s' "$PREFIJO" | sed 's/[.[\*^$]/\\&/g')(PLAN\.md|OBJECIONES-G0\.md|tareas/[^/]+\.md)$"
  AJENOS="$(git -C "$RAIZ" status --porcelain | grep -v '^?? ' | cut -c4- | grep -vE "$PATRON_PLAN" || true)"
  if [ -z "$AJENOS" ]; then
    PLAN_SIN_COMMIT="$(git -C "$RAIZ" status --porcelain --untracked-files=all | cut -c4- \
                       | grep -E "$PATRON_PLAN" || true)"
    SUCIO=""
  fi
fi
if [ -n "$SUCIO" ] && [ "$SOLO_VER" != "1" ]; then
  echo "✗ El tronco tiene cambios sin commitear:" >&2
  echo "$SUCIO" | head -10 | sed 's/^/    /' >&2
  echo "  Commitealos o descartalos antes de arrancar: el worktree de cada tarea se crea" >&2
  echo "  de HEAD, así que lo que no está commiteado no viaja, y al integrar se mezclaría" >&2
  echo "  con el trabajo del agente." >&2
  exit 1
fi

# Los jueces que corren en el proyecto son los del método que corre, no los del día en que se
# armó el esqueleto (`jueces_al_dia`, en _comun.sh).
if [ "$SOLO_VER" != "1" ]; then
  jueces_al_dia "$BASE" "$AQUI/.." || exit 1
fi

# Y la forma del plan, antes de gastar una sola llamada al modelo.
echo "══ verificando el plan antes de arrancar"
(cd "$BASE" && PLAN=PLAN.md python3 "$AQUI/validar-plan.py") || {
  echo "✗ El plan no valida. Arreglalo antes de lanzar 27 tareas sobre él." >&2; exit 1; }
# T32. En modo autónomo nadie firma G0, así que nadie cierra las decisiones abiertas. En el
# piloto 8 el plan decía «indicar el slug por defecto antes de lanzar T05», el G0 automático
# lo commiteó y T05 se lanzó igual: un modelo contestó IMPOSIBLE y los demás eligieron una
# respuesta sin decirlo. Una decisión abierta que nombra una tarea pendiente frena acá, antes
# del commit del G0 automático y de cualquier etapa. Sin modo autónomo la cierra quien firma.
if [ "$AUTONOMO_LOCAL" = "1" ]; then
  python3 "$AQUI/decisiones_abiertas.py" "$PLAN" || {
    echo "✗ hay una decisión abierta que bloquea una tarea pendiente. No hay respuesta" >&2
    echo "  correcta: la cierra una persona, en OBJETIVO.md, y el plan se rehace." >&2
    exit 1; }
fi
# Las objeciones de otra familia (objetar-plan.sh, desde planificar.sh): si existen, cada una
# tiene su respuesta —aceptada y aplicada, o descartada con motivo— antes de gastar una tarea.
# Si no existen, se dice: el plan no pasó por el revisor de otra familia.
if [ -f "$BASE/OBJECIONES-G0.md" ]; then
  python3 "$AQUI/objeciones.py" respuestas "$BASE/OBJECIONES-G0.md" | sed 's/^/  /'
  [ "${PIPESTATUS[0]}" -eq 0 ] || {
    echo "✗ hay objeciones de G0 sin responder. Las responde el arquitecto:" >&2
    echo "  bash $AQUI/planificar.sh  (o a mano, en «## Respuestas del arquitecto»)" >&2
    exit 1; }
elif git -C "$BASE" log -1 --format=%h -- OBJECIONES-G0.md 2>/dev/null | grep -q .; then
  # Estuvo commiteado y ya no está: borrar las objeciones no es responderlas.
  echo "✗ OBJECIONES-G0.md estuvo en el repo y desapareció: las objeciones se responden, no se borran" >&2
  exit 1
else
  echo "  ⊘ el plan no tiene OBJECIONES-G0.md: no lo atacó un revisor de otra familia (planificar.sh lo hace)"
fi
# Y el cruce ENTRE tareas, que `validar-plan.py` no hace: mira una tarea a la vez.
# Los dos defectos más caros del 2026-10-19 eran de a dos tareas — una exigía autorización sin
# dar el medio, otra pedía un hash que el login no puede verificar— y las dos pasaban sus
# propios tests. Cuesta un segundo acá y costó una hora de agente no tenerlo.
if [ -f "$AQUI/coherencia.py" ]; then
  # Código 3 = «no se pudo verificar, es del método o del entorno». Hay que separarlo ANTES
  # de concluir nada del plan: con el `python3` de macOS (3.9) este chequeo se caía y esta
  # puerta lo informaba como «el plan se contradice entre tareas». Ver EMPEZAR.md §0.
  PROYECTO="$BASE" python3 "$AQUI/coherencia.py"; RC_COH=$?
  if [ "$RC_COH" -eq 3 ]; then
    echo
    echo "✗ el cruce entre tareas NO se pudo verificar (el motivo está arriba)." >&2
    echo "  No es un defecto de tu plan: es el entorno. Y una puerta que no puede correr sus" >&2
    echo "  chequeos no autoriza 21 tareas de agente — MEDICION.md §4." >&2
    exit 1
  fi
  if [ "$RC_COH" -ne 0 ]; then
    echo
    echo "✗ el plan se contradice entre tareas. Una tarea que importa algo que nadie provee no"
    echo "  es ejecutable: el agente lo va a inventar, y después va a iterar contra su propio"
    echo "  ImportError hasta agotar el tiempo. Eso lo decide quien planifica, no el agente."
    exit 1
  fi
fi

if [ "$AUTONOMO_LOCAL" = "1" ] && [ "$SOLO_VER" != "1" ]; then
  echo "── cobertura de pruebas de uso"
  verificar_encargo --solo-cobertura || exit 1
fi

# `RECORDAR=si-falta`: la primera corrida de un plan APROBADO —la firma de G0 ya se
# verificó arriba— guarda la huella de cada enlace requisito↔tarea en `.cobertura.json`, y
# las corridas siguientes comparan contra ella. Sin eso, este chequeo sólo sabe si hay alguna
# tarea que NOMBRE el requisito, y un requisito se puede debilitar sin dejar de ser nombrado.
# «si-falta» y no «1»: re-bendecir en cada corrida haría que la comparación siempre diera
# «igual», que es la forma de que el chequeo sea decoración.
# `SOLO_VER=1` promete «qué haría, sin tocar nada», así que en ese modo no se registra ni se
# commitea: un ensayo que deja un commit es un ensayo que miente.
RECORDAR_COB="si-falta"; [ "$SOLO_VER" = "1" ] && RECORDAR_COB=""
(cd "$BASE" && ENCARGO="${ENCARGO:-OBJETIVO.md}" PLAN=PLAN.md RECORDAR="$RECORDAR_COB" \
   python3 "$AQUI/cobertura.py") || {
  echo "✗ El plan no cubre el encargo. Eso se decide arriba, no acá." >&2; exit 1; }
if [ -n "$PLAN_SIN_COMMIT" ]; then
  echo "── G0 automático: se commitea el plan tal como lo dejó el arquitecto"
  printf '%s\n' "$PLAN_SIN_COMMIT" | sed 's/^/    /'
  # shellcheck disable=SC2086
  git -C "$RAIZ" add -- $PLAN_SIN_COMMIT \
    && git -C "$RAIZ" commit -q -m "G0 automático: plan validado en forma, coherencia y cobertura" \
         -- $PLAN_SIN_COMMIT \
    || { echo "✗ no pude commitear el plan validado" >&2; exit 1; }
fi
[ "$SOLO_VER" = "1" ] || commitear_cobertura

# El stderr NO va a /dev/null: ahí viajan los dos avisos de que el corte de etapas puede
# estar mal —«sin archivos declarados, no se les puede aplicar la regla del choque» de
# _etapas.py, y «el plan declara etapas en un formato que el runner no lee entero» de
# correr-plan.sh—. Callados, dos tareas que escriben el MISMO archivo pueden salir en la misma
# etapa, en paralelo: es la falla que _etapas.py existe para evitar y que ya pasó una vez acá
# (BITACORA §13). El síntoma aparece tres pasos después, en `integrar.sh`, como un conflicto
# de merge que acusa a la segunda tarea.
#
# `planificar.sh` hace lo contrario con la misma sonda: captura sólo stderr y lo imprime. El
# que lo tiraba era el único que corre sin nadie mirando.
AVISOS_ETAPAS="$(mktemp)"
# El código de salida de `correr-plan.sh`, no el del `sed`: la salida vacía es el MISMO
# síntoma de tres estados distintos —el plan terminado, el plan sin tabla de tareas y el plan
# que no se puede ordenar— y el único que los separa es el código. Leído a través del pipe,
# con las 19 tareas de `ejemplo-pacman` en ✅ esto decía «✗ No pude deducir las etapas del
# plan» y salía 1: un plan correcto y terminado acusado de ilegible, que es el veredicto falso
# más caro de los tres porque manda a arreglar lo que está bien.
#
# `correr-plan.sh` ya tenía esta lección escrita adentro, al pie del arreglo de su propio
# `rc_etapas`. La aprendió el script que calcula las etapas y no el que lo llama: así es como
# una lección se pierde. Octava vez en este repo que un código de salida se lee del
# envoltorio y no del programa.
SALIDA_ETAPAS="$(SOLO_ETAPAS=1 bash "$AQUI/correr-plan.sh" 2>"$AVISOS_ETAPAS")"; RC_ETAPAS=$?
ETAPAS_TXT="$(printf '%s\n' "$SALIDA_ETAPAS" | sed -n 's/^  ETAPA [0-9]*: //p')"
if grep -q ⚠ "$AVISOS_ETAPAS" 2>/dev/null; then
  # El encabezado NO afirma la causa. Decía «pueden poner dos tareas que escriben el mismo
  # archivo en la misma etapa», que era la única causa que había cuando se escribió; desde el
  # 2026-11-29 también avisa por cobertura —pendientes que ninguna etapa nombra, o etapas que
  # nombran tareas que la tabla no tiene—, y un encabezado que nombra la causa equivocada es
  # un veredicto que no nombra a su sujeto.
  echo "⚠ el corte de etapas se dedujo CON AVISOS — leelos:"
  echo "   (dos tareas sobre el mismo archivo en una etapa, o etapas que no cubren la tabla)"
  sed 's/^/     /' "$AVISOS_ETAPAS"
fi
if [ "$RC_ETAPAS" -ne 0 ]; then
  # El motivo lo dijo `correr-plan.sh`, y es de quien planifica: un ciclo, una dependencia a
  # una tarea que no está en la tabla, un plan sin tabla. Se repite acá porque su stdout se
  # capturó y si no se imprime el rojo no dice qué pasó.
  printf '%s\n' "$SALIDA_ETAPAS" >&2
  sed 's/^/  /' "$AVISOS_ETAPAS" >&2
  rm -f "$AVISOS_ETAPAS"
  echo "✗ el plan no es ejecutable: el motivo está arriba y lo arregla quien planifica." >&2
  exit 1
fi
rm -f "$AVISOS_ETAPAS"
if [ -z "$ETAPAS_TXT" ]; then
  # Terminado, no ilegible. Y con código 0, porque no hay nada roto: lo que queda son los
  # gates que no son de comando.
  # Su propia línea —«todas las tareas están marcadas como hechas: no hay nada que lanzar»—
  # ya lo dice, así que no se repite: lo que falta es qué hacer con eso.
  printf '%s\n' "$SALIDA_ETAPAS"
  if [ "$AUTONOMO_LOCAL" = "1" ]; then
    [ "$SOLO_VER" != "1" ] || exit 0
    verificar_encargo --exigir
    exit $?
  fi
  echo "  Nada roto. Lo que sigue no lo corre este runner: G3 —la prueba de uso, con las"
  echo "  preguntas del plan— y G5, el despliegue. Para ver al agente trabajar, escribí una"
  echo "  tarea nueva con plantillas/TAREA.md, commiteala y lanzala."
  exit 0
fi

# Y la plataforma tiene que responder. Arrancar diez etapas contra una API caída gasta
# horas de reintentos y produce diagnósticos que señalan al agente.
if [ "$SOLO_VER" != "1" ]; then
  plataforma_responde_la_corrida || exit 1
fi

# Y los contextos declarados tienen que ser los reales. Declarar `limit.context` más
# grande que el `max_model_len` del servido hace que CADA tarea muera con un 400 que no se
# parece a su causa: el método lo informaba como «el agente no escribió el test». Pasó con
# un modelo servido con 5312 tokens cuya ficha nominal dice 128000 — la ficha del modelo no
# es el contrato del endpoint.
#
# `sync_limits.py` existía desde hacía semanas y hasta estaba nombrado en INFRAESTRUCTURA.md
# como la respuesta exacta a ese 400, pero era un paso manual de un runbook. Una cura que
# depende de que alguien se acuerde no es parte del método: es documentación.
# Desde el 2026-12-07 se sincroniza SOLO, en las dos direcciones (decisión de Jose): los
# límites declarados tienen que ser los que la plataforma sirve. Declarar de menos no da un
# 400, pero le recorta la memoria al agente: el ejecutor corrió semanas declarado con 31000
# y servido con 262144, y OpenCode compactaba la conversación a 1/8 de lo que tenía.
# Con la sonda apagada (agentes que no son de la plataforma) tampoco se sincroniza: escribiría
# la config activa con lo que sirve una plataforma que esta corrida no usa.
if [ "$SOLO_VER" != "1" ] && [ "${SONDA_PLATAFORMA:-1}" != 0 ] && [ -f "$AQUI/../colabhive/scripts/sync_limits.py" ]; then
  DRIFT_TODO="$(python3 "$AQUI/../colabhive/scripts/sync_limits.py" --activa 2>/dev/null | grep -E '^  →' || true)"
  if [ -n "$DRIFT_TODO" ]; then
    echo "  · sincronizo los limit.context con lo que sirve la plataforma:"
    printf '%s\n' "$DRIFT_TODO" | head -12 | sed 's/^/    /'
    python3 "$AQUI/../colabhive/scripts/sync_limits.py" --activa --write >/dev/null 2>&1 \
      || echo "  ⊘ sync_limits.py --write falló: los límites NO se sincronizaron" >&2
    DRIFT_TODO="$(python3 "$AQUI/../colabhive/scripts/sync_limits.py" --activa 2>/dev/null | grep -E '^  →' || true)"
  fi
  # Lo que quede DE MÁS después de escribir sí frena: cada tarea moriría con un 400 (T23).
  DRIFT="$(printf '%s\n' "$DRIFT_TODO" | contexto_de_mas)"
  if [ -n "$DRIFT" ]; then
    echo "✗ quedaron contextos declarados MAYORES que los que sirve la plataforma, aun después de sincronizar:" >&2
    echo "$DRIFT" | head -6 | sed 's/^/  /' >&2
    echo "  Cada tarea moriría con un 400 que no se parece a su causa. Mirá la salida de:" >&2
    echo "    python3 $AQUI/../colabhive/scripts/sync_limits.py --activa --write" >&2
    exit 1
  fi
fi

ETAPAS=()
while IFS= read -r l; do [ -n "$l" ] && ETAPAS+=("$l"); done <<< "$ETAPAS_TXT"
echo "══ ${#ETAPAS[@]} etapa(s); empezando en la $DESDE"

# Una sola corrida a la vez. Dos sobre los mismos worktrees se pisan —cada tarea borra y
# recrea el suyo—, y mientras una corre nadie puede editar los scripts: bash lee el archivo
# por posición mientras ejecuta, así que insertar líneas en un script en curso le hace
# ejecutar basura. Está escrito en METODO.md «Tres cosas que muerden» y lo incumplí igual,
# con la regla a la vista. Una regla que vive sólo en un documento es una regla que se
# incumple.
# La huella del CONTENIDO de los scripts, no del commit: lo que bash está leyendo es el
# archivo en el árbol, y lo lee por posición mientras ejecuta. Si cambia a mitad de corrida,
# los offsets se corren y el intérprete ejecuta pedazos de otro programa.
#
# La regla de no editar durante una corrida está escrita en METODO.md «Tres cosas que
# muerden» y la incumplieron las dos personas que la conocían: quien la escribió y yo, el
# 2026-10-19, mergeando tres veces con el plan en vuelo. El síntoma: la corrida salió del
# bucle de etapas después de la PRIMERA y cayó en el `echo` final, así que informó «Todas
# las etapas en verde» con siete etapas sin tocar. Dos veces, y en el log quedaron las dos.
#
# Y mi error fue peor que el descuido: afirmé que era seguro porque git reemplaza con
# rename. No lo hace para los archivos del árbol de trabajo —los abre con O_TRUNC y los
# reescribe en el mismo inodo—, así que el bash en curso ve el archivo cambiar debajo.
#
# Una regla que vive sólo en un documento es una regla que se incumple. Ahora es un comando.
# Fija la huella para TODA la corrida, y la heredan los hijos: `escribir-tests.sh` y
# `correr-tarea.sh` la verifican antes de cada intento con `instrumento_se_movio`.
instrumento_se_movio >/dev/null 2>&1 || true   # la fija si no estaba
HUELLA_SCRIPTS="$HUELLA_INSTRUMENTO"

# Por un LOCKFILE con el pid, no por `pgrep -f`. `pgrep -f` matchea cualquier proceso cuya
# línea de comando MENCIONE la cadena, y no puede distinguir una corrida de una mención: el
# 2026-10-20 mató un relanzamiento del plan porque mi propia suite de tests tenía
# `"scripts/correr-todo.sh"` en su línea de comando, dentro de una lista de archivos. El
# mensaje decía «ya hay una corrida activa (pid 45489)» y 45489 era un `python3 -m unittest`.
#
# Es la misma forma que este repo encontró quince veces el día anterior: un chequeo que lee
# texto confunde la mención con la cosa. El lockfile no se confunde — lo escribe sólo quien
# corre de verdad— y se verifica que el pid esté vivo, así que una corrida muerta a lo bruto
# no deja el plan trabado para siempre.
#
# Va en `.metricas/`, que ya está en el .gitignore: un lockfile commiteado sería peor que el
# problema que resuelve.
LOCK="$RAIZ/.metricas/corrida-activa"
mkdir -p "$(dirname "$LOCK")"
OTRA=""
if [ -f "$LOCK" ]; then
  PID_LOCK="$(cat "$LOCK" 2>/dev/null)"
  case "$PID_LOCK" in
    ''|*[!0-9]*) : ;;                                  # lockfile corrupto: se ignora
    "$$") : ;;                                         # el nuestro
    *) kill -0 "$PID_LOCK" 2>/dev/null && OTRA="$PID_LOCK" ;;
  esac
fi
if [ -n "$OTRA" ] && [ "$SOLO_VER" != "1" ]; then
  echo "✗ Ya hay una corrida activa (pid $OTRA)." >&2
  echo "  Dos corridas se pisan: cada tarea borra y recrea su worktree. Y mientras una" >&2
  echo "  corre, editar un script le hace ejecutar basura —bash lo lee por posición—." >&2
  echo "  Esperá a que termine, o cortala: kill $OTRA" >&2
  exit 1
fi
# Y se toma el lock, que se suelta al salir por cualquier vía.
if [ "$SOLO_VER" != "1" ]; then
  echo "$$" > "$LOCK"
  trap 'rm -f "$LOCK"' EXIT
fi

# Los números de etapa NO son estables entre corridas. Las etapas se deducen del grafo de
# dependencias sobre las tareas PENDIENTES, así que en cuanto una cierra, las que siguen se
# corren un lugar. Pasó: la etapa 1 era «T06a T08» y la 2 «T06b T12 T29»; al cerrar la 1, la
# 2 pasó a ser la 1, y retomar con `correr-todo.sh 2` salteó tres tareas sin un solo aviso.
#
# El argumento existe para retomar después de arreglar algo, y eso es legítimo. Lo que no
# puede es saltar trabajo callado.
# `${ETAPAS[@]+...}` y no `"${ETAPAS[@]}"`: en bash 3.2 —el que trae macOS—
# expandir un array VACÍO con `set -u` no imprime mal, ABORTA el script. Hoy un
# `exit 0` anterior lo intercepta, pero esa garantía la rompe mover una línea.
rechazar_salteo "$DESDE" "bash $AQUI/correr-todo.sh" ${ETAPAS[@]+"${ETAPAS[@]}"}

parar() {
  echo
  echo "⏸  Se detuvo en la etapa $1: $2"
  echo "   Decide una persona (HUMANO.md §4). Para retomar después de arreglarlo:"
  # El tercer argumento es el comando PRECISO, cuando el que para sabe uno mejor.
  # `correr-todo.sh N` re-corre la etapa ENTERA: si lo que falló fue la integración, eso
  # borra los worktrees que ya estaban en VERDE y manda a rehacer las implementaciones. Me
  # pasó hoy: la etapa 1 frenó en 3/3 con T04b y T26 las dos verdes, seguí este mensaje al
  # pie de la letra y tiré las dos. Los commits se recuperan del reflog, pero el mensaje no
  # avisaba de nada.
  if [ -n "${3:-}" ]; then
    echo "     $3"
    echo "   NO uses \`correr-todo.sh $1\`: re-corre la etapa entera y tira los worktrees"
    echo "   que ya están en verde. Los de esta etapa están en: git worktree list"
  else
    # SIN número de etapa, y es el arreglo de una contradicción del propio script: tres
    # líneas más arriba, cuando hay un comando preciso, dice «NO uses `correr-todo.sh N`:
    # re-corre la etapa entera y tira los worktrees que ya están en verde» — y acá lo
    # recomendaba. Peor: los números se recalculan en cada corrida, así que si la etapa
    # anterior cerró, el número que este mensaje imprime es el que `rechazar_salteo` va a
    # rechazar. Medido el 2026-10-27: la corrida paró «en la etapa 2», seguí este mensaje al
    # pie de la letra y la corrida siguiente se negó a arrancar —«al empezar en la etapa 2 se
    # saltean tareas que siguen pendientes»—, con el relanzamiento ya lanzado.
    #
    # Sin argumento arranca en la primera etapa con trabajo pendiente, que es exactamente lo
    # que uno quiere al retomar. La guarda y el consejo dicen ahora la misma cosa.
    echo "     bash $AQUI/correr-todo.sh    # arranca en la primera etapa con trabajo pendiente"
  fi
  exit 1
}

n=0
for etapa in "${ETAPAS[@]}"; do
  n=$((n+1)); [ "$n" -ge "$DESDE" ] || continue
  read -r -a tareas <<< "$etapa"
  echo
  echo "══════ ETAPA $n/${#ETAPAS[@]}: ${tareas[*]}"

  # ¿Siguen siendo los mismos scripts con los que arrancó esta corrida? Si no, lo que venga
  # de acá en adelante no es confiable —ni lo ya hecho, porque el bucle pudo haber saltado
  # pedazos sin decirlo—. Se para en el borde de etapa, que es donde todavía se puede.
  if instrumento_se_movio; then
    parar "$n" "los scripts del método CAMBIARON con la corrida en curso" \
          "bash $AQUI/correr-todo.sh    # relanzá: esta corrida ya no es confiable"
  fi

  if [ "$SOLO_VER" = "1" ]; then
    echo "   escribiría los tests (autor: $AUTOR_TESTS), correría las tareas y las integraría"
    continue
  fi

  # 0.a Los modelos calientes, antes de medir nada contra ellos. `min_replicas: 1` no es
  # autocurativo —configurado 1, corriendo 0— así que un modelo evacuado tarda ~253s en
  # arrancar y durante ese arranque el agente no imprime NADA. El vigilante de inactividad
  # corta a los 45s, así que sin calentar primero mataríamos arranques legítimos y lo
  # informaríamos como cuelgue. Es la misma trampa de siempre: el umbral sólo es válido si
  # la condición que mide es la que uno cree.
  if [ "${SONDA_PLATAFORMA:-1}" != 0 ] && command -v oc >/dev/null 2>&1; then
    # Se informa lo que dijo, no se juzga: `oc --warm` avisa «quedaron modelos fríos» cuando
    # alguno del equipo no se pudo levantar, y puede ser uno que esta corrida no usa. Quien
    # sabe si importa es la herramienta del proyecto, no este script.
    SALIDA_WARM="$(con_limite "$ARRANQUE_FRIO" oc --warm 2>&1)"
    echo "$SALIDA_WARM" | grep -E '^ *[●◐○]' | sed 's/^/  /' || true
    echo "$SALIDA_WARM" | grep -q "Quedaron modelos fríos" \
      && echo "  ⊘ quedaron modelos fríos: si la corrida usa uno de ésos, su arranque (~253s" \
      && echo "     sin imprimir nada) se va a ver como un cuelgue y el vigilante lo va a cortar"
  fi

  # 0. El entorno, antes de gastar una llamada al modelo. La etapa anterior pudo agregar
  # dependencias, y el gate —con razón— pone ROJO si falta el corredor de tests. Ese rojo
  # no sería del agente: sería nuestro.
  bash "$AQUI/preparar-entorno.sh" || parar "$n" "no pude preparar el entorno. El gate iba a reprobar por falta de herramientas, no por el código."

  # 1. Los tests, con su validación mecánica. Lo que no pase no se lanza.
  echo "── 1/3 tests (autor: $AUTOR_TESTS)"
  # La marca de plataforma es de esta etapa. `escribir-tests.sh` la borra al empezar cada tarea,
  # pero si aborta antes de llegar a una, la de una corrida anterior taparía su rechazo (G2).
  for t in "${tareas[@]}"; do rm -f "$BASE/.metricas/plataforma-$t"; done
  AUTOR_TESTS="$AUTOR_TESTS" bash "$AQUI/escribir-tests.sh" "${tareas[@]}" || true
  sin_tests=(); por_entorno=(); por_plataforma=()
  faltan=()
  for t in "${tareas[@]}"; do
    ruta="$(sed -n "s/^| *$t *| *\`\{0,1\}\([^ |\`]*\)\`\{0,1\} *|.*/\1/p" "$PLAN" | head -1)"
    [ -n "$ruta" ] && [ -f "$BASE/$ruta" ] || faltan+=("$t")
  done
  if [ "${#faltan[@]}" -gt 0 ]; then
    # La clasificación vive en `_comun.sh` para poder ejercitarla sin montar una corrida.
    CLAS="$(clasificar_sin_tests "$BASE" "${faltan[@]}")"
    read -r -a sin_tests <<< "$(printf '%s' "$CLAS" | sed -n 's/^validacion: //p')"
    read -r -a por_entorno <<< "$(printf '%s' "$CLAS" | sed -n 's/^entorno: //p')"
    read -r -a por_plataforma <<< "$(printf '%s' "$CLAS" | sed -n 's/^plataforma: //p')"
    for t in ${por_entorno[@]+"${por_entorno[@]}"}; do rm -f "$BASE/.metricas/entorno-$t"; done
    for t in ${por_plataforma[@]+"${por_plataforma[@]}"}; do rm -f "$BASE/.metricas/plataforma-$t"; done
    if [ "${#por_entorno[@]}" -gt 0 ]; then
      echo "  ⊘ no llegué a lanzar al agente en: ${por_entorno[*]}"
      echo "     No es el test ni la tarea: es el entorno. El motivo está arriba, en la línea"
      echo "     del worktree. Arreglalo y relanzá: no hay nada que reescribir."
    fi
    motivo=""
    [ "${#sin_tests[@]}" -gt 0 ] && motivo="los tests de ${sin_tests[*]} no pasaron su propia validación. Los escribe una persona o se repiensa la tarea."
    if [ "${#por_plataforma[@]}" -gt 0 ]; then
      echo "  ⊘ la plataforma cortó la etapa de tests en: ${por_plataforma[*]}"
      echo "     No es el test ni la tarea. Cuando la plataforma vuelva, relanzá: no hay nada"
      echo "     que reescribir."
    fi
    [ "${#por_entorno[@]}" -gt 0 ] && motivo="${motivo:+$motivo Y }en ${por_entorno[*]} no llegué a lanzar al agente: eso es del entorno, no del test."
    [ "${#por_plataforma[@]}" -gt 0 ] && motivo="${motivo:+$motivo Y }en ${por_plataforma[*]} la plataforma cortó la etapa: eso no es del test, se relanza."
    parar "$n" "$motivo"
  fi
  # Con el arquitecto este commit suele quedar VACÍO: `escribir-tests.sh` ya commiteó cada
  # oráculo aceptado («tests de TNN (arquitecto)») antes de la tarea siguiente. Un commit sin
  # cambios no es una falla y no frena nada.
  git -C "$RAIZ" add -A >/dev/null 2>&1
  git -C "$RAIZ" commit -q -m "tests de la etapa $n: ${tareas[*]}" >/dev/null 2>&1 || true

  # 2. Las tareas. El runner reintenta y corta en punto muerto por su cuenta.
  #
  # UNA sola invocación. Antes esto lanzaba correr-plan.sh en segundo plano Y correr-tarea.sh
  # en primer plano sobre las mismas tareas: dos agentes compitiendo por el mismo worktree,
  # que cada `correr-tarea.sh` borra y recrea (`rm -rf "$wt"`). Se pisaban. El síntoma era
  # una tarea roja sin causa visible en su log, y la cuenta de intentos duplicada en el
  # registro. correr-plan.sh ya llama a correr-tarea.sh: es el motor de reintentos.
  echo "── 2/3 tareas"
  # Por NOMBRE, no por índice: correr-plan.sh re-deduce las etapas y el mismo número
  # nombraba grupos distintos en los dos lados. Salteó T05 el 2026-10-19 — ver el comentario
  # largo en correr-plan.sh.
  SOLO_UNA=1 bash "$AQUI/correr-plan.sh" "${tareas[@]}" || true

  rojas=(); imposibles=()
  for t in "${tareas[@]}"; do
    v="$(veredicto "$RAIZ/../trabajo-$t/.tarea.log" 2>/dev/null)"
    case "$v" in
      VERDE) ;;
      IMPOSIBLE) imposibles+=("$t") ;;
      *) rojas+=("$t") ;;
    esac
  done
  if [ "${#imposibles[@]}" -gt 0 ]; then
    for t in "${imposibles[@]}"; do
      echo "   ⃠ $t: $(motivo_imposible "$RAIZ/../trabajo-$t/.tarea.log")"
    done
    parar "$n" "el agente declaró imposible(s): ${imposibles[*]}. Leé el motivo: suele ser cierto."
  fi
  # [C5] Con el arquitecto, una tarea roja SÓLO por mutantes vivos (paso 4b) vuelve al
  # arquitecto: el ejecutor no puede tocar el test, y un mutante vivo puede ser una aserción
  # que al test le falta (METODO.md, «El paso 4 es grueso; mutar es fino»). El ejecutor se
  # relanza sólo si el arquitecto dejó un oráculo NUEVO commiteado: sin él, la tarea reanudaría
  # su parche viejo contra el mismo test (revisión G2 de Codex).
  #
  # Vuelve MIENTRAS HAYA PROGRESO, hasta VUELTAS_MUTANTES (3) por etapa: si sobreviven los
  # MISMOS mutantes que en la vuelta anterior, es punto muerto y se para. Antes era una sola
  # vuelta; en la tanda 10 (ola 3, US) el arquitecto mató los mutantes que le mostraron, la
  # implementación siguiente dejó vivos otros, y la tarea se paró avanzando.
  if [ "$AUTOR_TESTS" = "arquitecto" ] && [ "${#rojas[@]}" -gt 0 ]; then
    FIRMAS_DIR="$(mktemp -d)"
    vueltas_m=0
    while [ "${#rojas[@]}" -gt 0 ] && [ "$vueltas_m" -lt "${VUELTAS_MUTANTES:-3}" ]; do
      vuelta=()
      for t in "${rojas[@]}"; do
        log_t="$RAIZ/../trabajo-$t/.tarea.log"
        solo_mutantes_vivos "$log_t" || continue
        firma="$(firma_mutantes "$log_t")"
        if [ -f "$FIRMAS_DIR/$t" ] && [ "$firma" = "$(cat "$FIRMAS_DIR/$t")" ]; then
          echo "  ✗ $t: sobreviven los mismos mutantes que en la vuelta anterior: sin progreso, queda roja"
          continue
        fi
        printf '%s' "$firma" > "$FIRMAS_DIR/$t"
        vuelta+=("$t")
      done
      [ "${#vuelta[@]}" -gt 0 ] || break
      vueltas_m=$((vueltas_m + 1))
      echo "── 1b/3 vuelta $vueltas_m al arquitecto (sólo sobrevivieron mutantes): ${vuelta[*]}"
      relanzar=()
      for t in "${vuelta[@]}"; do
        antes="$(git -C "$RAIZ" rev-parse HEAD)"
        motivo_4b="$(sed 's/\x1b\[[0-9;]*m//g' "$RAIZ/../trabajo-$t/.tarea.log" \
          | awk '/^=== gate ===/{b=""} {b=b $0 "\n"} END{printf "%s", b}' \
          | awk '/^── 4b\./{s=1; next} /^── /{s=0} s' | head -30)"
        MOTIVO_EXTERNO_TESTS="$motivo_4b" REESCRIBIR_TESTS=1 bash "$AQUI/escribir-tests.sh" "$t" || true
        # El commit del oráculo y además un cambio de verdad: un commit vacío con ese asunto
        # no es un oráculo nuevo (revisión G2 de Codex).
        if git -C "$RAIZ" log --format=%s "$antes..HEAD" 2>/dev/null | grep -qxF "tests de $t (arquitecto)" \
           && ! git -C "$RAIZ" diff --quiet "$antes" HEAD -- 2>/dev/null; then
          relanzar+=("$t")
        else
          echo "  ✗ $t: la vuelta al arquitecto no dejó un oráculo nuevo; queda roja"
        fi
      done
      [ "${#relanzar[@]}" -eq 0 ] || SOLO_UNA=1 bash "$AQUI/correr-plan.sh" "${relanzar[@]}" || true
      rojas=()
      for t in "${tareas[@]}"; do
        v="$(veredicto "$RAIZ/../trabajo-$t/.tarea.log" 2>/dev/null)"
        case "$v" in VERDE) ;; IMPOSIBLE) imposibles+=("$t") ;; *) rojas+=("$t") ;; esac
      done
      [ "${#imposibles[@]}" -eq 0 ] \
        || { rm -rf "$FIRMAS_DIR"; parar "$n" "el agente declaró imposible(s) después de la vuelta al arquitecto: ${imposibles[*]}. Leé el motivo: suele ser cierto."; }
      # Sin relanzar no hay log nuevo: otra vuelta miraría los mismos mutantes.
      [ "${#relanzar[@]}" -gt 0 ] || break
    done
    rm -rf "$FIRMAS_DIR"
  fi
  [ "${#rojas[@]}" -eq 0 ] || parar "$n" "quedaron en rojo: ${rojas[*]}"

  # 3. Integrar, de a una, con el gate del tronco de por medio.
  echo "── 3/3 integrar"
  bash "$AQUI/integrar.sh" "${tareas[@]}" \
    || parar "$n" "la integración no cerró" \
             "bash $AQUI/integrar.sh ${tareas[*]}"
  echo "✓ etapa $n completa"
done

[ "$SOLO_VER" != "1" ] || exit 0

echo
echo "══ Todas las etapas en verde."

# ── Y ANTES de decir que terminó: ¿el ENCARGO funciona?
#
# «Todas las etapas en verde» es un veredicto sobre las TAREAS, y eso no es lo que pidió
# nadie. Medido el 2026-11-26 en ejemplo-clasificados: 19 tareas cerradas, 46 tests de
# backend y 27 de frontend en verde, el smoke en 0 — y la API publicaba UNA ruta, el
# frontend no se podía construir y App.jsx era un `<h1>`. Ninguno de los 1041 tests del
# método ni de los 73 del proyecto lo vio: ninguno mira el producto corriendo.
#
# Esto lo mira, requisito por requisito, con las claves que el encargo ya declara. No es
# rojo por omisión —un ⊘ no detiene nada, igual que en el paso 8 del gate— pero se IMPRIME,
# que es la diferencia entre «pasó» y «nadie preguntó».
echo "── el encargo, requisito por requisito"
if [ "$AUTONOMO_LOCAL" = "1" ]; then
  verificar_encargo --exigir
  exit $?
fi
verificar_encargo || VERIFICAR_ENCARGO_RC=$?
if [ "${VERIFICAR_ENCARGO_RC:-0}" != "0" ]; then
  echo
  echo "⚠ el encargo NO está cumplido aunque las tareas hayan cerrado. Eso no se arregla"
  echo "   con otra vuelta del runner: o falta una tarea en el plan, o una tarea cerró"
  echo "   verde sin hacer lo que el requisito necesita. Las dos las decide una persona."
fi

echo
echo "Lo que sigue lo hace una persona:"
echo "  1. G3 — USÁ la cosa. Las preguntas, del plan:"
preguntas_de_g3 "$PLAN" || true
echo "  2. G4 — bash $BASE/scripts/pre-deploy.sh"
echo "  3. G5 — bash $BASE/scripts/deploy.sh staging"
bash "$AQUI/metricas.sh" 2>/dev/null || true
