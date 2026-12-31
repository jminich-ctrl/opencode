# Funciones compartidas por correr-tarea.sh, estado.sh y comparar-modelos.sh.
# Se carga con `.`; no se ejecuta sola. Compatible con el bash 3.2 de macOS.

# Las perillas del vigilante, declaradas acá y en ningún otro lado. Estaban enterradas en
# una expansión adentro de con_limite (`${INACTIVIDAD:-45}`), que es un valor que nadie
# puede leer ni testear sin leer el cuerpo de la función: un test que quería comprobar el
# valor por omisión terminó escribiéndolo él también, y entonces no comprobaba nada.
#
#   INACTIVIDAD  segundos de silencio que se toleran. Tiene que ser MAYOR que lo que tarda
#                la herramienta vigilada en informar su propio error —medido: la plataforma
#                tarda 68,4s en decir «upstream stream ended»—, o el vigilante tapa la
#                causa del cuelgue que vino a detectar.
#   ARRANQUE     igual, mientras el log no pase de UMBRAL_ARRANQUE. Se deja como perilla,
#                pero por omisión NO es más corta: un log de 61 bytes no distingue
#                «colgado al arrancar» de «el stream ya murió y todavía no lo informaron».
: "${INACTIVIDAD:=90}"
: "${ARRANQUE:=90}"
: "${UMBRAL_ARRANQUE:=1024}"
#   SIN_AVANCE_S segundos que un agente puede pasar sin dejar una versión NUEVA de los archivos
#                del proyecto (`AVANCE_EN`, en con_limite). Reemplaza al tope de tiempo total:
#                con 1200 s fijos se cortaba a quien venía escribiendo. El número es una
#                protección puesta a ojo, no una medición; por eso es amplio.
: "${SIN_AVANCE_S:=3600}"
# ARRANQUE_FRIO: cuánto se le concede a un modelo DESALOJADO para levantarse. Medido el
# 2026-10-20 con `oc --warm`: 91, 97 y 106 s según el modelo, y un POST de sonda contra el
# ejecutor desalojado contestó 200 a los 41,5 s después de que pedidos anteriores lo
# arrancaran. El número vive acá y lo usan los dos que lo necesitan —la sonda de plataforma y
# el presupuesto del calentador—, porque tenerlo dos veces es tenerlo mal una vez.
# Y 240 no alcanzaba, por una razón distinta de la de arriba: no es cuánto tarda el modelo en
# levantarse, es cuánto tarda el GATEWAY en decir que no. Medido el 2026-11-28, 9 pedidos a 5
# modelos: el gateway devuelve 503 —o 504— entre 296,6 y 299,9 s, un número tan estable que
# es claramente su tope y no conducta de los modelos. Con 240 el curl cortaba 58 s ANTES, así
# que la sonda nunca veía el 503 y reportaba «000 = ni contestó», que es otro diagnóstico:
# 000 se lee como silencio de red y 503 es el gateway diciendo explícitamente que no está
# sirviendo ese modelo. Y encima el mensaje de 000 aconseja reintentar, que con un 503 es
# gastar 5 minutos para que diga lo mismo (medido: 3 de 3 en el A3B).
: "${ARRANQUE_FRIO:=330}"
# Y desde el 2026-11-29 estos 330 SE PUEDEN USAR. Antes no: el edge cancela los pedidos sin
# `stream` a los 300 s —«the 300 s the API edge allows for a non-streamed answer», su propio
# mensaje— así que subir la paciencia de 240 a 330 fue subirle el tope a un reloj que no era
# el que cortaba, y la sonda quedaba estructuralmente incapaz de pasar con un modelo frío, que
# es para lo que existe. Con `stream` el edge espera al modelo. Medido el mismo día, mismo
# modelo y mismo minuto: sin stream 503 `no_warm_replica` a los 297 s; con stream, 200 y
# 1046 B de texto.

# Ubica el proyecto: el repo git del directorio actual (no el de estos scripts), así el
# mismo runner sirve para tu proyecto y para ejemplo-pacman. Deja RAIZ, PROYECTO y BASE.
#   RAIZ      el worktree principal del repo: correr esto desde adentro de un
#             ../trabajo-TNN no lo toma como repo (lo borraría al relanzar)
#   PROYECTO  la carpeta con tareas/, relativa a RAIZ. Si no viene en el entorno, la
#             más cercana hacia arriba desde donde estás parado
#   BASE      $RAIZ/$PROYECTO
# El sujeto del experimento es el ENUNCIADO. Si cambia entre intentos, los cortes y los
# reintentos gastados contra el anterior no cuentan contra éste: son dos experimentos
# distintos conflados en un número. Pasó con T26: arreglé el contrato a mitad de la etapa y
# el presupuesto de cortes ya estaba en 2 de 2, gastado contra el enunciado roto, así que lo
# que iba a frenar la etapa era el contador y no la tarea.
#
# La huella se saca del archivo que el agente VA A LEER —el del worktree, que sale del árbol
# commiteado— y no del que yo tengo abierto: lo que cuenta es lo que recibe el lector.
huella_enunciado() {
  [ -f "$1" ] || { echo ""; return 0; }
  git hash-object "$1" 2>/dev/null || echo ""
}

# rc=0 (hay que reiniciar) sólo si había una huella anterior y es distinta. Sin huella
# anterior es el primer intento: no hay nada que reiniciar, y tratarlo como cambio haría que
# el reinicio no distinga nada.
el_enunciado_cambio() {
  [ -n "${2:-}" ] && [ -n "${1:-}" ] && [ "$1" != "$2" ]
}

# La raíz del MÉTODO, deducida de dónde vive este archivo. Hasta ahora `$AGENTES` aparecía
# 31 veces en los mensajes del método y no existía como variable en ninguna parte: una ruta
# que el método le pedía al humano tener en la cabeza. Es la misma forma que este repo viene
# encontrando —una regla que vive sólo en un documento— aplicada a su propia ubicación.
#
# Se exporta para que los hijos la reciban, incluido el gate del proyecto, que necesita
# encontrar los chequeos que el método provee y que estaban copiados en cada proyecto.
AGENTES="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
export AGENTES

ubicar_proyecto() {
  git rev-parse --show-toplevel >/dev/null 2>&1 \
    || { echo "✗ Corré esto desde adentro del repo git de tu proyecto" >&2; exit 1; }
  # RAIZ es el repo DEL PROYECTO, y es el worktree en el que estás parado: `--show-toplevel`.
  # Decía `git worktree list | head -1`, que devuelve el worktree PRINCIPAL. Correr el plan
  # desde un worktree de desarrollo leía las tareas del tronco, y lo que medías no era el
  # árbol que estabas editando. Me pasó hoy probando el cableado de coherencia.py: dije «el
  # import huérfano no se detecta» cuando sí se detectaba — había medido el otro árbol.
  #
  # No es `dirname $BASH_SOURCE`: los scripts del método se corren contra el repo del
  # proyecto, que puede no ser el repo donde viven los scripts. Eso lo probé y rompió tres
  # tests de métricas, que corren metricas.sh contra un repo temporal.
  RAIZ="$(git rev-parse --show-toplevel)"
  if [ -z "${PROYECTO:-}" ]; then
    local rel
    rel="$(git rev-parse --show-prefix)"
    rel="${rel%/}"
    while [ -n "$rel" ] && [ ! -d "$RAIZ/$rel/tareas" ]; do
      case "$rel" in */*) rel="${rel%/*}" ;; *) rel="" ;; esac
    done
    PROYECTO="${rel:-.}"
    # Si desde acá no se ve ningún tareas/ hacia arriba, mirá hacia abajo: cuando hay
    # exactamente un proyecto en el repo, no tiene sentido exigir PROYECTO= a mano.
    if [ ! -d "$RAIZ/$PROYECTO/tareas" ]; then
      local candidatos n
      candidatos="$(cd "$RAIZ" && find . -maxdepth 2 -type d -name tareas -not -path '*/.git/*' \
                    | sed 's|^\./||; s|/tareas$||')"
      n="$(echo "$candidatos" | grep -c . || true)"
      if [ "$n" = "1" ]; then
        PROYECTO="$candidatos"
        echo "· proyecto detectado: $PROYECTO" >&2
      elif [ "${n:-0}" -gt 1 ]; then
        echo "✗ Hay varios proyectos en el repo; elegí uno con PROYECTO=<carpeta>:" >&2
        echo "$candidatos" | sed 's/^/    /' >&2
        exit 1
      fi
    fi
  fi
  BASE="$RAIZ/$PROYECTO"
  [ -d "$BASE/tareas" ] \
    || { echo "✗ No encuentro $BASE/tareas (¿falta PROYECTO=<carpeta con tareas/>?)" >&2; exit 1; }
  # Y se EXPORTA, para que los hijos no tengan que volver a adivinarlo.
  #
  # Estaba como variable de shell nomás, así que cada script hijo llamaba a `ubicar_proyecto`
  # de nuevo y lo re-detectaba del cwd. Normalmente sale bien, porque el cwd está adentro del
  # proyecto. Pero cuando el cwd ya no existe —justo después de borrar un worktree— la
  # detección cae en «buscá un tareas/ hacia abajo», encuentra los DOS ejemplos de este repo y
  # muere con «Hay varios proyectos». Pasó en la etapa 1 de clasificados: un error impreso que
  # no correspondía a ninguna decisión, y que podía tapar uno real.
  #
  # Es la misma forma de falla que el repo repite: una declaración que el lector no recibe.
  # Acá el que declara es el padre y el que no recibe es el hijo.
  export PROYECTO RAIZ BASE
}

# El log de una tarea tiene dos partes: lo que escribió el agente y, al final, lo que
# agrega el runner cuando el agente ya terminó:
#
#   === gate ===
#   <salida del gate>
#   === rc=<código de salida del gate>
#   === fin TNN · <hora>
#
# El veredicto sale del CÓDIGO DE SALIDA del gate, nunca del texto: el agente escribe
# "GATE VERDE" en su prosa aunque el gate esté rojo (pasó de verdad, ver BITACORA.md).

# Corre el gate en el directorio actual, agrega su salida al log y devuelve su código.
cerrar_con_gate() {
  local log="$1" id="$2" salida rc
  # El veredicto muta sin tope de tiempo, aunque el entorno traiga el presupuesto del agente.
  salida="$(PRESUPUESTO_MUTACION= bash scripts/gate.sh 2>&1)"
  rc=$?
  # El agente nunca commitea: deja todo sin trackear y `git merge tarea/TNN` no trae nada.
  # Si el gate dio verde, commiteamos nosotros para que la rama sea mergeable.
  if [ "$rc" = "0" ]; then
    git add -A >/dev/null 2>&1
    # Lo que escribe el RUNNER en el worktree no entra al commit, diga lo que diga el
    # .gitignore del proyecto: con uno corto (el de los ejemplos no traía `.pedido.txt`), el
    # prompt del ejecutor llegó al tronco de un proyecto real el 2026-12-11 (U05). La lista
    # es la del filtro INFRA del gate para los archivos que el runner deja en la raíz.
    # Sólo se des-agregan archivos NUEVOS (no versionados en HEAD): un `.artefactos/` versionado
    # —Pacman tiene uno— no se toca, y nada se borra del tronco. Las rutas salen de git, desde
    # la raíz del worktree, así que valen también con el proyecto en un subdirectorio, donde
    # el runner deja `.pedido.txt` en la raíz y el gate corre en el proyecto (revisión G2 de Codex).
    local nuevos_infra
    nuevos_infra="$(git diff --cached --name-only --diff-filter=A -z 2>/dev/null | tr '\0' '\n' \
      | grep -E '(^|/)(\.tarea\.log|\.pedido\.txt|\.plan\.log|\.segundos|\.base-ref|\.tests-base|\.tests\.log|\.corte|\.sucio-antes)$|(^|/)(\.opencode-data|\.metricas|\.artefactos)/' || true)"
    if [ -n "$nuevos_infra" ]; then
      ( cd "$(git rev-parse --show-toplevel)" && printf '%s\n' "$nuevos_infra" \
          | while IFS= read -r f; do git reset -q -- "$f" >/dev/null 2>&1; done )
    fi
    git -c user.name="agente" -c user.email="agente@local" \
        commit -q -m "$id: gate verde" >/dev/null 2>&1 \
      && printf '\n=== commiteado en la rama tarea/%s\n' "$id" >> "$log"
  fi
  printf '\n=== gate ===\n%s\n=== rc=%s\n=== fin %s · %s\n' \
    "$salida" "$rc" "$id" "$(date -u +'%H:%M:%S UTC')" >> "$log"
  return "$rc"
}

# La parte del agente: todo lo anterior a la ÚLTIMA marca "=== gate ===" (el agente
# podría imprimir una igual; la del runner siempre es la última).
parte_del_agente() {
  # Termina donde el arnés retoma: en la última marca `=== entorno ===` (lo que imprime
  # preparar-entorno.sh después del agente) si viene antes del gate, o en `=== gate ===`.
  # Sin la primera, las líneas sangradas de preparar-entorno —«    (tests=…)»— contaban como
  # trabajo del agente después de su último error, y el discriminante «¿terminó ahí?» de
  # error_del_agente y corte_de_plataforma no veía nunca un corte (2026-12-25).
  awk '{ l[NR] = $0; if ($0 == "=== gate ===") g = NR; if ($0 == "=== entorno ===") e = NR }
       END { n = g ? g - 1 : NR; if (e && (!g || e < g)) n = e - 1
             for (i = 1; i <= n; i++) print l[i] }' "$1"
}

# La otra mitad: lo que imprimió el gate final, después del último «=== gate ===». Vacío si el
# gate no corrió. Los marcadores del gate (ENTORNO_MOVIDO, DEUDA_DE_MOCK) se buscan SÓLO acá:
# en la tanda 9 (ola 1, UU, T06a) el ejecutor hizo `cat scripts/gate.sh`, el código fuente
# quedó en su mitad del log con el literal ENTORNO_MOVIDO, y `correr-plan.sh` diagnosticó
# «el entorno se movió» sobre un rojo de mutantes. Un marcador leído en el texto equivocado
# acusa a quien no fue.
parte_del_gate() {
  awk '{ l[NR] = $0; if ($0 == "=== gate ===") g = NR }
       END { if (g) for (i = g + 1; i <= NR; i++) print l[i] }' "$1"
}

# Lo que el gate NO juzgó, uno por línea, tal como lo dejó en el log.
#
# El gate ya decía «GATE VERDE — con 3 chequeo/s que no pudieron correr» y desde hoy los
# nombra. El problema es la capa de arriba: el runner mira el CÓDIGO del gate, que es 0, y
# escribía «✓ TNN gate VERDE» a secas. Las abstenciones se perdían en el límite entre los
# dos, que es el patrón que este repo tiene escrito como «nombrar la cosa no alcanza»:
# alguien declara algo y el que tiene que recibirlo no lo recibe.
#
# Desde la ÚLTIMA marca del runner, igual que `parte_del_agente`: el agente puede imprimir
# una marca igual y líneas que parezcan el veredicto. Sin marca no devuelve nada, porque
# «no encontré el veredicto» no puede dar lo mismo que «el veredicto no tenía abstenciones».
no_juzgado_por_el_gate() {
  [ -f "$1" ] || return 0
  awk '{ l[NR] = $0; if ($0 == "=== gate ===") g = NR }
       END { if (g) for (i = g + 1; i <= NR; i++)
                if (substr(l[i], 1, 16) == "    no juzgado: ") print substr(l[i], 17) }' "$1"
}

# De las líneas de cambio de `sync_limits.py` («…  31000 →  123000 (real …)»), las que
# declaran MÁS contexto que el que la plataforma sirve. Ésas son las que matan cada tarea
# con un 400; declarar de menos desperdicia contexto pero no rompe nada. Medido el
# 2026-12-03 en el piloto 4: Qwen declarado con 31000 y servido con 134016 frenó toda la
# ejecución antes de la primera tarea, por un peligro que el propio chequeo no describe.
contexto_de_mas() {
  awk '{ if (match($0, /[0-9]+ +→ +[0-9]+/)) {
           split(substr($0, RSTART, RLENGTH), n, / +→ +/)
           if (n[1] + 0 > n[2] + 0) print } }'
}

# El tope de salida que le pusimos a un modelo, de la config de opencode. Vacío si no hay.
tope_de_salida_de_modelo() {
  local cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 0
  python3 -I - "$cfg" "$1" <<'PYTOPE' 2>/dev/null
import json, sys
cfg = json.load(open(sys.argv[1]))
m = (cfg.get("provider", {}).get("colabhive", {}).get("models", {}) or {}).get(sys.argv[2], {})
print((m.get("limit") or {}).get("output") or "")
PYTOPE
}

# El veredicto PROVISORIO, que se pide en la PRIMERA línea.
#
# No autoriza nada. El que manda sigue siendo el de la última línea —`veredicto_declarado`—
# porque es el que salió después de razonar. Éste existe sólo para el caso en que la
# respuesta se corte: hoy, cuando se corta, se pierde TODO lo que el modelo había decidido, y
# el arnés sólo puede decir «está incompleto». Con la primera línea al menos queda en qué se
# estaba inclinando, y eso es evidencia para la persona que va a mirar.
#
# La asimetría es a propósito y es la que el repo ya usa: equivocarse hacia «que lo mire
# alguien» cuesta una consulta; hacia «reescribí» costó, medido, un agente entero. Un
# veredicto emitido ANTES de razonar no puede mandar.
veredicto_provisorio() {
  [ -f "$1" ] || return 0
  # Las primeras líneas de LA RESPUESTA, no del archivo. `head -1` era una línea de más
  # estricto: `opencode run` escribe su propio encabezado —el reset ANSI y la línea
  # `> build · <id de modelo>`— antes de lo que dijo el modelo, así que la primera línea no
  # vacía del archivo es nuestra, no suya.
  #
  # Medido el 2026-11-27 en el relevo de T04: el modelo cumplió y puso
  # `VEREDICTO PROVISORIO: REESCRIBIR` en la línea 8 de 472, después de 7 de encabezado.
  # Este lector devolvió vacío, así que el único dato que sobrevive a un corte de tope se
  # perdió y el arnés no pudo informarlo. La ventana sigue siendo CHICA a propósito: el
  # prompt pide ese campo PRIMERO, y buscarlo en todo el archivo lo confundiría con el
  # veredicto final, que va al final y significa otra cosa.
  grep -av '^[[:space:]]*$' "$1" | head -12 \
    | sed -nE 's/^[[:space:]*_`#>]*(VEREDICTO PROVISORIO: *(HUECO|REESCRIBIR)).*/\1/p' \
    | head -1
}

# Por qué puede haberse cortado una respuesta que NO trae error.
#
# Un corte por tope de salida no es una falla: la plataforma devuelve 200 y la respuesta
# termina a mitad de una frase. `error_del_agente` no encuentra nada porque no hay nada que
# encontrar, y el arnés informaba «✓ diagnóstico de 24.962 bytes» como si estuviera completo.
# Es la misma clase de silencio que el gate tenía con sus abstenciones: lo que no se declara
# se lee como que no pasó.
#
# Medido el 2026-11-23 en el diagnóstico de T16: 24.962 bytes de transcript contra un tope de
# 6000 tokens son 4,16 bytes por token, que es la relación normal de prosa con código. La
# respuesta gastó su tope ENTERO y el veredicto —que el prompt pide en la última línea— quedó
# del otro lado del corte.
#
# Y acá está lo que importa, que no es el tamaño: Qwen3.8-27B funde el razonamiento en
# `content` (§26), así que el tope se reparte entre pensar y contestar. Con un tope duro y el
# razonamiento compartiendo presupuesto, **lo que se pone al final es lo primero que se
# pierde.** Pedir el veredicto como última línea es pedirlo en el lugar más frágil.
#
# No se adivina un umbral. Se imprime la cuenta —el tope, los bytes, la estimación— y la
# decisión queda con quien lee, que es lo honesto cuando la relación bytes/token depende del
# texto.
contexto_del_corte() {   # <archivo de la respuesta> <id de modelo>
  local bytes tope est
  [ -f "$1" ] || return 0
  bytes="$(wc -c < "$1" | tr -d ' ')"
  tope="$(tope_de_salida_de_modelo "$2")"
  if [ -z "$tope" ]; then
    echo "     No hay tope de salida declarado para este modelo en la config de opencode,"
    echo "     así que no puedo decir si se cortó contra el suyo. Son $bytes bytes."
    return 0
  fi
  est="$(python3 -I -c "print(round($bytes/4.16))" 2>/dev/null)" || est="?"
  echo "     Tope de salida de este modelo: $tope tokens. La respuesta son $bytes bytes,"
  echo "     que a 4,16 bytes por token —la relación medida acá— son unos $est tokens."
  if [ "${est:-0}" -ge "$(python3 -I -c "print(int($tope*0.9))" 2>/dev/null || echo 999999)" ]; then
    echo "     GASTÓ SU TOPE: el corte es del tope, no de la plataforma ni del modelo. El"
    echo "     veredicto se pide en la ÚLTIMA línea y el razonamiento comparte el mismo"
    echo "     presupuesto (§26: este modelo funde el razonamiento en content), así que lo"
    echo "     último es lo primero que se pierde. Subir el tope o pedir el campo antes."
  fi
}

# El campo VEREDICTO de un diagnóstico, leído DONDE SE PIDIÓ: la última línea no vacía.
#
# No es un `grep` del archivo entero. El prompt del relevo cita la línea que pide —«terminá
# con 'VEREDICTO: HUECO — …' o 'VEREDICTO: REESCRIBIR'»— y el modelo recita su instrucción.
# Medido en la corrida real de T16 del 2026-11-23: el diagnóstico salió de 24.962 bytes, se
# cortó a mitad de frase, NO declaró veredicto, y sus únicas dos apariciones de la palabra
# eran el prompt citado de vuelta —primero HUECO, después REESCRIBIR—. El extractor hacía
# `grep -aoE … | tail -1`, leyó la segunda, y el paso 2 arrancó como si el arquitecto hubiera
# dictaminado que la tarea era arreglable sola. Un veredicto falso emitido por el
# instrumento y no por el modelo.
#
# Y el corte no trae marcador: `error_del_agente` no encontró nada porque no hubo error de
# plataforma. Un diagnóstico truncado en silencio es indistinguible de uno completo salvo
# por una cosa: no termina con su veredicto. Por eso se lee ahí y en ningún otro lado.
#
# La clase de caracteres admite markdown (`**VEREDICTO: …**`) y NO admite `-` ni comillas:
# el prompt cita la línea como «- 'VEREDICTO: …'», y el guión volvería a hacerla matchear.
#
# `sed -nE` y no `sed -n`: `\|` es extensión de GNU y el sed de BSD no lo tiene. Con `\|` esto
# no matchea NUNCA, así que todo diagnóstico sale «incompleto» y el relevo no llega al paso 2
# jamás. Una guarda que se dispara siempre es tan inútil como una que no se dispara.
veredicto_declarado() {
  [ -f "$1" ] || return 0
  grep -av '^[[:space:]]*$' "$1" | tail -1 \
    | sed -nE 's/^[[:space:]*_`#>]*(VEREDICTO: *(HUECO|REESCRIBIR)).*/\1/p'
}

# La línea del verde, con las abstenciones adentro. Es una función y no un `echo` en el
# runner para que se pueda probar sin levantar un agente: el defecto que arregla es
# justamente del renderizado.
linea_de_verde() {   # <id> <log>
  local nj n
  nj="$(no_juzgado_por_el_gate "$2")"
  if [ -z "$nj" ]; then echo "✓ $1 gate VERDE"; return 0; fi
  n="$(printf '%s\n' "$nj" | awk 'END { print NR + 0 }')"
  echo "✓ $1 gate VERDE — pero $n chequeo/s no juzgaron: $(printf '%s' "$nj" | tr '\n' '|' | sed 's/|/ · /g')"
}

# Una falla de la HERRAMIENTA, que es distinta de un error que el agente haya impreso al
# correr un comando. El patrón decía `^Error: .*` y atrapaba la salida de npm o de vite:
# T07 quedó informada como «ERROR del agente» con el gate en VERDE, que es exactamente lo
# contrario de lo que el método dice que hay que hacer.
#
# Y no manda sobre el gate: si el gate pudo decidir, decide el gate (P2). Esto sirve para
# explicar un rojo, o para distinguir «el agente no llegó a trabajar» de «trabajó mal»
# —aunque eso el gate ya lo dice con «no hay ningún cambio: la tarea no se hizo»—.
# Los errores del canal que son de la PLATAFORMA (y no de la tarea, del modelo ni de los
# permisos). Una sola lista para los dos que reintentan: `escribir-tests.sh` y `correr-plan.sh`.
PATRON_CORTE_PLATAFORMA='Service Unavailable|overloaded|Too Many Requests|rate limit|"type":"api_error"|ECONNRESET|socket hang up|Cannot connect to API|Unable to connect|database is locked'

# El texto del error si el intento MURIÓ en un error del canal de opencode que es de la
# plataforma; nada si no. Para `correr-plan.sh`, que decide si el rojo es de la tarea.
# Anclado en la última línea con el prefijo de color con que opencode pinta SUS errores y
# exigiendo que el agente no haya hecho nada después (lo mismo que `error_del_agente` hace con
# el canal), y NO sobre el texto suelto del log: ahí un comando puede imprimir «Internal Server
# Error» y el límite local deja «el agente no respondió», y ninguno de los dos es la
# plataforma (revisión G2 de Codex, 4ª vuelta).
corte_de_plataforma() {
  local agente nro cola linea esc
  esc="$(printf '\033')"
  agente="$(parte_del_agente "$1")"
  # Al PRINCIPIO de la línea: un comando que imprime ese prefijo a mitad de línea no es
  # opencode (revisión G2, 5ª vuelta). Las líneas del arnés que se ignoran después son las
  # que empiezan con `·` o `===`, como en `error_del_agente`. Un aviso `⊘` después del error
  # cobra el intento: el agente también puede escribir `⊘` (revisión G2, 6ª vuelta), y en los
  # logs reales no hay nada después del error (límite declarado).
  nro="$(printf '%s\n' "$agente" | grep -a -n "^${esc}\[91m${esc}\[1mError: " | tail -1 | cut -d: -f1)"
  [ -n "$nro" ] || return 0
  cola="$(printf '%s\n' "$agente" | tail -n "+$((nro + 1))" | sed "s/${esc}\[[0-9;]*m//g" \
          | grep -v '^[[:space:]]*$' | grep -cv '^[[:space:]]*\(·\|===\)')"
  [ "${cola:-0}" -eq 0 ] || return 0
  linea="$(printf '%s\n' "$agente" | sed -n "${nro}p" | sed "s/${esc}\[[0-9;]*m//g; s/^Error: *//")"
  case "$linea" in
    *"rejected permission"*|*"rejected the request"*|*"permission to use"*|*"Permission denied by"*) return 0 ;;
  esac
  printf '%s\n' "$linea" | grep -qE "$PATRON_CORTE_PLATAFORMA|inference timed out|SSE read timed out|upstream stream ended|Failed to allocate GPU|Failed to start inference server|Bad Gateway|Internal Server Error|Gateway Timeout" \
    && printf '%s\n' "$linea" | cut -c1-200
  return 0
}

# ¿El error que devolvió `error_del_agente` es un corte PASAJERO de la plataforma —una respuesta
# 5xx o 429, o la conexión caída—, que vale reintentar sin contarlo? El techo de tiempo («el
# agente no respondió») y un permiso denegado no lo son: repetirlos es repetir el mismo muro.
corte_pasajero() {
  case "$1" in
    *"no respondió"*|*"permiso denegado"*) return 1 ;;
  esac
  printf '%s\n' "$1" | grep -qE 'Bad Gateway|Service Unavailable|Gateway Timeout|Too Many Requests|overloaded|rate limit|"status": ?(5[0-9][0-9]|429)|ECONNRESET|socket hang up|Cannot connect to API|Unable to connect'
}

# ¿El corte es una CUOTA AGOTADA —saldo o límite de uso del proveedor— y no un corte pasajero?
# LA PACIENCIA CON LA PLATAFORMA, una sola regla para los que la llaman: un corte pasajero no
# gasta un intento del agente, y cada corte SEGUIDO espera más que el anterior. Medido el
# 2026-12-27: con tres planes a la vez NVIDIA contestó 429, el declarador del corredor reintentó
# en el acto y gastó sus tres intentos en un minuto.
#   esperar_corte <cortes seguidos, contando éste>  → 1 si ya se llegó al tope; si no, espera y 0
esperar_corte() {
  local n="$1" base="${PLAN_PLATAFORMA_ESPERA:-60}" tope="${PLAN_CORTES_MAX:-2}"
  [ "$n" -le "$tope" ] || return 1
  sleep "$((base * n))"
}

# Entra por `corte_de_plataforma` como cualquier otro (`"type":"api_error"`), y ahí se
# reintentaba con espera hasta CORTES_MAX: doce vueltas contra un muro que no se mueve hasta
# que el saldo se renueve. Tomado de trellis (`provider_budget.py`, leído el 2026-12-21): la
# cuota agotada pausa la corrida sin gastar intentos, y se separa de un 429 suelto, que sí es
# pasajero. Se mira sólo el error que ya devolvió `corte_de_plataforma`, nunca el texto del agente.
#
# Sólo señales de SALDO. «You exceeded your current quota» lo devuelve Gemini también al tocar el
# límite por minuto, que se renueva solo (revisión G2 de Qwen): esa frase sola no alcanza, y
# cualquier señal de ventana corta (por minuto, «try again in», Retry-After) lo vuelve pasajero.
cuota_agotada() {
  printf '%s\n' "$1" | grep -qiE 'per minute|per second|requests per|tokens per|try again in|retry-after|rate.?limit' && return 1
  printf '%s\n' "$1" | grep -qiE 'usage_limit_reached|insufficient_quota|credit balance is too low|out of credits|billing_hard_limit|monthly (usage )?limit'
}

error_del_agente() {
  # Sin los colores, y UNA sola vez para los tres chequeos. El log guarda la salida de
  # opencode con escapes ANSI: la línea real es `\e[91m\e[1mError: \e[0m{"message":…}`, así
  # que `^Error:` no ancla nunca. Lo descubrí verificando contra una copia del log que yo
  # mismo había limpiado para poder leerla — el camino que no ejercita el defecto.
  local limpio
  limpio="$(parte_del_agente "$1" | sed "s/$(printf '\033')\[[0-9;]*m//g")"

  # El SOBRE, no el texto. La plataforma devuelve siempre
  # `Error: {"message":"…","type":"api_error"}`, y esta función enumeraba MENSAJES: reconocía
  # «Failed to start inference server» y «upstream stream ended» porque están en la lista de
  # abajo, y dejaba pasar `memory_delivery_unavailable`, que el 2026-10-19 mató T11 y T20 en
  # la misma etapa. Los dos intentos quedaron anotados como «no hay ningún cambio: la tarea
  # no se hizo», o sea contra el modelo.
  #
  # Una lista de mensajes envejece con cada error nuevo de la plataforma, y lo que envejece
  # CALLA: el error nuevo no se parece a un error, se parece a un modelo que no pudo. El
  # sobre es el contrato del endpoint y no cambia. La enumeración queda para los que llegan
  # sin sobre.
  # Y el sobre también tiene que haber TERMINADO el intento, con el discriminante de abajo: un
  # comando del agente puede imprimir un `api_error` (lo midió la revisión G2 de Codex,
  # 2026-12-25) y si después el agente sigue trabajando, ahí no murió nada. Se mira el ÚLTIMO.
  local sobre nro_sobre cola_sobre
  nro_sobre="$(printf '%s\n' "$limpio" | grep -a -n '^Error: {"message":".*","type":"api_error"}' \
               | tail -1 | cut -d: -f1)"
  if [ -n "$nro_sobre" ]; then
    cola_sobre="$(printf '%s\n' "$limpio" | tail -n "+$((nro_sobre + 1))" \
                  | grep -v '^[[:space:]]*$' | grep -cv '^[[:space:]]*\(·\|===\)')"
    if [ "${cola_sobre:-0}" -eq 0 ]; then
      sobre="$(printf '%s\n' "$limpio" | sed -n "${nro_sobre}p" \
               | sed -n 's/^Error: {"message":"\(.*\)","type":"api_error"}.*/\1/p')"
      printf '%s\n' "$sobre" | cut -c1-200
      return 0
    fi
  fi

  # El CANAL de opencode, que no es el texto ni el sobre. `Cannot connect to API: Unable to
  # connect` lo emite opencode cuando no llega a haber respuesta que envolver: no trae JSON
  # y la enumeración de abajo no lo tenía. El 2026-11-01, en la corrida `f1793574932`, 8 de
  # 21 intentos murieron así y T03b..T06b quedaron en «punto muerto: no escribió
  # tests/test_sN.py declarando TestSN» — cierto en la letra y falso en el sujeto, que es el
  # modo de falla que el comentario de arriba dice que envejece y CALLA. Van dos veces.
  #
  # Lo que se ancla es el prefijo con el que opencode pinta SUS errores,
  # `\e[91m\e[1mError: \e[0m`, sobre el log SIN limpiar. Y se ancla ahí y no en `^Error: `
  # porque lo segundo lo falsifica cualquier comando que el agente corra: T06, T07 y T27
  # cerraron en verde con un `Error: Cannot find native binding` de npm en el log, y
  # `test_un_error_que_imprimio_un_comando_no_es_falla_de_la_herramienta` existe justo para
  # que eso no vuelva a contarse como falla de la herramienta. Primero escribí la versión con
  # `^Error: ` y ese test la reprobó antes de que la commiteara.
  #
  # Si opencode cambia su paleta, el que se entera es
  # `test_el_corte_de_conexion_de_opencode_no_es_falla_de_la_tarea`, que corre sobre el log
  # REAL guardado como fixture. Un detector que se queda mudo tiene que romper un test, no
  # degradar en silencio.
  # Y el canal solo no alcanza: tiene que haber TERMINADO el intento ahí.
  #
  # Primera versión de esto: «si opencode pintó un error, es de la plataforma». Falso, y lo
  # mostró la corrida f1793591536 el 2026-11-02, cuatro veces. El agente hace
  # `Read src/datos/d4.py` sobre un archivo que todavía no existe —porque lo va a escribir
  # él—, opencode pinta `Error: File not found: …` por su canal de error, y el agente
  # SIGUE: dos líneas después hay un `Write src/datos/d4.py` y la tarea termina bien. Con la
  # versión de antes esos cuatro intentos quedaron anotados como «la plataforma cortó el
  # intento» y entraron al dataset como rechazos que no eran rechazos.
  #
  # Un error del canal que el agente SOBREVIVE es ruido de herramienta, no un corte. El
  # discriminante es si después del error el agente volvió a actuar: si no hay ni una línea
  # suya después, el intento murió ahí y es de la plataforma; si hay, se sigue de largo y que
  # decidan los otros chequeos. Se ignoran las líneas del ARNÉS —las que empiezan con `·` o
  # con `===`— porque las imprime el método después de que el agente terminó, no el agente.
  #
  # Cuarta vez que escribo un instrumento que reprueba al brazo bueno, y la segunda hoy.
  local agente_limpio canal nro_error cola
  agente_limpio="$(parte_del_agente "$1")"
  # EL ÚLTIMO marcador de error, no el primero. `-m1` + `tail -1` y no `-m1` solo.
  #
  # El discriminante de abajo —«¿el intento TERMINÓ en ese error?»— es correcto y se estaba
  # aplicando al error equivocado. Medido el 2026-11-22 diagnosticando T16: el log traía tres
  # marcadores. Los dos primeros eran `File not found` de un `Read` sobre un archivo que
  # todavía no existe —ruido de herramienta, el agente siguió 68 líneas más— y el tercero y
  # último era `SSE read timed out`, el corte real de la plataforma. Con el primero, `cola`
  # daba 68, la función concluía «lo sobrevivió» y devolvía vacío: `replanificar-relevo.sh`
  # declaró «✓ diagnóstico de 8759 bytes» sobre un diagnóstico CORTADO a mitad de una frase,
  # se lo pasó al que escribe y el enunciado salió duplicado.
  #
  # Mirar el ÚLTIMO no afloja el discriminante, lo aplica donde corresponde: si después del
  # último error hay trabajo, el intento siguió y no hay nada que informar —el caso del
  # fixture `opencode-error-recuperable.txt`, que sigue verde—. Si no hay nada después, ahí
  # murió, y da igual cuántos errores benignos hubo antes.
  #
  # Cuarta vez HOY que el defecto es anclar en la primera aparición: tres fueron tests míos
  # con `str.index` y esta es la del instrumento.
  nro_error="$(printf '%s\n' "$agente_limpio" \
               | grep -a -n "$(printf '\033')\[91m$(printf '\033')\[1mError: " \
               | tail -1 | cut -d: -f1)"
  if [ -n "$nro_error" ]; then
    cola="$(printf '%s\n' "$agente_limpio" | tail -n "+$((nro_error + 1))" \
            | sed "s/$(printf '\033')\[[0-9;]*m//g" \
            | grep -v '^[[:space:]]*$' | grep -cv '^[[:space:]]*\(·\|===\)')"
    if [ "${cola:-0}" -eq 0 ]; then
      canal="$(printf '%s\n' "$agente_limpio" | sed -n "${nro_error}p" \
               | sed "s/$(printf '\033')\[[0-9;]*m//g" | sed -n 's/^Error: *\(.*\)/\1/p')"
      if [ -n "$canal" ]; then
        # NO toda muerte por el canal es de la plataforma. Un permiso denegado a una
        # herramienta llega por acá igual que un 503, y el 2026-11-10 la corrida de
        # clasificados lo informó como «la plataforma cortó el intento: The user rejected
        # permission to use this specific tool call» y lo contó como *corte de plataforma 1
        # de 12*. Dos daños, y el segundo es el que no se ve:
        #   1. regala un reintento que va a morir igual, porque el permiso no cambia solo;
        #   2. infla el denominador de «perdidas por plataforma», que es el MISMO número con
        #      el que informamos la salud de la plataforma (15% histórico, EXPERIMENTOS:
        #      «los dos denominadores»). Una falla de configuración NUESTRA entrando como
        #      falla de un tercero es la peor clase de contaminación: mejora lo que medimos
        #      de nosotros y empeora lo que medimos de ellos, las dos en la dirección cómoda.
        # Se devuelve con marca para que el que cuenta cortes pueda distinguirlo. No se
        # devuelve vacío: lo que calla envejece, y esto tiene que gritar quién lo tiene que
        # arreglar —nosotros, en la config de permisos—.
        case "$canal" in
          *"rejected permission"*|*"rejected the request"*|*"permission to use"*|*"Permission denied by"*)
            # El permiso puede ser el `doom_loop` de opencode: tres llamadas idénticas seguidas
            # a la misma herramienta y pide permiso para seguir, que `opencode run` rechaza.
            # Medido el 2026-12-22 en mi-proyecto (T01): el arquitecto llamó a `bash`, que no
            # tiene, hasta el corte, y se informaba como un permiso más. El prefijo se queda
            # —es lo que cuentan los consumidores: nuestro, no de la plataforma— y se nombra
            # la causa. Mira el ÚLTIMO pedido: uno anterior de bucle no explica este corte.
            local ultimo herr
            ultimo="$(printf '%s\n' "$limpio" | sed -n 's/.*permission requested: \([a-z_]*\) (\([^)]*\)).*/\1 \2/p' | tail -1)"
            case "$ultimo" in
              "doom_loop "*)
                herr="$(printf '%s\n' "$limpio" | sed -n "s/.*tried to call unavailable tool '\([^']*\)'.*/\1/p" | tail -1)"
                if [ "${ultimo#doom_loop }" = invalid ] && [ -n "$herr" ]; then
                  printf 'permiso denegado por el arnés (NO es la plataforma): bucle del agente: llamó una y otra vez a «%s», una herramienta que no tiene (doom_loop)\n' "$herr"
                elif [ "${ultimo#doom_loop }" = invalid ]; then
                  # `invalid` es la herramienta que opencode usa para las llamadas que no existen,
                  # no una que el agente pidió: nombrarla sería un diagnóstico inventado.
                  printf 'permiso denegado por el arnés (NO es la plataforma): bucle del agente: llamó una y otra vez a una herramienta que no tiene (doom_loop)\n'
                else
                  printf 'permiso denegado por el arnés (NO es la plataforma): bucle del agente: repitió la misma llamada a «%s» con los mismos argumentos (doom_loop)\n' "${ultimo#doom_loop }"
                fi | cut -c1-200
                return 0 ;;
            esac
            printf 'permiso denegado por el arnés (NO es la plataforma): %s\n' "$canal" | cut -c1-200
            return 0
            ;;
        esac
        printf '%s\n' "$canal" | cut -c1-200
        return 0
      fi
    fi
  fi

  # Una llamada a herramienta emitida como TEXTO. El modelo escribe `<tool_call>` en el
  # contenido en vez de pedirla por el canal de herramientas: nadie la ejecuta, el modelo no
  # recibe resultado y la corrida muere sin tocar un archivo. El gate entonces dice «no hay
  # ningún cambio: la tarea no se hizo», que es cierto y **no se parece a su causa** — es un
  # fallo de PROTOCOLO entre el modelo y el harness, no del enunciado ni del tamaño.
  #
  # Pasó con T26 el 2026-10-19 y el ejecutor `f5d76140`, después de que el mismo modelo
  # escribiera bien el test de esa misma tarea. Va acá adentro y no en un chequeo aparte
  # para que lo hereden los tres que ya leen esta función: la huella del reintento, el
  # veredicto del runner y la columna de `comparar-modelos.sh`. El tercero es el que
  # importa: sin esto, una falla de protocolo se cuenta como falla de LA TAREA y corrompe la
  # comparación entre modelos — un inválido contado como reprobado.
  #
  # Anclado a principio de línea: con una coincidencia en cualquier lugar del texto, un
  # agente que MENCIONE `<tool_call>` quedaría marcado como error, y un detector que marca a
  # todos no distingue a ninguno.
  if printf '%s\n' "$limpio" | grep -qE '^[[:space:]]*<(tool_call>|function[/ ])'; then
    echo "el modelo emitió una llamada a herramienta como TEXTO (<tool_call>): fallo de protocolo, no de la tarea"
    return 0
  fi

  # «el agente no respondió» es una frase NUESTRA: la escribe el arnés al principio de la
  # línea (`Error: …` en correr-tarea y planificar, sin prefijo en comparar-modelos) cuando
  # `con_limite` corta. Buscada en cualquier parte, la encontraba
  # en el pedido del reintento («falló así: el agente no respondió…») que el agente imprimió
  # con un comando, y un corte por tiempo pasaba a ser de plataforma (T04, 2026-12-24).
  local techo
  techo="$(printf '%s\n' "$limpio" | sed -n 's/^\(Error: \)\{0,1\}\(el agente no respondió[^"]*\).*/\2/p' | head -1)"
  if [ -n "$techo" ]; then
    printf '%s\n' "$techo" | cut -c1-200
    return 0
  fi
  # La enumeración, para los errores que llegan sin sobre y sin canal, con el MISMO
  # discriminante que el canal: cuenta sólo si el intento TERMINÓ ahí. Buscada en cualquier
  # parte, leía el texto del agente como si fuera de la plataforma: medido el 2026-12-25 en
  # clasificados-v2 (T04), un script del agente imprimía «Cuerpo (primeros 500 chars)», el
  # `50[0234] ` casó, el intento quedó como «agente: 500» con el gate ROJO por tres motivos
  # reales, y el reintento recibió «500» como motivo en vez de lo que el gate encontró.
  local patron nro_enum cola_enum
  patron='inference timed out[^"]*|SSE read timed out|database is locked|upstream stream ended[^"]*|maximum context length is [0-9]*[^"]*|Failed to allocate GPU|Failed to start inference server[^"]*|Bad Gateway|Service Unavailable|Internal Server Error|50[0234] '
  nro_enum="$(printf '%s\n' "$limpio" | grep -a -n -E "$patron" | tail -1 | cut -d: -f1)"
  [ -n "$nro_enum" ] || return 1
  cola_enum="$(printf '%s\n' "$limpio" | tail -n "+$((nro_enum + 1))" \
               | grep -v '^[[:space:]]*$' | grep -cv '^[[:space:]]*\(·\|===\)')"
  [ "${cola_enum:-0}" -eq 0 ] || return 1
  printf '%s\n' "$limpio" | sed -n "${nro_enum}p" | grep -m1 -oE "$patron"
}


# ¿Responde la plataforma? Un 502 de nginx no es una falla de la tarea ni del agente, y
# reintentar contra una plataforma caída gasta el presupuesto de todas las tareas sin
# aprender nada. Pasó: la API pasó de responder en 3s a devolver 502 en TODO —incluido
# `/models`— y el método lo informaba como «el test no pasa ni con la implementación del
# propio agente», que es el diagnóstico más lejano posible de la causa.
# Qué modelo usa un agente, según la config de OpenCode. Existe porque el id del modelo
# estaba clavado en tres scripts a la vez —la sonda de acá, warm.sh y anclar.sh— y los tres
# quedaron apuntando al modelo viejo el día que los agentes cambiaron. El de la sonda fue
# el caro: consultaba un modelo que ningún agente usaba, que encima estaba frío y roto, se
# comía el timeout, y la corrida entera se negaba a arrancar diciendo «la plataforma no
# responde» con la plataforma perfectamente arriba.
# El entorno de la plataforma, en UN solo lado y sin pisar a quien llama.
#
#   cargar_entorno_colabhive
#
# Siete scripts tenían `[ -f ~/.config/colabhive/env ] && . ~/.config/colabhive/env` copiado,
# y corría DESPUÉS de recibir el entorno, así que pisaba el `COLABHIVE_BASE_URL` que le pasó
# quien los llama. Ninguno de los siete se podía apuntar a otra plataforma —ni medir—, y lo
# intestable es lo que se rompe sin que nadie se entere: el canal sin memoria estuvo meses
# sin un test por esto, y su primer test le pegó a la plataforma REAL con un id de juguete y
# recibió un 404.
#
# Lo que ya viene seteado GANA; el archivo sólo rellena lo que falte. Y vive acá porque es una
# regla con siete lectores, y una regla copiada en siete lados es una regla que va a divergir
# —la forma que este repo repite, y que hoy ya costó tres defectos—.
# UN solo lector del prefijo de proveedor, para que los lanzadores no lo fijen cada uno.
#
# `MODELO=` existe para medir un papel con otro modelo sin tocar la config. Hasta el
# 2026-11-30 los dos lanzadores que lo aceptan —`planificar.sh` y `replanificar.sh`— armaban
# «colabhive/$MODELO» a mano, cada uno en su línea. O sea que un modelo de otro proveedor no
# era expresable, y el día que uno de los dos lo aprendiera el otro seguiría sin saberlo: el
# arreglo vive en un hermano y no en el otro, que es la familia de defectos que este repo
# persigue desde el principio.
#
# Con proveedor explícito («openai/gpt-5-mini») pasa tal cual; sin él, es de ColabHive.
# La ruta que se le da a un agente, sin `..` ni `.`. Medido el 2026-12-04 en la criba del autor
# de tests: el pedido decía «…/catalogo/../tests-T05/./tareas/T05-….md», y Luna y gpt-oss-120b
# la resolvieron a mano mal —uno pidió `…/catalogo/PLAN.md`, el otro `…/<brazo>/src/`—, el
# arnés les negó el permiso por estar fuera del worktree y la sesión terminó en 17 segundos.
# Lo que se juzgó fue cómo el modelo normaliza una ruta, no cómo escribe tests.
ruta_limpia() {
  python3 -c 'import os, sys; print(os.path.normpath(sys.argv[1]), end="")' "$1"
}

modelo_con_proveedor() {
  case "${1:-}" in
    */*) printf '%s' "$1" ;;
    *)   printf 'colabhive/%s' "$1" ;;
  esac
}

interprete_del_proyecto() {
  # UNA sola casa para «qué intérprete usa este proyecto», porque hay DOS consumidores con
  # necesidades distintas y hasta el 2026-12-01 sólo uno estaba atendido:
  #
  #   · el GATE y los chequeos del método, que leen `PY_PROYECTO` y lo invocan explícito;
  #   · el AGENTE, que corre `pytest` o `python` A MANO en su shell y toma lo que haya en el
  #     PATH — o sea el intérprete del sistema, sin las dependencias del proyecto.
  #
  # Medido el 2026-12-01 sobre 138 logs de corridas reales: **1892 errores de entorno, 13,7
  # por corrida**, de los cuales 66 son `No module named 'fastapi'` y 55 de `pymysql`.
  # Ninguno es del modelo y todos los paga el modelo: el veredicto los cuenta como intentos
  # fallidos suyos, que es la patología que este repo persigue —un veredicto que no nombra a
  # su sujeto—, y acá la cometía el arnés contra el modelo que juzga.
  #
  # `preparar-entorno.sh` ya enlaza el `.venv` del tronco al worktree, y el comentario de los
  # DOS lanzadores ya explicaba el problema completo: «el venv del proyecto no viaja al
  # worktree, así que correría contra el intérprete del sistema y no vería las dependencias».
  # Lo explicaba y lo arreglaba sólo para el gate. El arreglo vivía en un hermano y no en el
  # otro, que es la familia dominante del repo.
  #
  # No instala nada ni adivina: si el proyecto no tiene `.venv`, no hace nada y devuelve 0.
  # Un proyecto que no es Python no tiene por qué tener uno.
  local base="${1:-${BASE:-}}"
  [ -n "$base" ] || return 0
  [ -x "$base/.venv/bin/python" ] || return 0
  PY_PROYECTO="$base/.venv/bin/python"
  export PY_PROYECTO
  # Idempotente: los lanzadores pueden llamarla más de una vez por corrida y un PATH que
  # acumula el mismo directorio veinte veces es un PATH que nadie puede leer en un log.
  case ":$PATH:" in
    *":$base/.venv/bin:"*) ;;
    *) PATH="$base/.venv/bin:$PATH"; export PATH ;;
  esac
}

cargar_entorno_colabhive() {
  # La clave de la API externa se carga ACÁ, dentro del único punto de entrada que ya existe,
  # y no con una llamada aparte en cada lanzador: hay ONCE scripts que cargan el entorno, así
  # que una segunda llamada serían once oportunidades de que a uno le falte. El nombre de la
  # función queda más angosto que lo que hace, y lo digo en vez de taparlo.
  if [ -f "$HOME/.config/openai/env" ]; then
    local _k="${OPENAI_API_KEY:-}"
    . "$HOME/.config/openai/env"
    [ -n "$_k" ] && OPENAI_API_KEY="$_k"     # lo que ya estaba en el entorno manda
    export OPENAI_API_KEY
  fi
  [ -f "$HOME/.config/colabhive/env" ] || return 0
  local url="${COLABHIVE_BASE_URL:-}" clave="${COLABHIVE_API_KEY:-}"
  . "$HOME/.config/colabhive/env"
  [ -n "$url" ] && COLABHIVE_BASE_URL="$url"
  [ -n "$clave" ] && COLABHIVE_API_KEY="$clave"
  export COLABHIVE_BASE_URL COLABHIVE_API_KEY
  # `return 0` explícito. Hoy no hace falta —el `export` de arriba ya devuelve 0— y lo mido
  # así: quitándolo, los tests siguen verdes. Queda como red para el día en que alguien
  # agregue un `[ -n ... ] &&` al final, porque entonces la función devolvería 1 por no haber
  # tenido nada que rellenar, y un cargador de entorno que informa falla por haber hecho su
  # trabajo rompe a todo el que lo llame con `&&`.
  #
  # Lo escribo así porque la primera versión de este comentario decía que sin el `return` la
  # función YA devolvía 1, y era falso: el `export` está en medio. Un comentario que afirma un
  # mecanismo que no ocurre es la misma clase de problema que un chequeo que no mide.
  return 0
}

# Las reglas de FORMA del plan y de los enunciados, DENTRO del proyecto.
#
# Medido el 2026-11-29 con un modelo capaz sobre el pedido textual del arnés: hizo la
# descomposición bien —partió la tarea por capas, saltó la letra tomada— y falló en cuatro
# reglas mecánicas, las cuatro porque no las tenía de dónde sacar. Las tres vías que llegan al
# arquitecto las dejaban afuera A LA VEZ: el prompt de sistema le manda seguir
# `plantillas/TAREA.md` y `plantillas/` NO EXISTE dentro de un proyecto; el pedido de cada
# vuelta termina con «No abras la documentación del método»; y los validadores que las exigen o
# dan verde en silencio o dan rojo sin que hubiera podido deducirlas.
#
# El contraejemplo que prueba que se arregla está en el repo: el pedido del tester dice «las
# reglas de cómo escribir tests están en AGENTS.md: leelas», y ese archivo SÍ existe dentro del
# proyecto. Por eso sus reglas mecánicas llegan y las del arquitecto no.
#
# Va COMMITEADO y no sólo copiado: los replanificadores corren al agente en un worktree creado
# de HEAD, así que un archivo sin commitear no existe ahí. Y el commit lo hace una persona a
# propósito: ya hay nueve escritores automáticos en el método que silencian el rechazo de git
# con `>/dev/null 2>&1`, y agregar el décimo —encima en medio de una corrida, dejando el tronco
# sucio para que `correr-todo.sh` aborte con un mensaje que no se parece a su causa— es peor
# que frenar acá con el motivo escrito.
asegurar_forma() {
  local proy="${1:-${BASE:-.}}" origen="${RAIZ:-.}/plantillas/FORMA.md" destino
  [ -f "$origen" ] || return 0            # sin la plantilla no opinamos
  destino="$proy/FORMA.md"
  cmp -s "$origen" "$destino" 2>/dev/null && return 0
  local que="falta"; [ -f "$destino" ] && que="quedó viejo"
  cp "$origen" "$destino" 2>/dev/null || {
    echo "⊘ no pude escribir $destino: lanzo igual, pero el arquitecto no tiene sus reglas" >&2
    return 0
  }
  echo "✗ FORMA.md $que en $proy, y acabo de copiarlo. Commitealo antes de lanzar:" >&2
  echo "    git add $destino && git commit -m 'reglas de forma del plan'" >&2
  echo "  Son las reglas mecánicas que los chequeos hacen cumplir, y el arquitecto las lee de" >&2
  echo "  ahí. Sin commitear no existen en el worktree donde corre el replanificador, y el" >&2
  echo "  tronco sucio además haría abortar al runner con un mensaje que no se parece a esto." >&2
  return 1
}

# Los jueces que el esqueleto copió al proyecto (`metodo`, `armar_si_falta`) los mantiene el
# MÉTODO, pero la copia se hacía una sola vez y nunca se actualizaba. Medido el 2026-12-25 en
# clasificados-v2, T04: el proyecto corría el `gate.sh` del día en que se armó, sin el arreglo
# del 2026-12-23 que corre el selector de la tarea cuando la falla no se atribuye por nombre.
# El paso 1 dio verde con la clase en rojo, la mutación la encontró roja al calibrar, y la
# tarea llegó a punto muerto pidiéndole al arquitecto mutantes que no existían.
#
# Se actualiza sólo la copia que es, byte a byte, una versión ANTERIOR de la plantilla: su
# blob está en la historia de `plantillas/<f>`. Una copia adaptada (los ejemplos marcan sus
# bloques `DIFERENCIA`) no es ninguna versión, y no se pisa: se dice que el juez que corre no
# es el del método. El commit lleva sólo esos archivos; lo demás del tronco no se toca.
#   $1 = raíz del proyecto, $2 = raíz del método. Devuelve 1 sólo si no pudo commitear.
jueces_al_dia() {
  local proy="$1" metodo="$2" f origen destino rel blob actualizados=()
  git -C "$metodo" rev-parse --git-dir >/dev/null 2>&1 || {
    echo "  ⊘ el método no es un repo de git: no verifiqué si los jueces del proyecto están al día"
    return 0; }
  for f in gate.sh _arquitectura.py pre-deploy.sh; do
    origen="$metodo/plantillas/$f"; destino="$proy/scripts/$f"; rel="scripts/$f"
    [ -f "$origen" ] && [ -f "$destino" ] || continue
    cmp -s "$origen" "$destino" && continue
    if ! git -C "$proy" diff --quiet HEAD -- "$rel" 2>/dev/null; then
      echo "  ⊘ $rel tiene cambios sin commitear: no lo comparo con el del método"
      continue
    fi
    blob="$(git -C "$proy" hash-object "$rel" 2>/dev/null)"
    [ -n "$blob" ] || { echo "  ⊘ no pude leer $rel: no lo comparo con el del método"; continue; }
    if git -C "$metodo" log --format= --raw --no-abbrev -- "plantillas/$f" 2>/dev/null \
         | awk '{ print $4 }' | grep -qxF "$blob"; then
      cp "$origen" "$destino" && actualizados+=("$rel")
    else
      echo "  ⊘ $rel no es ninguna versión de plantillas/$f: es una copia adaptada y no la piso."
      echo "     El juez que corre en este proyecto no es el del método."
    fi
  done
  [ "${#actualizados[@]}" -gt 0 ] || return 0
  if git -C "$proy" add -- "${actualizados[@]}" && git -C "$proy" -c user.name="${GIT_AUTHOR_NAME:-metodo}" \
       -c user.email="${GIT_AUTHOR_EMAIL:-metodo@local}" commit -q -m "Jueces del método al día (metodo)" \
       -- "${actualizados[@]}"; then
    echo "  ✓ jueces del método al día: ${actualizados[*]} (eran una versión vieja de la plantilla)"
  else
    # Sin el commit el juez nuevo no viaja al worktree de la tarea: se vuelve al de HEAD, para
    # no dejar el tronco sucio con un archivo que nadie pidió cambiar.
    git -C "$proy" reset -q -- "${actualizados[@]}" 2>/dev/null
    git -C "$proy" checkout -q -- "${actualizados[@]}" 2>/dev/null
    echo "✗ no pude commitear ${actualizados[*]} al día (lo dejé como estaba): el worktree de cada tarea sale de HEAD" >&2
    return 1
  fi
}

# El sustrato de diseño (E3 de experimentos/preregistro-diseno-visual.md). PRENDIDO por omisión
# desde el 2026-12-26, por decisión de Jose («si no hacemos un sitio de los 90»; enmienda del
# pre-registro): E6 sigue pendiente como medición, no como permiso. METODO_DISENO=0 lo apaga
# (así corre el brazo A). Con una
# interfaz declarada en el encargo deja en `diseno/` la fuente (`tokens.json`, que el proyecto
# cambia) y lo que se genera de ella para esa interfaz —web: tokens.css y base.css; canvas:
# tokens.js; terminal: colores.py—, y lo commitea, como el esqueleto. Lo generado se rehace
# siempre desde tokens.json: un valor no puede estar en el CSS y no en los tokens.
#   $1 = raíz del proyecto, $2 = raíz del método. Imprime la línea para el pedido del plan.
sembrar_diseno() {
  local proy="$1" metodo="$2" interfaz encargo="$1/${ENCARGO:-OBJETIVO.md}" f tocados=()
  case "${METODO_DISENO:-1}" in 0|no|false) return 0 ;; esac
  [ -f "$encargo" ] || return 0
  interfaz="$(sed -n 's/^[[:blank:]]*\(- \)\{0,1\}\*\*Interfaz:\*\*[[:blank:]]*`\{0,1\}\([A-Za-zñ]*\).*/\2/p' "$encargo" | head -1 | tr 'A-Z' 'a-z')"
  case "$interfaz" in web|canvas|terminal) ;; *) return 0 ;; esac
  mkdir -p "$proy/diseno"
  [ -f "$proy/diseno/tokens.json" ] || { cp "$metodo/plantillas/diseno/tokens.json" "$proy/diseno/"; tocados+=(diseno/tokens.json); }
  if ! python3 "$metodo/scripts/tokens.py" verificar "$proy/diseno/tokens.json" >&2; then
    echo "✗ diseno/tokens.json no cumple la regla de los tokens: no genero nada" >&2; return 1
  fi
  # A un temporal y después al lugar: con `>` directo, un generador que se cae deja el archivo
  # truncado, y ese vacío se commiteaba (revisión G2 de Qwen).
  generar() {  # <formato> <archivo>
    local tmp; tmp="$(mktemp)"
    if python3 "$metodo/scripts/tokens.py" "$1" "$proy/diseno/tokens.json" > "$tmp"; then
      mv "$tmp" "$proy/$2" && tocados+=("$2")
    else
      rm -f "$tmp"; echo "✗ tokens.py $1 falló: no dejé $2" >&2; return 1
    fi
  }
  case "$interfaz" in
    web)      generar css diseno/tokens.css || return 1
              [ -f "$proy/diseno/base.css" ] || { cp "$metodo/plantillas/diseno/base.css" "$proy/diseno/"; tocados+=(diseno/base.css); } ;;
    canvas)   generar js diseno/tokens.js || return 1 ;;
    terminal) generar python diseno/tokens.py && generar terminal diseno/colores.py || return 1 ;;
  esac
  git -C "$proy" rev-parse --is-inside-work-tree >/dev/null 2>&1 || {
    echo "⊘ $proy no es un repo de git: dejé diseno/ sin commitear" >&2; return 0; }
  git -C "$proy" add -- "${tocados[@]}" >/dev/null 2>&1
  if ! git -C "$proy" diff --cached --quiet -- "${tocados[@]}" 2>/dev/null; then
    git -C "$proy" -c user.name="${GIT_AUTHOR_NAME:-metodo}" -c user.email="${GIT_AUTHOR_EMAIL:-metodo@local}" \
      commit -q -m "Diseño del método (metodo)" -- "${tocados[@]}" \
      || { echo "✗ no pude commitear diseno/" >&2; return 1; }
    echo "· dejé el diseño por omisión en diseno/ (${tocados[*]}) y lo commiteé" >&2
  fi
  local generados; generados="$(printf '%s\n' "${tocados[@]}" | grep -v '^diseno/tokens.json$' | paste -sd' ' -)"
  # Cómo se arma una interfaz de hoy, dicho como propiedades y no como un stack: vale con la
  # biblioteca estándar y con un framework. El diseño ya trae el tema oscuro, la escala y el
  # contraste; lo que se le pide al plan es que la página los USE y que se vea en un celular.
  local arquitectura=""
  case "$interfaz" in
    web) arquitectura="La interfaz web se arma así; el plan lo pone en el contrato de la tarea que sirve la página:
- \`<!doctype html>\`, \`<html lang>\`, \`<meta charset=\"utf-8\">\`, \`<title>\` y \`<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\`.
- HTML semántico: header, main, form con un label por campo, article o li por elemento de una lista, y un texto para la lista vacía.
- Tres hojas enlazadas con \`<link rel=\"stylesheet\">\` y ruta ABSOLUTA, en este orden: /diseno/tokens.css, /diseno/base.css y la hoja propia del proyecto. base.css no se toca: lo propio va en la hoja propia, con las variables de tokens.css (var(--color-…), var(--espacio-…)) y sin colores ni tamaños escritos.
- El contrato de la tarea que sirve la página nombra esas rutas, una por una (GET /diseno/tokens.css, GET /diseno/base.css, GET de la hoja propia), con Content-Type text/css: sin eso, un servidor que sólo sirve / devuelve 404 y la página sale sin estilo.
- Sin colores ni tamaños en atributos style= del HTML.
- Primero el celular: el diseño base se lee bien a 390 px de ancho y se ensancha con grid o flex hasta un ancho máximo; no es un breakpoint de 390.
- Si el stack ya tiene plantillas, el HTML va en plantillas; no se agrega un motor nuevo." ;;
  esac
  printf '%s' "El diseño del proyecto ya existe en diseno/: tokens.json es la fuente, y ${generados} lo que el método armó para la interfaz ${interfaz}. En «## Diseño» cada rol es «por omisión — diseno/tokens.json» salvo que el encargo diga otra cosa, y la tarea que arma la interfaz usa esos archivos (enlazarlos o importarlos) en vez de escribir colores o tamaños: un test de estilo verifica que se usen, no un valor.${arquitectura:+ $arquitectura}"
}

modelo_del_agente() {
  # El ID corto se conserva para métricas. Las sondas piden el identificador completo.
  local agente="${1:-ejecutor}" formato="${2:-id}" cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 1
  python3 - "$cfg" "$agente" "$formato" <<'PYMOD' 2>/dev/null
import json, sys
cfg = json.load(open(sys.argv[1]))
m = ((cfg.get("agent") or {}).get(sys.argv[2]) or {}).get("model") or ""
print(m if sys.argv[3] == "completo" else m.rsplit("/", 1)[-1], end="")
PYMOD
}

# OpenCode puede salir con 0 y truncar la lista si stdout es una tubería.
# Enviar la lista a un archivo conserva el final, donde suelen estar los roles propios.
primarios_opencode() {
  local listado rc
  listado="$(mktemp)" || return 1
  if opencode agent list > "$listado" 2>/dev/null; then
    sed -n 's/^\([[:alnum:]_.-][[:alnum:]_.-]*\) (primary)$/\1/p' "$listado"
    rc=$?
  else
    rc=1
  fi
  rm -f "$listado"
  return "$rc"
}

# ¿La CONFIG declara a este agente como primario? 0 sí, 1 no, 2 no pude averiguar (⊘).
#
# Preguntárselo a la config es distinto de preguntárselo a `opencode agent list`, y la
# diferencia es el diagnóstico. Medido el 2026-11-28: ese comando devolvió dos veces una lista
# con sólo los agentes propios de OpenCode —build, plan, compaction, summary, title— y ninguno
# de los configurados, intermitentemente, con el `opencode.json` intacto.
#
# Con una sola fuente el veredicto es «no está configurado» y manda a arreglar un archivo que
# está bien. Cruzando las dos, el veredicto correcto es «la herramienta no cargó tu config»,
# que es otra cosa y además se reintenta. Acá no hay ninguna lista de agentes propios de
# OpenCode escrita a mano: lo que se cruza es lo que el proyecto declara contra lo que la
# herramienta dice.
agente_primario_en_config() {
  local agente="$1" cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 2
  command -v python3 >/dev/null 2>&1 || return 2
  local r
  r="$(python3 - "$cfg" "$agente" <<'PYAG' 2>/dev/null
import json, sys
try:
    cfg = json.load(open(sys.argv[1]))
except Exception:
    print("no-pude", end=""); sys.exit(0)
a = (cfg.get("agent") or {}).get(sys.argv[2]) or {}
print("si" if a.get("mode") == "primary" else "no", end="")
PYAG
)"
  case "$r" in
    si) return 0 ;;
    no) return 1 ;;
    *)  return 2 ;;
  esac
}

# ¿Está DECLARADO este id en la config de OpenCode? Un modelo que no está declarado muere
# en ~2 segundos con un error genérico que parece de plataforma, y lo tomamos tres veces como
# «ese modelo no sirve». La regla que cierra el agujero vive en MEDICION.md: ninguna corrida
# de menos de 10 segundos cuenta como fallo del modelo. Esto la detecta antes de correr.
# Devuelve 0 si está, 1 si no está, 2 si no se pudo averiguar (⊘: no es un no).
modelo_declarado() {
  local id="$1" cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 2
  command -v python3 >/dev/null 2>&1 || return 2
  # El veredicto viaja por stdout, no por el código de salida de python: con `|| return 2`
  # el `sys.exit(1)` de «no está declarado» era indistinguible de un python que se cayó, y
  # el chequeo contestaba ⊘ —«no pude averiguar»— para el único caso que vino a detectar.
  # Un ⊘ tapando un «no» es el mismo defecto que este chequeo existe para evitar.
  local r
  r="$(python3 - "$cfg" "$id" <<'PYDEC' 2>/dev/null
import json, sys
try:
    cfg = json.load(open(sys.argv[1]))
except Exception:
    print("⊘"); sys.exit(0)
buscado = sys.argv[2].split("/")[-1]
for prov in (cfg.get("provider") or {}).values():
    if buscado in (prov.get("models") or {}):
        print("si"); sys.exit(0)
print("no")
PYDEC
)"
  case "$r" in si) return 0 ;; no) return 1 ;; *) return 2 ;; esac
}

# ¿El cuerpo que contestó la plataforma ES una respuesta de chat, o sólo un 200?
#
# Defecto 19, abierto desde el 2026-10-20: la sonda miraba el CÓDIGO y nada más. El método ya
# movió esta sonda una vez por lo mismo —`/models` devolvía 200 mientras los pedidos reales
# daban 502— y el agujero se reprodujo un nivel más adentro: un 200 cuyo cuerpo es
# `{"error": "model not loaded"}` contaba como plataforma sana.
cuerpo_es_respuesta() {
  # UN lector para las DOS formas, porque desde el 2026-11-29 la sonda pide `stream` y el
  # resto del repo no. Dos lectores serían el defecto que este repo persigue por su nombre.
  #
  # Imprime QUÉ vio —`contenido` o `razonamiento`— y no sólo si vio algo, por una medición de
  # ese día: Inkling 2 Mini contestó 200 en 38 s, gastó los 256 tokens enteros y los puso
  # TODOS en `reasoning`, con `content` vacío y `finish_reason: length`. Un modelo así está
  # vivo y no produce: «contestó» y «contestó algo que sirve» siguen sin ser lo mismo, y el
  # que decide necesita esa diferencia en el mensaje.
  #
  # La exigencia es distinta en cada forma A PROPÓSITO, no por divergencia: en una respuesta
  # entera la PRESENCIA de la clave ya es la señal (`content: null` con `tool_calls` es una
  # respuesta legítima), mientras que en un stream los primeros trozos traen `content: ""`
  # por protocolo, así que ahí hace falta que sea no vacío.
  command -v python3 >/dev/null 2>&1 || return 0   # sin python3 no opinamos
  python3 -I - "$1" <<'PYCUERPO' 2>/dev/null
import json, sys

def de_entera(d):
    for ch in (d.get("choices") or []):
        m = ch.get("message")
        if isinstance(m, dict) and ("content" in m or "tool_calls" in m):
            return "contenido"
        if isinstance(m, dict) and ("reasoning" in m or "reasoning_content" in m):
            return "razonamiento"
    return ""

def de_trozo(d):
    for ch in (d.get("choices") or []):
        m = ch.get("delta")
        if not isinstance(m, dict):
            continue
        if m.get("content") or m.get("tool_calls"):
            return "contenido"
        if m.get("reasoning") or m.get("reasoning_content"):
            return "razonamiento"
    return ""

crudo = open(sys.argv[1], encoding="utf-8", errors="replace").read()
visto = ""
try:
    visto = de_entera(json.loads(crudo))
except Exception:
    pass
if visto != "contenido":
    for linea in crudo.splitlines():
        if not linea.startswith("data:"):
            continue
        trozo = linea.split(":", 1)[1].strip()
        if not trozo or trozo == "[DONE]":
            continue
        try:
            v = de_trozo(json.loads(trozo))
        except Exception:
            continue
        if v == "contenido":
            visto = v
            break
        visto = visto or v
if visto:
    print(visto)
sys.exit(0 if visto else 1)
PYCUERPO
}

mensaje_de_error_del_gateway() {
  # Lo que el gateway EXPLICA cuando rechaza. Existe porque la sonda lo tiraba: imprimía el
  # cuerpo sólo en el camino del 200, así que con 503 informaba la secuencia de códigos y
  # descartaba el texto. El 2026-11-29 ese texto decía, literal, el arreglo que nos faltaba:
  # «the 300 s the API edge allows for a NON-STREAMED answer (no_warm_replica) … or send it
  # with stream=true to wait for the model». `grep -rn no_warm_replica` sobre el repo entero
  # daba cero. La plataforma nos lo venía diciendo en cada rechazo.
  command -v python3 >/dev/null 2>&1 || return 0
  python3 -I - "$1" <<'PYERR' 2>/dev/null
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(0)
e = d.get("error")
if isinstance(e, dict):
    m = (e.get("message") or "").strip()
    c = (e.get("code") or "").strip()
    if m:
        print((f"[{c}] " if c else "") + m[:400])
PYERR
}

# El pedido de TAMAÑO REAL: 20 KB de prompt con definiciones de herramientas, que es la forma
# que tiene un pedido de agente. Se construye con python3 y no con un heredoc de bash porque
# el JSON armado a mano en esta función ya nos costó un «HTTP 000000».
payload_de_tamano_real() {
  MODELO_SONDA_PL="$1" python3 -I - "$2" <<'PYPAYLOAD' 2>/dev/null
import json, os, sys
relleno = ("Contexto de una tarea del metodo, con su plan y su diff. " * 400)[:20000]
herramientas = [
    {"type": "function", "function": {
        "name": n, "description": f"sonda {n}",
        "parameters": {"type": "object",
                       "properties": {"p": {"type": "string"}, "q": {"type": "string"}},
                       "required": ["p"]}}}
    for n in ("read", "write", "edit", "bash", "grep", "glob")
]
json.dump({"model": os.environ["MODELO_SONDA_PL"], "max_tokens": 4, "stream": True,
           "messages": [{"role": "user", "content": relleno}],
           "tools": herramientas}, open(sys.argv[1], "w"))
PYPAYLOAD
}

# LA CLAVE NUNCA EN LA LÍNEA DE COMANDOS.
#
# `-H "Authorization: Bearer $CLAVE"` pone la clave en el argv del curl, y el argv de
# cualquier proceso lo lee cualquiera con un `ps`. Medido el 2026-11-28: un `pgrep -fl curl`
# hecho para ver si la sonda estaba viva imprimió la clave entera en texto plano. No es un
# riesgo teórico — pasó, y el que la vio no la estaba buscando.
#
# `printf` es BUILTIN de bash, así que no hay un segundo proceso cuyo argv exponga el valor;
# curl lee la cabecera de stdin con `-H @-`. Verificado contra la API: 200.
#
# El `-d` del pedido sigue por donde iba —inline o `@archivo`—: stdin queda libre para esto.
cabecera_de_autorizacion() {
  printf 'Authorization: Bearer %s\n' "${COLABHIVE_API_KEY:-}"
}

cuerpo_solo_keepalive() {
  # Reconoce los comentarios SSE del gateway sin confundirlos con un error o respuesta.
  awk '
    /^[[:space:]]*:[[:space:]]*keep-alive[[:space:]]*$/ { pulso = 1; next }
    /[^[:space:]]/ { otro = 1; exit }
    END { exit !(pulso && !otro) }
  ' "$1"
}

# ¿La máquina se durmió desde el instante <epoch>? En macOS, `kern.sleeptime` guarda el último
# sueño, también los de tapa cerrada. Sin el dato (otro sistema) contesta que no. Tandas 15 y
# 16: la laptop viajó cerrada, cada intento murió en «Cannot connect to API» o por tiempo, y
# los cortes se gastaron de noche hasta dejar la tarea roja sin que nada fallara despierto.
# `METODO_SLEEPTIME_CMD` es para los tests.
durmio_desde() {
  local s
  s="$(bash -c "${METODO_SLEEPTIME_CMD:-sysctl -n kern.sleeptime}" 2>/dev/null \
       | sed -n 's/^{ *sec = \([0-9][0-9]*\),.*/\1/p' | head -1)"
  # +1: `sec` trunca los microsegundos; un sueño en el mismo segundo del arranque también cuenta.
  [ -n "$s" ] && [ "$((s + 1))" -ge "$1" ]
}

plataforma_responde() {
  # Con agentes que no son de la plataforma —el ensayo, con su agente falso— sondearla no mide
  # nada y la hace decidir la corrida: el 2026-12-11 el ensayo «cumple» dio rojo y «miente» dio
  # verde, los dos porque ColabHive respondía mal, sin que se lanzara una sola tarea.
  [ "${SONDA_PLATAFORMA:-1}" = 0 ] && { echo "  ⊘ sonda de plataforma apagada (SONDA_PLATAFORMA=0)" >&2; return 0; }
  [ -n "${COLABHIVE_BASE_URL:-}" ] || return 0      # sin configurar, no opinamos
  local codigo modelo
  modelo="${MODELO_SONDA:-$(modelo_del_agente ejecutor completo)}"
  if [ -z "$modelo" ]; then
    echo "  ⊘ no pude saber qué modelo usa el ejecutor: la sonda de plataforma no corre" >&2
    return 0   # no sabemos: no es excusa para frenar, pero queda dicho
  fi
  # La API de ColabHive recibe el ID sin prefijo. OpenCode maneja los demás proveedores.
  case "$modelo" in
    colabhive/*) modelo="${modelo#colabhive/}" ;;
    */*)
      echo "  ⊘ el modelo pedido ($modelo) es de otro proveedor: la sonda de ColabHive no" >&2
      echo "    lo mide, así que no opino sobre si responde. Si falla, el error va a venir" >&2
      echo "    del propio opencode." >&2
      return 0 ;;
  esac

  # Antes de preguntarle a la plataforma, preguntarle a nuestra config. Si el id no está
  # declarado, el 2 segundos que viene después NO es un dato sobre el modelo: es un defecto
  # nuestro, y hay que decirlo con ese nombre.
  modelo_declarado "$modelo"
  case $? in
    1) echo "✗ el modelo «${modelo}» no está declarado en provider.*.models de ${CONFIG_OC:-$HOME/.config/opencode/opencode.json}" >&2
       echo "  Es un defecto de configuración, no del modelo: sin declarar, el pedido muere en" >&2
       echo "  ~2 segundos con un error genérico que parece de plataforma." >&2
       return 1 ;;
    2) echo "  ⊘ no pude leer la config de OpenCode: no verifico si «${modelo}» está declarado" >&2 ;;
  esac
  # Contra `/chat/completions` CON herramientas, no contra `/models`. Listar modelos pasa
  # por otro camino: lo vimos devolver 200 mientras las peticiones reales de un agente
  # —20 KB de prompt y definiciones de herramientas— devolvían 502. Un chequeo que pasa
  # mientras el camino que importa falla es un falso verde, y éste iba a dejar arrancar una
  # corrida de nueve etapas contra una plataforma que no podía atenderla.
  # La paciencia es ARRANQUE_FRIO y no 45 s. Con 45, la sonda no sobrevive al arranque de un
  # modelo desalojado —medido: 91 a 106 s— así que devolvía «HTTP 000» y el runner abortaba
  # el plan entero con «la plataforma de modelos no responde», que es falso: la plataforma
  # contestaba 200 a otros modelos en 13 s. Nos bloqueó tres lanzamientos el 2026-10-20 y me
  # llevó a culpar primero al `nohup` y después al segundo plano, las dos veces mal.
  #
  # Es la misma regla que el vigilante de inactividad: **un vigilante tiene que perder la
  # carrera contra el error que la herramienta vigilada sabe informar.** Si corta antes, no
  # observa el sistema, lo fabrica. Y de paso la sonda CALIENTA: el POST es lo que arranca la
  # réplica, así que esperarla es más útil que no esperarla.
  # TRES muestras, no una. La plataforma es intermitente —está anotado y medido— y una
  # muestra puntual de un servicio intermitente no alcanza para declararlo caído: el
  # 2026-10-21 un 502 abortó un plan de 7 etapas y dos minutos después el mismo pedido, con
  # y sin herramientas, contestaba 200. El costo de reintentar son segundos; el de un aborto
  # falso es un lanzamiento entero y un diagnóstico que apunta a la plataforma.
  #
  # No tapa una caída real: si las tres fallan, el veredicto es el mismo que antes, y la
  # SECUENCIA de códigos se informa siempre. «502 200» y «502 502 502» dicen cosas
  # distintas, y el que decide necesita esa diferencia.
  local intentos=3 i=1 codigos="" cuerpo_tmp pl_tmp codigo_grande
  local tipo_de_cuerpo="" tipo_grande="" erg=""
  cuerpo_tmp="$(mktemp)"
  while [ "$i" -le "$intentos" ]; do
    : > "$cuerpo_tmp"
    # LA CLAVE VA POR STDIN, NO POR LA LÍNEA DE COMANDOS. Ver `cabecera_de_autorizacion`.
    codigo="$(cabecera_de_autorizacion \
              | curl -s -N -m "$ARRANQUE_FRIO" -o "$cuerpo_tmp" -w '%{http_code}' \
              "$COLABHIVE_BASE_URL/chat/completions" \
              -H @- \
              -H "Content-Type: application/json" \
              -d '{"model":"'$modelo'","stream":true,
                   "max_tokens":4,"messages":[{"role":"user","content":"OK"}],
                   "tools":[{"type":"function","function":{"name":"read",
                     "description":"sonda","parameters":{"type":"object",
                     "properties":{"p":{"type":"string"}}}}}]}' 2>/dev/null)"
    # Sin `|| echo 000`: cuando curl no conecta ya imprime «000» y además sale distinto de
    # cero, así que el `||` agregaba otro y el mensaje decía «HTTP 000000». Un mensaje con un
    # valor inventado es justo lo que vengo arreglando todo el día.
    codigo="${codigo:-000}"
    codigos="${codigos:+$codigos }$codigo"
    if [ "$codigo" = "200" ]; then
      # CON `stream`, EL 200 LLEGA ANTES QUE EL MODELO. El edge manda los encabezados en
      # cuanto acepta el pedido, así que el código dejó de ser el veredicto y el veredicto es
      # el cuerpo. Medido el 2026-11-29: el arquitecto devolvió 200 y CERO trozos en 600 s con
      # el stream abierto. Un chequeo que mirara sólo el código daría verde ahí.
      tipo_de_cuerpo="$(cuerpo_es_respuesta "$cuerpo_tmp")"
      if [ -z "$tipo_de_cuerpo" ]; then
        # El gateway puede abrir el stream y mantenerlo vivo mientras el modelo no responde.
        if cuerpo_solo_keepalive "$cuerpo_tmp"; then
          echo "  · intento $i/$intentos: la sonda chica recibió sólo keep-alive" >&2
          i=$((i+1))
          continue
        fi
        echo "✗ la plataforma contestó 200 pero el CUERPO no trae ni un trozo de respuesta" >&2
        echo "  «Contestó» y «contestó algo que sirve» no son lo mismo, y con stream el 200" >&2
        echo "  sale en cuanto el edge acepta el pedido: el modelo puede no haber arrancado." >&2
        erg="$(mensaje_de_error_del_gateway "$cuerpo_tmp")"
        [ -n "$erg" ] && echo "  el gateway explica: $erg" >&2
        head -c 200 "$cuerpo_tmp" | sed 's/^/     /' >&2
        rm -f "$cuerpo_tmp"
        return 1
      fi
      # ── Y ahora el pedido que se parece al que hace una corrida. Un 200 de 4 tokens no
      # autoriza nada: el incidente que mudó esta sonda a /chat/completions fue justamente
      # que 20 KB con herramientas devolvían 502 mientras lo chico pasaba.
      pl_tmp="$(mktemp)"
      if payload_de_tamano_real "$modelo" "$pl_tmp"; then
        : > "$cuerpo_tmp"
        codigo_grande="$(cabecera_de_autorizacion \
                        | curl -s -N -m "$ARRANQUE_FRIO" -o "$cuerpo_tmp" -w '%{http_code}' \
                        "$COLABHIVE_BASE_URL/chat/completions" \
                        -H @- \
                        -H "Content-Type: application/json" \
                        -d @"$pl_tmp" 2>/dev/null)"
        codigo_grande="${codigo_grande:-000}"
        tipo_grande="$(cuerpo_es_respuesta "$cuerpo_tmp")"
        # DOS causas, DOS mensajes. Hasta el 2026-12-01 este `if` disparaba por un no-200 o
        # por un cuerpo irreconocible y los dos imprimían «no atiende pedidos de tamaño» con
        # «HTTP $codigo_grande» en la línea de al lado — así que cuando la causa era la
        # segunda, el veredicto decía «no atiende» mostrando «HTTP 200»: se contradecía con su
        # propia evidencia. Lo vi en vivo al relanzar el arquitecto: ✗ «NO uno de tamaño» y
        # abajo «→ HTTP 200». Un veredicto que no nombra a su sujeto, dentro de la sonda cuyo
        # único trabajo es atribuir bien.
        # Y la distinción no es cosmética: la acción del operador es distinta. Un no-200 es la
        # plataforma caída o saturada y se espera. Un 200 con cuerpo que no es una respuesta
        # suele ser el modelo que no arrancó, o un error del gateway envuelto en 200 — y ahí
        # esperar no alcanza.
        if [ "$codigo_grande" != "200" ]; then
          echo "✗ la plataforma atiende pedidos chicos (HTTP $codigos) y NO uno de tamaño" >&2
          echo "  real: 20 KB de prompt con 6 herramientas → HTTP $codigo_grande. Eso es la" >&2
          echo "  forma que tiene cada pedido de una corrida, así que esto no autoriza una." >&2
          rm -f "$cuerpo_tmp" "$pl_tmp"
          return 1
        fi
        if [ -z "$tipo_grande" ]; then
          if cuerpo_solo_keepalive "$cuerpo_tmp"; then
            echo "  · intento $i/$intentos: la sonda de tamaño real recibió sólo keep-alive" >&2
            rm -f "$pl_tmp"
            i=$((i+1))
            continue
          fi
          echo "✗ el pedido de tamaño real devolvió HTTP 200 y un cuerpo que NO es una respuesta" >&2
          echo "  El edge aceptó y contestó; lo que contestó no sirve. No es «no atiende" >&2
          echo "  pedidos grandes»: suele ser el modelo que todavía no arrancó, o un error del" >&2
          echo "  gateway envuelto en 200. Esperar no alcanza: mirá si la réplica está levantada." >&2
          erg="$(mensaje_de_error_del_gateway "$cuerpo_tmp")"
          [ -n "$erg" ] && echo "  el gateway explica: $erg" >&2
          head -c 200 "$cuerpo_tmp" | sed 's/^/     /' >&2
          rm -f "$cuerpo_tmp" "$pl_tmp"
          return 1
        fi
        echo "  · verificado: trozos de respuesta en el pedido chico y en uno de 20 KB con" >&2
        echo "    6 herramientas, que es la forma de un pedido de agente" >&2
        if [ "$tipo_de_cuerpo" = "razonamiento" ] || [ "$tipo_grande" = "razonamiento" ]; then
          echo "  ⚠ lo que llegó es SÓLO cadena de pensamiento, sin contenido: el modelo está" >&2
          echo "    vivo y puede gastar el presupuesto entero sin emitir un carácter. Medido" >&2
          echo "    en Inkling 2 Mini el 2026-11-29: 256 tokens, todos en «reasoning»." >&2
        fi
      else
        echo "  ⊘ no pude armar el pedido de tamaño real: verifiqué sólo el chico" >&2
      fi
      [ "$i" -gt 1 ] && echo "  ⚠ la sonda pasó al intento $i de $intentos (códigos de la sonda chica: $codigos): respuesta intermitente, los tiempos de esta corrida no son comparables" >&2
      rm -f "$cuerpo_tmp" "$pl_tmp"
      return 0
    fi
    i=$((i+1))
  done
  if [ "$codigo" = "200" ]; then
    echo "✗ la sonda agotó $intentos intentos y el último pedido recibió sólo keep-alive, sin respuesta del modelo (HTTP $codigos en la sonda chica)" >&2
    rm -f "$cuerpo_tmp"
    return 1
  fi
  echo "✗ la plataforma de modelos no responde: HTTP $codigos ($intentos intentos) en $COLABHIVE_BASE_URL/chat/completions" >&2
  erg="$(mensaje_de_error_del_gateway "$cuerpo_tmp")"
  [ -n "$erg" ] && echo "  el gateway explica: $erg" >&2
  rm -f "$cuerpo_tmp"
  # EL 503 SE NOMBRA, Y SE DICE QUÉ HACER CON ÉL.
  #
  # El defecto original era que con ARRANQUE_FRIO=240 el curl cortaba 58 s antes de que el
  # gateway contestara —503/504 entre 296,6 y 299,9 s, medido el 2026-11-28 en 9 pedidos a 5
  # modelos— así que esto decía «000 = ni contestó», que es otro diagnóstico.
  #
  # Mi primera corrección fue peor: cortar en la PRIMERA muestra al ver un 503, porque medí
  # 3 de 3 en el A3B de 35B. Está mal, y lo desmiente la otra medición del mismo día: el
  # arquitecto dio 504 a las 09:0x y 200 en 233 s a las 10:00, después de que varios pedidos
  # míos lo arrancaran. El POST es lo que levanta la réplica —está escrito veinte líneas más
  # arriba— así que las tres muestras no son sólo muestras: son el calentador. Sacarlas
  # cambia un diagnóstico lento por uno rápido y equivocado.
  #
  # Una muestra no puede distinguir «desalojado y cargando» de «no se va a servir nunca», y
  # tres tampoco: lo que hacen las tres es darle tiempo a la carga. Así que se queda el
  # muestreo, y lo que se arregla es lo que esto DICE.
  case "$codigos" in
    *503*|*504*)
      echo "  (503/504 = el gateway tiene el modelo DESALOJADO. Estos $intentos pedidos son" >&2
      echo "  además lo que lo arranca: medido el 2026-11-28, «${modelo}» dio 504 y 50 minutos" >&2
      echo "  después, tras varios pedidos, contestó 200 en 233s. Reintentá el comando entero.)" >&2 ;;
  esac
  # 000 es silencio de verdad: el curl se fue sin respuesta. Con ARRANQUE_FRIO por encima del
  # punto donde el gateway contesta (~298 s medidos), un 000 ya no puede ser un 503 que no
  # alcanzamos a ver, así que el consejo de reintentar vuelve a ser honesto.
  [ "$codigo" = "000" ] && echo "  (000 = ni contestó en ${ARRANQUE_FRIO}s, que es MÁS que los ~298s en que el gateway rechaza: esto es silencio, no un rechazo que no vimos. Si el modelo estaba desalojado, este mismo pedido lo arrancó: reintentá una vez.)" >&2
  echo "  No es la tarea ni el agente. Reintentar contra una plataforma caída gasta el" >&2
  echo "  presupuesto de todas las tareas sin aprender nada." >&2
  return 1
}

# Conserva lo que se puede aprender de un intento ANTES de destruir su worktree.
#
# Guardaba sólo el transcript, en tres de los cinco lugares que destruyen worktrees. Lo que
# faltaba es el CÓDIGO: `recordar_falla` sólo escribe un registro cuando el veredicto es
# VERDE, así que de un intento que el gate reprobó el método no guardaba nada ejecutable —
# y el parche de un intento rechazado es exactamente el material que necesita la condición
# central del experimento de memoria (ver experimentos/memoria-verificada.md §2).
#
# Los 16 rechazados que tenemos hoy son un rescate accidental de worktrees de experimento
# que estaban por borrarse. Sin esto, cada corrida sigue destruyendo material.
#
#   conservar_intento <worktree> <id>
# Deja la base del árbol vacía y con el esquema puesto, antes de una pasada de la suite.
#
#   limpiar_base_del_arbol <ruta del worktree>
#
# El validador de tests corre el MISMO test dos veces —una sin la implementación y otra con
# ella— y el test inserta sus datos en la preparación, haya implementación o no. Así que la
# segunda pasada choca con la fila que dejó la primera SOBRE LA MISMA BASE, por nueva que sea.
# Medido el 2026-10-25: con la base propia ya creada y anunciada, T26 seguía dando
# `Duplicate entry 'test@example.com' for key 'usuarios.email'`.
#
# O sea que aislar por worktree era NECESARIO y NO SUFICIENTE. Lo que el aislamiento habilita
# es esto: vaciar la base no le rompe nada a ninguna tarea hermana, porque es de un solo
# árbol. Era la única objeción que esta salida tenía.
#
# Vacía el PROYECTO y no el método, igual que el DROP: el método no sabe qué tablas hay.
limpiar_base_del_arbol() {
  local wt="$1" ent db
  [ -n "$wt" ] && [ -d "$wt" ] || return 0
  [ -x "$BASE/scripts/entorno.sh" ] || return 0
  ent="$wt/${PROYECTO:-.}/.entorno"
  # Un ENLACE es el `.entorno` del tronco: ésa es la base del proyecto y no se vacía.
  [ -f "$ent" ] && [ ! -L "$ent" ] || return 0
  db="$(sed -n 's/^export MYSQL_DB=//p' "$ent" | head -1 | tr -d "\"'")"
  [ -n "$db" ] || return 0
  # Devuelve si LIMPIÓ, y eso es lo que permite medir a quién cobrarle un choque de UNIQUE.
  # Antes terminaba en `|| true` y devolvía 0 siempre, así que quien la llamaba no podía
  # distinguir «la base quedó vacía» de «no pude». Con eso, el ⊘ del `Duplicate entry`
  # afirmaba «lo causa el MÉTODO» sin haberlo medido — y el 2026-10-25 esa afirmación era
  # falsa tres corridas seguidas: la base SÍ se limpiaba entre pasadas, y el estado venía del
  # intento anterior porque su base no se tiraba al rehacer el worktree.
  ( cd "$BASE" && MYSQL_DB="$db" bash scripts/entorno.sh --limpiar ) >/dev/null 2>&1
}

# La base de un worktree se va CON el worktree.
#
#   tirar_base_del_worktree <ruta del worktree>
#
# Desde el 2026-10-25 cada worktree tiene su propia base —antes todos escribían en la misma,
# nadie la limpiaba, y el validador de tests, que corre el mismo test DOS VECES, chocaba en la
# segunda con la fila que insertó la primera: `Duplicate entry ... for key 'usuarios.email'`,
# y el veredicto se lo cobraba al test—. Si nadie la tira, el servidor se llena de bases
# muertas, que es cambiar una fuga por otra.
#
# El DROP lo hace el PROYECTO, no el método: `scripts/entorno.sh --tirar` del proyecto sabe
# dónde está su cliente y cómo se llama su base, y el método no. Es la misma división que ese
# archivo declara en su encabezado. Si el proyecto no tiene ese script, acá no hay nada que
# hacer y no se inventa nada.
#
# Se llama ANTES de `git worktree remove`: después el `.entorno` con el nombre de la base ya
# no está, y nadie sabría qué tirar.
tirar_base_del_worktree() {
  local wt="$1" proy ent db
  [ -n "$wt" ] || return 0
  # Un worktree que ya no está en el disco no es «nada que hacer»: es que alguien llamó a
  # esto DESPUÉS de borrarlo, y entonces la base queda viva y nadie se entera. Fue
  # exactamente lo que pasó en `escribir-tests.sh`, donde la llamada estaba después de un
  # `rm -rf`. El aviso es el que convierte un silencio en un dato.
  if [ ! -d "$wt" ]; then
    # ¿Nunca existió, o lo borraron antes de tiempo? Lo dice GIT: si conoce el worktree, el
    # directorio estuvo y alguien se lo llevó —y entonces su base quedó viva—. Si no lo
    # conoce, es la limpieza PREVENTIVA de la primera corrida y no hay nada que avisar.
    #
    # Sin la distinción el aviso salía en TODA corrida de tarea, que es la forma más rápida
    # de que alguien aprenda a ignorarlo. Lo midió `correr-tarea.sh` al lanzar T15 y T20.
    if git -C "$RAIZ" worktree list --porcelain 2>/dev/null \
         | grep -qxF "worktree $(cd "$(dirname "$wt")" 2>/dev/null && pwd)/$(basename "$wt")"
    then
      echo "     ⚠ $wt ya no está: no pude saber qué base tirar. Si era un worktree con base" >&2
      echo "        propia, quedó viva en el servidor. Hay que tirarla ANTES de borrar el" >&2
      echo "        directorio, porque su nombre vive en su .entorno." >&2
    fi
    return 0
  fi
  proy="$wt/${PROYECTO:-.}"
  [ -x "$BASE/scripts/entorno.sh" ] || return 0
  ent="$proy/.entorno"
  # Un ENLACE es el `.entorno` del tronco: ahí la base es la del proyecto y no se toca.
  [ -f "$ent" ] && [ ! -L "$ent" ] || return 0
  db="$(sed -n 's/^export MYSQL_DB=//p' "$ent" | head -1 | tr -d "\"'")"
  [ -n "$db" ] || return 0
  ( cd "$BASE" && MYSQL_DB="$db" bash scripts/entorno.sh --tirar ) 2>/dev/null \
    || echo "     ⚠ quedó la base $db en el servidor: tirala con MYSQL_DB=$db bash scripts/entorno.sh --tirar"
}

# El pedido de un lanzador que NO crea worktree —el arquitecto corre en el proyecto mismo— y
# por lo tanto no pasa por `conservar_intento`. Va al MISMO directorio que los demás para que
# el índice del dataset tenga un solo lugar donde mirar: dos lugares es la forma en que este
# repo pierde la mitad de las cosas.
#
#   conservar_pedido_suelto <pedido> <id> [prefijo]
#
# El prefijo lo decide quien llama, igual que en `conservar_intento`: `intento` por defecto y
# `exito` cuando el veredicto fue verde. Sin el prefijo, el positivo del dataset queda
# indistinguible del negativo, que es justo lo que hay que poder distinguir.
# La carpeta de evidencia de una tarea (`fallidos-<id>`) es HERMANA del proyecto, así que dos
# proyectos con la misma carpeta de arriba comparten `../fallidos-T01`. Medido el 2026-12-22:
# arkanoid, clasificados-piloto, clasificados-v2 y mi-proyecto, los cuatro en ~, escribían en
# el mismo ~/fallidos-T01, y `replanificar.sh` le pasa al arquitecto «el último transcript» de
# esa carpeta: el de otro proyecto, si fue el último en fallar.
#
# La carpeta nueva lleva `.proyecto` con la ruta de su dueño. Si la de siempre es de otro —o es
# una vieja sin marca y con contenido, que no se sabe de quién es—, este proyecto usa la suya,
# `fallidos-<id>.p<cksum de su ruta>`. La vieja no se toca ni se adjudica: la siguen viendo los
# lectores de lo histórico (`fallidos_del_proyecto`, cosechar, dataset), y nadie le escribe más.
# Antes de esto seguía compartida, y eran justo las de los cuatro proyectos de ~ (G2 de Qwen).
_yo_proyecto() { (cd "$RAIZ" 2>/dev/null && pwd -P); }
_sufijo_proyecto() { printf '.p%s' "$(_yo_proyecto | cksum | cut -d' ' -f1)"; }

carpeta_fallidos() {  # <id> → la ruta, sin crearla
  local base="$RAIZ/../fallidos-$1"
  if [ -f "$base/.proyecto" ]; then
    [ "$(cat "$base/.proyecto" 2>/dev/null)" = "$(_yo_proyecto)" ] || base="$base$(_sufijo_proyecto)"
  elif [ -d "$base" ] && [ -n "$(ls -A "$base" 2>/dev/null)" ]; then
    base="$base$(_sufijo_proyecto)"
  fi
  printf '%s' "$base"
}

# Para LEER la evidencia de <id> (replanificar, el relevo): la carpeta propia si ya existe; si
# no, la vieja sin marca, que es lo que había antes de las marcas. Escribir va siempre a la propia
# (`carpeta_fallidos`), así que desde el primer intento fallido con el método nuevo se lee la
# propia; la vieja, de la que no se sabe el dueño, sólo en la transición. Medido el 2026-12-22: sin
# esto, 14 tests del replanificador —que simulan la carpeta de siempre— no encontraban el motivo.
carpeta_fallidos_para_leer() {  # <id>
  local propia base="$RAIZ/../fallidos-$1"
  propia="$(carpeta_fallidos "$1")"
  if [ -d "$propia" ] || [ ! -d "$base" ] || [ -f "$base/.proyecto" ]; then printf '%s' "$propia"
  else printf '%s' "$base"; fi
}

crear_fallidos() {  # <carpeta> → la crea y, si es nueva o está vacía, la marca como de este proyecto
  mkdir -p "$1" 2>/dev/null || return 1
  [ -f "$1/.proyecto" ] && return 0
  [ -z "$(ls -A "$1" 2>/dev/null)" ] && _yo_proyecto > "$1/.proyecto" 2>/dev/null
  return 0
}

fallidos_del_proyecto() {  # → «<id> <carpeta>» por cada carpeta de evidencia de ESTE proyecto
  local d n id yo suf
  yo="$(_yo_proyecto)"; suf="$(_sufijo_proyecto)"
  for d in "$RAIZ"/../fallidos-*; do
    [ -d "$d" ] || continue
    if [ -f "$d/.proyecto" ] && [ "$(cat "$d/.proyecto" 2>/dev/null)" != "$yo" ]; then continue; fi
    n="$(basename "$d")"; id="${n#fallidos-}"; id="${id%"$suf"}"
    printf '%s %s\n' "$id" "$d"
  done
}

conservar_pedido_suelto() {
  local pedido="${1:-}" id="${2:-plan}" pre="${3:-intento}" dest ts
  [ -n "$pedido" ] || return 0
  dest="$(carpeta_fallidos "$id")"
  ts="$(date -u +%Y%m%dT%H%M%SZ)"
  crear_fallidos "$dest" || return 0
  printf '%s' "$pedido" > "$dest/$pre-$ts.pedido.txt" 2>/dev/null
  # La premisa que el pedido no trae adentro: qué versión de FORMA.md leyó el modelo. Sin esto
  # el par queda sin su premisa y el registro miente por omisión.
  if [ -f "$BASE/FORMA.md" ] && command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$BASE/FORMA.md" 2>/dev/null | cut -c1-12 > "$dest/$pre-$ts.forma.sha" 2>/dev/null
  fi
}

conservar_intento() {
  # $3 = prefijo del archivo, `intento` por defecto y `exito` cuando el gate dio VERDE. El
  # dataset necesita distinguir el positivo del negativo, y el directorio se llama
  # `fallidos-<id>`: sin el prefijo, un éxito guardado ahí queda indistinguible de una falla.
  # (El nombre del directorio quedó: renombrarlo toca cuatro scripts, los documentos y los
  # `fallidos-*` que ya existen en disco en los proyectos. Anotado, no hecho.)
  local wt="$1" id="${2:-tarea}" pre="${3:-intento}" dest log ts
  [ -d "$wt" ] || return 0
  dest="$(carpeta_fallidos "$id")"
  # UN solo timestamp para todo lo que este intento deja. Estaba calculado adentro del bucle,
  # así que el transcript y cualquier otra pieza del mismo intento podían caer en segundos
  # distintos y quedar sin forma de unirse. El par de un dataset se une por nombre o no se une.
  ts="$(date -u +%Y%m%dT%H%M%SZ)"
  # El log se llama distinto según el camino: .tarea.log en el runner, .tests.log al
  # escribir tests, .log en los arneses de experimento.
  for log in "$wt/.tarea.log" "$wt/.tests.log" "$wt/.log"; do
    [ -f "$log" ] || continue
    crear_fallidos "$dest"
    # En UTC, igual que el encabezado que el runner escribe adentro del log. Estaba en hora
    # local, y hoy leí «16:38 UTC» adentro de un archivo llamado `intento-133855` y concluí
    # que el transcript se había perdido: comparé dos relojes distintos y por un rato creí
    # que el método destruía su propia evidencia. Con la fecha, además, dos corridas del
    # mismo minuto de días distintos no se pisan.
    cp "$log" "$dest/$pre-$ts.log" 2>/dev/null
    break
  done
  # EL PEDIDO: la ENTRADA del par. Medido el 2026-11-29: el método guardaba 119 parches (la
  # salida), 44 veredictos (la etiqueta) y 2327 archivos de material crudo, y CERO pedidos. Sin
  # la entrada no hay par, y sin par no se puede destilar el contexto a los pesos: el alumno
  # tiene que aprender a producir esa salida SIN el texto que hoy le decimos.
  #
  # Lo deja el lanzador en `$wt/.pedido.txt`, igual que el log: el conservador no lo construye
  # ni lo adivina, lo encuentra. Y viaja con el MISMO timestamp y el MISMO prefijo que el
  # transcript, así que positivo y negativo se distinguen y el par se une por nombre.
  if [ -f "$wt/.pedido.txt" ]; then
    crear_fallidos "$dest"
    cp "$wt/.pedido.txt" "$dest/$pre-$ts.pedido.txt" 2>/dev/null
    # La premisa que el pedido NO trae adentro: desde el 2026-11-29 el pedido referencia
    # `FORMA.md` en vez de inlinear sus reglas, y para destilar hay que saber QUÉ versión leyó
    # el modelo. Sin esto el par queda sin su premisa y el registro miente por omisión.
    if [ -f "$BASE/FORMA.md" ] && command -v shasum >/dev/null 2>&1; then
      shasum -a 256 "$BASE/FORMA.md" 2>/dev/null | cut -c1-12         > "$dest/$pre-$ts.forma.sha" 2>/dev/null
    fi
  fi
  # El parche: lo que el agente escribió, aplicable con `git apply`. Sin los archivos de
  # infraestructura que prepara el método, que no son trabajo del agente.
  #
  # Contra la base FIJADA, no contra HEAD. `cerrar_con_gate` commitea en la rama cuando el
  # gate da VERDE —para que `git merge tarea/TNN` traiga algo—, así que en el camino del
  # éxito HEAD ya incluye el trabajo del agente y los dos lados del diff quedan vacíos: de
  # un intento que PASÓ no se guardaba nada ejecutable. Medido el 2026-11-03 sobre las siete
  # corridas en disco: 140 transcripts de éxito y CERO parches; 66 de fracaso, 51 con parche.
  # La asimetría no era de los éxitos, era del rc: sin rc 0 no hay commit y el diff ve todo.
  #
  # Es el defecto que este repo ya tenía documentado y arreglado del otro lado:
  # `correr-tarea.sh` escribe `.base-ref` precisamente porque «cualquier chequeo de diff se
  # vuelve ciego en cuanto el agente commitea: es el defecto más común de los gates
  # publicados», y el gate la lee de ahí. El conservador de evidencia seguía en HEAD.
  # Octava vez que el arreglo vivía en el hermano.
  #
  # Si no hay `.base-ref` o no se puede resolver, se degrada a HEAD —lo de hoy— y no se cae:
  # un ⊘ no es un «no».
  local sucios
  sucios="$(archivos_del_agente "$wt")"
  if [ -n "$sucios" ]; then
    crear_fallidos "$dest"
    # EL MISMO `$ts` QUE EL TRANSCRIPT, no un `date` propio. Medido el 2026-11-29 sobre los
    # 119 parches en disco: 18 tenían un timestamp que no coincidía con NINGÚN log, porque
    # esta línea calculaba el suyo y el bucle de arriba el suyo, a setenta líneas de
    # distancia. Esos 18 intentos tienen su salida en un archivo que no se puede unir con su
    # entrada ni con su transcript: para el dataset están perdidos aunque estén en el disco.
    parche_del_worktree "$wt" > "$dest/parche-$ts.diff"
    echo "     (intento conservado en $dest: transcript y parche de $(echo "$sucios" | grep -c .) archivo/s)"
  fi
}

# La base fijada del worktree, o HEAD si no hay `.base-ref` o no se resuelve: un ⊘ no es
# un «no». Ver el comentario del parche en `conservar_intento`.
base_del_worktree() {
  local wt="$1" base
  base="$(cat "$wt/.base-ref" 2>/dev/null)"
  git -C "$wt" rev-parse --verify "${base:-HEAD}" >/dev/null 2>&1 || base=""
  printf '%s' "${base:-HEAD}"
}

# Los archivos que escribió el agente contra la base fijada, sin la infraestructura que
# prepara el método. Uno por línea.
archivos_del_agente() {
  local wt="$1" base
  local infra='\.sucio-antes|\.opencode-data|\.tarea\.log|\.pedido\.txt|\.tests\.log|\.log|\.corte|\.base-ref|\.tests-base|\.venv|_env/|\.entorno|node_modules|package-lock\.json|__pycache__|\.oc/'
  base="$(base_del_worktree "$wt")"
  { git -C "$wt" diff --name-only "$base" 2>/dev/null; \
    git -C "$wt" ls-files --others --exclude-standard 2>/dev/null; } \
    | grep -vE "$infra" | sort -u | grep . || true
}

# El parche de lo que escribió el agente, aplicable con `git apply` desde la raíz del repo.
# Es el que `conservar_intento` guarda y el que `parche_reanudable` reaplica: uno solo.
parche_del_worktree() {
  local wt="$1" base sucios f
  base="$(base_del_worktree "$wt")"
  sucios="$(archivos_del_agente "$wt")"
  [ -n "$sucios" ] || return 1
  git -C "$wt" diff --binary "$base" -- $sucios 2>/dev/null
  # Los archivos nuevos no salen en `diff HEAD`: van con /dev/null como origen.
  for f in $sucios; do
    git -C "$wt" ls-files --error-unmatch "$f" >/dev/null 2>&1 && continue
    [ -f "$wt/$f" ] || continue
    ( cd "$wt" && git diff --binary --no-index -- /dev/null "$f" 2>/dev/null )
  done
  return 0
}

# ¿El único rojo del gate en este log es la mutación (paso 4b)? 0 sí, 1 no.
#
# Se exige que el gate haya dado ROJO, que todos sus ✗ caigan en la sección 4b y que sean
# tantos como los fallos que el gate contó: un ⊘ que el gate cuente como fallo sin ✗ deja
# los números distintos y no se reanuda.
solo_rojo_de_mutacion() {
  local log="$1"
  [ -f "$log" ] || return 1
  awk '{ gsub(/\033\[[0-9;]*m/, "") }
       $0 == "=== gate ===" { g = 1; next }
       !g { next }
       /^── / { sec = $2; sub(/\.$/, "", sec); next }
       /^GATE ROJO \(/ { rojo = 1; n = $3; sub(/^\(/, "", n); next }
       /✗/ { if (sec == "4b") m++; else otro = 1 }
       END { exit !(rojo && m > 0 && !otro && m == n + 0) }' "$log"
}

# ¿El ÚLTIMO gate de este log dio rojo SÓLO porque sobrevivieron mutantes? 0 sí, 1 no.
#
# Más estricto que `solo_rojo_de_mutacion`, y para otra cosa: decide si una tarea vuelve al
# ARQUITECTO (correr-todo.sh, U03 [C5]). Mira sólo el último bloque «=== gate ===» —un log con
# un gate viejo de mutantes y uno nuevo sin mutación no cuenta— y exige que cada ✗ del 4b sea
# «sobreviven mutantes»: «falta scripts/mutar.py» también cae en el 4b y no es del test
# (revisión G2 de Codex, 2026-12-11).
solo_mutantes_vivos() {
  local log="$1"
  [ -f "$log" ] || return 1
  awk '{ gsub(/\033\[[0-9;]*m/, "") }
       $0 == "=== gate ===" { g = 1; sec = ""; rojo = 0; n = 0; m = 0; otro = 0; next }
       !g { next }
       /^── / { sec = $2; sub(/\.$/, "", sec); next }
       /^GATE ROJO \(/ { rojo = 1; n = $3; sub(/^\(/, "", n); next }
       /^=== rc=/ { rc = $2; sub(/^rc=/, "", rc); next }
       /^ *✗ / { if (sec == "4b" && $0 ~ /^ *✗ sobreviven mutantes/) m++; else otro = 1 }
       END { exit !(rojo && rc == "1" && m > 0 && !otro && m == n + 0) }' "$log"
}

# La firma de los mutantes que sobrevivieron en el ÚLTIMO gate del log: una línea por
# mutante, «archivo [operador] código», ordenadas y sin el número de línea (que se corre cuando
# el código cambia). Vacía si no hay mutantes vivos.
#
# Medido el 2026-12-13 en la tanda 10 (ola 3, US): la vuelta al arquitecto por mutantes era
# UNA, y el arquitecto mató los que le mostraron (`</select>`); la implementación siguiente
# dejó vivos OTROS (`movilidad`), y la tarea quedó en punto muerto aunque cada vuelta
# avanzaba. Con la firma, correr-todo.sh distingue progreso (cambió) de punto muerto (igual).
firma_mutantes() {
  local log="$1"
  [ -f "$log" ] || return 0
  awk '{ gsub(/\033\[[0-9;]*m/, "") }
       $0 == "=== gate ===" { g = 1; sec = ""; n = 0; delete f; next }
       !g { next }
       /^── / { sec = $2; sub(/\.$/, "", sec); next }
       sec == "4b" && /^ *→ / {
         l = $0; sub(/^ *→ */, "", l)
         sub(/:[0-9]+ +\[/, " [", l); gsub(/  +/, " ", l); sub(/ +$/, "", l)
         f[++n] = l }
       END { for (i = 1; i <= n; i++) print f[i] }' "$log" | sort -u
}

# Si el intento anterior de esta tarea puede reanudarse, escribe su parche en un temporal e
# imprime la ruta. Sale 1 sin imprimir nada si no corresponde.
#
# Medido el 2026-12-03 en T07 del piloto de catálogo: cuatro reintentos abrieron un worktree
# nuevo desde la base, y el código que ya pasaba la suite y el alcance —sólo sobrevivía un
# mutante— se perdía con el worktree. El cierre necesitó que una persona le pasara a mano el
# diff del intento anterior al siguiente. Reanudar conserva ese trabajo, y sólo cuando es el
# mismo problema: la base fijada del intento es el HEAD de hoy (mismos tests, mismo
# enunciado) y el único rojo del gate fue la mutación. Si la base se movió, el parche se
# escribió contra otro contrato y se arranca de cero.
#
# Al lado del parche, en `<ruta>.mutantes`, los mutantes que ese gate dejó vivos (una línea por
# mutante, de `firma_mutantes`). Medido el 2026-12-25 en un examen de lectura a los modelos reales:
# el pedido del reintento decía «el gate sólo encontró mutantes vivos» sin decir cuáles, y pedido
# que nombrara una, el ejecutor inventó una línea «Sobra» del enunciado (2 de 2).
#
# Y si el intento anterior NO califica, el último intento CONSERVADO que sí (3er argumento: el
# id de la tarea). Medido el 2026-12-25 en T04 de clasificados-v2: dos intentos llegaron a
# «sólo sobreviven mutantes»; el tercero, reanudado sobre ellos, rompió un test y dejó un
# archivo fuera del alcance, y el cuarto arrancó de cero porque sólo se miraba el intento
# inmediatamente anterior: el mejor parche estaba en el disco y nadie lo leyó. La guarda es la
# misma —un gate cuyo único rojo fue la mutación, contra la misma base que el HEAD de hoy—, y
# la base se lee del log («base del diff: <sha>»), que es lo que el gate juzgó.
parche_reanudable() {
  local wt="$1" raiz="$2" id="${3:-}" base actual tmp dir log ts
  actual="$(git -C "$raiz" rev-parse HEAD 2>/dev/null)"
  [ -n "$actual" ] || return 1
  if [ -d "$wt" ] && solo_rojo_de_mutacion "$wt/.tarea.log"; then
    base="$(cat "$wt/.base-ref" 2>/dev/null)"
    if [ -n "$base" ] && [ "$base" = "$actual" ]; then
      tmp="$(mktemp)" || return 1
      if parche_del_worktree "$wt" > "$tmp" && [ -s "$tmp" ]; then
        firma_mutantes "$wt/.tarea.log" > "$tmp.mutantes"
        printf '%s\n' "$tmp"
        return 0
      fi
      rm -f "$tmp"
    fi
  fi
  [ -n "$id" ] || return 1
  dir="$(carpeta_fallidos_para_leer "$id")"
  [ -d "$dir" ] || return 1
  # El glob, no `ls`: una ruta con espacios se partía en el `for` (revisión G2 de Qwen). Ordena
  # ascendente y el timestamp es de ancho fijo: se recorre de atrás para adelante.
  local logs i
  logs=("$dir"/intento-*.log)
  for (( i = ${#logs[@]} - 1; i >= 0; i-- )); do
    log="${logs[$i]}"
    [ -f "$log" ] || continue
    ts="${log##*/intento-}"; ts="${ts%.log}"
    [ -s "$dir/parche-$ts.diff" ] || continue
    solo_rojo_de_mutacion "$log" || continue
    base="$(awk '{ gsub(/\033\[[0-9;]*m/, "") }
             $0 == "=== gate ===" { g = 1; next }
             g && /^base del diff: [0-9a-f]+/ { b = $4 } END { print b }' "$log")"
    [ "${#base}" -ge 7 ] || continue
    case "$actual" in "$base"*) ;; *) continue ;; esac
    tmp="$(mktemp)" || return 1
    cp "$dir/parche-$ts.diff" "$tmp" && { firma_mutantes "$log" > "$tmp.mutantes"; printf '%s\n' "$tmp"; return 0; }
    rm -f "$tmp"
    return 1
  done
  return 1
}

# EL MISMO REANUDAR, DEL LADO DE LOS TESTS (T27).
#
#   parche_de_tests_reanudable <wt> <raiz> <rojos-del-intento>   → ruta de un parche o nada
#
# `parche_reanudable` lee el log del gate de `correr-tarea.sh`; `escribir-tests.sh` no tiene
# ese log, pero sí la lista de rojos de su intento. Se reanuda sólo si hubo UN rojo, y fue
# de mutantes vivos, con la misma base que hoy. Medido el 2026-12-03 en el piloto 7: T05
# bajó de 2 mutantes vivos a 1 entre el intento 2 y el 3, y el 4, que volvió a empezar de
# cero, retrocedió a un error de importación. Al test del intento 3 le faltaba una aserción.
parche_de_tests_reanudable() {
  local wt="$1" raiz="$2" rojos="$3" base actual tmp n
  [ "${REANUDAR:-1}" != "0" ] || return 1
  [ -d "$wt" ] || return 1
  n="$(printf '%s\n' "$rojos" | grep -c .)"
  [ "${n:-0}" = "1" ] || return 1
  # T33: también el código 3 de la mutación («el test NO EJECUTA…»). Basta UN mutante en una
  # línea no ejecutada para que el rojo salga con ese titular, y en T04 (2026-12-04) eso
  # pasó en los nueve rechazos por mutación: ninguno se reanudó, cada intento reescribió la
  # implementación y los números de línea del reintento apuntaban a código que ya no existía.
  case "$rojos" in "sobreviven mutantes"*|"el test NO EJECUTA las líneas"*) ;; *) return 1 ;; esac
  base="$(cat "$wt/.base-ref" 2>/dev/null)"
  actual="$(git -C "$raiz" rev-parse HEAD 2>/dev/null)"
  [ -n "$base" ] && [ "$base" = "$actual" ] || return 1
  tmp="$(mktemp)" || return 1
  if ! parche_del_worktree "$wt" > "$tmp" || [ ! -s "$tmp" ]; then
    rm -f "$tmp"
    return 1
  fi
  printf '%s\n' "$tmp"
}

# El VEREDICTO del arnés, al lado del transcript y del parche.
#
#   conservar_veredicto <id> <motivo> [detalle]
#
# Por qué existe, y es un defecto medido hoy (2026-11-10): `replanificar.sh` le arma al
# arquitecto el «Lo que falló» grepeando `✗` del TRANSCRIPT del agente. Pero el transcript
# es lo que el agente imprimió mientras trabajaba, no el veredicto del que juzga. En los
# cuatro rechazos de la etapa 1 de clasificados el único `✗` del transcript era la línea
# genérica «la suite está en rojo», mientras el motivo real —«el test parchea un lugar donde
# el patch no va a tener efecto», con la ruta exacta a poner en su lugar— vivía sólo en la
# salida por consola de `escribir-tests.sh` y se perdía al terminar la corrida.
#
# El arquitecto recibió la categoría en vez del dato y no cambió nada: «no es una
# replanificación fallida, es una que no ocurrió». Ocho minutos de agente para nada, por
# segunda vez —la primera está escrita en el propio `replanificar.sh`, con fecha 2026-10-23—.
# El arreglo de entonces acotó CUÁNTO se pasaba y no DE DÓNDE sale.
#
# Es la misma regla que este repo ya tiene escrita para `PROCEDENCIA.md`: **el veredicto es
# el del arnés, no el del log**, porque el agente imprime el gate varias veces mientras
# trabaja y el último no es el veredicto. Lo que faltaba era que el arnés lo ESCRIBIERA.
#
# Y es, otra vez, el patrón que `METODO.md` llama «nombrar la cosa no alcanza»: el motivo
# estaba calculado, en una variable, a tres líneas del que lo necesitaba — y no tenía camino.
conservar_veredicto() {
  local id="${1:-tarea}" motivo="${2:-}" detalle="${3:-}" dest
  [ -n "$motivo" ] || return 0
  dest="$(carpeta_fallidos "$id")"
  crear_fallidos "$dest" || return 0
  # Mismo reloj y mismo formato que el transcript y el parche: UTC con fecha. Con hora local
  # ya creímos una vez que el método destruía su propia evidencia.
  {
    printf '%s\n' "$motivo"
    [ -n "$detalle" ] && printf '%s\n' "$detalle"
  } > "$dest/veredicto-$(date -u +%Y%m%dT%H%M%SZ).txt" 2>/dev/null || true
}

# ── El tronco no es un worktree: lo que un agente escribe de más, se mide y se saca.
#
# `replanificar.sh` y `replanificar-relevo.sh` corren `cd "$BASE"` sobre el proyecto REAL,
# no sobre una copia: sus agentes tienen permiso de escritura sobre el tronco. El prompt se
# lo prohíbe —«NO modifiques ningún archivo del plan ni de las tareas. NO escribas ningún
# archivo: tu respuesta ES el entregable»— y nadie lo verificaba. Un prompt no es un permiso.
#
# Medido el 2026-10-24: el relevo de T05c corrió de 10:16:44 a 10:27:07 y el que tenía que
# reescribir el enunciado IMPLEMENTÓ la tarea. Dejó `backend/app/rutas/ads.py` —89 líneas,
# sin seguimiento— en el tronco a las 10:26:51, y la corrida terminó con `exit=0` diciendo
# sólo «✗ no escribió el cuerpo nuevo»: cierto en la letra y callado en lo grave.
#
# Lo que estaba en juego no era el archivo de más sino la corrida siguiente: ese código iba
# a quedar ahí para que el próximo intento de tests-first de T05c lo encontrara ya hecho
# —justo lo que `validar-plan.py` prohíbe— y para que el paso 0 del gate viera «implementó
# la feature, el test pasa» y concluyera «el test no prueba nada», que es el diagnóstico
# equivocado. Dos corridas distintas unidas por un archivo que nadie puso en ninguna foto.
#
# La foto de `escribir-tests.sh` no alcanza: mide el worktree del ejecutor, y esto pasa
# fuera de todo worktree. Vive acá y no copiado en los dos replanificadores porque es UNA
# regla con DOS lectores, y una regla copiada en dos lados es una regla que va a divergir.

# La foto de ANTES. Igual que `.sucio-antes` del chequeo de alcance: lo que ya estaba no lo
# escribió el agente. El archivo de destino aparece en su propia foto —la redirección lo
# crea antes de que corra el `git`— y por eso se resta solo.
foto_proyecto() {
  local destino="$1"
  ( cd "$BASE" 2>/dev/null || exit 1
    { git diff --name-only --relative HEAD 2>/dev/null
      git ls-files --others --exclude-standard 2>/dev/null; } | sort -u ) > "$destino" \
    || : > "$destino"
}

# Lo que apareció después de la foto y no estaba permitido, por stdout y relativo a $BASE.
#
# Sin foto NO dice «limpio»: avisa que no pudo medir. Un chequeo que informa verde cuando le
# falta el instrumento es el defecto que este archivo entero persigue.
escrituras_de_mas() {
  local foto="$1" permitido="$2"
  if [ ! -f "$foto" ]; then
    echo "  ⚠ sin foto del tronco ($foto): no se puede medir qué escribió el agente" >&2
    return 0
  fi
  ( cd "$BASE" 2>/dev/null || exit 0
    { git diff --name-only --relative HEAD 2>/dev/null
      git ls-files --others --exclude-standard 2>/dev/null; } | sort -u \
      | comm -23 - "$foto" | grep -vE "$permitido" | grep . ) || true
}

# Saca del tronco lo que el agente escribió sin permiso y lo deja aparte. NO lo borra: el
# 2026-10-24 ese archivo de más era la prueba de un HUECO del plan. Tenía un `GET /ads` que
# devolvía `501 No implementado` con el comentario «esta funcionalidad no está implementada
# en el servicio de ads según el alcance de la tarea T05c», escrito por el propio modelo
# antes de que nadie se lo preguntara, y coincidía con el diagnóstico del 27B. Borrarlo
# habría borrado la evidencia del defecto, que es lo único que este método produce.
sacar_escrituras_de_mas() {
  local id="$1"; shift
  local dest="$RAIZ/../relevo-escribio-$id" f
  for f in "$@"; do
    mkdir -p "$dest/$(dirname "$f")"
    if git -C "$BASE" ls-files --error-unmatch "$f" >/dev/null 2>&1; then
      cp "$BASE/$f" "$dest/$f" 2>/dev/null && git -C "$BASE" checkout -- "$f" 2>/dev/null
    else
      mv "$BASE/$f" "$dest/$f" 2>/dev/null
    fi
  done
  echo "$dest"
}

# El guardia entero, para que cada replanificador llame UNA línea:
#
#   revisar_escrituras_de_mas <foto> <id> <quién> [patrón extra permitido]
#
# Permitido siempre: el andamio que el arnés mismo escribe dentro del proyecto. El `[^/]*`
# del log y la barra del directorio están para que el permiso no tape un archivo del agente
# que apenas empiece parecido. Devuelve 1 si hubo algo de más.
revisar_escrituras_de_mas() {
  local foto="$1" id="$2" quien="$3" extra="${4:-}" demas
  local permitido="^(\\.relevo-[^/]*\\.log|\\.replan-[^/]*\\.log|\\.opencode-data/|\\.oc/${extra:+|$extra})"
  demas="$(escrituras_de_mas "$foto" "$permitido")"
  [ -n "$demas" ] || return 0
  echo "  ✗ $quien escribió en el tronco $(echo "$demas" | grep -c .) archivo/s y tenía PROHIBIDO escribir:"
  echo "$demas" | sed 's/^/       /'
  echo "     sacados del tronco, guardados en $(sacar_escrituras_de_mas "$id" $demas)"
  return 1
}

# ¿Los archivos de esta tarea están commiteados?
#
#   tarea_sin_commitear <id>     0 = limpio, 1 = sucio (y lo imprime)
#
# El worktree sale del árbol COMMITEADO. Un arreglo del contrato o del test que esté sin
# commitear NO llega al agente y no se entera nadie: trabaja contra la versión vieja, el gate
# lo juzga contra la vieja, y el rojo que sale no habla de lo que arreglaste.
#
# Vive acá y no copiado en los dos runners porque es UNA declaración con DOS lectores, y una
# regla copiada en dos lados es una regla que va a divergir — la forma que este repo repite.
# Estaba sólo en `correr-tarea.sh`, y en `escribir-tests.sh` la consecuencia era peor: ahí no
# se pierde una corrida, se ACEPTA el artefacto equivocado. El validador compara el test del
# agente contra la implementación de referencia del propio agente, las dos escritas contra el
# enunciado viejo, así que los tres pasos pasan y el test del contrato viejo se copia al
# tronco. Lo encontró una auditoría, no una corrida: el defecto estaba latente.
tarea_sin_commitear() {
  local id="$1" sucios
  sucios="$(cd "$RAIZ" && { git diff --name-only HEAD -- "$PROYECTO/tareas/${id}"-*.md 2>/dev/null
      # Y el archivo de test que la tarea declara: el agente no lo toca, pero el gate lo usa.
      local decl
      decl="$(sed -n -e 's/`Archivo: */`/' -e 's/.*`\([^`]*\)`, *clase `[A-Za-z0-9_]*`.*/\1/p' \
              "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
      [ -n "$decl" ] && git diff --name-only HEAD -- "$PROYECTO/$decl" 2>/dev/null
    } | grep . | sort -u || true)"
  [ -n "$sucios" ] || return 0
  echo "✗ $id: estos archivos de la tarea tienen cambios SIN COMMITEAR, y el worktree sale"
  echo "  del árbol commiteado: el agente trabajaría contra la versión vieja."
  printf '     %s\n' $sucios
  echo "  Commiteá el contrato y el test antes de lanzar, o el rojo que salga no va a hablar"
  echo "  de lo que arreglaste."
  return 1
}

# Qué significa un punto muerto, cuando se puede decir.
#
#   explicar_punto_muerto <huella>
#
# Dos cortes por LÍMITE TOTAL no son «el agente falla igual»: son «trabajó todo el
# presupuesto y no terminó», dos veces, y eso habla de la TAREA. `escribir-tests.sh` ya lo
# explicaba en su propio camino y `correr-plan.sh` sólo decía «punto muerto»: el arreglo
# estaba de un lado y no del hermano, que es la forma que este repo repite.
#
# Pasó con T05 el 2026-10-19: dos cortes de 1200s, y el transcript mostraba al agente
# escribiendo los tres archivos que la tarea pide y quedándose sin tiempo iterando. No era
# el enunciado —ése ya se había arreglado— ni el modelo: era el presupuesto.
#
# No lleva números escritos a mano. Un número en un mensaje envejece y después miente; lo
# que lleva es el comando que lo calcula, que es la regla P2 del método.
explicar_punto_muerto() {
  case "${1:-}" in
    *"límite total"*)
      echo "      Eso no es el agente fallando igual: trabajó TODO el presupuesto sin dejar"
      echo "      una versión nueva de los archivos, las dos veces. Habla de la TAREA, no del modelo."
      echo "      Mirá el transcript y decidí con eso:"
      echo "        · si escribió todo lo que la tarea pide y se cortó iterando, es"
      echo "          presupuesto. Relanzala sola con más:"
      echo "            LIMITE_AGENTE=$((SIN_AVANCE_S * 2)) bash \$AGENTES/scripts/correr-plan.sh ${2:-TNN}"
      echo "        · si iteró contra algo que no existe, es el enunciado: le falta el medio."
      echo "        · si escribió de más, fuera de su alcance, la tarea es demasiado grande."
      # «el éxito más lento» y no «el máximo»: el máximo que `metricas.sh` imprimía era un
      # ROJO de 1855 s —más largo que el propio límite, porque el número incluye el gate— y
      # el éxito más lento medía 970. Calibrar un presupuesto con el techo del vigilante es
      # medirse con la propia regla. El lector ahora imprime la línea que este mensaje pide.
      echo "      Cuánto margen hay entre este presupuesto y el éxito más lento, medido"
      echo "      en la línea «éxito más lento» de:"
      echo "        bash \$AGENTES/scripts/metricas.sh" ;;
    *"siguen fallando"*)
      # El punto muerto nombraba un culpable sin material para distinguirlo: las tres
      # salidas que ofrecía —relanzar, partir, hacer a mano— asumen las tres que el defecto
      # está en la tarea o en el modelo. Medido el 2026-10-27 con modelos de verdad: de
      # cuatro tareas en punto muerto, TRES eran del test (parcheaba el módulo donde el
      # nombre se define, y el enunciado mandaba traerlo con `from`, así que el patch no
      # pegaba) y la implementación era palabra por palabra la del contrato. Relanzar,
      # partir o hacerla a mano no arreglan ninguna de las tres.
      clasificar_test_de_la_tarea "${2:-}" ;;
  esac
}

# ¿El test de esta tarea puede pasar? Lo único que se puede afirmar barato es lo contrario:
# que NO puede, porque parchea donde el patch no tiene efecto.
#
#   clasificar_test_de_la_tarea <id>
clasificar_test_de_la_tarea() {
  local id="$1" esperado ruta archivo sal rc
  [ -n "$id" ] || return 0
  if [ ! -f "$AQUI/_mocks.py" ]; then
    echo "      ⊘ no pude revisar si el test puede pasar: falta \$AGENTES/scripts/_mocks.py."
    echo "        Sin eso no sabés si el rojo es del test o de la implementación."
    return 0
  fi
  esperado="$(sed -n "s/^| *$id *| *\`\{0,1\}\([^ |\`]*\)\`\{0,1\} *| *\`\{0,1\}\([A-Za-z0-9_]*\)\`\{0,1\} *|.*/\1/p" \
              "$RAIZ/PLAN.md" 2>/dev/null | head -1)"
  ruta="$esperado"
  case "$ruta" in
    *.py) ;;
    *) return 0 ;;
  esac
  [ -f "$RAIZ/$ruta" ] || { echo "      ⊘ no encontré $ruta para revisar si el test puede pasar."; return 0; }
  archivo="$(ls "$RAIZ/tareas/${id}"-*.md 2>/dev/null | head -1)"
  sal="$(cd "$RAIZ" && "${PY_PROYECTO:-python3}" "$AQUI/_mocks.py" "$ruta" "${archivo:-}" . 2>&1)"; rc=$?
  if [ "$rc" = "1" ]; then
    echo "      El defecto está en el TEST, no en la implementación:"
    printf '%s\n' "$sal" | sed 's/^  /        /'
    echo "        Arreglá el test y relanzá. Relanzar sin tocarlo vuelve al mismo rojo."
  elif [ "$rc" != "0" ]; then
    echo "      ⊘ no pude determinar si el test puede pasar (rc=$rc):"
    printf '%s\n' "$sal" | sed 's/^  /        /'
  fi
}

# ¿Se movió el brazo de control respecto de su línea base?
#
#   control_se_movio <clave> <herramientas_ahora> <veredicto_ahora>
#     0 = no se movió, la tanda es válida
#     1 = se movió: se movió el arnés, la tanda se descarta ENTERA
#     2 = primera corrida: queda como línea base, el criterio aplica desde la segunda
#
# Está acá y no dentro del comparador por el mismo motivo que la regla de mayoría del banco:
# **una regla que decide el resultado tiene que poder ejercitarse sin correr la campaña.**
#
# El criterio es CONTINUO y sobre lo que tiene varianza baja (llamadas a herramientas), no un
# conteo binomial de gate sobre doce ítems. La banda de ±2 ítems que proponía el diseño estaba
# calculada con p=0,83, que es la tasa de tool-call; la tasa de VERDE del control, medida, es
# 0,42 por corrida, y con ésa ±2 descarta el 29% de los bloques buenos. Un conteo de 12 con
# banda ±5 ya no controla nada: ésa es la señal de que no puede ser el control.
control_se_movio() {
  local clave="$1" tools="$2" gate="${3:-?}" base prev t_prev g_prev movio=""
  base="$RAIZ/.metricas/control-base.csv"
  mkdir -p "$(dirname "$base")"
  prev="$(grep -F "$clave|" "$base" 2>/dev/null | tail -1)"
  case "$tools" in ''|*[!0-9]*) tools=0 ;; esac
  if [ -z "$prev" ]; then
    # La línea base se escribía sin validar NADA, y un control que ya estaba roto cuando se
    # la escribió se AUTO-VALIDA para siempre: con `tools=0` la primera mitad del criterio
    # queda apagada —pide `t_prev > 0`— y con un veredicto estable la segunda nunca dispara.
    # Es justo el modo de falla para el que esta función existe («el modelo de un partner daba
    # 0 de 6 llamadas por un defecto del arnés») y no podía verlo. Lo encontró una auditoría
    # ejercitando la función con `tools=0`, no una corrida: los cinco casos pineados en los
    # tests usaban 6, 5 y 2 llamadas y veredicto VERDE.
    if [ "$tools" -le 0 ] || [ "$gate" = "?" ]; then
      echo "el control no sirve como línea base: $tools llamada(s) a herramientas, veredicto «${gate}». Un control que no actúa no puede señalar que el arnés se movió."
      return 1
    fi
    echo "$clave|$tools|$gate|$(date -u +%FT%TZ)" >> "$base"
    return 2
  fi
  t_prev="$(echo "$prev" | cut -d'|' -f3)"; g_prev="$(echo "$prev" | cut -d'|' -f4)"
  # Herramientas a la mitad o menos: dejó de actuar. Es el modo de falla medido — el modelo de
  # un partner daba 0 de 6 llamadas por un defecto del arnés, no del modelo.
  case "$t_prev" in ''|*[!0-9]*) t_prev=0 ;; esac
  # Y una línea base degenerada que quedó escrita ANTES de este chequeo tampoco sirve: hay
  # que decirlo en vez de dar la tanda por válida.
  if [ "$t_prev" -le 0 ] || [ "$g_prev" = "?" ]; then
    echo "la línea base del control está degenerada ($t_prev herramientas, veredicto «${g_prev}»): no puede detectar nada. Borrá su línea de $base y volvé a medirla con el arnés sano."
    return 1
  fi
  [ "$t_prev" -gt 0 ] && [ "$((tools * 2))" -lt "$t_prev" ] \
    && movio="las llamadas a herramientas cayeron de $t_prev a $tools"
  [ "$g_prev" != "?" ] && [ "$gate" != "?" ] && [ "$gate" != "$g_prev" ] \
    && movio="${movio:+$movio; }el veredicto del control pasó de $g_prev a $gate"
  if [ -n "$movio" ]; then echo "$movio"; return 1; fi
  echo "$clave|$tools|$gate|$(date -u +%FT%TZ)" >> "$base"
  return 0
}

# ¿Por qué esta tarea no tiene test en el tronco? Son tres causas, y sólo la primera es del agente.
#
#   clasificar_sin_tests <base> <id>...
#     imprime tres líneas: "validacion: <ids>", "entorno: <ids>" y "plataforma: <ids>"
#
# La tercera, desde el 2026-12-20: la etapa que agotó sus cortes de plataforma tampoco es del
# agente. El 429 de NVIDIA con 8 arquitectos en paralelo se informaba como test rechazado.
# Queda afuera, a propósito, el corte por cuelgue con la plataforma respondiendo: ése apunta a
# la herramienta, que es otra causa con otro remedio, y no hay medición que la separe todavía.
#
# «No hay test» puede ser que el agente escribió uno que no pasó la validación —eso es del
# agente— o que el método no llegó a lanzarlo. Medido el 2026-10-27: dos corridas en paralelo
# compartieron el directorio padre de los worktrees, `git worktree add` falló con «already
# exists», y la etapa cerró diciendo «los tests de T01a T06a no pasaron su propia validación.
# Los escribe una persona o se repiensa la tarea». Las dos tareas nunca llegaron al agente.
#
# Vive acá y no inline en `correr-todo.sh` por la misma razón que la regla de mayoría del
# banco y `rechazar_salteo`: una regla que decide el resultado tiene que poder ejercitarse sin
# correr la campaña. Inline sólo se podía verificar montando un plan que pasara todas las
# puertas anteriores, que es medir el andamio.
clasificar_sin_tests() {
  local base="$1"; shift
  local val="" ent="" pla="" t
  for t in "$@"; do
    if [ -f "$base/.metricas/entorno-$t" ]; then
      ent="${ent:+$ent }$t"
    elif [ -f "$base/.metricas/plataforma-$t" ]; then
      pla="${pla:+$pla }$t"
    else
      val="${val:+$val }$t"
    fi
  done
  echo "validacion: $val"
  echo "entorno: $ent"
  echo "plataforma: $pla"
}

# ¿El tope de salida del agente ENTRA en el tiempo que le damos? Devuelve 0 si entra, 1 si
# no, y lo dice.
#
# Existe porque este defecto ya pasó dos veces con dos formas distintas. §30: el tope se
# subió a 10000 tokens y la espera se hizo crecer con él, pero el borde cortaba a los 300 s
# y esa espera NUNCA se usó — el tope y el límite se contradecían y nadie hizo la división.
# Y el 2026-11-21: el arquitecto se cortaba a mitad del razonamiento con el tope en 4096, y
# subirlo a 10000 sin tocar el límite de 1800 s habría dejado 161 s para escribir, o sea
# habría MOVIDO la falla de «cortado por tokens» a «matado por el reloj», con un diagnóstico
# nuevo y el mismo resultado.
#
# La velocidad NO se adivina: medida el 2026-11-21 contra el 27B FP8, 6,1 y 6,6 tok/s en dos
# corridas. Se toma el piso, porque el que importa es el caso lento. Si cambia el modelo o
# el servido hay que volver a medirla — y que esté acá, con fecha, es lo que hace que se
# note que envejeció.
# Piso GLOBAL, para un modelo que nadie midió. Es un piso y no un promedio a propósito: ante
# la duda conviene creer que es lento, porque el error cómodo —creerlo rápido— deja pasar un
# tope que no entra y mata la corrida.
#
# Pero un piso global solo NO alcanza, y lo vi apenas lo usé con un segundo modelo: gpt-oss-20b
# hace 35 tok/s, así que su tope de 8625 son 246 s, y el guardia —dividiendo por 6,1— calculaba
# 1414 s y lo habría RECHAZADO. Un guardia que reprueba al brazo bueno se apaga, y apagado es
# peor que ninguno porque figura en la lista. Así que la velocidad se lee POR MODELO de la
# config, donde la escribe `medir-tps.py --escribir` con su fecha, y el piso queda para los que
# todavía no tienen medición.
TOK_S_PISO="${TOK_S_PISO:-6.1}"

# La velocidad medida de un modelo, si la config la tiene. Vacío si no.
#
# El SEGUNDO argumento es qué campo: `tok_s` (la mediana, por omisión) o `tok_s_min` (la
# corrida más lenta de la medición). Un solo lector con un parámetro, y no dos funciones con
# el mismo heredoc: la copia byte-idéntica de este heredoc en otra función es uno de los
# hallazgos de la auditoría del 2026-11-26.
tok_s_de_modelo() {
  local mid="$1" campo="${2:-tok_s}" cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 0
  python3 - "$cfg" "$mid" "$campo" <<'PYTPS' 2>/dev/null
import json, sys
cfg = json.load(open(sys.argv[1]))
m = (cfg.get("provider", {}).get("colabhive", {}).get("models", {}) or {}).get(sys.argv[2], {})
v = m.get(sys.argv[3])
print(v if isinstance(v, (int, float)) and v > 0 else "")
PYTPS
}
# El gateway corta CUALQUIER pedido a los 20 minutos, pase lo que pase del lado nuestro.
# Está escrito en OPENCODE.md desde octubre —«timeout: false … el gateway corta igual a los
# 20 min»— y el guardia no lo sabía: chequeaba sólo contra NUESTRO reloj. Por eso dejó pasar
# un tope de 8192 que a 6,1 tok/s son 1343 s, y las cuatro replanificaciones del 2026-11-21
# murieron a los ~20 min con «inference timed out». El dato estaba declarado y el que lo
# tenía que recibir no lo recibía: el patrón de METODO.md, cometido por el chequeo que
# escribí ESE MISMO DÍA para que no volviera a pasar.
#
# Medido el 2026-11-21: un pedido streameado de 8192 tokens tardó 1231 s y la PLATAFORMA lo
# completó bien (`finish_reason: length`, `[DONE]`). O sea que la pared no es la inferencia:
# es el gateway. La distinción importa porque se arregla distinto.
GATEWAY_TOPE_S="${GATEWAY_TOPE_S:-1200}"
presupuesto_coherente() {
  local agente="${1:-arquitecto}" limite="${2:-1800}" mid cfg tope segs quien
  cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || return 0          # sin config no se opina: ⊘ no es un no
  mid="$(modelo_del_agente "$agente")"
  [ -n "$mid" ] || return 0
  tope="$(python3 - "$cfg" "$mid" <<'PYTOPE' 2>/dev/null
import json, sys
cfg = json.load(open(sys.argv[1]))
m = (cfg.get("provider", {}).get("colabhive", {}).get("models", {}) or {}).get(sys.argv[2], {})
print((m.get("limit") or {}).get("output") or "")
PYTOPE
)"
  [ -n "$tope" ] || return 0
  # Por modelo si está medida, el piso si no. Y se DICE cuál se usó: un número sin
  # procedencia no se puede volver a chequear.
  # La MÁS LENTA conocida, no la mediana. «¿Puede morir por reloj?» es una pregunta de peor
  # caso, y con la mediana este guardia aprobaba un tope que una corrida lenta ya se pasa:
  # medido el 2026-11-26 sobre el arquitecto, mediana 6,6 tok/s y la más lenta de tres 4,7.
  # A 6,6 los 6000 tokens son 909 s y entran en los 1200 del gateway; a 4,7 son 1277 s y no.
  # O sea que el tope que el guardia bendecía hoy ya puede morir por reloj, y el error que
  # llega es «inference timed out», que acusa a la inferencia cuando la inferencia andaba
  # bien. Un guardia que divide por la mediana es un guardia que no dispara cuando debería.
  local tps fuente
  tps="$(tok_s_de_modelo "$mid" tok_s_min)"
  if [ -n "$tps" ]; then
    fuente="la corrida más lenta medida"
  else
    tps="$(tok_s_de_modelo "$mid")"
    if [ -n "$tps" ]; then
      fuente="la mediana medida (no hay mínimo registrado: remedí con medir-tps.py --escribir)"
    else
      tps="$TOK_S_PISO"; fuente="piso (este modelo no está medido)"
    fi
  fi
  segs="$(python3 -c "print(round($tope/$tps))" 2>/dev/null)" || return 0
  # El que manda es el reloj MÁS CORTO, no el nuestro. Chequear sólo contra `LIMITE_AGENTE`
  # es lo que dejó pasar el tope de 8192: nuestro límite eran 3600 s y el gateway 1200.
  quien=nuestro
  if [ "$GATEWAY_TOPE_S" -lt "$limite" ]; then limite="$GATEWAY_TOPE_S"; quien="del gateway"; fi
  if [ "${segs:-0}" -gt "$limite" ]; then
    echo "  ⚠ el tope de salida de '$agente' no entra en el reloj $quien: $tope tokens a" >&2
    echo "    ${tps} tok/s ($fuente) son ${segs}s y el tope es ${limite}s. El agente va a morir por" >&2
    echo "    reloj a mitad de la respuesta, con un diagnóstico que no se parece a la causa" >&2
    echo "    —el del gateway llega como «inference timed out», que apunta a la inferencia" >&2
    echo "    cuando la inferencia andaba bien—." >&2
    echo "    Techo duro a esa velocidad: $(python3 -c "print(int($limite*$tps))") tokens. Bajá limit.output, o cambiá el modelo del papel." >&2
    return 1
  fi
  return 0
}

# La huella de los scripts que produjeron una medición. Dos filas con huellas distintas NO se
# comparan — es el punto 7 de la regla de parada de MEDICION.md, que decía «cambiaste el
# instrumento entre dos corridas: no son comparables» y no tenía cómo saberlo.
#
# Vive acá y no adentro de `anotar_intento` porque la etapa que escribe los tests también la
# necesita, y la escribe en otro archivo (`.metricas/veredictos.jsonl`). Copiarla sería la
# regla en dos lados que este repo tiene documentado que diverge — pasó con el marcador de
# `sin-commitear`, que `congelar-banco.sh` tenía y el registro no.
huella_instrumento() {
  # Cubre `scripts/` Y los prompts de sistema, porque las dos cosas son el instrumento.
  #
  # Medido el 2026-11-29: hasta ese día hasheaba sólo `HEAD:scripts`, así que cambiar lo que el
  # arquitecto tiene escrito en su prompt —la pieza que más influye en lo que hace— no movía
  # ninguna huella: dos corridas con prompts distintos quedaban indistinguibles en `.metricas`.
  # `huella_contextos` cubre los `limit.context` de la config y nadie cubría `config/prompts/`.
  # Es «un dato declarado que nadie cruza contra otro», aplicado al registro de mediciones.
  #
  # El valor da un salto de una sola vez el día que esto entra: las filas anteriores llevan la
  # huella vieja y no son comparables con las nuevas. Es el precio de que de ahora en más sí lo
  # sean, y queda dicho acá para que nadie lo lea como una regresión.
  local instrumento
  instrumento="$(git -C "$RAIZ" rev-parse --short HEAD:scripts 2>/dev/null || echo "?")"
  local prompts
  prompts="$(git -C "$RAIZ" rev-parse --short HEAD:colabhive/config/prompts 2>/dev/null || echo "")"
  [ -n "$prompts" ] && instrumento="${instrumento}.${prompts}"
  # Si el árbol de trabajo tiene cambios en scripts/, la huella del COMMIT miente: lo que
  # corrió no es lo commiteado, y dos corridas con scripts distintos comparten huella — que
  # es justo el estado contra el que avisa el guardia de `correr-todo.sh`.
  # Con HEAD: `git diff --quiet -- <ruta>` compara árbol↔ÍNDICE, así que un `git add scripts/`
  # —el reflejo de cualquiera que quiera mirar su propio diff antes de lanzar— apagaba la
  # marca y la fila quedaba con la huella del commit viejo y sin aviso.
  git -C "$RAIZ" diff --quiet HEAD -- scripts colabhive/config/prompts 2>/dev/null \
    || instrumento="${instrumento}+sin-commitear"
  printf '%s\n' "$instrumento"
}

# Registro de intentos: una línea por corrida, para que las métricas lean datos y no
# adivinen del texto de las tareas. Vive fuera del árbol versionado del proyecto.
# Cuántas veces se replanificó una tarea, y con qué motivo cada vez.
#
# Por qué existe. El método reintenta una tarea dos veces y después la deja en punto muerto,
# y cuando una persona corre `replanificar.sh` el contador vuelve a cero: nada cuenta las
# RONDAS. Medido: T05c acumuló tres replanificaciones y T16 lleva más, y las dos se siguen
# tratando como «tarea difícil». Si tres reescrituras del enunciado no la desbloquean, lo que
# está mal no es el enunciado.
#
# La regla es de superpowers (MIT), `skills/systematic-debugging`: «Si ≥3 arreglos fallaron,
# PARÁ y cuestioná la arquitectura. Esto NO es una hipótesis fallida, es una arquitectura
# equivocada». Y el otro lado de la regla también importa: «cada arreglo revela un problema
# nuevo en otro lugar» ES la señal, así que el contador NO exige que el motivo se repita.
# T16 falló por tres motivos distintos, y eso la hace más sospechosa, no menos.
#
# Se anota DESPUÉS de que el agente corrió, aceptado o descartado: lo que se cuenta son
# rondas gastadas, y una ronda descartada se gastó igual.
anotar_replanificacion() {
  local id="$1" motivo="${2:-}" resultado="${3:-}"
  local reg="$RAIZ/.metricas/replanificaciones.csv"
  local ENCABEZADO="fecha,proyecto,tarea,resultado,motivo,instrumento"
  mkdir -p "$(dirname "$reg")"
  if [ ! -f "$reg" ]; then
    echo "$ENCABEZADO" > "$reg"
  elif [ "$(head -1 "$reg")" != "$ENCABEZADO" ]; then
    # No se migra en silencio: el que lo lea tiene que saber que las columnas no son las que
    # cree. Es el mismo criterio que `anotar_intento`, sin su maquinaria, porque este
    # registro es nuevo y no hay historia que convertir.
    echo "⊘ $reg tiene otro encabezado que el de ahora: las columnas no se comparan" >&2
  fi
  printf '%s,%s,%s,%s,%s,%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${PROYECTO:-.}" "$id" \
    "$resultado" "$(printf '%s' "$motivo" | tr ',;"\n\r' '     ' | cut -c1-120)" \
    "$(huella_instrumento)" >> "$reg"
}

# Cuántas rondas de replanificación ya gastó esta tarea. 0 si no hay registro.
replanificaciones_de() {
  local id="$1" reg="$RAIZ/.metricas/replanificaciones.csv"
  [ -f "$reg" ] || { echo 0; return 0; }
  # `awk END{print n+0}` y NO `grep -c . || echo 0`: con cero filas, `grep -c` imprime 0 y
  # ADEMÁS devuelve 1, así que el `|| echo 0` imprime otro 0 y la función devuelve dos
  # líneas. `[ "$RONDAS" -ge "$TOPE_REPLAN" ]` con eso revienta —«integer expression
  # expected»— y el tope no se aplica: una guarda que no puede dispararse, la quinta de este
  # repo. Una función que cuenta imprime UN número y nada más.
  awk -F, -v t="$id" 'NR>1 && $3==t {n++} END {print n+0}' "$reg" 2>/dev/null || echo 0
}

# Los motivos de las rondas anteriores, para que el aviso traiga la evidencia y no la
# categoría. Tercera vez que este repo aprende que un veredicto sin el dato no sirve.
motivos_de_replanificacion() {
  local id="$1" reg="$RAIZ/.metricas/replanificaciones.csv"
  [ -f "$reg" ] || return 0
  awk -F, -v t="$id" 'NR>1 && $3==t {printf "     · %s  [%s]  %s\n", $1, $4, $5}' "$reg" 2>/dev/null
}

# El tope de rondas. 3 por la medición de superpowers y por T05c; se puede subir a mano
# cuando una persona decide que vale la pena, y queda escrito en la corrida.
TOPE_REPLAN="${TOPE_REPLAN:-3}"

anotar_intento() {
  local id="$1" ver="$2" segs="$3" modelo="${4:-}" log="${5:-}" etapa="${6:-implementacion}"
  local reg="$RAIZ/.metricas/intentos.csv" motivo=""
  # El motivo va al registro porque "falló" no se puede analizar y "falló por esto" sí. Es
  # la misma huella que usa el runner para decidir si reintentar: una sola fuente.
  # `tr` también sobre saltos de línea y retornos: la huella devolvía varias líneas y cada
  # salto partía la fila en dos, dejando filas huérfanas de un campo. Sanear acá además de
  # arreglar la huella es a propósito: el registro no puede depender de que quien lo
  # alimenta se porte bien.
  [ -n "$log" ] && motivo="$(huella_de_falla "$log" 2>/dev/null | tr ',;"\n\r' '     ' | cut -c1-80)"
  # Si el arnés emitió su propio veredicto, ése es el motivo. `escribir-tests.sh` lo tiene en
  # `MOTIVO_TESTS` y registraba en su lugar la huella del transcript del agente: el síntoma
  # en vez de la causa (`HANDOFF.md` §2.2).
  #
  # En un ERROR manda el error del agente cuando la huella lo encontró («agente: …»): es la
  # causa que `metricas.sh` reparte por proveedor. Si no lo encontró, la huella es la primera
  # línea con ✗ del transcript, que puede ser código: medido el 2026-12-24 en clasificados-v2,
  # T04, un corte «getaddrinfo ENOTFOUND» quedó registrado como «print(f ✗ {msg} )
  # sys.exit(1)», y el arnés sí lo había dicho. Ahí vale lo que dijo el arnés.
  if [ -n "${MOTIVO_DEL_ARNES:-}" ] && { [ "$ver" != ERROR ] || [ "${motivo#agente: }" = "$motivo" ]; }; then
    motivo="$(printf '%s' "$MOTIVO_DEL_ARNES" | tr ',;"\n\r' '     ' | cut -c1-80)"
  fi
  # Un VERDE no tiene motivo de falla. La huella busca la última línea con ✗ en el
  # transcript, y en un intento que salió bien esa línea es cualquier cosa que el agente
  # escribió o leyó: medido el 2026-12-23 en clasificados-v2, la fila VERDE de los tests de
  # T02 quedó con el motivo «print(f ✗ {msg} ) sys.exit(1)», un pedazo de código. Un motivo
  # en una fila verde es un dato que dice que algo falló cuando no falló nada.
  [ "$ver" = VERDE ] && motivo=""
  # Un intento que no dio verde y llega sin motivo no puede quedar con el campo vacío: vacío se
  # lee como «nada que decir», y es «nadie dejó la causa». Medido el 2026-12-26 con
  # scripts/frenos.py: 10 ERROR de mi-proyecto (instrumento 28a7b29) sin motivo, imposibles de
  # atribuir. La marca no inventa una causa: dice que falta.
  if [ "$ver" != VERDE ] && [ -z "$(printf '%s' "$motivo" | tr -d '[:space:]')" ]; then
    motivo="sin causa registrada: ni el gate ni el arnés dejaron motivo"
  fi
  mkdir -p "$(dirname "$reg")"
  # `concurrencia`: corridas de agente vivas al arrancar ésta. Va como COLUMNA y no como nota
  # al pie porque es lo que decide si la fila sirve para medir tiempo: el mismo modelo pasa de
  # 16,3 a 122 tok/s según la ocupación, y `correr-tarea.sh` corre con PARALELAS=8 por omisión.
  # Toda fila con concurrencia > 1 queda fuera del análisis de tiempo POR CONSTRUCCIÓN, no por
  # criterio de quien analiza.
  # Sin `|| echo 1`: `grep -c .` imprime «0» Y sale distinto de cero cuando no hay nada, así
  # que el `||` agregaba otra línea y la variable quedaba con DOS valores («0\n1»). Es el
  # mismo defecto que dejaba el mensaje «HTTP 000000» en la sonda de plataforma. `wc -l` no
  # falla, así que no hace falta el respaldo.
  # Quien lanza la corrida la mide al ARRANCAR y la pasa en `CONCURRENCIA_AL_ARRANCAR`.
  # Contarla acá es contarla al cerrar, que es otra cosa y es la que no sirve (ver
  # `correr-tarea.sh`). El respaldo queda para los llamadores que no la pasan
  # —`cerrar-tarea.sh`, que es trabajo humano y no compite con nada—.
  local concurrencia="${CONCURRENCIA_AL_ARRANCAR:-}"
  [ -n "$concurrencia" ] || concurrencia="$(pgrep -f "opencode run" 2>/dev/null | wc -l | tr -d ' ')"
  [ -n "$concurrencia" ] || concurrencia=0
  local instrumento contextos
  instrumento="$(huella_instrumento)"
  # Los contextos declarados, que también son el instrumento. Las filas viejas quedan con
  # el campo VACÍO, que es lo honesto: no dice «el mismo contexto», dice «no se registró».
  contextos="$(huella_contextos)"
  # `etapa`: escribir-tests o implementacion. Va como COLUMNA porque son poblaciones
  # distintas con dificultad distinta, y una tasa de verde que las promedia no mide ninguna
  # de las dos. Las filas viejas quedan con el campo vacío, que es «no se registró» y no
  # «implementación»: inventarles la etapa sería peor que no tenerla.
  local ENCABEZADO="fecha,proyecto,tarea,veredicto,segundos,modelo,motivo,concurrencia,instrumento,contextos,etapa"
  if [ ! -f "$reg" ]; then
    echo "$ENCABEZADO" > "$reg"
  elif [ "$(head -1 "$reg")" != "$ENCABEZADO" ]; then
    # El encabezado se escribía SÓLO si el archivo no existía, así que agregar la columna
    # `motivo` dejó un registro con 6 nombres y filas de 7 campos. `csv.DictReader` manda el
    # séptimo a la clave None y `metricas.sh` leía `motivo` vacío SIEMPRE: el bloque «motivos
    # de rojo que se repiten» nunca imprimió nada, con datos de sobra para imprimirlo.
    # Una columna que nadie puede leer no existe, y el que la escribe no se enteró nunca.
    # Reescribir SÓLO el encabezado dejaba las filas viejas con menos campos que los nombres,
    # y `csv.DictReader` manda los que sobran a la clave None o deja los que faltan en None:
    # las dos formas de una columna ilegible. Así que se rellenan las filas al ancho nuevo.
    local n_cols
    n_cols="$(echo "$ENCABEZADO" | tr ',' '\n' | grep -c .)"
    python3 - "$reg" "$ENCABEZADO" "$n_cols" <<'PYMIG'
import sys
ruta, encabezado, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
lineas = open(ruta).read().rstrip("\n").split("\n")
salida = [encabezado]
for l in lineas[1:]:
    if not l:
        continue
    campos = l.split(",")
    if len(campos) == 1:          # continuación huérfana de un campo con salto de línea
        salida[-1] += " " + l
        continue
    campos += [""] * (n - len(campos))
    salida.append(",".join(campos[:n]))
open(ruta, "w").write("\n".join(salida) + "\n")
PYMIG
    echo "  (registro migrado a $n_cols columnas: el encabezado no nombraba todas las escritas)" >&2
  fi
  echo "$(date -u +%FT%TZ),${PROYECTO:-.},$id,$ver,$segs,$modelo,$motivo,$concurrencia,$instrumento,$contextos,$etapa" >> "$reg"
}

# VERDE / ROJO / IMPOSIBLE si el runner ya cerró el log; vacío si la tarea sigue corriendo.
#
# IMPOSIBLE es un veredicto de primera clase, no un rojo: el agente declaró que la tarea no
# se puede hacer. Medido en dos estudios independientes: darle esa salida baja el reward
# hacking de 54% a 9% y de 23,6% a 5,3%. Sin ella, un modelo al que se le pide lo imposible
# hace pasar el test de alguna forma. Y NO se reintenta: reintentar lo imposible es
# exactamente la presión que produce la trampa.
veredicto() {
  local log="$1" rc
  [ -f "$log" ] || return 0
  tail -n 1 "$log" | grep -q '^=== fin ' || return 0
  # El orden importa y es P2: si el gate pudo decidir, decide el gate. IMPOSIBLE sólo
  # manda cuando el comando no dio verde — un agente que declara imposible y además deja
  # la suite en verde hizo el trabajo, y el trabajo verificado gana.
  rc="$(grep -E '^=== rc=[0-9]+$' "$log" | tail -n 1 | sed 's/^=== rc=//')"
  if [ "$rc" = "0" ]; then echo VERDE; return 0; fi
  if parte_del_agente "$log" | grep -qE '^ *IMPOSIBLE:'; then echo IMPOSIBLE; return 0; fi
  echo ROJO
}

huella_scripts() {
  # TODOS los archivos del directorio, no los `*.sh`. El instrumento incluye los diez `.py`
  # que viven acá: `_imports.py` y `_suprimidas.py` son lo que el gate ejecuta, `mutar.py` y
  # `vaciar.py` deciden si un test se acepta, `coherencia.py` y `_etapas.py` deciden si el
  # plan arranca y cómo se cortan las etapas. Editar uno con el plan en vuelo —que es
  # literalmente lo que pasó cuatro veces el 2026-10-20— pasaba el guardia de borde de etapa
  # en silencio: la etapa 1 se juzgaba con un chequeo y la etapa 5 con otro, y el guardia
  # decía que era la misma corrida. Sin lista de extensiones a propósito: una enumeración
  # envejece callando, y cada `.py` nuevo que se mueva acá quedaba afuera sin que nada avise.
  # Se saltean los que empiezan con punto (`.DS_Store`, swaps del editor): no son el método.
  # El directorio es un ARGUMENTO con valor por omisión: sin eso la función sólo puede
  # hablar del método instalado y no hay forma de apuntarla a un árbol de prueba, así que su
  # conducta no se puede verificar — sólo su texto. Lo descubrí rompiendo el test que la
  # verificaba: al mudarla acá quedó inverificable, que es peor que estar en el lugar
  # equivocado.
  local dir="${1:-$AGENTES/scripts}"
  find "$dir" -maxdepth 1 -type f ! -name '.*' 2>/dev/null | LC_ALL=C sort \
    | tr '\n' '\0' | xargs -0 cat 2>/dev/null | git hash-object --stdin 2>/dev/null || echo "?"
}

# ¿Cambió el instrumento desde que arrancó esto? Se compara contra `HUELLA_INSTRUMENTO`, que
# fija el primero que pregunte y heredan los hijos.
#
# Se verifica ANTES DE CADA INTENTO y no sólo en el borde de etapa, que es donde estaba. El
# guardia de borde de etapa mira en el único momento en que ya es tarde: entre dos bordes
# pueden pasar cuarenta minutos y seis intentos, y cualquier edición en esa ventana queda
# fuera de su alcance. Lo demostré rompiéndolo: el 2026-10-21 edité `escribir-tests.sh` dos
# veces con un intento en curso —con la regla a la vista y después de citarla cuatro veces—
# y el guardia no se enteró. Es el mismo problema que `huella_enunciado` ya resuelve bien, en
# el mismo archivo: comparar la huella del sujeto antes de cada intento, no por tanda.
# La huella de los CONTEXTOS DECLARADOS, que son parte del instrumento y no vivían en
# ninguna huella. `huella_scripts` cubre `scripts/`; el `limit.context` de cada modelo vive
# en la config de opencode, afuera del repo, así que cambiarlo no movía ninguna huella y las
# filas de antes y después quedaban comparables sin serlo.
#
# Medido el 2026-10-21: el ejecutor venía declarado con 32000 cuando la plataforma le sirve
# 241000 —ocho veces menos— y al corregirlo NADA dijo que las filas anteriores dejaban de
# ser comparables. Un cambio de contexto cambia lo que el sujeto puede hacer; es la misma
# clase de cosa que cambiar un script, y el registro no la veía.
#
# Se hashea SÓLO `{id: limit.context}` y no el archivo entero: la config lleva tema, atajos
# y claves, y un cambio de tema no vuelve incomparables dos corridas. Una huella que se
# mueve por cosas que no afectan al sujeto es una huella que nadie va a poder usar.
huella_contextos() {
  local cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}"
  [ -f "$cfg" ] || { echo "?"; return 0; }
  python3 -I - "$cfg" 2>/dev/null <<'PYCTX' || echo "?"
import hashlib, json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    print("?"); raise SystemExit
pares = []
for pv in (d.get("provider") or {}).values():
    for mid, m in ((pv.get("models") or {}).items()):
        ctx = (m.get("limit") or {}).get("context")
        if ctx:
            pares.append("%s=%s" % (mid, ctx))
print(hashlib.sha1("\n".join(sorted(pares)).encode()).hexdigest()[:7] if pares else "?")
PYCTX
}

instrumento_se_movio() {
  local ahora; ahora="$(huella_scripts)"
  # «?» es «no pude calcular la huella», y comparar dos «?» daba IGUAL: con la huella rota al
  # arrancar, el guardia pasaba en silencio el resto de la corrida. No poder medir el
  # instrumento no es lo mismo que medirlo quieto (revisión de trellis, 2026-12-21: allí la
  # identidad del juez que no se puede calcular falla cerrada, «unavailable:<error>»).
  # Y el vacío tampoco es una huella (G2 de Qwen): «» = «» también comparaba igual.
  if [ -z "$ahora" ] || [ "$ahora" = "?" ] || [ "${HUELLA_INSTRUMENTO:-}" = "?" ]; then
    echo "  ✗ no pude calcular la huella de los scripts del método (git hash-object falló):" >&2
    echo "     sin ella no puedo saber si el instrumento cambió con la corrida en curso." >&2
    return 0
  fi
  if [ -z "${HUELLA_INSTRUMENTO:-}" ]; then
    HUELLA_INSTRUMENTO="$ahora"; export HUELLA_INSTRUMENTO; return 1
  fi
  [ "$ahora" = "$HUELLA_INSTRUMENTO" ] && return 1
  echo "  ✗ los scripts del método CAMBIARON con la corrida en curso" >&2
  echo "     (instrumento al arrancar: $HUELLA_INSTRUMENTO · ahora: $ahora)" >&2
  echo "     bash lee los scripts por posición mientras ejecuta: lo que siga no es" >&2
  echo "     confiable, y lo ya hecho tampoco, porque el bucle pudo saltar pedazos." >&2
  return 0
}

# Empezar en la etapa N saltea las anteriores. El argumento existe para retomar después de
# arreglar algo, y eso es legítimo; lo que no puede es saltar trabajo callado.
#
#   rechazar_salteo <desde> <comando para relanzar> <etapa>...
#
# UNA copia, en el método, y los dos runners la llaman. La guardia nació del salteo de T05 y
# se escribió sólo en `correr-todo.sh`: `correr-plan.sh` siguió tomando el índice sin guardia,
# o sea que el arreglo dejó abierto el script hermano del defecto que venía a cerrar. Es la
# cuarta vez en un día que un arreglo se aplica a una copia y no a su hermana, así que esta
# vez no hay copia que desincronizar.
rechazar_salteo() {
  local desde="$1" relanzar="$2"; shift 2
  [ "$desde" -gt 1 ] 2>/dev/null || return 0
  local salteadas="" i=0 etapa
  for etapa in "$@"; do
    i=$((i+1)); [ "$i" -lt "$desde" ] || break
    salteadas="$salteadas $etapa"
  done
  [ -n "$(echo "$salteadas" | tr -d ' ')" ] || return 0
  echo "✗ Al empezar en la etapa $desde se saltean tareas que siguen pendientes:$salteadas" >&2
  echo "  Los números de etapa se recalculan en cada corrida: al cerrar una etapa, las" >&2
  echo "  que siguen se corren un lugar. El número que anotaste ya no significa lo mismo." >&2
  echo "  Corré sin argumento —arranca en la primera etapa con trabajo pendiente—:" >&2
  echo "    $relanzar" >&2
  exit 1
}

# Qué veredicto se ESCRIBE en el registro: el del gate primero, siempre.
#
#   veredicto_registrado <rc del gate> <error de la herramienta> <log>
#
# Vive acá, como función, y no inline en el llamador, porque inline sólo se podía verificar
# leyéndolo — y ahí fue donde el arreglo se perdió. `correr-tarea.sh` decidía con
# `[ -n "$error" ] && echo ERROR || veredicto "$log"`, o sea el ruido de la herramienta ANTES
# del código del gate, mientras doce líneas más abajo un comentario declaraba lo contrario
# para el mensaje de consola. Medido: T07, T27 y T06 del 2026-10-04 tienen su commit
# `TNN: gate verde` al segundo exacto de una fila ERROR —y `cerrar_con_gate` commitea sólo
# con rc 0, así que el commit prueba el verde—; `metricas.sh` las informaba como «nunca
# llegaron a verde» Y las descontaba como pérdida de plataforma. Es P2: el juez es un
# comando, y si el comando dio verde, el log no lo desmiente.
veredicto_registrado() {
  local rc="${1:-1}" error="${2:-}" log="${3:-}"
  if [ "$rc" -eq 0 ]; then echo VERDE; return 0; fi
  if [ -n "$error" ]; then echo ERROR; return 0; fi
  # `veredicto` no imprime nada si el log está incompleto (sin la línea `=== fin`), y una
  # columna vacía es una fila que ningún lector puede clasificar. El gate ya dijo que no es
  # verde, así que el respaldo es ROJO: lo único que `veredicto` agrega sobre el rc es
  # distinguir IMPOSIBLE, y para eso necesita el log.
  local v; v="$(veredicto "$log")"
  echo "${v:-ROJO}"
}

# El motivo que declaró el agente, para que el humano lo lea sin abrir el log.
motivo_imposible() {
  # Con el MISMO ancla que el veredicto de arriba (`^ *IMPOSIBLE:`): suelto, casaba una mención
  # en prosa. Medido el 2026-12-21 en T05: el arquitecto explicó «…escribe `IMPOSIBLE:` (AGENTS
  # regla 7) o, peor, …» y escribir-tests.sh cortó la etapa por «declaró la tarea imposible».
  parte_del_agente "$1" | grep -m1 -E '^ *IMPOSIBLE:' | sed 's/^ *//' | cut -c1-120
}

# DEFECTO-DEL-METODO: el canal del agente para decir que lo que lo traba es del MÉTODO (un
# script, una plantilla, una instrucción que contradice lo que el método verifica), no de su
# tarea. AGENTS.md, regla 17. No es IMPOSIBLE —la tarea puede seguir—: es un aviso al que
# mantiene el método, que hasta ahora se perdía en la prosa del log.
#
# Lo tomé de trellis (`system_feedback`, 2026-12-21): cada reporte va a `.metodo/defectos.jsonl`
# con una HUELLA normalizada —minúsculas, lo que va entre backticks pasa a <id>, los números a
# <n>— para que el mismo defecto contado con otro número de línea sea el mismo. Una huella
# anotada en `.metodo/defectos-ack` ya es conocida: se registra igual y no se avisa.
#
#   registrar_defectos <log del agente> <rol> [tarea]
# Imprime un «⊘» por defecto nuevo. Sale 0 siempre: registrar no es juzgar.
registrar_defectos() {
  local log="$1" rol="$2" tarea="${3:-}" dir="${BASE:-.}/.metodo"
  [ -f "$log" ] || return 0
  parte_del_agente "$log" \
    | PYTHONIOENCODING=utf-8 python3 -c '
import hashlib, json, os, re, sys, time
rol, tarea, dir_ = sys.argv[1], sys.argv[2], sys.argv[3]
vistos, nuevos = set(), []
for linea in sys.stdin:
    m = re.match(r"^\s*DEFECTO-DEL-METODO:\s*(.+?)\s*$", linea)
    # La línea de ejemplo de la regla 17, citada tal cual (un `cat AGENTS.md`). Por igualdad y
    # no por «empieza con <»: un reporte real puede empezar con `<archivo:línea>` (G2 de Qwen).
    if not m or m.group(1).strip("` ") == "<qué y dónde, en una línea>":
        continue
    texto = m.group(1)[:300]
    norma = re.sub(r"\s+", " ", re.sub(r"\d+", "<n>", re.sub(r"`[^`]*`", "<id>", texto.lower()))).strip()
    huella = hashlib.sha256(f"v1|{rol}|{norma}".encode()).hexdigest()[:12]
    if huella in vistos:
        continue
    vistos.add(huella)
    nuevos.append((huella, texto))
if not nuevos:
    sys.exit(0)
os.makedirs(dir_, exist_ok=True)
try:
    ack = set(open(os.path.join(dir_, "defectos-ack"), encoding="utf-8").read().split())
except OSError:
    ack = set()
with open(os.path.join(dir_, "defectos.jsonl"), "a", encoding="utf-8") as f:
    for huella, texto in nuevos:
        f.write(json.dumps({"fecha": time.strftime("%Y-%m-%dT%H:%M:%S"), "rol": rol,
                            "tarea": tarea, "huella": huella, "texto": texto},
                           ensure_ascii=False) + "\n")
for huella, texto in nuevos:
    if huella not in ack:
        en = f" ({tarea})" if tarea else ""
        print(f"  ⊘ el {rol} reportó un defecto del método{en}: {texto}  [huella {huella}]")
' "$rol" "$tarea" "$dir" 2>"${TMPDIR:-/tmp}/defectos.$$.err" \
    || { echo "  ⊘ no pude registrar los defectos del método que reportó el $rol${tarea:+ ($tarea)}: $(tail -1 "${TMPDIR:-/tmp}/defectos.$$.err" 2>/dev/null)"; }
  rm -f "${TMPDIR:-/tmp}/defectos.$$.err"
  return 0
}

pedido_con_enunciado() {
  local pedido="$1" enunciado="$2"
  if [ ! -r "$enunciado" ]; then
    echo "✗ no se puede leer el enunciado del worktree: $enunciado" >&2
    return 1
  fi
  printf '%s\n\nEnunciado del worktree:\n\n' "$pedido"
  cat "$enunciado"
}

# Huella de la falla: qué rompió, en forma comparable entre intentos. Sale del primer ✗ del
# gate que corrió el runner, o del error de OpenCode si el agente no llegó a trabajar.
#
# Para qué: dos intentos que fallan por LO MISMO no son lo mismo que dos que fallan por
# cosas distintas. Lo primero es un problema de especificación y reintentar no lo arregla;
# lo segundo puede ser una tarea grande de más. El runner corta en el primer caso, y la
# distinción es la que el humano necesita para decidir (HUMANO.md §4).
huella_de_falla() {
  local log="$1" err
  [ -f "$log" ] || return 0
  err="$(error_del_agente "$log")"
  if [ -n "$err" ]; then echo "agente: $err" | cut -c1-90; return 0; fi
  # El primer rojo CON su detalle. El gate imprime la categoría en la línea del ✗ y el dato
  # —qué archivo, qué test, qué import— en las líneas sangradas que siguen. Quedarse con la
  # primera línea daba motivos como «✗ tocó archivos intocables (tests o el propio gate):»,
  # con los dos puntos y nada detrás: el reintento no sabía QUÉ había tocado y repetía.
  # Pasó con T08 y terminó en punto muerto por eso.
  #
  # Y además la huella sirve para decidir si hay punto muerto: sin el dato, tocar dos
  # archivos distintos daba la misma huella y el método lo leía como la misma falla.
  #
  # `escribir-tests.sh` ya tenía esta lección escrita; este camino no la había aprendido.
  # Sin colores y sin las líneas de herramienta de OpenCode. Un transcript sin
  # `=== gate ===` —el de `escribir-tests.sh`— se recorre entero, y ahí el primer `✗` era
  # casi siempre `✗ Read <ruta> failed`: el agente leyó un archivo que todavía no existía y
  # siguió trabajando. Medido el 2026-12-03 sobre 70 fallos de esa fase: 33 quedaron
  # registrados con ese motivo, que no causó ninguno
  # (`experimentos/reparto-por-causa-2026-12-03.md`).
  sed "s/$(printf '\033')\[[0-9;]*m//g" "$log" \
    | grep -vE '^✗ [A-Z][A-Za-z]* .* failed$' \
    | awk '{ l[NR] = $0; if ($0 == "=== gate ===") g = NR }
       END { for (i = g + 1; i <= NR; i++) print l[i] }' \
    | awk '/✗/ && !vi { vi = 1; print; next }
           vi && /^ +[^ ]/ && !/^ *[✗✓⊘·]/ && n < 3 { print; n++; next }
           vi { exit }' \
    | sed -E 's/^ +//' \
    | sed -E 's/(^|[^A-Za-z0-9])[0-9]{2,}/\1N/g' \
    | tr '\n' ' ' | sed 's/  */ /g; s/ *$//' | cut -c1-220
  # Los números sueltos se normalizan para que dos fallas iguales con contadores distintos
  # den la misma huella; «T06c» NO, porque el 06 va pegado a una letra y mutilarlo deja
  # mensajes como «los tests de TNc siguen fallando».
  #
  # El comentario va ACÁ, después del pipe, y no al final de la línea del `sed`. Estaba
  # pegado con `# …` al final de una línea y seguía en las dos siguientes, así que el
  # `| tr '\n' ' ' | cut -c1-220` del final quedó DENTRO del comentario: nunca corrió. La
  # huella devolvía hasta 4 líneas, `anotar_intento` las metía sin comillas en el CSV, y el
  # registro quedó con filas huérfanas de un solo campo. Un comentario que se come el código
  # no se ve leyendo: se ve corriendo la función y contando las líneas.
}

# Corre un comando con límite de tiempo. macOS no trae `timeout`, y perl sí está siempre.
#
# Existe porque pasó: `opencode run` se quedó 31 minutos con el log en 0 bytes mientras la
# API del modelo respondía en 3 segundos. Sin límite, **un agente colgado detiene la corrida
# para siempre**, y para un método que se vende como autónomo eso es peor que un error: un
# error se reintenta, un cuelgue no se nota.
#
#   con_limite 900 opencode run --agent ejecutor "..."
#
# Sale 142 si cortó por tiempo (SIGALRM), y eso se trata como un intento fallido con motivo
# propio: es reintentable, porque la próxima vez puede andar.
# Mata el GRUPO de procesos, no sólo el líder: `opencode` arranca hijos (node, servidores
# de lenguaje) y una señal al líder los deja huérfanos corriendo. En una sesión larga eso se
# acumula y la máquina se degrada sin que nadie relacione una cosa con la otra.
con_limite() {
  local segundos="$1"; shift
  # En base 10 explícita: «08» o «09» en bash son octales inválidos y la resta del último tramo
  # abortaba al guardián (revisión G2 de Codex). Un límite que no es un número no es un límite.
  case "$segundos" in ''|*[!0-9]*) echo "con_limite: límite inválido «${segundos}»" >&2; return 2 ;; esac
  segundos=$((10#$segundos))
  local pid guardian rc disparo avance="${AVANCE_EN:-}"
  # Es de ESTA llamada: heredada, el `con_limite` de la suite que lance el agente dejaría de
  # tener tope. `unset` y no `local`: en el bash 3.2 de macOS el hijo seguía viendo la de afuera.
  unset AVANCE_EN
  # La marca de que el guardián cortó. Sin ella (revisión G2 de Codex, 2026-12-11): al morir el
  # líder por el TERM, `wait` volvía, se mataba al guardián antes de su KILL y un hijo que
  # ignora TERM quedaba vivo; y un 137/143 propio del agente se leía como corte nuestro.
  disparo="$(mktemp)"; rm -f "$disparo"
  set -m                      # cada hijo arranca en su propio grupo de procesos
  "$@" &
  pid=$!
  set +m
  ( # Dos relojes. El total ($segundos) es la red de seguridad; el de INACTIVIDAD sobre el
    # log es el que detecta, porque un agente que trabaja escribe y uno trabado no.
    #
    # LO QUE COSTÓ UN DÍA ENTERO. Acá decía 45s de silencio, y 20s mientras el log no
    # pasara del encabezado, con el argumento de que «un proceso con menos de 1 KB y veinte
    # segundos sin escribir una letra está colgado, no pensando».
    #
    # Falso, y la medición lo dio vuelta: sin vigilante, lo que pasa de verdad es que la
    # plataforma corta el stream a mitad de la generación y tarda **68,4 segundos** (tres
    # corridas, idéntico) en informarlo con `upstream stream ended without a complete EOS
    # handshake`. Durante todo ese rato el log sigue en 61 bytes —el encabezado—, o sea que
    # las DOS ventanas mataban el proceso antes del diagnóstico: la de arranque por 48
    # segundos, la larga por 23. Ese error no aparece ni una sola vez en ningún log del día.
    #
    # El «cuelgue de arranque» que esas ventanas creían detectar ERA este error, tapado por
    # ellas. Por eso ahora hay una sola ventana y es más larga que el informe de la
    # herramienta: **un vigilante tiene que perder siempre la carrera contra el error que
    # la herramienta vigilada sabe imprimir**. Si corta antes, no observa el sistema: lo
    # fabrica, y deja un cuelgue sin causa que nadie puede diagnosticar.
    #
    # El costo de aflojar es real —cada cuelgue verdadero cuesta 90s en vez de 45— y es
    # barato al lado de un día de diagnóstico contra evidencia que uno mismo borró.
    # El tramo es de 15 s salvo el último, que es lo que falta hasta el límite. Con tramos
    # fijos el corte se redondeaba hacia arriba al múltiplo de 15: `con_limite 20` cortaba a
    # los 30, y `con_limite 1` a los 15 (U04, 2026-12-11).
    #
    # Con `AVANCE_EN=<carpeta>` el primer reloj no es el total: vuelve a cero cada vez que los
    # archivos quedan como no habían estado antes en esta llamada. Ir y volver entre dos
    # versiones no es avanzar, así que un agente que da vueltas se corta igual.
    local t=0 quieto=0 callado=0 tam_anterior=-1 tam conex=0 paso vistas="" huella trabajo="" ahora
    [ -n "$avance" ] && vistas=" ? $(huella_de_avance "$avance") "
    # Adónde va el motivo del corte. Sin vigilante de inactividad el único reloj es el total,
    # y un llamador que vigila sólo el total (el arquitecto, que no escribe hasta pensar)
    # quedaba con «cortado por tiempo» a secas: `escribir-tests.sh` lo contaba como cuelgue,
    # con presupuesto de 12, cuando el agente había trabajado 40 minutos (T04, 2026-12-24).
    local corte="${ARCHIVO_CORTE:-${LOG_VIGILADO:+$LOG_VIGILADO.corte}}"
    while [ "$t" -lt "$segundos" ]; do
      paso=15; [ $((segundos-t)) -lt "$paso" ] && paso=$((segundos-t))
      sleep "$paso"; t=$((t+paso))
      kill -0 "$pid" 2>/dev/null || exit 0
      if [ -n "$avance" ]; then
        huella="$(huella_de_avance "$avance")"
        # Vacía es que no se pudo mirar, y no poder mirar no es avanzar.
        case "$vistas" in *" ${huella:-?} "*) ;; *) vistas="$vistas$huella "; t=0 ;; esac
      fi
      if [ -n "${LOG_VIGILADO:-}" ]; then
        tam="$(wc -c < "$LOG_VIGILADO" 2>/dev/null || echo 0)"
        local limite_quieto="$INACTIVIDAD"
        # La ventana de arranque existe sólo como perilla; por omisión es la misma, porque
        # un log corto no distingue «colgado al arrancar» de «la plataforma todavía no
        # contó que cortó el stream»: medido, en ese caso el log queda en 61 bytes.
        [ "${tam:-0}" -lt "$UMBRAL_ARRANQUE" ] && limite_quieto="$ARRANQUE"
        if [ "$tam" = "$tam_anterior" ]; then
          quieto=$((quieto+paso)); callado=$((callado+paso))
          if [ "$quieto" -ge "$limite_quieto" ]; then
            # Callado no es lo mismo que colgado. Antes de matar, se mira si el grupo
            # todavía tiene una conexión abierta: si la tiene, está esperando al modelo
            # —generar un archivo largo son minutos sin imprimir una letra— y se reinicia
            # el reloj del silencio. El límite total sigue siendo el techo, así que esto
            # no puede esperar para siempre.
            conex="$(conexiones_vivas "$pid")"
            # …pero NO para siempre. Pasado el muro del gateway, una conexión abierta ya no
            # puede significar «está esperando al modelo»: el gateway cortó la respuesta y lo
            # que queda es un socket que nadie va a contestar.
            #
            # Medido el 2026-11-22 replanificando T16: el arquitecto escribió hasta los 956s
            # y después nada. `opencode` siguió con la conexión abierta, así que esta rama
            # reinició el reloj del silencio catorce minutos seguidos, y con LIMITE_AGENTE en
            # 3600 habría esperado cuarenta más. Lo corté a mano, que es justo lo que un
            # vigilante existe para no hacer falta.
            #
            # Esto NO baja `LIMITE_AGENTE`, y el principio que lo prohíbe sigue respetado: el
            # vigilante tiene que perder la carrera contra el error que la herramienta sabe
            # informar, y la ventana donde ese informe es posible termina en el muro del
            # gateway. Después de ahí no hay informe que tapar. Lo único que se saca es el
            # permiso de posponer indefinidamente, no la paciencia.
            #
            # El muro se cuenta desde la última letra, no desde que arrancó el agente: es el
            # tope de UN pedido. Contado desde el arranque, a los 20 minutos de trabajo
            # cualquier pausa de 90 s mataba a un agente que esperaba al modelo (2026-12-31).
            # Y sin conexión tampoco está colgado si su árbol trabaja: una suite larga y muda.
            ahora="$(trabajo_del_arbol "$pid")"
            if [ "$ahora" != "$trabajo" ] && [ "$callado" -lt "${GATEWAY_TOPE_S:-1200}" ]; then
              trabajo="$ahora"; quieto=0
              continue
            fi
            if [ "$conex" != "SIN_LSOF" ] && [ "${conex:-0}" -gt 0 ] \
               && [ "$callado" -lt "${GATEWAY_TOPE_S:-1200}" ]; then
              quieto=0
              continue
            fi
            if [ "$conex" != "SIN_LSOF" ] && [ "${conex:-0}" -gt 0 ]; then
              echo "inactividad ${limite_quieto}s CON conexión abierta, pasado el muro del gateway (${GATEWAY_TOPE_S:-1200}s): a esta altura un socket abierto no es un modelo pensando, es una respuesta que el gateway ya cortó y que nadie va a contestar" > "$corte"
              break
            fi
            # Qué reloj cortó: el mensaje de un corte tiene que decirlo, o se informa "no
            # respondió en 1200s" cuando en realidad se lo cortó a los 90 por silencio, y
            # el próximo que lo lea va a buscar un problema de lentitud que no existe.
            [ -n "${LOG_VIGILADO:-}" ] && echo "inactividad ${limite_quieto}s y $([ "$conex" = "SIN_LSOF" ] && echo 'sin poder mirar si había conexión abierta (⊘)' || echo 'sin ninguna conexión abierta') — lo cortamos nosotros: si la herramienta tenía un error que no llegó a imprimir, no lo vamos a ver$([ "${tam:-0}" -lt "$UMBRAL_ARRANQUE" ] && echo ' · el log no pasó del encabezado')" > "$corte"
            break
          fi
        else
          quieto=0; callado=0; tam_anterior="$tam"; trabajo="$(trabajo_del_arbol "$pid")"
        fi
      fi
    done
    [ -n "$corte" ] && [ ! -f "$corte" ] && echo "límite total ${segundos}s${avance:+ sin avance: ninguna versión nueva de los archivos}" > "$corte"
    : > "$disparo"
    # Los grupos se juntan ANTES del TERM: muerto el agente, sus hijos ya no son descendientes de
    # nadie. OpenCode lanza cada comando de su shell en un grupo propio, así que matar sólo el del
    # agente dejaba huérfano al gate que él había lanzado, mutando el archivo de la tarea mientras
    # el runner la juzgaba: dio rojo un código que nadie escribió (turnos T03, 2026-12-27).
    local grupos g
    grupos="$(grupos_del_arbol "$pid")"
    kill -TERM "$pid" 2>/dev/null
    for g in $grupos; do kill -TERM -"$g" 2>/dev/null; done
    sleep 5
    kill -KILL "$pid" 2>/dev/null
    for g in $grupos; do kill -KILL -"$g" 2>/dev/null; done ) >/dev/null 2>&1 &
  # El guardián NO hereda stdout: si lo hereda, su `sleep` mantiene la tubería abierta y
  # quien capture la salida espera el límite entero aunque el comando ya haya terminado.
  # Medido: tres casos de test tardaban 66s en vez de 3.
  guardian=$!
  wait "$pid"; rc=$?
  # 142 = lo cortamos nosotros, y sólo si el guardián disparó. Entonces se lo espera: su KILL al
  # grupo, cinco segundos después del TERM, es lo que barre a los hijos que ignoran TERM.
  if [ -f "$disparo" ]; then
    wait "$guardian" 2>/dev/null
    rm -f "$disparo"
    return 142
  fi
  kill "$guardian" 2>/dev/null
  wait "$guardian" 2>/dev/null
  # Un 142 que el comando devolvió por su cuenta no es un corte nuestro: se informa como 1 para
  # que quien llama no lo lea como «límite alcanzado» (revisión G2 de Codex).
  [ "$rc" = 142 ] && return 1
  return "$rc"
}

# ¿El grupo de procesos tiene alguna conexión TCP abierta? Es la señal de vida que el
# silencio no da: medido, un `opencode` colgado tiene CERO conexiones y el hilo principal
# parado en `kevent64`, mientras uno que trabaja mantiene dos abiertas de punta a punta
# —muestreado cada 5s durante cuatro minutos, a través de silencios de hasta 40s—.
#
# Imprime el número, o SIN_LSOF si no se pudo mirar. Esa distinción importa: un chequeo
# que no pudo correr no dice «está vivo». Si lo dijera, en una máquina sin `lsof` un
# cuelgue no se cortaría nunca, que es peor que el problema que vino a resolver.
#
# Lo que NO cubre, y conviene saberlo: opencode mantiene la conexión viva entre peticiones,
# así que un cuelgue POSTERIOR a conectarse no baja el contador. Para ésos quedan el
# límite total y `error_del_agente`.
# Los modelos que la corrida va a usar DE VERDAD, uno por línea: «<id> <papel>,<papel>».
#
# TODOS los agentes declarados, no una lista escrita acá a mano. Los scripts piden
# `arquitecto` y `ejecutor`, pero OpenCode usa por su cuenta `title`, `summary` y
# `compaction` para la maquinaria de la sesión: si ésos están caídos, la sesión del agente se
# cae igual y el veredicto va a decir que falló la tarea. Una lista a mano envejece con el
# primer papel nuevo, que es la forma que este repo repite.
modelos_de_la_corrida() {
  local cfg="${CONFIG_OC:-$HOME/.config/opencode/opencode.json}" formato="${1:-id}"
  [ -f "$cfg" ] || return 1
  command -v python3 >/dev/null 2>&1 || return 1
  python3 - "$cfg" "$formato" <<'PYCORR' 2>/dev/null
import json, sys
try:
    cfg = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(1)
por_modelo = {}
orden = []
for nombre, a in sorted((cfg.get("agent") or {}).items()):
    m = (a or {}).get("model") or ""
    if not m:
        continue
    if sys.argv[2] == "completo":
        if "/" not in m:
            m = f"colabhive/{m}"
    else:
        m = m.rsplit("/", 1)[-1]
    if m not in por_modelo:
        por_modelo[m] = []; orden.append(m)
    por_modelo[m].append(nombre)
for m in orden:
    print(m, ",".join(por_modelo[m]))
PYCORR
}

# La sonda del PREFLIGHT: todos los modelos que la corrida va a usar, no uno.
#
# `plataforma_responde` mide `modelo_del_agente ejecutor` y nada más. Una corrida usa varios
# —en la config de hoy, 13 papeles declarados sobre 3 modelos distintos— y las réplicas se
# caen de a una: el 2026-10-24 el monitoreo midió réplicas ancladas con `min=1` que quedaron
# en `actuales=0`, y el 27B estuvo TRES HORAS caído mientras el ejecutor contestaba 200. Con
# esa sonda el preflight daba verde y la corrida moría en la primera replanificación,
# informando que falló la tarea.
#
# Un chequeo que mide un sujeto y autoriza a otro es el defecto central de este método, y
# acá estaba en la puerta: es lo único que separa «no arrancar» de nueve etapas de agentes.
#
# El mensaje nombra los PAPELES y no sólo el id. «1af07b1f-5832 no responde» no le sirve a
# nadie; «el modelo de arquitecto, plan, reviewer, seguridad no responde» se puede actuar.
#
# El que sigue mirando un solo modelo es `escribir-tests.sh`, y está bien: ahí la pregunta es
# otra —«¿la plataforma está viva AHORA, o el cuelgue es de la herramienta?»— y se hace en
# medio de un bucle de reintentos, donde sondear tres modelos cuesta minutos por intento.
plataforma_responde_la_corrida() {
  # NVIDIA tiene su propia sonda, prendida por `metodo` con SONDA_NVIDIA=1. Antes no había
  # ninguna: SONDA_PLATAFORMA=0 (no hay nada que calentar) apagaba también la pregunta «¿responde?»,
  # y un modelo caído aparecía a mitad de la corrida como falla de una tarea (inventario del
  # 2026-12-22). Va primero y aparte para no cambiar qué significa SONDA_PLATAFORMA.
  if [ "${SONDA_NVIDIA:-0}" = 1 ]; then
    modelos_nvidia_responden || return 1
  fi
  # Con agentes que no son de la plataforma —el ensayo, con su agente falso— sondearla no mide
  # nada y la hace decidir la corrida: el 2026-12-11 el ensayo «cumple» dio rojo y «miente» dio
  # verde, los dos porque ColabHive respondía mal, sin que se lanzara una sola tarea.
  [ "${SONDA_PLATAFORMA:-1}" = 0 ] && { echo "  ⊘ sonda de plataforma apagada (SONDA_PLATAFORMA=0)" >&2; return 0; }
  [ -n "${COLABHIVE_BASE_URL:-}" ] || return 0      # sin configurar, no opinamos
  local lista m papeles caidos=0 probados=0
  lista="$(modelos_de_la_corrida completo)"
  if [ -z "$lista" ]; then
    echo "  ⊘ no pude leer qué modelos usa la corrida: sondeo sólo el del ejecutor" >&2
    plataforma_responde
    return $?
  fi
  # Here-string y no tubería: el `while` de un pipe corre en un subshell y los contadores no
  # sobreviven. Es el defecto que este repo ya tuvo tres veces, con guardas detrás de una
  # tubería que no podían disparar.
  while read -r m papeles; do
    [ -n "$m" ] || continue
    papeles="${papeles//,/ }"
    case "$m" in
      colabhive/*) ;;
      nvidia/*) [ "${SONDA_NVIDIA:-0}" = 1 ] && continue
        echo "  ⊘ la sonda de ColabHive no mide $m ($papeles). OpenCode usará su proveedor." >&2
        continue ;;
      *)
        echo "  ⊘ la sonda de ColabHive no mide $m ($papeles). OpenCode usará su proveedor." >&2
        continue ;;
    esac
    probados=$((probados+1))
    if MODELO_SONDA="$m" plataforma_responde; then
      echo "  ✓ responde el modelo de $papeles"
    else
      echo "✗ NO responde el modelo de $papeles (${m#colabhive/})" >&2
      caidos=$((caidos+1))
    fi
  done <<<"$lista"
  if [ "$caidos" -gt 0 ]; then
    echo "✗ $caidos de $probados modelos de esta corrida no responden." >&2
    echo "  Arrancar así gasta el presupuesto de cada tarea que toque ese papel, y el rojo" >&2
    echo "  que salga va a nombrar la tarea en vez del modelo caído." >&2
    return 1
  fi
  return 0
}

# ¿Responden los modelos de NVIDIA que la corrida va a usar? Los de la config (por agente) y los
# que la corrida pasa por entorno —MODELO, MODELO_ARQ, MODELO_ARQ_VUELTA—, que son los del
# arquitecto y el planificador y NO figuran en la config: el 2026-12-22 el arquitecto era Qwen
# por METODO_MODELO_GRANDE y la config sólo nombraba Lightning y Super VL.
#
# Un pedido mínimo (max_tokens=1) a la API de cada uno. 200 responde; 429 también —está vivo y
# limitado, y frenar por eso sería peor que el límite—; cualquier otro código o ninguno es ✗.
# La clave va en un archivo de cabecera con permisos 600, nunca en la línea de comandos.
modelos_nvidia_responden() {
  local clave="${NVIDIA_CLAVE:-$HOME/.config/nvidia/api_key}" base="${NVIDIA_BASE_URL:-https://integrate.api.nvidia.com/v1}"
  local lista m papeles caidos=0 probados=0 codigo t res i=0 pids="" f
  # Sin el valor en el mensaje: si alguien puso la clave misma en NVIDIA_CLAVE (en vez de la
  # ruta), imprimirla la mandaría al log (G2 de Qwen, 2026-12-22).
  if [ ! -r "$clave" ]; then
    echo "  ⊘ no encuentro el archivo de la clave de NVIDIA (NVIDIA_CLAVE o ~/.config/nvidia/api_key): no sondeo sus modelos" >&2; return 0
  fi
  lista="$( { modelos_de_la_corrida completo
              [ -n "${MODELO:-}" ] && echo "$MODELO planificador"
              [ -n "${MODELO_ARQ:-}" ] && echo "$MODELO_ARQ arquitecto"
              [ -n "${MODELO_ARQ_VUELTA:-}" ] && echo "$MODELO_ARQ_VUELTA arquitecto-de-vuelta"; } | awk '$1 ~ /^nvidia\// { if (!($1 in p)) o[++n] = $1; p[$1] = p[$1] (p[$1] ? "," : "") $2 }
                             END { for (i = 1; i <= n; i++) print o[i], p[o[i]] }')"
  if [ -z "$lista" ]; then
    echo "  ⊘ la corrida no usa modelos de NVIDIA: no hay nada que sondear" >&2; return 0
  fi
  # En PARALELO y con tope largo. Medido el 2026-12-22: Qwen contestó 200 a un pedido de un
  # token en 92 y 119 s —la cola de NVIDIA, no una caída—, y un tope de 60 s lo daba por caído.
  # Lento no es caído: un 200 que tarda se informa con su tiempo y no frena.
  res="$(mktemp -d "${TMPDIR:-/tmp}/sonda-nvidia.XXXXXX")" || return 0
  while read -r m papeles; do
    [ -n "$m" ] || continue
    i=$((i+1))
    printf '%s %s\n' "$m" "$papeles" > "$res/$i.modelo"
    ( _pedido_nvidia "$m" "$clave" "$base" > "$res/$i.res" ) &
    pids="$pids $!"
  done <<<"$lista"
  # Sólo los PIDs propios: un `wait` pelado espera también los procesos de fondo de quien llama.
  # shellcheck disable=SC2086
  [ -n "$pids" ] && wait $pids
  for f in "$res"/*.modelo; do
    [ -f "$f" ] || continue
    read -r m papeles < "$f"
    # Sin salto de línea al final (es el -w de curl): `read` carga los valores y devuelve 1.
    codigo=""; t=""; read -r codigo t < "${f%.modelo}.res" 2>/dev/null || :
    [ "$codigo" = 000 ] && codigo=""
    probados=$((probados+1))
    case "$codigo" in
      200|429)
        if [ "$codigo" = 429 ]; then
          echo "  ✓ responde el modelo de ${papeles//,/, } (${m#nvidia/}), limitado ahora mismo (HTTP 429)"
        elif [ "${t%%.*}" -gt "${LENTO_SONDA_NVIDIA:-60}" ] 2>/dev/null; then
          echo "  ✓ responde el modelo de ${papeles//,/, } (${m#nvidia/}), pero tarda ${t%%.*} s en un pedido mínimo: la cola de NVIDIA está cargada y los agentes pueden cortarse por tiempo"
        else
          echo "  ✓ responde el modelo de ${papeles//,/, } (${m#nvidia/})"
        fi ;;
      401|403)
        echo "✗ NVIDIA rechaza la clave para ${m#nvidia/} (HTTP $codigo): no es el modelo, es la clave (~/.config/nvidia/api_key)" >&2
        caidos=$((caidos+1)) ;;
      *) echo "✗ NO responde el modelo de ${papeles//,/, } (${m#nvidia/}): HTTP ${codigo:-sin respuesta}${t:+ en ${t%%.*} s}" >&2
         caidos=$((caidos+1)) ;;
    esac
  done
  rm -rf -- "$res"
  if [ "$caidos" -gt 0 ]; then
    echo "✗ $caidos de $probados modelos de NVIDIA de esta corrida no responden: no se lanza." >&2
    return 1
  fi
  return 0
}

# Un pedido de un token a un modelo de NVIDIA → «<código> <segundos>». La clave va a curl por un
# pipe (`<(…)`), nunca a un archivo: un archivo con la clave sobrevivía a un Ctrl-C durante la
# espera (G2 de Qwen, 2026-12-22), y en la línea de comandos se vería en `ps`. Un 5xx se
# reintenta UNA vez: un tropiezo de la API no es un modelo caído y frenaría la corrida entera.
_pedido_nvidia() {
  local m="$1" clave="$2" base="$3" r n=1
  while :; do
    r="$(curl -s -m "${TOPE_SONDA_NVIDIA:-300}" -o /dev/null -w '%{http_code} %{time_total}' \
           -H @<(printf 'Authorization: Bearer %s\nContent-Type: application/json\n' "$(tr -d ' \n\r' < "$clave")") \
           -d "{\"model\":\"${m#nvidia/}\",\"messages\":[{\"role\":\"user\",\"content\":\"ok\"}],\"max_tokens\":1}" \
           "$base/chat/completions" 2>/dev/null)"
    case "${r%% *}" in 5??) [ "$n" -lt 2 ] && { n=$((n+1)); sleep "${PAUSA_SONDA_NVIDIA:-5}"; continue; } ;; esac
    printf '%s' "$r"; return 0
  done
}

# Los PIDs del ÁRBOL: el proceso y todos sus descendientes.
#
# Hace falta porque `lsof -g` mira el GRUPO de procesos, y el grupo no es el árbol: basta un
# envoltorio entre `con_limite` y el agente para que la conexión al modelo quede afuera del
# grupo que se consulta. Medido el 2026-10-24 con el arnés real:
#
#   agente como hijo DIRECTO de con_limite  →  150s callado, NO se cortó por silencio
#   el mismo agente dentro de `bash -c`     →  cortado a los 15s, «sin ninguna conexión»
#
# O sea que la protección dependía de un detalle estructural invisible en el call site. Hoy
# ninguno envuelve al agente, así que esto no era un defecto activo: era una trampa puesta
# para el próximo que agregue uno, y nada lo habría avisado —el síntoma es «el agente se
# colgó», con el sujeto equivocado—.
descendientes() {
  local raiz="$1" h
  echo "$raiz"
  for h in $(pgrep -P "$raiz" 2>/dev/null); do
    descendientes "$h"
  done
}

# Los GRUPOS de procesos del árbol, uno por línea, sin el de quien pregunta: un comando que
# comparte grupo con el runner no puede llevarse puesto al runner.
grupos_del_arbol() {
  local p propio
  propio="$(ps -o pgid= -p $$ 2>/dev/null | tr -d ' ')"
  for p in $(descendientes "$1"); do
    ps -o pgid= -p "$p" 2>/dev/null | tr -d ' '
  done | grep -E '^[0-9]+$' | sort -u | grep -vxE "${propio:-0}|0|1"
}

# Qué procesos tiene el árbol y cuánta CPU llevan. Si cambia entre dos miradas, algo corre.
trabajo_del_arbol() {
  ps -o pid=,time= -p "$(descendientes "$1" | tr '\n' ',' | sed 's/,$//')" 2>/dev/null \
    | awk '{ n = split($2, a, /[-:]/); s = 0; for (i = 1; i <= n; i++) s = s * 60 + a[i]
             c += s; print $1 } END { print "cpu", int(c) }'
}

# La huella de los archivos de una carpeta: qué versión del trabajo hay. Sin los registros ni lo
# generado, que cambian solos, y sin binarios (una base de datos de prueba no es avance).
# Vacía si no es un repo: ahí no se puede ver el avance y el límite queda como tope total.
huella_de_avance() {
  local nuevos=--others cambios=""
  git -C "$1" rev-parse --git-dir >/dev/null 2>&1 || return 0
  if git -C "$1" rev-parse --verify -q HEAD >/dev/null; then
    cambios="$(set -o pipefail; git -C "$1" diff HEAD 2>/dev/null | cksum)" || return 0
  else
    nuevos="--cached --others"      # todavía sin commits: todo es nuevo
  fi
  # Con -z: sin él, git escribe `café.txt` entre comillas y con escapes, y no se lo encuentra.
  ( cd "$1" || exit 0
    { echo "$cambios"; git rev-parse --verify -q HEAD
      git ls-files -z $nuevos --exclude-standard -x '*.log' -x '*.corte' -x '*.pyc' \
          -x __pycache__ -x node_modules -x .venv 2>/dev/null \
        | xargs -0 grep -Il '' /dev/null 2>/dev/null | tr '\n' '\0' | xargs -0 cksum /dev/null 2>/dev/null
    } | cksum | tr ' ' '-' )
}

# ¿Tiene el agente alguna conexión abierta? Callado no es lo mismo que colgado: generar un
# archivo largo son minutos sin imprimir una letra, y mientras eso pasa el socket al modelo
# sigue ESTABLISHED.
#
# Devuelve un número (0 = ninguna) o `SIN_LSOF` si el chequeo no se puede hacer. Es una
# pregunta de PRESENCIA, no un conteo: la unión de grupo y árbol puede contar dos veces la
# misma conexión, y al único lector le importa si es mayor que cero.
#
# Se conserva el chequeo del grupo ADEMÁS del árbol porque son dos formas de perder al
# proceso: un hijo que se cambia de grupo sale del primero, y un proceso que se desprende del
# padre sale del segundo. Union, no reemplazo.
conexiones_vivas() {
  local lsof_bin="${LSOF:-lsof}" pids
  command -v "$lsof_bin" >/dev/null 2>&1 || { echo "SIN_LSOF"; return; }
  pids="$(descendientes "$1" | sort -u | tr '\n' ',' | sed 's/,$//')"
  { "$lsof_bin" -nP -g "$1" 2>/dev/null
    [ -n "$pids" ] && "$lsof_bin" -nP -p "$pids" 2>/dev/null
  } | grep -c ESTABLISHED
}

# Por qué se cortó el último `con_limite`: "inactividad 90s" o "límite total 1200s".
# Lo escribe el guardián y se consume una sola vez.
motivo_del_corte() {
  local f="${1:-${LOG_VIGILADO:-}}.corte"
  [ -f "$f" ] || { echo "cortado por tiempo"; return; }
  cat "$f"; rm -f "$f"
}

# ── MEMORIA DEL MÉTODO ───────────────────────────────────────────────────────────────
# Medido sobre nuestras propias fallas, cuatro modelos, diseño A/B/C:
#     A sin memoria        6/24  (25%)
#     B memoria correcta  18/24  (75%)
#     C memoria de OTRA    6/24  (25%)   ← mismo largo de prompt, compra CERO
# C ≡ A dice que lo que sube es el CONTENIDO, no el texto. Y el dato que cambia la economía
# del método: CodeScout-1.7B pasa de 1/6 a 5/6 con memoria correcta y supera al 30B sin
# memoria. Veníamos eligiendo entre modelos que se mueven de 2 a 3 sobre 6.
#
# La memoria que funciona es la VERIFICADA: la que lleva el veredicto de un comando que
# puede reprobar. El método la produce en cada corrida y la tiraba al log.

# Anota una falla con su arreglo, cuando la tarea pasa a verde después de haber fallado.
# El registro es el trío que el método ya tiene: qué se pidió, qué falló, qué lo arregló.
recordar_falla() {
  local id="$1" motivo="$2" arreglo="$3"
  [ -n "$motivo" ] || return 0
  local dir="$BASE/memoria"; mkdir -p "$dir"
  local f="$dir/${id}.md"
  # Una tarea puede fallar varias veces; cada registro es una entrada, no un reemplazo.
  {
    echo "## $(date -u '+%Y-%m-%d %H:%M UTC') · $id"
    echo
    echo "**Falló así:** $motivo"
    echo
    echo "**Quedó en verde al:** $arreglo"
    echo
  } >> "$f"
  echo "  · registrado en memoria/${id}.md"
  # Y se commitea EN EL ACTO. Lo escribía y lo dejaba sin trackear, así que `integrar.sh`
  # —que se niega a mergear con el tronco sucio, y tiene razón— frenó la etapa 1 de
  # clasificados con T04b y T26 las DOS en verde. El método bloqueándose con su propia
  # salida: la memoria verificada es la primera cosa que el runner escribe en el tronco y
  # nadie la había puesto en un commit. Y el mensaje que salía —«el tronco tiene cambios sin
  # commitear»— hacía pensar en un descuido del humano.
  #
  # El pathspec al final es a propósito: commitea ESTE archivo y no barre lo que haya sucio.
  # Y reintenta, porque las tareas de una etapa corren en paralelo y pueden pelearse el
  # `index.lock`.
  local i=0
  while [ "$i" -lt 3 ]; do
    git -C "$RAIZ" add "$f" >/dev/null 2>&1 \
      && git -C "$RAIZ" commit -q -m "$id: memoria verificada" -- "$f" >/dev/null 2>&1 \
      && break
    i=$((i+1)); sleep 1
  done
  # Si no se pudo, decirlo acá: el síntoma aparece después, en integrar.sh, y allá no se
  # puede saber de dónde vino.
  [ "$i" -ge 3 ] && echo "  ⚠ no pude commitear memoria/${id}.md — integrar.sh va a frenar por tronco sucio" >&2
  return 0
}

# El registro de enlaces de cobertura (`.cobertura.json`), commiteado EN EL ACTO y por el
# mismo motivo que la memoria de arriba: lo escribe `cobertura.py` cuando `correr-todo.sh`
# verifica la firma de G0 —o sea ANTES de la primera tarea— y si queda sin trackear,
# `integrar.sh` frena la etapa 1 con las tareas en verde, con un mensaje («el tronco tiene
# cambios sin commitear») que hace pensar en un descuido del humano. Ya pasó con `memoria/`.
#
# Y commitearlo no es sólo para desatascar: el valor entero del registro es que una
# re-bendición de un enlace quede en el diff, y un archivo sin trackear no tiene diff.
#
# Pathspec al final, como arriba: commitea ESTE archivo y no barre lo que haya sucio al lado.
# Las preguntas del gate humano G3, leídas del plan e IMPRESAS. No «están en PLAN.md».
#
# Las dos puertas que cierran una corrida —`correr-plan.sh` y `correr-todo.sh`— mandaban a una
# persona a buscarlas a un archivo, y el archivo podía no tenerlas: medido el 2026-10-27, el
# plan de `ejemplo-pacman` no tiene la sección G3, y es justamente el proyecto donde el hueco
# se midió (54 tests verdes, cinco problemas en el primer minuto de juego). Un puntero a algo
# que puede no existir es la misma falla que un extractor que busca una forma que el productor
# no emite, con una persona en el lugar del extractor.
#
# Acá, y no copiado en las dos puertas: es un juicio —qué cuenta como pregunta de G3— y el
# método ya tiene medido lo que cuesta copiar un juicio.
preguntas_de_g3() {
  local plan="${1:-$PLAN}" seccion
  [ -f "$plan" ] || { echo "  ⊘ no encuentro $plan: no puedo mostrarte las preguntas de G3"; return 0; }
  seccion="$(awk '/^#+ *G3[^|]*prueba de uso/{d=1;next} d && /^#+ /{exit} d' "$plan"              | grep -E '^[[:space:]]*[-*] \[[ xX]\]' || true)"
  if [ -z "$seccion" ]; then
    echo "  ✗ $plan NO tiene preguntas de G3, y G3 es el único gate que mide lo que ningún"
    echo "    comando mide. Sin él, esto termina verde y malo. La plantilla las trae:"
    echo "    plantillas/PLAN.md — y el validador del plan ahora lo exige."
    return 1
  fi
  printf '%s\n' "$seccion" | sed 's/^[[:space:]]*/    /'
  return 0
}

commitear_cobertura() {
  local reg="${1:-$BASE/.cobertura.json}"
  # Sólo si está SIN TRACKEAR: si ya está en git, un cambio suyo es una re-bendición y ésa
  # la commitea quien la decidió, no el runner por atrás.
  [ -n "$(git -C "$RAIZ" ls-files --others --exclude-standard -- "$reg" 2>/dev/null)" ] || return 0
  local i=0
  while [ "$i" -lt 3 ]; do
    git -C "$RAIZ" add "$reg" >/dev/null 2>&1 \
      && git -C "$RAIZ" commit -q -m "G0: enlaces de cobertura aprobados" -- "$reg" >/dev/null 2>&1 \
      && break
    i=$((i+1)); sleep 1
  done
  [ "$i" -ge 3 ] && echo "  ⚠ no pude commitear .cobertura.json — integrar.sh va a frenar por tronco sucio" >&2
  return 0
}

# Los registros que le sirven a una tarea: los de las tareas que tocaron ALGUNO de sus
# archivos. No todos —un prompt lleno de memoria ajena es el caso C, que compra cero— ni
# sólo los propios, porque la falla suele estar en el archivo compartido.
memoria_para() {
  local id="$1" archivo dir="$BASE/memoria"
  [ -d "$dir" ] || return 0
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  [ -n "$archivo" ] || return 0
  local mios otros_id otros_arch
  mios="$(sed -n 's/^\*\*Archivos que podés tocar:\*\* *//p' "$archivo" | tr ',' '\n' | sed 's/^ *//; s/ *$//' | grep . || true)"
  [ -n "$mios" ] || return 0
  for f in "$dir"/*.md; do
    [ -f "$f" ] || continue
    otros_id="$(basename "$f" .md)"
    [ "$otros_id" = "$id" ] && { cat "$f"; continue; }
    otros_arch="$(ls "$BASE/tareas/${otros_id}"-*.md 2>/dev/null | head -1)"
    # Un registro cuya tarea ya no existe NO se puede emparejar por archivos, y antes se
    # descartaba callado. Pasa de verdad: T06 se partió en T06a/T06b/T06c y su archivo se
    # borró, así que un `memoria/T06.md` quedaría inalcanzable para siempre sin que nadie se
    # entere. Es la clase de falla de PRUEBAS.md —dejar de mirar en vez de fallar— y acá la
    # consecuencia es una memoria que existe y no llega. Se salta igual (entregar memoria
    # ajena compra cero y gasta contexto: C ≡ A), pero lo dice.
    if [ -z "$otros_arch" ]; then
      # El prefijo `_` es la convención para un registro que NO es de una tarea: lo lee el
      # replanificador (MEM_PLAN en replanificar.sh), no el ejecutor. Ése se salta callado.
      case "$otros_id" in _*) continue ;; esac
      echo "  ⊘ memoria/$otros_id.md: no hay tareas/${otros_id}-*.md, no puedo saber si aplica" >&2
      continue
    fi
    # ¿Comparten algún archivo? Entonces su falla puede repetirse acá.
    if sed -n 's/^\*\*Archivos que podés tocar:\*\* *//p' "$otros_arch" 2>/dev/null \
       | tr ',' '\n' | sed 's/^ *//; s/ *$//' | grep -qxF -f <(printf '%s\n' "$mios") 2>/dev/null; then
      cat "$f"
    fi
  done
}

# El segmento que declara la tarea (FORMA.md, regla 16), o vacío. Va al CUERPO de los commits
# de integración y de cierre como `Segmento: S-…`, nunca al asunto: «TNN: hecha» e «Integrar
# TNN» se comparan al pie de la letra en varios sitios. Con eso, `git log --grep "Segmento:
# S-X"` trae todo lo de un área, que es para lo que existe el código.
segmento_de() {
  sed -n 's/^\*\*Segmento:\*\* *`\{0,1\}\(S-[A-Z0-9][A-Z0-9-]*\).*/\1/p' \
    "$BASE/tareas/$1"-*.md 2>/dev/null | head -1
}

# Cierra una tarea integrada: la marca hecha en su archivo (es lo que lee estado.sh),
# saca el worktree y borra la rama. Sin esto la tarea figura "verde" para siempre y nadie
# se entera de que está mergeada — o peor, de que no lo está.
# NO llama a conservar_intento, y es correcto: esto corre cuando la tarea YA cerró verde y
# está integrada, así que su código vive en un commit. Lo que hay que conservar es el intento
# que el gate RECHAZÓ, y de eso se ocupan los otros cuatro sitios.
# La ficha de cierre de una tarea integrada: por qué se hizo, qué se hizo, a qué afecta, la
# salida REAL de la verificación y cómo revertirla. La pidió la bitácora de Adolfo (21/12) y se
# había perdido: el merge dejaba sólo «Integrar T04», y para saber qué tocó o cómo deshacerlo
# había que reconstruirlo con git. Va a `.metodo/fichas/<id>.md`, que no se versiona: la arma
# el método, y lo generado no se commitea.
#
#   escribir_ficha <id> <commit del merge> <log de la tarea> <testigo del tronco>
escribir_ficha() {
  local id="$1" sha="$2" log="$3" testigo="${4:-}" archivo dir f tmp completo v padres
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  dir="$BASE/.metodo/fichas"
  mkdir -p "$dir" 2>/dev/null || { echo "  ⊘ no pude crear $dir: la tarea $id queda sin ficha de cierre"; return 0; }
  f="$dir/$id.md"
  completo="$(git -C "$RAIZ" rev-parse --verify -q "$sha^{commit}" 2>/dev/null)" \
    || { echo "  ⊘ «${sha}» no es un commit: la tarea $id queda sin ficha de cierre"; return 0; }
  # Un merge se revierte con -m 1 y sus cambios son los de su segundo padre; un commit suelto
  # (un fast-forward, aunque integrar.sh usa --no-ff) se revierte sin -m y es él mismo.
  padres="$(git -C "$RAIZ" rev-list --parents -n 1 "$completo" | wc -w | tr -d ' ')"
  tmp="$(mktemp "$dir/.$id.XXXXXX")" || return 0
  {
    printf '# Ficha de cierre — %s\n\n' "$( [ -n "$archivo" ] && head -1 "$archivo" | sed 's/^# *//' || echo "$id")"
    printf 'Integrada el %s en el commit `%s`.\n\n' "$(date '+%Y-%m-%d %H:%M')" "${completo:0:12}"
    printf '## Por qué\n\n'
    if [ -z "$archivo" ]; then
      echo "⊘ no encontré tareas/${id}-*.md."
    elif grep -q '^## Objetivo' "$archivo"; then
      awk '/^## Objetivo/ { e = 1; next } e && /^## / { exit } e' "$archivo" | sed '/./,$!d' | head -20
    else
      echo "⊘ la tarea no tiene sección «## Objetivo»."
    fi
    printf '\n## Qué se hizo\n\n'
    if [ "$padres" -ge 3 ]; then git -C "$RAIZ" log --format='- %s' "$completo^1..$completo^2"
    else git -C "$RAIZ" log -1 --format='- %s' "$completo"; fi
    printf '\n## Afecta a\n\n'
    git -C "$RAIZ" diff --name-status "$completo^1" "$completo" 2>/dev/null | sed 's/^/- /'
    printf '\n## Verificación (salida real)\n\n'
    v="$(veredicto "$log" 2>/dev/null)"
    printf 'Gate de la tarea: %s.\n\n````\n' "${v:-⊘ sin veredicto (no encontré el cierre del gate en el log)}"
    if [ -f "$log" ]; then parte_del_gate "$log" | sed "s/$(printf '\033')\[[0-9;]*m//g" | tail -25
    else echo "⊘ no encontré el log de la tarea ($log)"; fi
    printf '````\n\nTronco después del merge: %s\n' "${testigo:-⊘ sin dato}"
    if [ "$padres" -ge 3 ]; then printf '\n## Cómo revertir\n\n```\ngit revert -m 1 %s\n```\n' "$completo"
    else printf '\n## Cómo revertir\n\n```\ngit revert %s\n```\n' "$completo"; fi
  } > "$tmp" 2>/dev/null && mv -f "$tmp" "$f" \
    || { rm -f "$tmp"; echo "  ⊘ no pude escribir $f: la tarea $id queda sin ficha de cierre"; return 0; }
  echo "  · ficha de cierre: ${f#"$BASE"/}"
}

marcar_hecha_y_limpiar() {
  local id="$1" rama="$2" archivo
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  if [ -n "$archivo" ]; then
    if grep -q '^\*\*Estado:\*\*' "$archivo"; then
      sed -i '' 's/^\*\*Estado:\*\*.*/**Estado:** ✅ hecha/' "$archivo" 2>/dev/null \
        || sed -i 's/^\*\*Estado:\*\*.*/**Estado:** ✅ hecha/' "$archivo"
    else
      # estado.sh lee esta línea; si falta, la tarea figura pendiente para siempre.
      sed -i '' '2i\
\
**Estado:** ✅ hecha
' "$archivo" 2>/dev/null || true
    fi
    git -C "$RAIZ" add "$archivo" >/dev/null 2>&1
  fi
  # Y la columna Estado de la tabla del plan, que es la que lee el deductor de etapas.
  # Marcar sólo el archivo dejaba la tarea "pendiente" para el deductor: T01 de
  # clasificados se integró, quedó verde en el tronco, y la etapa 1 la volvía a lanzar.
  # Dos declaraciones de lo mismo que leen dos lectores distintos; otra vez.
  if [ -f "$BASE/PLAN.md" ] && grep -qE "^\| *$id *\|" "$BASE/PLAN.md"; then
    "${PY_METODO:-python3}" - "$BASE/PLAN.md" "$id" <<'PYFIN'
import re, sys
plan, tid = sys.argv[1], sys.argv[2]
with open(plan) as fh:
    texto = fh.read()
# Sólo la fila de la tabla de tareas (5 columnas), y sólo su última celda.
def marcar(m):
    celdas = m.group(0).rstrip("\n").strip("|").split("|")
    if len(celdas) < 5 or "✅" in celdas[-1]:
        return m.group(0)
    celdas[-1] = " ✅ hecha "
    return "|" + "|".join(celdas) + "|\n"
nuevo = re.sub(rf"^\| *{re.escape(tid)} *\|.*\|\s*$\n?", marcar, texto, count=1, flags=re.M)
if nuevo != texto:
    with open(plan, "w") as fh:
        fh.write(nuevo)
PYFIN
    git -C "$RAIZ" add "$BASE/PLAN.md" >/dev/null 2>&1
  fi
  local seg; seg="$(segmento_de "$id")"
  git -C "$RAIZ" commit -q -m "$id: hecha" ${seg:+-m "Segmento: $seg"} >/dev/null 2>&1 || true
  # conservar_intento: no-aplica — la tarea cerró verde y su código ya está commiteado.
  # La base se va con el worktree, también por el camino del VERDE. Este sitio es el quinto
  # que destruye un worktree y era el único que no tiraba su base: una tarea que cierra bien y
  # se integra dejaba su base viva en el servidor. Medido el 2026-10-25 después de integrar
  # T15: su worktree ya no estaba y `clasificados_trabajo_T15` seguía ahí.
  #
  # El test de los cinco sitios declara este como «no-aplica» para `conservar_intento`, y es
  # correcto —no hay intento que conservar cuando la tarea cerró verde y su código vive en un
  # commit—. Pero la base no es el intento: eso sí aplica, y la excepción de un chequeo se
  # leyó como excepción del otro.
  tirar_base_del_worktree "$RAIZ/../trabajo-$id"
  git -C "$RAIZ" worktree remove --force "$RAIZ/../trabajo-$id" 2>/dev/null
  git -C "$RAIZ" branch -D "$rama" >/dev/null 2>&1
}

# Las rutas que declara un campo «Archivos que podés tocar» (el texto después de los dos
# puntos, por stdin), una por línea. Es el MISMO programa que `archivos_de_la_tarea` de
# `plantillas/gate.sh`: el gate juzga al ejecutor y `escribir-tests.sh` al arquitecto con la
# misma lista, y la conducta de los dos la cruza pruebas/test_rutas_sin_extension.py. Acepta
# archivos sin extensión (`.gitignore`, `Makefile`): el patrón anterior los perdía.
# Límite: la lista se separa con comas. «Makefile y Dockerfile» da sólo `Makefile`, porque
# un archivo sin extensión se reconoce por ser la primera palabra de su elemento.
# Las rutas (una por línea, por stdin) que el .gitignore del directorio actual esconde: git no
# las commitearía. Un archivo ignorado no sale en el diff —el alcance no lo ve— y sigue en el
# disco, así que los tests lo importan igual. Medido el 2026-12-22 en clasificados-v2 (T01): el
# arquitecto agregó `datos/` para la carpeta de datos y escondió `src/datos/avisos.py`; el
# validador tomó el `.gitignore` como toda la implementación, lo revirtió, y acusó al test de
# «pasar con el código de antes». Un directorio declarado cuenta si lo nuevo que cae adentro
# queda ignorado (un __pycache__ adentro no lo esconde). Sale «<ruta> (lo esconde <archivo>:<línea>:<patrón>)». Es la misma regla que el
# paso 2 de plantillas/gate.sh, que no carga este archivo.
entregables_escondidos() {
  local r linea sonda
  while IFS= read -r r; do
    [ -n "$r" ] || continue
    # Un directorio con archivos seguidos no figura como ignorado aunque todo lo NUEVO que caiga
    # adentro sí lo esté: se pregunta por un archivo nuevo de prueba en él.
    sonda="$r"; case "$r" in */) sonda="${r}sonda_del_metodo" ;; esac
    linea="$(git check-ignore -v -- "$sonda" 2>/dev/null)" || continue
    printf '%s (lo esconde %s)\n' "$r" "${linea%%$'\t'*}"
  done
}

rutas_de_la_lista() {
  awk 'NR == 1' | tr ',' '\n' | tr -d '`"*[]' \
    | awk '{ for (i = 1; i <= NF; i++) { t = $i; sub(/^[^A-Za-z0-9_.\/-]+/, "", t); sub(/[^A-Za-z0-9_.\/-]+$/, "", t); sub(/[.;:]+$/, "", t)
               if (t !~ /^[A-Za-z0-9_.\/-]+$/) continue
               if (t ~ /\// || t ~ /[A-Za-z0-9_-]\.[A-Za-z0-9]+$/ || t ~ /^\.[A-Za-z0-9_]/ \
                   || (i == 1 && t ~ /^[A-Za-z0-9_]/)) print t } }' | sort -u
}
