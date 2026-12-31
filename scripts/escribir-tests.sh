#!/usr/bin/env bash
# Escribe los tests de una tarea, y los valida mecánicamente antes de aceptarlos.
#
#   bash $AGENTES/scripts/escribir-tests.sh T03
#   bash $AGENTES/scripts/escribir-tests.sh T03 T04 T05
#
# Por qué existe: escribir los tests era lo último del método que seguía siendo trabajo
# manual, y con un plan de 28 tareas eso son 28 archivos a mano. Es también lo que el
# método declara no delegable, porque lo medimos: en 15 tareas el agente nunca falló
# implementando algo especificado y falló CUATRO VECES escribiendo tests que probaran algo
# —asserts como `assertTrue(len(x) > 0)` que pasan igual con el código viejo—.
#
# **La salida no es delegarlo igual: es delegarlo detrás de un gate que ataque esa falla.**
# El agente escribe el test Y una implementación de referencia que después se tira, y los
# tests se aceptan sólo si pasan estas cuatro:
#
#   1. El test FALLA contra el código actual. Si pasa, no prueba nada.
#   2. Con la implementación de referencia, PASA. Si no, el test está mal escrito —y es la
#      regla que nos costó dos corridas de A/B aprender a mano.
#   3. Los mutantes de la referencia MUEREN (scripts/mutar.py). Si sobreviven, el test
#      cubre la línea y no verifica su comportamiento: es el test vacuo, medido.
#   4. El archivo y la clase son exactamente los que declara el plan.
#
# La referencia se descarta siempre: al tronco sólo llega el archivo de test. El worktree
# es desechable, así que el tronco nunca ve la implementación de referencia.
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"

# La cuota agotada del proveedor corta la tarea sin gastar reintentos: reintentar no la renueva.
# La bandera se lee y se APAGA: prendida, la tarea siguiente heredaba «cuota agotada» por un 500
# cualquiera (revisión G2 de Qwen). Función aparte para que la rama del corte de plataforma siga
# leyéndose de un vistazo.
por_cuota() {
  CUOTA_AGOTADA=0
  echo "  ✗ $id: el proveedor dice que la cuota está agotada ($ERROR_PLAT)."
  echo "     No es la tarea ni el modelo, y reintentar no lo arregla: cuando se renueve el"
  echo "     saldo, retomá. Log: $log"
  mkdir -p "$BASE/.metricas"
  printf 'cuota agotada: %s\n' "$ERROR_PLAT" > "$BASE/.metricas/plataforma-$id"
}
ubicar_proyecto
cargar_entorno_colabhive
[ $# -ge 1 ] || { echo "uso: $0 TNN [TNN ...]" >&2; exit 1; }

# ── QUIÉN escribe los tests (U02 del plan de unificación, 2026-12-11).
#
# `arquitecto` (por omisión): el modelo grande escribe el test, decide las ambigüedades al final
# del enunciado y deja una referencia que se tira. Es el autor medido (tandas 3–5,
# experimentos/preregistro-tanda3-ta.md); su pedido y sus reglas vienen de `ta-tarea.sh`, y lo
# que se gana al traerlos acá es la maquinaria de este script: worktree con entorno y base
# propios, línea base de fallas y la suite del proyecto (`scripts/correr-suite.sh`), no
# `unittest` clavado.
#
# `chico`: el camino de antes, byte a byte. `METODO_TESTS=autor-chico` —el modo de
# `correr-todo.sh` que reproduce mediciones viejas— lo elige si AUTOR_TESTS no está puesto.
if [ -z "${AUTOR_TESTS:-}" ]; then
  AUTOR_TESTS=arquitecto
  [ "${METODO_TESTS:-}" = "autor-chico" ] && AUTOR_TESTS=chico
fi
case "$AUTOR_TESTS" in
  arquitecto|chico) ;;
  *) echo "✗ AUTOR_TESTS=$AUTOR_TESTS: vale «arquitecto» o «chico»" >&2; exit 1 ;;
esac
# Por omisión, el modelo grande de NVIDIA (opencode) que declara `_modelos.sh`, el mismo de
# `metodo`. Era Nemotron 3 Ultra (tanda 5) hasta que NVIDIA lo retiró (404, 2026-12-21). Antes era `claude -p` con Opus: un cambio de costo y de proveedor que el G0 de la
# unificación cerró sin que lo viera una persona, y que la revisión de Jose vetó (U4,
# 2026-12-12). Opus sigue disponible con ARQ_MOTOR=claude.
ARQ_MOTOR="${ARQ_MOTOR:-opencode}"
. "$AQUI/_modelos.sh"
if [ "$ARQ_MOTOR" = claude ]; then MODELO_ARQ="${MODELO_ARQ:-claude-opus-5-5}"
else MODELO_ARQ="${MODELO_ARQ:-$MODELO_NVIDIA_GRANDE}"; fi
# La vuelta por mutantes (REESCRIBIR_TESTS=1) la hace otro modelo: en el banco del 2026-12-15
# (experimentos/preregistro-banco-vuelta-mutantes.md) MiniMax M3.1 flash resolvió 3 de 3 casos
# y Ultra 0 de 3. MiniMax corre por NVIDIA, así que con ARQ_MOTOR=claude la vuelta no cambia.
MODELO_ARQ_PASADA="$MODELO_ARQ"
# ORACULO_ESTADOS=1 (banco de estados, experimentos/preregistro-banco-estados.md): una oración más
# en el pedido del arquitecto. Fase 2: el test de T06a pedía el enlace «Publicar» sólo con el
# catálogo vacío, y la implementación que sólo lo ponía ahí pasó. Sin el interruptor, el pedido es
# el de siempre, byte a byte.
case "${ORACULO_ESTADOS:-}" in
  "") ORACULO_ESTADOS_TXT="" ;;
  1) ORACULO_ESTADOS_TXT=" Un ítem que no dice en qué estado vale, vale en todos: si la función recibe una lista, testealo con la lista vacía y con al menos un elemento, no sólo en uno de los dos." ;;
  *) echo "✗ ORACULO_ESTADOS=«${ORACULO_ESTADOS}» no es un valor conocido (vacío o 1)" >&2; exit 1 ;;
esac
if [ "$ARQ_MOTOR" = claude ]; then MODELO_ARQ_VUELTA="$MODELO_ARQ"
else MODELO_ARQ_VUELTA="${MODELO_ARQ_VUELTA:-$MODELO_NVIDIA_VUELTA}"; fi
# Y un respaldo para cuando la vuelta no llega al modelo. Tanda 15, ola 1: MiniMax no respondió
# en las dos vueltas de U1 (`Too Many Requests` en el log de opencode, nada escrito) y U2 gastó
# cinco horas entre cortes por tiempo y 504 sobre el mismo modelo. Super VL es el segundo del
# banco (2 de 3). Un intento que la plataforma cortó o que no respondió pasa al otro modelo; una
# falla del modelo, no.
if [ "$ARQ_MOTOR" = claude ]; then MODELO_ARQ_VUELTA_RESPALDO="$MODELO_ARQ_VUELTA"
else MODELO_ARQ_VUELTA_RESPALDO="${MODELO_ARQ_VUELTA_RESPALDO:-$MODELO_NVIDIA_GRANDE}"; fi
turnar_modelo_de_la_vuelta() {
  [ "$VUELTA" = 1 ] && [ "$MODELO_ARQ_VUELTA_RESPALDO" != "$MODELO_ARQ_VUELTA" ] || return 0
  if [ "$MODELO_ARQ" = "$MODELO_ARQ_VUELTA" ]; then MODELO_ARQ="$MODELO_ARQ_VUELTA_RESPALDO"
  else MODELO_ARQ="$MODELO_ARQ_VUELTA"; fi
  echo "     ↻ el intento no llegó al modelo: la vuelta sigue con ${MODELO_ARQ}"
}
# Sólo importa con el arquitecto: con `chico`, un ARQ_MOTOR heredado no cambia nada y no aborta.
if [ "$AUTOR_TESTS" = "arquitecto" ]; then
  case "$ARQ_MOTOR" in
    claude|opencode) ;;
    *) echo "✗ ARQ_MOTOR=$ARQ_MOTOR: vale «claude» u «opencode»" >&2; exit 1 ;;
  esac
fi

AGENTE="${AGENTE:-tester}"
# Cuántas veces se reintenta la escritura de un test que no pasa su validación. Sin
# esto, una generación inconsistente —el test del agente contra la implementación del
# agente— paraba la corrida y pedía una persona.
# ── TRES, no dos. Y el motivo es que el tope hacía doble trabajo.
#
# El caso «trabado» ya se detecta aparte, por motivo REPETIDO: ahí se declara punto muerto y
# no se gasta otra corrida, que está bien. Así que este tope sólo ata a las tareas que están
# AVANZANDO: las que cambian de defecto en cada vuelta porque el arnés les devuelve el
# detalle del rechazo y ellas lo corrigen.
#
# Medido el 2026-11-27, una sola corrida de la etapa 1 de clasificados, ocho tareas:
#
#   punto muerto (motivo repetido)                 0
#   cortadas por este tope, cambiando de defecto   4   T04 T16 T26 T33
#   tests aceptados                                4   T20 T28 T32 T34
#
# T04 es el caso típico: intento 1 parcheó donde el patch no pega, intento 2 ya no —pasó a
# fallar porque el test no ejecutaba las líneas de la implementación—. Dos defectos distintos
# corregidos en orden, y se le acabó el presupuesto en el medio. En la corrida anterior, con
# los defectos del método todavía adentro, hubo 4 punto muerto y 2 cortes por tope; cerrados
# esos defectos, los punto muerto pasaron a 0 y todo lo que queda es progreso cortado.
#
# La tercera vuelta cuesta una corrida de agente por tarea y sólo se gasta en quien avanza.
REINTENTOS_TESTS="${REINTENTOS_TESTS:-3}"
# Los cortes por cuelgue de la herramienta llevan cuenta aparte, y más generosa. No es lo
# mismo que una falla de contenido: ésa no se va a ir sola y reintentarla gasta modelo, pero
# un cuelgue intermitente sí se va —el mismo prompt anduvo seis de seis veces aislado—, así
# que reintentar es la respuesta correcta y no un gasto. Con los dos en la misma cuenta,
# dos cuelgues seguidos agotaban el presupuesto de una tarea que nunca llegó a fallar.
# Doce, no cinco. Con el cuelgue de arranque cortado a los 20s, doce cortes son cuatro
# minutos de sobrecarga en el peor caso —barato comparado con una corrida detenida— y el
# cuelgue es de la herramienta, no de la tarea: insistir es la respuesta correcta. T06 se
# quedó sin presupuesto con cinco y nunca llegó a producir un test.
CORTES_MAX="${CORTES_MAX:-12}"

# Y los cortes por LÍMITE TOTAL llevan su propia cuenta, mucho más corta.
#
# El presupuesto de arriba está justificado con esta cuenta, textual: «con el cuelgue de
# arranque cortado a los 20s, doce cortes son cuatro minutos de sobrecarga en el peor caso».
# Eso vale para el corte por INACTIVIDAD, que es el cuelgue transitorio de la herramienta:
# opencode inicializa y nunca le pide nada al modelo, y reintentar es la respuesta correcta.
#
# Un corte por límite total es otra cosa: el agente TRABAJÓ los 1200s y no terminó. Doce de
# esos no son cuatro minutos, son cuatro horas — y no dicen nada de la herramienta: dicen
# algo de la TAREA. Medido el 2026-10-19 en T05: tres cortes seguidos por límite total, cero
# por inactividad, y el tercer transcript mostraba al agente iterando contra un `ImportError`
# de una función que él mismo había inventado porque la tarea le exigía autorización sin
# decirle con qué. Con el presupuesto mezclado, el método se iba a quedar cuatro horas sin
# decir una palabra sobre un defecto del plan.
#
# `motivo_del_corte` ya distinguía los dos casos; lo que faltaba era usar la distinción.
CORTES_TOTAL_MAX="${CORTES_TOTAL_MAX:-2}"

# Diagnostica y deja el motivo anotado para el reintento.
# El segundo argumento es el DETALLE: la salida del chequeo que reprobó, la que dice qué
# poner en lugar de lo que está mal. Sin esto el reintento le pasaba al agente SÓLO el
# titular —«el test parchea un lugar donde el patch no va a tener efecto»— y el reemplazo
# concreto, que el chequeo calcula y imprime, se quedaba en el log del humano. Medido el
# 2026-10-27: de siete tareas, cuatro repitieron el mismo patch dos veces y quedaron en punto
# muerto; el reemplazo exacto llegó al transcript del agente CERO veces. Un rojo que el
# acusado no puede leer no es accionable, aunque sea correcto.
dim() { DIMS="${DIMS:-}$1=$2"$'\n'; }
#
# Y `malo` registra la DIMENSIÓN del paso que rechazó. Medido el 2026-11-03 sobre los 414
# rechazos nativos del dataset: **400 (97%) no traían una sola dimensión en `✗`**, con mediana
# de 6 dimensiones en un aceptado y 1 en un rechazado. El motivo era de diseño y no un olvido:
# `dim nombre ✓` se llamaba cuando un paso PASA, y los 26 puntos de rechazo guardaban el motivo
# en prosa sin tocar la dimensión. El gate corta ahí, así que el campo decía hasta dónde llegó
# y no qué falló — justo lo que el docstring de `_veredicto.py` vende como el activo raro de
# este dataset.
#
# Deducirlo del último paso registrado NO se puede, y está probado: con `{"alcance": "✓"}`
# aparecen dos motivos distintos. El dato tiene que escribirse donde la decisión se toma.
#
# `malo` es el embudo único de los 26 puntos, así que acá hay UN cambio y no 26. Cada bloque
# declara su nombre con `paso`; `malo` lo consume y lo LIMPIA, para que un segundo rechazo sin
# nombre propio no herede el del bloque anterior —una dimensión mal atribuida es peor que una
# que falta—. Lo que quede sin declarar sale como `sin_paso_declarado`: visible en el dato y
# auditable, en vez de adivinado.
#
# Un rechazo porque el chequeo FALTA —«falta _mocks.py»— también marca ✗ en su dimensión, y no
# ⊘: el ⊘ del método significa «no se pudo determinar y no cuenta como pase», y acá el intento
# quedó rechazado de verdad. El motivo en prosa dice cuál de las dos cosas fue.
paso() { PASO="$1"; }
# ¿Alguno de los rojos de ESTE intento ya había salido antes en esta tarea?
#
# Compara conjuntos y no cadenas: un intento con varios rojos está representado por todos,
# no por el último que se imprimió. Si cualquiera vuelve, el agente no lo está arreglando.
ya_fallo_por_esto() {
  local r
  [ -n "${MOTIVOS_VISTOS:-}" ] || return 1
  printf '%s\n' "${ROJOS_DEL_INTENTO:-}" | grep -v '^$' | while IFS= read -r r; do
    printf '%s\n' "$MOTIVOS_VISTOS" | grep -qxF "$r" && echo SI
  done | grep -q SI
}

# ¿Todo lo que falló antes es lo mismo que falla ahora? Entonces no es un ciclo (A→B→A) sino un
# punto muerto con cortes de plataforma en el medio: el corte borra HUELLA_ANTERIOR y no
# MOTIVOS_VISTOS. Medido el 2026-12-21 en T05: «A, 429, 429, 429, A» se informó como «corrige un
# defecto y rompe el otro», con un solo motivo en la lista.
solo_lo_mismo() {
  local otros
  otros="$(printf '%s\n' "$MOTIVOS_VISTOS" | grep -v '^$' \
           | grep -vxF -f <(printf '%s\n' "${ROJOS_DEL_INTENTO:-$MOTIVO_TESTS}" | grep -v '^$'))"
  [ -z "$otros" ]
}

malo() {
  echo "  ✗ $1"; MOTIVO_TESTS="$1"; [ -n "${2:-}" ] && DETALLE_TESTS="$2"; fallos=1
  # TODOS los rojos del intento, no sólo el último. `MOTIVO_TESTS` se sobrescribe con cada
  # llamada, y el detector de ciclos comparaba ESE valor: un intento con varios rojos quedaba
  # representado por el que salió al final, que es arbitrario.
  #
  # Medido el 2026-11-27 en T16: el error de alcance —`favorites.py` fuera de la etapa— salió
  # en los TRES intentos, y en el tercero un rojo de contrato lo sobrescribió. Resultado: tres
  # cadenas distintas en la historia, ciclo invisible, tres corridas de agente gastadas en un
  # defecto que no se estaba arreglando. Acá es un solo punto porque `malo` es el único lugar
  # del script que emite un rojo.
  ROJOS_DEL_INTENTO="${ROJOS_DEL_INTENTO:+$ROJOS_DEL_INTENTO
}$1"
  dim "${PASO:-sin_paso_declarado}" ✗
  PASO=""
}

# ── ⊘ DECLINADO: el chequeo no APLICA a este material, y eso no rechaza el intento.
#
# Medido el 2026-11-27: las tres tareas de frontend de la etapa 1 —T32, T33, T34— murieron
# en punto muerto porque `_aserciones.py` lee Python y sus tests son `.test.ts`. Seis
# corridas de agente contra un muro que ningún agente puede mover: un `.ts` no va a ser un
# `.py` nunca. Y eso viola la regla del método —un rojo que no se le puede atribuir al
# agente es un defecto nuestro—.
#
# Lo que NO cambia: un chequeo que no pudo ejecutarse sigue dando rojo (rc=2), porque eso
# salió de un falso verde real y está en EMPEZAR.md como algo que no se toca. Lo que se
# agrega es la otra mitad: `rc=3` es «no aplica», se declina y se DICE, igual que el
# `SIN_ARRANQUE` de `smoke.sh` y el 3 de `correr-suite.sh`. El veredicto queda en ⊘ para
# que el registro diga que esa dimensión no se midió, en vez de afirmar que pasó.
declinado() {
  echo "  ⊘ $1"
  dim "${PASO:-sin_paso_declarado}" ⊘
  PASO=""
}

# ── El veredicto, escrito como DATO y no sólo como prosa ───────────────────────────────
#
# `colab-verdicts-v1` es el activo raro de este método: no trayectorias de código —eso
# abunda— sino el juicio de un gate que corre los tests, dimensión por dimensión, con el
# motivo del rechazo. El 2026-10-29 lo exporté parseando los logs: salió bien para los
# aceptados y 30 registros quedaron con la dimensión de mutación en «sin dato», porque el
# bloque del intento se partía. Un dataset que infiere campos de prosa hereda los huecos del
# parser, así que el registro se escribe acá, donde el dato existe.
#
# Va a `.metricas/`, que está en el .gitignore: es dato de medición, no del proyecto.
# `MODELO_TESTS=` mide el papel del autor de tests con otro modelo sin tocar la config, como
# `MODELO=` hace con el arquitecto (T21). El registro tiene que nombrar al modelo que corrió, no
# al de la config: si no, comparar dos testers da dos filas con el mismo nombre.
modelo_del_tester() {
  if [ "$AUTOR_TESTS" = "arquitecto" ]; then
    printf '%s' "${MODELO_ARQ##*/}"
  elif [ -n "${MODELO_TESTS:-}" ]; then
    printf '%s' "${MODELO_TESTS##*/}"
  else
    modelo_del_agente "$AGENTE" 2>/dev/null
  fi
}

emitir_veredicto() {
  printf '%s' "${DIMS:-}" | python3 "$AQUI/_veredicto.py" \
    --destino "$BASE/.metricas/veredictos.jsonl" \
    --tarea "$id" --test "$ruta" --clase "${clase:-}" \
    --veredicto "$1" --motivo "${2:-}" --raiz "$BASE" \
    --desde "${wt:-}${wt:+/}${PROYECTO:-.}" \
    --modelo "$(modelo_del_tester)" \
    --segundos "${SEGUNDOS_DEL_INTENTO:-}" \
    --instrumento "$(huella_instrumento)" --contextos "$(huella_contextos)" \
    --etapa escribir-tests 2>/dev/null || true
  # Y al registro que lee `metricas.sh`, que es otro archivo y no lo veía nunca: esta etapa
  # escribía su veredicto en `veredictos.jsonl` —rico en contenido, insumo del dataset— y
  # NO en `.metricas/intentos.csv`. O sea que el informe del método no mostraba una sola
  # fila de la etapa que más falla: 19 rechazos el 2026-11-10 y el informe en blanco.
  # Son dos registros con dos propósitos, y el error era que uno de ellos no se escribía.
  # ERROR y no ROJO cuando la falla no es del modelo. `emitir_veredicto rechazado` corre
  # DESPUÉS de que los chequeos pusieron `PLATAFORMA_CORTO`/`PERMISO_DENEGADO`, pero ANTES de
  # la rama que dice «no cuenta contra la tarea»: con `aceptado ? VERDE : ROJO` un corte de
  # plataforma dejaba una fila ROJO en el registro —hasta 12 por tarea con CORTES_MAX— y
  # `metricas.sh` la contaba contra el modelo Y no la sumaba a «perdidas por plataforma»,
  # que sólo cuenta ERROR. La contaminación que `error_del_agente` arregló por un lado,
  # entrando por el otro. `correr-tarea.sh` no comete esto porque usa `veredicto_registrado`.
  _ver_reg=ROJO
  [ "$1" = aceptado ] && _ver_reg=VERDE
  { [ "${PLATAFORMA_CORTO:-0}" = "1" ] || [ "${PERMISO_DENEGADO:-0}" = "1" ]; } && _ver_reg=ERROR
  [ "${DECLARO_IMPOSIBLE:-0}" = "1" ] && _ver_reg=IMPOSIBLE
  # La forma CORTA del id, igual que `correr-tarea.sh`: las 91 filas que ya existen dicen
  # `f5d76140`, y escribir el uuid completo partía el mismo modelo en dos baldes —
  # `Modelos usados: f5d76140 (91), f5d76140-5b4d-… (47)`— y rompía todo corte por modelo.
  # `|| true` como el emisor de arriba: un registro perdido es un dato menos, una corrida
  # caída por el registro es una medición perdida. Lo agregué sin esto y el test
  # `test_el_veredicto_nunca_tira_la_corrida` lo atrapó — el invariante estaba escrito.
  # El motivo de la fila es el veredicto de ESTE intento, el que llegó como `$2`. En un ROJO
  # siempre; en un ERROR también va, y el registro prefiere el error del agente si la
  # huella lo encontró: sin él, la huella de este transcript puede ser una línea de código.
  # Fuera de un `$(...)`: el bash 3.2 de macOS cierra la sustitución en el `)` del patrón
  # de un `case`, y el registro de clasificados-v2 se llenó de «printf '%s' … esac)».
  _motivo_reg=""
  case "$_ver_reg" in ROJO|ERROR) _motivo_reg="${2:-}" ;; esac
  MOTIVO_DEL_ARNES="$_motivo_reg" \
  anotar_intento "$id" "$_ver_reg" \
    "${SEGUNDOS_DEL_INTENTO:-0}" "$(modelo_del_tester | cut -c1-8)" \
    "${log:-}" escribir-tests 2>/dev/null || true
}


# Uno o varios directorios de código, separados por coma. El Pacman tiene uno (`src`); un
# proyecto con back y front tiene dos. Asumir uno era un supuesto que se colaba de calibrar
# contra un solo proyecto.
CODIGO="${CODIGO:-src}"
PATRON_CODIGO="^($(echo "$CODIGO" | tr ',' '|'))/"

EN_CONFIG=0
RECONOCIDO=0
# El arquitecto no es un agente de OpenCode (o es `build`, con ARQ_MOTOR=opencode): la consulta
# del primario es sólo del autor chico.
if [ "$AUTOR_TESTS" = "arquitecto" ]; then RECONOCIDO=1; else
agente_primario_en_config "$AGENTE" || EN_CONFIG=$?
fi
[ "$RECONOCIDO" = "1" ] || for consulta in 1 2 3; do
  LISTA_AGENTES="$(primarios_opencode)" || LISTA_AGENTES=""
  if grep -qxF "$AGENTE" <<< "$LISTA_AGENTES"; then
    RECONOCIDO=1
    break
  fi
  [ "$EN_CONFIG" = "0" ] || break
done
if [ "$RECONOCIDO" = "0" ]; then
  if [ "$EN_CONFIG" = "0" ]; then
    echo "✗ OpenCode no cargó el agente primario '$AGENTE' después de tres consultas." >&2
    exit 1
  fi
  # El tester habitual es subagente. Desde la CLI se usa un primario explícito.
  AGENTE="ejecutor"
fi


# ¿El archivo de test declara el grupo? <dir del proyecto> <archivo> <grupo>
# Si el corredor del proyecto DECLARA su forma (`correr-suite.sh --forma`), manda su regex del
# agrupador. Si no la declara —los corredores de antes del 2026-12-21—, la tabla por extensión de
# siempre. Una sola función: eran dos copias de la misma tabla, y el día que se arregló una
# (vitest), la otra siguió reescribiendo tests que ya estaban bien.
declara_grupo() {
  local dir="$1" archivo="$2" grupo="$3" agr pat
  [ -f "$archivo" ] || return 1
  grep -q -- "$grupo" "$archivo" 2>/dev/null || return 1
  agr="$(cd "$dir" 2>/dev/null && bash scripts/correr-suite.sh --forma 2>/dev/null | sed -n 's/^agrupador=//p' | head -1)"
  case "$agr" in
    *"{GRUPO}"*) grep -qE -- "${agr//\{GRUPO\}/$grupo}" "$archivo" 2>/dev/null; return ;;
  esac
  case "$archivo" in
    *.py)                                      pat="class $grupo" ;;
    *.test.ts|*.test.tsx|*.test.js|*.test.jsx) pat="describe" ;;
    *)                                         pat="$grupo" ;;
  esac
  grep -q -- "$pat" "$archivo" 2>/dev/null
}

# ¿La vuelta por mutantes cambió el oráculo? <dir del proyecto> <test> <enunciado, relativo>
# Las dos únicas salidas válidas de la vuelta: el test distinto del tronco, o una línea
# «- Sobra:» agregada al enunciado. Una sola definición para los dos que la usan: el
# seguimiento (¿la sesión entregó algo?) y [C5v] (¿se acusa al arquitecto?). Con dos copias,
# el seguimiento preguntaba sólo «¿el test declara el grupo?», que en la vuelta es cierto de
# entrada —el test ya está en el tronco—, y una sesión que terminó sin tocar nada no se seguía:
# medido el 2026-12-26 en T04 de clasificados-v2, dos vueltas de Qwen terminaron solas (rc 0, la
# última a los 16 minutos de un pedido al modelo sin respuesta) y [C5v] las contó como el
# arquitecto que eligió no cambiar nada, hasta el punto muerto.
# Sólo el 1 de `git diff --quiet` es «hay diferencias»: 128 (no es un repo, worktree que ya no
# está) o 127 (sin git) se leían como «cambió» y la sesión vacía pasaba por entrega (revisión
# G2 de Qwen, 2026-12-26).
vuelta_cambio_el_oraculo() {
  local dir="$1" test="$2" enun="$3" rc
  git -C "$dir" diff --quiet HEAD -- "$test" 2>/dev/null; rc=$?
  [ "$rc" = 1 ] && return 0
  [ "$rc" = 0 ] || return 1
  git -C "$dir" diff HEAD -- "$enun" 2>/dev/null | grep -qE '^[+]- Sobra:'
}

# ¿Está en el árbol la implementación de referencia? <dir del proyecto> <test> <rutas de la tarea>
# Las rutas van una por línea; sin rutas no hay con qué contestar y no se acusa.
#
# El pedido decía «es sólo para validarte: no se entrega», y el arquitecto obedecía: la escribía,
# probaba con ella y la borraba. Sin referencia no hay contra qué validar el test. Tres intentos
# en dos proyectos el 2026-12-27; gastos frenó ahí, y con un motivo ajeno («importa paquetes que
# los requirements no declaran: src»), porque sin ella tampoco existe `src/`.
hay_referencia() {
  local dir="$1" test="$2" rutas="$3" f
  [ -n "$rutas" ] || return 0
  while IFS= read -r f; do
    [ -n "$f" ] && [ "$f" != "$test" ] && [ -e "$dir/$f" ] || continue
    [ -n "$(git -C "$dir" status --porcelain --untracked-files=all -- "$f" 2>/dev/null | grep -v '^.\{0,1\}D')" ] && return 0
  done <<< "$rutas"
  return 1
}

# ¿La sesión del arquitecto entregó? <dir del proyecto> <test> <grupo> <enunciado, relativo> <rutas>
# Que el test declare el grupo y que haya dejado la referencia. En la vuelta, con el test ya en
# el tronco, además que haya cambiado el oráculo.
arquitecto_entrego() {
  local dir="$1" test="$2" grupo="$3" enun="$4"
  declara_grupo "$dir" "$dir/$test" "$grupo" || return 1
  hay_referencia "$dir" "$test" "${5:-}" || return 1
  [ "${VUELTA:-0}" = 1 ] || return 0
  git -C "$dir" cat-file -e "HEAD:./$test" 2>/dev/null || return 0
  vuelta_cambio_el_oraculo "$dir" "$test" "$enun"
}

# Cómo se declara el grupo, en palabras para el pedido del agente: la forma del corredor si la
# declara (con sus notas: cómo cargan los tests el código), y si no la tabla de siempre.
como_se_declara() {  # <dir del proyecto> <grupo>
  local forma agr notas
  forma="$(cd "$1" 2>/dev/null && bash scripts/correr-suite.sh --forma 2>/dev/null)"
  agr="$(printf '%s\n' "$forma" | sed -n 's/^agrupador=//p' | head -1)"
  case "$agr" in
    *"{GRUPO}"*)
      notas="$(printf '%s\n' "$forma" | sed -n 's/^nota=//p' | tr '\n' ' ')"
      printf 'el corredor del proyecto encuentra el grupo con el regex «%s»%s' "${agr//\{GRUPO\}/$2}" "${notas:+; notas del corredor: $notas}" ;;
    *) printf 'en .py, `class %s`; en .test.ts, un describe con ese nombre' "$2" ;;
  esac
}

# El regex con que el corredor declara el grupo, para decírselo al agente; vacío si no declara.
regex_del_grupo() {  # <dir del proyecto> <grupo>
  local agr
  agr="$(cd "$1" 2>/dev/null && bash scripts/correr-suite.sh --forma 2>/dev/null | sed -n 's/^agrupador=//p' | head -1)"
  case "$agr" in *"{GRUPO}"*) printf '%s' "${agr//\{GRUPO\}/$2}" ;; esac
}

for id in "$@"; do
  # La marca de plataforma es de ESTA corrida: una que quedó de antes haría pasar un rechazo de
  # verdad por corte de plataforma.
  rm -f "$BASE/.metricas/plataforma-$id"
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  [ -n "$archivo" ] || { echo "✗ $id: no existe tareas/${id}-*.md"; continue; }

  # Qué test pide el plan para esta tarea: archivo y clase, de su propia tabla.
  esperado="$(sed -n "s/^| *$id *| *\`\{0,1\}\([^ |\`]*\)\`\{0,1\} *| *\`\{0,1\}\([A-Za-z0-9_]*\)\`\{0,1\} *|.*/\1 \2/p" \
              "$BASE/PLAN.md" | head -1)"
  if [ -z "$esperado" ]; then
    esperado="$(sed -n 's/.*`\(tests\/[A-Za-z0-9_./]*\)`.*clase `\([A-Za-z0-9_]*\)`.*/\1 \2/p' "$archivo" | head -1)"
  fi
  ruta="$(echo "$esperado" | cut -d' ' -f1)"; clase="$(echo "$esperado" | cut -d' ' -f2)"
  if [ -z "$ruta" ] || [ -z "$clase" ]; then
    echo "✗ $id: ni el plan ni la tarea declaran archivo y clase de test. Eso lo decide quien planifica."
    continue
  fi

  # Cómo se declara el agrupador depende del lenguaje, igual que más abajo. Con la forma
  # Python hardcodeada acá, un `.test.ts` que YA estaba bien en el tronco se reescribía en
  # cada corrida — contra la regla del propio método, «reescribir lo que pasa lo empeora»—.
  # La excepción es la VUELTA al arquitecto (U03 [C5] del plan de unificación): el ejecutor quedó
  # rojo sólo por mutantes vivos y `correr-todo.sh` le pide al arquitecto que revise su test.
  # Ahí el test existe a propósito, y se reescribe con el motivo.
  VUELTA=0
  [ "${REESCRIBIR_TESTS:-0}" = "1" ] && [ "$AUTOR_TESTS" = "arquitecto" ] && VUELTA=1
  # El modelo es por tarea: el registro (`modelo_del_tester`) y el log nombran al que corrió.
  MODELO_ARQ="$MODELO_ARQ_PASADA"; [ "$VUELTA" = 1 ] && MODELO_ARQ="$MODELO_ARQ_VUELTA"
  if [ "$VUELTA" = 0 ] && declara_grupo "$BASE" "$BASE/$ruta" "$clase"; then
    echo "· $id: $ruta ya declara $clase — no se toca (reescribir lo que pasa lo empeora)"
    continue
  fi

  intento=1; cortes=0; cortes_total=0; MOTIVO_TESTS=""; HUELLA_ANTERIOR=""; MOTIVOS_VISTOS=""; DETALLE_TESTS=""
  ENUNCIADO_ANTERIOR=""   # por tarea: sin esto la tarea hereda la huella de la anterior
  while :; do
  wt="$(ruta_limpia "$RAIZ/../tests-$id")"
  # El transcript del intento anterior, ANTES de borrar el worktree. Es el único lugar
  # donde está escrito por qué falló, y recrear el worktree lo borraba: hoy lo perdí cuatro
  # veces y cada vez tuve que reproducir la corrida a mano, veinte minutos por vez, para
  # leer una línea. Cuando por fin leí una, la causa estaba ahí entera.
  #
  # Es el mismo defecto que un vigilante que corta antes del error, con otro mecanismo: el
  # método destruyendo la evidencia de sus propias fallas.
  if [ -f "$wt/.tests.log" ]; then
    FALLIDOS="$(carpeta_fallidos "$id")"; crear_fallidos "$FALLIDOS"
    cp "$wt/.tests.log" "$FALLIDOS/intento-$(date -u +%Y%m%dT%H%M%SZ).log" 2>/dev/null \
      && echo "     (transcript del intento guardado en $FALLIDOS)"
  fi
  # ANTES del `rm -rf`, no después. Estaba al revés, y `conservar_intento` arranca con
  # `[ -d "$wt" ] || return 0`: era código muerto. El transcript sobrevivía de casualidad por
  # el `cp` manual de arriba —el arreglo viejo y parcial—, pero el PARCHE se perdía siempre.
  # Evidencia al descubrirlo: `fallidos-T26` tenía 9 transcripts y 0 parches, mientras
  # `fallidos-T05`, que pasa por correr-tarea.sh (el hermano que lo hace bien), tenía 3.
  # O sea que la fábrica de dataset no recogía NADA del camino de tests, que es justo donde
  # el método mide que el agente falla más: 4 de 15 escribiendo tests, 0 implementando.
  # Antes de borrar el worktree: si el único rojo fueron mutantes vivos, el intento
  # siguiente parte de este código (T27).
  REANUDAR_TESTS=""
  if [ "$intento" -gt 1 ]; then
    REANUDAR_TESTS="$(parche_de_tests_reanudable "$wt" "$RAIZ" "${ROJOS_DEL_INTENTO:-}")" || REANUDAR_TESTS=""
  fi
  conservar_intento "$wt" "${id:-${TAREA:-tests}}"
  # La base se tira ANTES del `rm -rf`, no después. `tirar_base_del_worktree` necesita leer
  # el `.entorno` del worktree para saber CÓMO SE LLAMA la base, y el `rm -rf` se lo lleva:
  # la llamada quedaba antes de `worktree remove` —que es lo que pide el encabezado de la
  # función— y después del `rm -rf`, así que salía por su guarda sin tirar nada.
  #
  # Medido el 2026-10-25 en los tres intentos de T26: la base de un worktree NUNCA se tiraba
  # entre intentos. El intento siguiente la encontraba con lo que dejó el anterior —el log lo
  # delata, porque no vuelve a decir «aplicando migración»— y el validador chocaba con
  # `Duplicate entry 'test@example.com'` en su segunda pasada. Eso se informaba como un ⊘
  # cuya explicación decía «hay que limpiar la base entre pasadas o aislarla por corrida»:
  # las dos cosas ya estaban hechas, y lo que faltaba era esto.
  tirar_base_del_worktree "$wt"
  rm -rf "$wt"
  git -C "$RAIZ" worktree remove --force "$wt" 2>/dev/null
  git -C "$RAIZ" branch -D "tests/$id" 2>/dev/null
  # El mismo guardia que correr-tarea.sh, y por la misma razón: el worktree sale de HEAD.
  # Acá la consecuencia es PEOR —allá se pierde una corrida, acá se acepta y se copia al
  # tronco el test del enunciado viejo—, porque la validación compara el test del agente
  # contra la implementación de referencia del propio agente, las dos escritas contra el
  # enunciado que el agente vio. Los tres pasos pasan y el artefacto equivocado aterriza.
  tarea_sin_commitear "$id" || break
  # La marca, porque el motivo se perdía y el veredicto acusaba al que no era. Medido el
  # 2026-10-27: dos corridas en paralelo compartieron el directorio padre de los worktrees
  # —los nombres son `tests-<id>` y no llevan el proyecto—, `git worktree add` falló con
  # «already exists», y `correr-todo.sh` cerró la etapa diciendo «los tests de T01a T06a no
  # pasaron su propia validación. Los escribe una persona o se repiensa la tarea». Las dos
  # tareas NUNCA llegaron al agente: no había test que reescribir ni tarea que repensar.
  # `correr-plan.sh` ya separa su lista ENTORNO con «no es la tarea ni el modelo»; esto es
  # la mitad que faltaba del lado de los tests.
  if ! git -C "$RAIZ" worktree add -q -b "tests/$id" "$wt" 2>&1; then
    echo "✗ $id: no pude crear el worktree — es del entorno, no del test"
    # EN $BASE, NO EN $RAIZ. Su único lector —`clasificar_sin_tests` en `_comun.sh`— y
    # su único limpiador —`correr-todo.sh:358`— lo buscan en `$BASE/.metricas/`, y
    # `BASE="$RAIZ/$PROYECTO"`. Con un proyecto en un subdirectorio, que es el caso de las 156
    # filas reales del registro, el marcador se escribía donde nadie lo lee: la rama «no es el
    # test ni la tarea, es el entorno» era INALCANZABLE POR CONSTRUCCIÓN, y cada caso así se
    # informaba como «los tests de $id no pasaron su propia validación. Los escribe una
    # persona o se repiensa la tarea» — con el agente sin haberse lanzado nunca. Medido el
    # 2026-11-29. Lo vigila `test_el_marcador_de_entorno_se_escribe_donde_su_lector_lo_busca`.
    mkdir -p "$BASE/.metricas"
    printf 'no pude crear el worktree %s\n' "$wt" > "$BASE/.metricas/entorno-$id"
    break
  fi
  # El enunciado que el agente va a leer es el de ESTE worktree, recién salido de HEAD. Si
  # cambió desde el intento anterior, el sujeto es otro y los contadores arrancan de cero:
  # ver `huella_enunciado` en _comun.sh. MOTIVO_TESTS y HUELLA_ANTERIOR también, porque
  # «un intento anterior falló así, no repitas ese camino» se le inyecta en el pedido y ese
  # camino lo había causado el enunciado viejo.
  ENUNCIADO="$(huella_enunciado "$wt/$PROYECTO/tareas/$(basename "$archivo")")"
  if el_enunciado_cambio "$ENUNCIADO" "${ENUNCIADO_ANTERIOR:-}"; then
    echo "  · $id: el enunciado cambió — intentos y cortes vuelven a cero (sujeto nuevo)"
    intento=1; cortes=0; cortes_total=0; MOTIVO_TESTS=""; HUELLA_ANTERIOR=""; MOTIVOS_VISTOS=""; DETALLE_TESTS=""
  fi
  ENUNCIADO_ANTERIOR="$ENUNCIADO"
  # El worktree es nuevo: no tiene venv ni node_modules. Sin esto, una tarea de frontend
  # se rechaza por falta de corredor, que es un defecto del método y no del test.
  bash "$AQUI/preparar-entorno.sh" "$wt/$PROYECTO" 2>&1 | sed 's/^/  /'

  # La base del diff y la LÍNEA BASE DE TESTS, antes de que el agente toque nada —igual que
  # hace `correr-tarea.sh` para la etapa de implementación, y por el mismo motivo, que su
  # propio comentario explica: «el método es tests-first, al empezar la etapa el tronco tiene
  # los tests de todas sus tareas y la implementación de ninguna, así que la suite no puede
  # estar verde; sin esta lista el gate de cada tarea la vería roja por los tests de sus
  # hermanas y ninguna podría cerrar».
  #
  # Esta etapa no las escribía, y el efecto lo medimos el 2026-10-20 con T05a: `AGENTS.md`
  # manda correr el gate, el gate del worktree de tests no tenía línea base, las 3 fallas
  # preexistentes del tronco (de T26 y T04b, ya mergeadas, por `CR_CONN_HOST_ERROR`) se le
  # cobraban a la tarea, y el veredicto quedaba INSATISFACIBLE. El agente escribía su test y
  # su implementación, el gate le decía «la suite está en rojo», e iteraba hasta agotar los
  # 1200 s. Tres corridas, seis intentos, tres puntos muertos, todos informados como «habla
  # de la TAREA». No hablaban de la tarea.
  #
  # Quinta vez en el día que el arreglo vive en un hermano y no en el otro.
  git -C "$wt" rev-parse HEAD > "$wt/.base-ref"
  if [ -f "$wt/$PROYECTO/scripts/correr-suite.sh" ]; then
    ( cd "$wt/$PROYECTO" && bash scripts/correr-suite.sh --fallas > .tests-base 2>/dev/null ) || true
    # Una copia FUERA del worktree para [C4e]: la de adentro la puede reescribir el autor, y el
    # alcance la perdona por nombre (revisión G2 de Codex).
    TESTS_BASE_FUERA="$(mktemp)"; cp "$wt/$PROYECTO/.tests-base" "$TESTS_BASE_FUERA" 2>/dev/null || : > "$TESTS_BASE_FUERA"
    # Sexta vez que el arreglo vivía en el hermano y no acá, y las dos mitades son del
    # hermano: `correr-tarea.sh` las tiene desde el 2026-10-26 con su comentario, y este
    # script seguía con el `|| echo 0` —que da «0\n0», porque `grep -c` IMPRIME 0 y ADEMÁS
    # sale 1— y sin la guarda. Lo delató el log de una corrida real: «· línea base: 0» y
    # «0 test(s) ya fallando» en dos líneas.
    N_BASE="$(grep -c . "$wt/$PROYECTO/.tests-base" 2>/dev/null)"; N_BASE="${N_BASE:-0}"
    echo "  · línea base: ${N_BASE} test(s) ya fallando"
    # Y la otra mitad: con la línea base vacía y la suite roja, el gate le cobra a esta tarea
    # las fallas de sus hermanas, que es justo lo que la línea base existe para evitar. Este
    # script lanza una corrida de agente igual que `correr-tarea.sh`, así que frenar antes
    # vale lo mismo acá: el gate juzga al CERRAR, cuando ya se gastó.
    ( cd "$wt/$PROYECTO" && bash scripts/correr-suite.sh >/dev/null 2>&1 ); RC_SUITE_BASE=$?
    if [ "$RC_SUITE_BASE" = "1" ] && [ "$N_BASE" = "0" ]; then
      echo "✗ la suite está en ROJO y la línea base salió VACÍA." >&2
      echo "  La función «fallas» de scripts/correr-suite.sh no entiende la salida de este" >&2
      echo "  corredor: es un EXTRACTOR y sabe del stack, igual que «correr_suite». Con la" >&2
      echo "  lista vacía el gate le va a cobrar a $id las fallas de sus hermanas." >&2
      echo "  Arreglá el patrón de «fallas» y volvé a lanzar." >&2
      continue
    fi
  fi
  # El venv del tronco, igual que en correr-tarea.sh: el del worktree es un enlace, pero
  # si el enlace no está, el validador correría con el intérprete del sistema y no vería
  # las dependencias — y el diagnóstico que saldría es "el test está mal".
  # Igual que `correr-tarea.sh`: el gate Y el agente necesitan el intérprete del proyecto.
  interprete_del_proyecto "$BASE"


  # LA FOTO DEL WORKTREE SUCIO, antes de que el agente toque nada.
  #
  # El chequeo de alcance compara contra HEAD, así que le cobra a la tarea TODO lo que
  # difiera del commit — incluido lo que el propio runner dejó en el worktree antes de
  # lanzar al agente: `.tests-base`, los enlaces a .venv y .entorno, lo que venga.
  #
  # Cadáver del 2026-10-23: T05c fue rechazada con «tocó archivos que no le corresponden:
  # backend/app/datos/ads.py backend/app/servicios/ads.py». Su transcript tiene DOS Write y
  # los dos son legítimos —su test y su único archivo declarado—; de datos/ads.py no hay ni
  # una mención en todo el log. Esos dos archivos los había commiteado T05b veinticinco
  # minutos antes, en `b06a1cd T05b: gate verde`.
  #
  # O sea: la tarea escribió sólo lo suyo y el método la acusó por el trabajo de su hermana.
  # Es la segunda vez que este mismo gate atribuye a una tarea los cambios de otra: la
  # primera fue el «rompiste tests que andaban antes» del 21 de octubre, que tampoco era
  # causal. Y es el defecto central de esta investigación —un veredicto que nombra al sujeto
  # equivocado— en el chequeo que decide si el trabajo del agente entra al tronco.
  #
  # Restar la foto hace el chequeo correcto por construcción, sin depender de saber QUÉ
  # ensució el worktree: lo que ya estaba antes no lo hizo el agente.
  ( cd "$wt/$PROYECTO" 2>/dev/null || cd "$wt"
    { git diff --name-only --relative HEAD 2>/dev/null; git ls-files --others --exclude-standard; } \
      | sort -u > "$wt/.sucio-antes" ) || : > "$wt/.sucio-antes"
  # `grep -c .` imprime 0 Y SALE CON 1 cuando no hay líneas, así que el `|| echo 0` disparaba
  # TAMBIÉN y la variable quedaba con «0\n0». El `[ -gt ]` reventaba con
  # «[: 0 0: integer expression expected», y justo en el caso más común —el worktree limpio—:
  # el aviso no podía imprimirse nunca y en su lugar salía un error de bash en el log de la
  # corrida. Una medición que no mide y encima ensucia la evidencia que uno lee después.
  # Lo destapó la corrida real de T05c, no la suite: ningún test miraba esta línea.
  # La foto se lista a sí misma: la redirección crea `.sucio-antes` antes de que corra
  # `ls-files --others`. Queda en la foto, para que el alcance la reste, pero no se cuenta
  # como heredada: con el worktree limpio el aviso decía «ya traía 1 archivo» (T26).
  heredados="$(grep -vxF '.sucio-antes' "$wt/.sucio-antes" 2>/dev/null | grep -c .)"; heredados="${heredados:-0}"
  [ "$heredados" -gt 0 ] 2>/dev/null && echo "  · el worktree ya traía $heredados archivo(s) cambiado(s): no se le cobran a la tarea"
  # Después de la línea base y de la foto: el código reanudado es del agente, y el alcance
  # y la mutación lo tienen que juzgar como suyo (T27).
  AVISO_REANUDADO=""
  if [ -n "${REANUDAR_TESTS:-}" ]; then
    if git -C "$wt" apply --binary "$REANUDAR_TESTS" 2>/dev/null; then
      AVISO_REANUDADO="Tu intento anterior ya está aplicado en este worktree: su test y su implementación pasaron todo menos la mutación. Partí de ese código, no lo reescribas desde cero: agregá los casos y las aserciones que maten a los mutantes que siguen vivos. "
      echo "  · reanudo el intento anterior: su único rojo fue la mutación"
    else
      echo "  ⊘ no pude aplicar el parche del intento anterior: arranco de cero"
    fi
    rm -f "$REANUDAR_TESTS"; REANUDAR_TESTS=""
  fi

  log="$wt/.tests.log"
  # El reloj que detecta el cuelgue es el de inactividad sobre este log: el agente que
  # trabaja escribe todo el tiempo, el colgado no escribe nada.
  # El valor de INACTIVIDAD lo declara _comun.sh en un solo lugar. Acá decía 45,
  # que era el valor viejo: una tercera copia del mismo número, de las que quedan
  # viejas sin que nadie se entere.
  export LOG_VIGILADO="$log"
  # Antes de gastar un intento: ¿sigue siendo el mismo instrumento? Editar un script con
  # una corrida en vuelo le hace ejecutar basura a bash, y el guardia de borde de etapa se
  # enteraba cuarenta minutos después. Ver `instrumento_se_movio` en _comun.sh.
  # `break 2`: sale del bucle de intentos Y del de tareas. Con un `break` simple pasaría a
  # la tarea siguiente, que es lo contrario de lo que dice el mensaje — y lo que viniera
  # después se juzgaría con el instrumento nuevo, que es el defecto que esto ataja.
  if instrumento_se_movio; then
    echo "     No se lanza este intento. Relanzá la corrida desde cero." >&2
    break 2
  fi
  # La ruta del enunciado va ABSOLUTA Y DENTRO DEL WORKTREE. Las dos otras formas fallan,
  # cada una por su lado:
  #   · absoluta del repo ORIGINAL -> OpenCode la ve como `external_directory` y la rechaza
  #     por permisos (está escrito en correr-tarea.sh y hoy se vio en el log:
  #     «permission requested: external_directory (/Users/jose/*); auto-rejecting»);
  #   · relativa (`tareas/X.md`) -> OpenCode la resuelve contra la RAÍZ DEL WORKTREE y no
  #     contra el `cd` de este bloque, y ahí no hay `tareas/`: el proyecto vive en
  #     `$wt/$PROYECTO`. El 2026-10-21 el intento murió con
  #     «Read /Users/jose/tests-T05a/tareas/T05a-avisos-datos.md failed: File not found»
  #     mientras el archivo estaba en `/Users/jose/tests-T05a/ejemplo-clasificados/tareas/`.
  #
  # Que la absoluta del worktree SÍ se puede leer lo prueba ese mismo log: falló con «File
  # not found» y no con un rechazo de permisos. Y no depender de cómo OpenCode resuelve una
  # ruta relativa es lo correcto además por otra razón: el 2026-10-21 el mismo prompt anduvo
  # en un intento y falló en el siguiente, así que esa resolución no es estable.
  if [ "$AUTOR_TESTS" = "arquitecto" ]; then
    echo "▶ $id · arquitecto ($ARQ_MOTOR, $MODELO_ARQ) escribe $ruta::$clase"
  else
  echo "▶ $id · $AGENTE escribe $ruta::$clase"
  fi
  # El reloj del intento. Va al registro porque sin segundos no hay forma de distinguir «el
  # modelo no pudo» de «la herramienta se colgó», y es además la columna que decide si una
  # fila sirve para medir tiempo (junto con la concurrencia).
  SEGUNDOS_DEL_INTENTO=0
  _t0="$(date +%s)"
  : > "$log"  # y se agrega: el agente puede pisarlo (ver correr-tarea.sh)
  (
    cd "$wt/$PROYECTO" || exit 1
    export XDG_DATA_HOME="$wt/.opencode-data"; mkdir -p "$XDG_DATA_HOME"
    # EL PEDIDO, A UNA VARIABLE Y AL DISCO: es la ENTRADA del par de entrenamiento, y el
    # método guardaba la salida (el parche) y la etiqueta (el veredicto) y no la entrada.
    # `conservar_intento` lo encuentra en `$wt/.pedido.txt` y lo copia con el mismo timestamp
    # y el mismo prefijo que el transcript, así el par se une por nombre.
    # T35. Los ítems del contrato, numerados, para que cada test cite el que verifica. Vacío
    # si el contrato no tiene viñetas: ahí el chequeo de trazabilidad no aplica.
    ITEMS_C="$(python3 "$AQUI/_trazabilidad.py" listar "$wt/$PROYECTO/tareas/${archivo##*/}" 2>/dev/null)"
    TRAZA="${ITEMS_C:+ El contrato tiene estos ítems: $(printf '%s' "$ITEMS_C" | tr '\n' ' ') Cada ítem tiene que tener al menos un test que lo verifique, y cada test cita en su docstring el ítem que verifica, por ejemplo [C2]. No escribas tests de algo que el contrato no pide.}"
    PEDIDO_DEL_AGENTE="${MOTIVO_TESTS:+Un intento anterior falló así: $MOTIVO_TESTS. ${DETALLE_TESTS:+El chequeo dijo exactamente esto, y dice qué poner en su lugar: $(printf '%s' "$DETALLE_TESTS" | head -45 | cut -c1-200 | tr '\n' ' ') }No repitas ese camino. }${AVISO_REANUDADO:-}Leé \`$(ruta_limpia "$wt/$PROYECTO/tareas/${archivo##*/}")\`. Ojo: esta corrida es la que CREA los tests, así que todavía no existen, los estás creando vos. Hacé la tarea completa: la implementación Y sus tests, las dos cosas con la herramienta write. El archivo de test es '$ruta' y su agrupador se llama '$clase'. Si el enunciado dice «Prohibido tocar: tests/», eso es para quien implementa después: en esta etapa '$ruta' es tuyo y es lo que se entrega. Las reglas de cómo escribir tests están en AGENTS.md: leelas. ${TRAZA:-} Al terminar corré 'bash scripts/correr-suite.sh $ruta::$clase' y mostrá su salida real."
    if [ "${AUTONOMO_LOCAL:-0}" = "1" ]; then
      PEDIDO_DEL_AGENTE="$(pedido_con_enunciado "$PEDIDO_DEL_AGENTE" "$(ruta_limpia "$wt/$PROYECTO/tareas/${archivo##*/}")")" || exit 1
    fi
    if [ "$AUTOR_TESTS" = "arquitecto" ]; then
      # [C3] El pedido de `ta-tarea.sh`, adaptado: la suite es la del proyecto y el motivo del
      # rechazo anterior viaja con su detalle, como en el pedido del autor chico. La frase
      # «esta corrida es la que CREA los tests» es la que el ensayo usa para reconocer la fase.
      ENUNCIADO_WT="$(ruta_limpia "$wt/$PROYECTO/tareas/${archivo##*/}")"
      ARCHIVOS_TAREA="$(sed -n 's/^\*\*Archivos que podés tocar:\*\* *//p' "tareas/${archivo##*/}" | head -1)"
      PEDIDO_VUELTA=""
      [ "$VUELTA" = 1 ] && PEDIDO_VUELTA="Tu test de esta tarea ya está en el tronco y el ejecutor lo pasó, pero el gate encontró mutantes vivos en su implementación: líneas que tu test ejecuta y no verifica. Lo que dijo el gate: $(printf '%s' "${MOTIVO_EXTERNO_TESTS:-}" | head -30 | cut -c1-200 | tr '\n' ' ') Resolvé CADA línea viva de una de estas dos formas, y ninguna otra: (a) si el contrato o tus decisiones piden esa conducta, agregá en el archivo de test de la tarea la aserción que la verifica (sin borrar las que hay); (b) si no la piden, agregá en «## Decisiones del arquitecto» la línea «- Sobra: <archivo>:<línea> \`<la sentencia, copiada del gate>\` — <por qué el contrato no la pide>», y el ejecutor la va a poder sacar. El número de línea cambia de una implementación a otra: lo que identifica la línea es la sentencia, así que copiala siempre. Reescribir sólo la implementación de referencia no resuelve nada: el test y el enunciado quedan iguales y la tarea sigue roja. "
      PEDIDO_DEL_AGENTE="${PEDIDO_VUELTA}${MOTIVO_TESTS:+Un intento anterior tuyo falló la validación así: $MOTIVO_TESTS. ${DETALLE_TESTS:+El chequeo dijo exactamente esto: $(printf '%s' "$DETALLE_TESTS" | head -45 | cut -c1-200 | tr '\n' ' ') }No repitas ese camino. }Sos el arquitecto. Escribí los TESTS DE ACEPTACIÓN de la tarea $id (\`$ENUNCIADO_WT\`) antes de que exista su implementación: esta corrida es la que CREA los tests, y otro agente, un modelo chico, va a implementar contra tus tests sin poder cambiarlos.
1. Leé el enunciado entero, AGENTS.md, el código y los tests. Si el enunciado deja algo ambiguo que un implementador podría resolver de dos formas, DECIDILO: agregá al final de \`$ENUNCIADO_WT\` una sección «## Decisiones del arquitecto» con cada decisión en una línea, y testeala. No cambies el texto que ya tiene el enunciado: sólo agregás al final. No repitas ahí cabeceras del enunciado (\`# T…\`, \`**Estado:**\`, \`**Depende de:**\`, \`**Archivos que podés tocar:**\`, \`## Tests\`). Una decisión precisa el contrato, no lo recorta: nada de «fuera de alcance» ni «no se verifica en esta tarea». No dejes requisitos sin verificar por ambiguos.
2. Escribí $ruta con el agrupador $clase ($(como_se_declara "$BASE" "$clase")). Verificá cada ítem del contrato y de tus decisiones; cada test cita en su docstring el ítem. No exijas nada que ni el enunciado ni tus decisiones fijen (nombres internos, atributos, textos no dados). Tests sin cuelgues: timeouts y cierre de servidores. Tu test tiene que FALLAR con el código de hoy.${ORACULO_ESTADOS_TXT}
3. Escribí una implementación de referencia en $ARCHIVOS_TAREA que pase tus tests y DEJALA ESCRITA al terminar: el método corre tus tests contra ella para aceptarlos, y después la descarta él. Si la borrás, tus tests se rechazan. No toques otros archivos.
4. Si un test de una tarea ANTERIOR contradice este enunciado (fija algo que esta tarea cambia a propósito), corregí ese assert en su archivo, sin borrar métodos, y anotá en tus decisiones el archivo y por qué. Nunca para tapar un bug de tu referencia. El implementador va a seguir tus DECISIONES, no tu referencia: un assert viejo que exige una estructura que tus decisiones reemplazan también es obsoleto aunque tu referencia lo cumpla, así que corregilo igual.
5. Corré 'bash scripts/correr-suite.sh $ruta::$clase' y 'bash scripts/correr-suite.sh'. Los tests de otras tareas de esta etapa pueden estar rojos porque su implementación todavía no existe; lo que no puede aparecer con tu referencia es una falla NUEVA.
No leas nada fuera de este directorio, y tampoco escribas fuera: OpenCode rechaza ese permiso y tu sesión termina sin entregar. Para probar algo, usá tu referencia y la suite del paso 5. Escribí $ruta temprano —una primera versión apenas entendiste el contrato— y mejorala después: una sesión que se corta antes de escribir no entrega nada.${ITEMS_C:+
El contrato tiene estos ítems, numerados:
$ITEMS_C
Cada ítem tiene que tener al menos un test que lo verifique de verdad, y cada test cita en su docstring el ítem que verifica, por ejemplo [C2]. Ningún ítem queda sin test: si uno parece necesitar un archivo que no podés tocar, mirá si el código que ya existe lo cumple y testealo igual.}"
      if [ "${AUTONOMO_LOCAL:-0}" = "1" ]; then
        PEDIDO_DEL_AGENTE="$(pedido_con_enunciado "$PEDIDO_DEL_AGENTE" "$ENUNCIADO_WT")" || exit 1
      fi
      printf '%s' "$PEDIDO_DEL_AGENTE" > "$wt/.pedido.txt" 2>/dev/null || true
      # [C2] Como en `ta-tarea.sh`: sólo el reloj de avance. `claude -p` no escribe nada hasta
      # terminar, así que el vigilante de inactividad lo cortaría pensando.
      unset LOG_VIGILADO
      ARCHIVO_CORTE="$log.corte"; rm -f "$ARCHIVO_CORTE"
      if [ "$ARQ_MOTOR" = "opencode" ]; then
        AVANCE_EN=. con_limite "${LIMITE_ARQ:-$SIN_AVANCE_S}" \
          env ${ARQ_OPENCODE_CONFIG:+OPENCODE_CONFIG="$ARQ_OPENCODE_CONFIG"} opencode run --agent build \
          --model "$MODELO_ARQ" "$PEDIDO_DEL_AGENTE" 2>&1 < /dev/null
        rc_arq=$?
        # LA MISMA SESIÓN, NO UNA NUEVA. Con `opencode run`, una respuesta que es sólo texto
        # cierra la sesión: el modelo anuncia «ahora escribo el test» y el turno se termina.
        # Medido el 2026-12-21 en T05 con dos modelos (Nemotron 120B y Qwen 35B), cinco
        # intentos: leían todo y terminaban sin escribir, y cada reintento volvía a leer todo
        # de cero. Si salió bien y el archivo no declara el grupo, se le dice «seguí» en SU
        # sesión (`--continue`; las sesiones viven en XDG_DATA_HOME, una por worktree), que ya
        # tiene leído lo que necesita. No con un IMPOSIBLE declarado, ni después de un corte.
        seguir=0
        _enun_rel="tareas/${archivo##*/}"
        _rutas_ref="$(printf '%s\n' "$ARCHIVOS_TAREA" | rutas_de_la_lista)"
        while [ "$rc_arq" = 0 ] && [ "$seguir" -lt "${SEGUIMIENTOS_ARQ:-2}" ] \
              && ! arquitecto_entrego "$wt/$PROYECTO" "$ruta" "$clase" "$_enun_rel" "$_rutas_ref" \
              && ! grep -qE '^ *IMPOSIBLE:' "$log" 2>/dev/null; do
          seguir=$((seguir+1))
          if [ "$VUELTA" = 1 ] && declara_grupo "$wt/$PROYECTO" "$wt/$PROYECTO/$ruta" "$clase" \
             && ! vuelta_cambio_el_oraculo "$wt/$PROYECTO" "$ruta" "$_enun_rel"; then
            echo "  ↻ seguimiento $seguir: la sesión terminó sin cambiar $ruta ni anotar «- Sobra:»; sigue la MISMA sesión"
            _sigue="Seguí con la vuelta de la tarea $id: tu sesión terminó sin cambiar $ruta y sin agregar ninguna línea «- Sobra:» en «## Decisiones del arquitecto» de $_enun_rel, así que los mutantes siguen vivos. No vuelvas a leer lo que ya leíste. AHORA, por cada línea viva del pedido: agregá en $ruta la aserción que la verifica (con la herramienta edit), o anotá «- Sobra: <archivo>:<línea> \`<la sentencia>\` — <por qué el contrato no la pide>» al final de $_enun_rel. Dejá también escrita tu implementación de referencia en $ARCHIVOS_TAREA: el método valida con ella y la descarta después. Al final corré la suite como dice el pedido."
          elif declara_grupo "$wt/$PROYECTO" "$wt/$PROYECTO/$ruta" "$clase" \
             && ! hay_referencia "$wt/$PROYECTO" "$ruta" "$_rutas_ref"; then
            echo "  ↻ seguimiento $seguir: la sesión terminó sin dejar la implementación de referencia; sigue la MISMA sesión"
            _sigue="Seguí con la tarea $id: tu test está, pero falta tu implementación de referencia en $ARCHIVOS_TAREA. El método corre tus tests contra ella para aceptarlos y después la descarta él: tiene que quedar escrita cuando termines. Escribila AHORA con la herramienta write (si la borraste, volvé a escribirla), corré la suite como dice el pedido y NO la borres."
          else
            echo "  ↻ seguimiento $seguir: la sesión terminó sin escribir $ruta; sigue la MISMA sesión"
            _sigue="Seguí con la tarea $id: tu sesión terminó y $ruta todavía no existe o no declara $clase. No vuelvas a leer lo que ya leíste. Escribilo AHORA con la herramienta write (una primera versión que verifique el contrato), después la referencia, y corré la suite como dice el pedido."
          fi
          AVANCE_EN=. con_limite "${LIMITE_SEGUIMIENTO_ARQ:-$SIN_AVANCE_S}" \
            env ${ARQ_OPENCODE_CONFIG:+OPENCODE_CONFIG="$ARQ_OPENCODE_CONFIG"} opencode run --continue \
            --agent build --model "$MODELO_ARQ" \
            "$_sigue" 2>&1 < /dev/null
          rc_arq=$?
        done
        exit "$rc_arq"
      else
        # Las herramientas de `ta-tarea.sh` y además la suite del proyecto, que el pedido manda
        # correr: con sólo `Bash(python3:*)` el modo no interactivo le negaría ese comando.
        AVANCE_EN=. con_limite "${LIMITE_ARQ:-$SIN_AVANCE_S}" claude -p "$PEDIDO_DEL_AGENTE" \
          --model "$MODELO_ARQ" --permission-mode acceptEdits \
          --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3:*)" "Bash(ls:*)" \
          "Bash(bash scripts/correr-suite.sh:*)" 2>&1 < /dev/null
      fi
      exit $?
    fi
    printf '%s' "$PEDIDO_DEL_AGENTE" > "$wt/.pedido.txt" 2>/dev/null || true
    COMO=(--agent "$AGENTE")
    [ -n "${MODELO_TESTS:-}" ] && COMO+=(--model "$(modelo_con_proveedor "$MODELO_TESTS")")
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run "${COMO[@]}" \
      "$PEDIDO_DEL_AGENTE" 2>&1 < /dev/null
  ) >> "$log" 2>&1
  RC_AGENTE=$?
  SEGUNDOS_DEL_INTENTO=$(( $(date +%s) - _t0 ))
  registrar_defectos "$log" arquitecto "${id:-}"

  cd "$wt/$PROYECTO" || break
  fallos=0
  # Los rojos de ESTE intento, vacíos al empezar: acumularlos entre intentos haría que todo
  # pareciera repetido y el ciclo cortaría en el segundo, siempre.
  ROJOS_DEL_INTENTO=""
  # T33. El detalle tampoco: `malo` sólo lo pisa si recibe uno, así que un rojo sin detalle
  # heredaba el del intento anterior. Medido en control-k2 de T04: un rechazo por mutación
  # llegó al agente con el texto «HUECO del plan» de otro rojo, de otro intento.
  DETALLE_TESTS=""
  DIMS=""
  PASO=""
  CORTE_DEL_INTENTO=""
  # 142 = SIGALRM: el agente no respondió en el límite. Es un intento fallido con motivo
  # propio y reintentable, no un test malo: pasó que `opencode run` se quedó 31 minutos con
  # el log en 0 bytes mientras la API del modelo respondía en 3 segundos.
  paso respuesta_del_agente
  if [ "${RC_AGENTE:-0}" = "142" ]; then
    _corte="$(motivo_del_corte "$log")"; CORTE_DEL_INTENTO="$_corte"
    # Un corte por LÍMITE TOTAL con el test ya escrito no es un intento sin entrega. Medido en
    # T04 de clasificados-v2 (2026-12-24): dos intentos dejaron el test y la referencia con la
    # suite en OK y se los cortó mientras seguían verificando por su cuenta; el arnés los tiró
    # sin mirarlos. Los chequeos de abajo no dependen de que el agente diga «terminé», así que
    # juzgan lo que quedó. Si reprueba, el motivo es el del chequeo, que dice más que el corte;
    # y el corte se sigue contando contra CORTES_TOTAL_MAX en la rama del 142.
    case "$_corte" in
      "límite total"*)
        if [ "$AUTOR_TESTS" = "arquitecto" ] && [ -f "$ruta" ] \
           && declara_grupo "$wt/$PROYECTO" "$ruta" "$clase"; then
          echo "  · el agente se cortó por $_corte, pero dejó $ruta declarando $clase: lo juzgan los chequeos"
        else
          malo "el agente no respondió: $_corte"
        fi ;;
      *) malo "el agente no respondió: $_corte" ;;
    esac
  fi
  # Y los errores de PLATAFORMA, con el mismo detector que usa `correr-tarea.sh`. Esta etapa
  # no lo llamaba —`error_del_agente` aparecía 2 veces en su hermana y 0 acá—, así que un
  # `{"message":"memory_session_expired","type":"api_error"}` se informaba como
  # «✗ no escribió backend/tests/X.py declarando TestX»: cierto en la letra y falso en el
  # sujeto. La tarea gastaba un reintento por una falla que no era suya, y el registro
  # anotaba un rojo del modelo.
  #
  # Medido el 2026-10-21 en T05a: el agente venía leyendo archivos con normalidad y la API
  # le cortó la sesión. Es la misma familia que mató T11 y T20 el 2026-10-19 con
  # `memory_delivery_unavailable`, y el detector ya reconoce el sobre `api_error` completo
  # —no una lista de mensajes— justo por eso. Séptima vez en el día que el arreglo vive en
  # un hermano y no en el otro.
  ERROR_PLAT="$(error_del_agente "$log")"
  # `claude -p` no pinta sus errores como opencode: la regla es la de `ta-tarea.sh` —si no llegó
  # a escribir el test y el log trae una caída de la API, se repite sin contarlo—.
  if [ "$AUTOR_TESTS" = "arquitecto" ] && [ -z "$ERROR_PLAT" ] && [ ! -f "$wt/$PROYECTO/$ruta" ]; then
    ERROR_PLAT="$(grep -oE "$PATRON_CORTE_PLATAFORMA" "$log" 2>/dev/null | head -1)"
  fi
  # Y el log PROPIO de opencode, que no sale por la consola. Tanda 15, ola 1, U1, T05: la API
  # devolvió `Too Many Requests`, opencode lo anotó en `$XDG_DATA_HOME/opencode/log/` y salió
  # sin escribir nada y sin decir nada; el gate lo informó como [C5v] «no cambiaste el test»
  # dos veces, hasta el punto muerto. Sólo cuenta si el intento no cambió NADA: un agente que
  # trabajó y además se cruzó con un error no se vuelve plataforma por eso.
  if [ "$AUTOR_TESTS" = "arquitecto" ] && [ "$ARQ_MOTOR" = "opencode" ] && [ -z "$ERROR_PLAT" ] \
     && [ "${RC_AGENTE:-0}" != "142" ] && git diff --quiet HEAD 2>/dev/null \
     && [ -z "$(git ls-files --others --exclude-standard 2>/dev/null | grep -vE '(^|/)\.')" ]; then
    ERROR_PLAT="$(grep -aoE 'AI_APICallError: [^"]*' "$wt/.opencode-data/opencode/log/opencode.log" 2>/dev/null | tail -1)"
  fi
  paso plataforma
  if [ -n "$ERROR_PLAT" ] && [ "$fallos" = "0" ]; then
    # Un permiso denegado NO es la plataforma y NO se reintenta: el permiso no cambia solo,
    # así que cada reintento vuelve a morir en la misma herramienta y además suma al
    # denominador con el que informamos la salud de la plataforma. Ver `error_del_agente`.
    case "$ERROR_PLAT" in
      "permiso denegado por el arnés"*)
        malo "$ERROR_PLAT"
        PERMISO_DENEGADO=1
        ;;
      *)
        malo "la plataforma cortó el intento: $ERROR_PLAT"
        PLATAFORMA_CORTO=1
        # La cuota agotada no se renueva en 60 s: es la misma regla que correr-plan.sh, que
        # estaba escrita en un hermano y no en éste (auditoría del juez, 2026-12-21).
        if cuota_agotada "$ERROR_PLAT"; then CUOTA_AGOTADA=1; fi
        ;;
    esac
  fi
  # Otra vez, porque el agente pudo CREAR el manifiesto: T30 escribe el package.json con
  # vitest, y recién ahora se sabe que hace falta instalarlo.
  bash "$AQUI/preparar-entorno.sh" "$wt/$PROYECTO" >> "$log" 2>&1

  # 0. Alcance. Va PRIMERO porque sin esto el chequeo 1 miente: si el agente implementó la
  # feature en el archivo real, el test pasa y el gate concluye "el test no prueba nada",
  # que es el diagnóstico equivocado. Nos pasó en la primera corrida.
  # Los permitidos salen del archivo de tarea, igual que en el gate: una lista escrita acá
  # a mano queda vieja en cuanto el plan crece.
  # Las rutas declaradas, tal cual: archivos y directorios. El patrón es genérico porque
  # una lista de extensiones escrita a mano envejece con el primer stack nuevo.
  # El mismo lector que el gate (`rutas_de_la_lista`, en _comun.sh): antes había un patrón
  # propio que perdía `.gitignore` y cualquier archivo sin extensión. El punto se escapa: sin
  # eso `.gitignore` permitía también `xgitignore`.
  RUTAS_OK="$(sed -n 's/^\*\*Archivos que podés tocar:\*\* *//p' "tareas/$(basename "$archivo")" \
              | rutas_de_la_lista)"
  PERMITIDOS="$(echo "$RUTAS_OK" | grep . | sed 's#[.]#\\.#g; s#/$#/.*#; s#^#^#; s#$#$#' | tr '\n' '|' | sed 's/|$//')"
  # Un `__init__.py` nuevo y vacío que la tarea no declara no es una entrega ni un HUECO del plan:
  # es costumbre. Se saca antes de validar, así el test se prueba en las condiciones en que lo va
  # a recibir el ejecutor. Si de verdad hiciera falta, la suite lo dice en rojo. Rechazó un
  # intento en turnos y otro en gastos (2026-12-27). Con contenido, se juzga como cualquier otro.
  git ls-files --others --exclude-standard | grep -E '(^|/)__init__\.py$' | while IFS= read -r _f; do
    [ -n "$PERMITIDOS" ] && printf '%s\n' "$_f" | grep -qE "$PERMITIDOS" && continue
    grep -q '[^[:space:]]' "$_f" && continue
    rm -f "./$_f"; echo "  · saqué $_f: vacío y no declarado, el test se valida sin él"
  done
  # Lo que el agente tocó = lo que difiere ahora MENOS lo que ya difería antes de que corra.
  TOCADOS="$( { git diff --name-only --relative HEAD 2>/dev/null; git ls-files --others --exclude-standard; } \
              | sort -u | comm -23 - "$wt/.sucio-antes" 2>/dev/null \
              || { git diff --name-only --relative HEAD 2>/dev/null; git ls-files --others --exclude-standard; } )"
  # Ojo: `$$` en bash es el PID, no un `$` literal. Armar el patrón en una variable aparte
  # evita esa clase de error, que en un grep no falla: deja de matchear y todo queda "fuera".
  # El lock lo escribe nuestro `npm install` al preparar el entorno, no el agente.
  # `.pedido.txt` lo escribe EL ARNÉS, no el agente: es la entrada del par de entrenamiento y
  # se guarda en el worktree antes de lanzar. Sin perdonarlo acá, el chequeo de alcance se lo
  # cobra al agente —«tocó archivos que no le corresponden»— y la tarea llega a punto muerto
  # por un archivo que el modelo nunca vio. Medido el 2026-11-29 al agregarlo: ocho tests de
  # pipeline en rojo, y el mensaje acusaba al agente y hasta proponía declarar un HUECO del
  # plan. Es la SEXTA lista de infraestructura del método; las otras cinco las cruza
  # `test_lo_que_el_arnes_escribe_en_el_worktree_no_se_le_cobra_al_agente`.
  PATRON_OK="^($ruta|\.tests\.log|\.pedido\.txt|\.opencode-data/.*|([A-Za-z0-9_-]+/)?package-lock\.json)\$"
  [ -n "$PERMITIDOS" ] && PATRON_OK="$PATRON_OK|$PERMITIDOS"
  FUERA="$(echo "$TOCADOS" | grep -vE "$PATRON_OK" | grep . || true)"
  # [C4a] El arquitecto además escribe sus decisiones en el enunciado y puede corregir tests
  # de tareas anteriores: esos dos no son alcance, los juzga [C4b–d,g] más abajo. Un test
  # anterior es un archivo de test que no es el de esta tarea, por el nombre: se cuente o no
  # como «existente», [C4d] decide.
  ENUNCIADO_REL="tareas/${archivo##*/}"
  VIEJOS=""
  if [ "$AUTOR_TESTS" = "arquitecto" ]; then
    for _f in $TOCADOS; do
      [ "$_f" = "$ruta" ] && continue
      case "${_f##*/}" in
        test_*|*_test.*|*.test.*|*.spec.*) VIEJOS="$VIEJOS $_f" ;;
      esac
    done
    _resto=""
    for _f in $FUERA; do
      [ "$_f" = "$ENUNCIADO_REL" ] && continue
      case " $VIEJOS " in *" $_f "*) continue ;; esac
      _resto="$_resto$_f"$'\n'
    done
    FUERA="$(printf '%s' "$_resto" | grep . || true)"
  fi
  paso alcance
  # El .gitignore que se commitea con el test no puede esconder lo que la tarea entrega: el
  # ejecutor tampoco podría entregarlo (ver `entregables_escondidos`).
  ESCONDIDOS="$(printf '%s\n%s\n' "$ruta" "$RUTAS_OK" | entregables_escondidos)"
  if [ -n "$ESCONDIDOS" ]; then
    malo "el .gitignore esconde archivos que esta tarea entrega: git no los commitearía, y el ejecutor tampoco podría entregarlos" \
         "$(printf '%s\n' "$ESCONDIDOS" | head -3 | tr '\n' ';')"
    printf '%s\n' "$ESCONDIDOS" | sed 's/^/     → /'
    echo "     Acotá el patrón a lo que querías ignorar (p. ej. «/datos/» en la raíz, no «datos/» en cualquier lado)."
  fi
  if [ -n "$FUERA" ]; then
    # CREADO o MODIFICADO, y no es un detalle de presentación: decide QUIÉN es el acusado.
    #
    # Medido en T16 el 2026-11-22. El veredicto decía «tocó archivos que no le corresponden:
    # backend/app/datos/favorites.py backend/app/datos/users.py» y era verdad, pero el
    # ejecutor no estaba desobedeciendo: la reescritura del arquitecto le había agregado al
    # contrato «si el usuario no existe, devuelve 404» y una lista de objetos con las claves
    # `id, ad_id, favorited, status`. En el tronco NO existe `datos/users.py` y
    # `get_user_favorites` devuelve `list[int]`. O sea: el contrato pedía algo que no se
    # puede cumplir con el único archivo que la tarea declara en «Archivos que podés tocar».
    # El ejecutor hizo lo único que podía y lo confesó por escrito —«Función dummy para
    # satisfacer el test»—.
    #
    # Ese veredicto vuelve al arquitecto (`conservar_veredicto` → `replanificar.sh`), y con
    # el texto viejo lo que leía era «el ejecutor tocó lo que no debía». La respuesta
    # razonable a eso es apretar «Prohibido tocar», no sacar el requisito imposible: el
    # enunciado queda igual de incumplible y la tarea se traba para siempre. Es el defecto
    # que este repo ya tiene escrito tres veces —«la categoría en vez del dato»— pero peor,
    # porque además acusa al imputado equivocado.
    #
    # El prompt del replan YA tiene la regla (3): si la tarea necesita algo que ninguna
    # tarea del plan entrega, hay que decir HUECO en vez de inventarlo. Nadie se la estaba
    # disparando porque el veredicto no traía el dato que la activa. Un archivo que no
    # existe en HEAD y hubo que crear ES ese dato, y `git cat-file -e` lo decide: un comando,
    # no una interpretación.
    FUERA_NUEVOS=""; FUERA_VIEJOS=""
    for _f in $FUERA; do
      if git cat-file -e "HEAD:./$_f" 2>/dev/null; then
        FUERA_VIEJOS="$FUERA_VIEJOS $_f"
      else
        FUERA_NUEVOS="$FUERA_NUEVOS $_f"
      fi
    done
    _porque=""
    [ -n "$FUERA_NUEVOS" ] && _porque="HUECO del plan:$FUERA_NUEVOS no existe(n) en el tronco y ninguna tarea del plan los entrega, así que para cumplir el contrato de ESTA tarea hubo que crearlos. El defecto es del enunciado, no del que lo intentó: el contrato exige algo que no se puede cumplir con los archivos que la tarea declara en «Archivos que podés tocar». Se arregla declarando el HUECO o ajustando el contrato a lo que el tronco ya entrega, NO agregando otra prohibición. "
    [ -n "$FUERA_VIEJOS" ] && _porque="$_porque""Existen en el tronco:$FUERA_VIEJOS. El contrato de esta tarea les exige una forma que todavía no dan. O se declaran en «Archivos que podés tocar», o el contrato se ajusta a lo que ya entregan, o es un HUECO de la tarea que debía entregarlos. "
    malo "tocó archivos que no le corresponden a esta etapa:$(echo " $FUERA" | tr '\n' ' ')" \
         "$_porque"
    echo "     Puede tocar los archivos de la tarea y su archivo de test. Nada más."
    printf '     %s\n' "$_porque" | fold -s -w 92 | sed '2,$s/^/     /'
  else
    echo "  ✓ sólo tocó el test y los archivos de la tarea"
    dim alcance ✓
  fi

  # ── [C5v] LA VUELTA POR MUTANTES TIENE QUE CAMBIAR EL ORÁCULO.
  #
  # El pedido de la vuelta dice que reescribir sólo la referencia no resuelve nada. Igual, un
  # intento que hacía sólo eso pasaba todos los chequeos —el test es el del tronco, ya
  # validado—, se aceptaba, y recién al commitear aparecía «el oráculo quedó idéntico»: la
  # tarea quedaba roja sin gastar los otros intentos. Medido dos veces con Ultra: tanda 11,
  # ola 3, T07a, y tanda 12, ola 1, U2, T06a, donde el único archivo del parche fue
  # `src/vistas.py`. Como rojo del intento, el arquitecto recibe por qué y vuelve a probar.
  # Sólo si el test ya está en el tronco: uno nuevo no tiene contra qué ser idéntico.
  #
  # Del lado del enunciado, lo único que cuenta es una línea «- Sobra:» agregada. Cualquier
  # otro cambio no toca el oráculo: medido el 2026-12-14 (banco de la vuelta, caso C,
  # Lightning), una vuelta agregó «- Mutantes del gate resueltas: …» a las decisiones, sin
  # tocar el test, y pasaba porque el enunciado había cambiado.
  if [ "$VUELTA" = 1 ] && [ "$fallos" -eq 0 ] && git cat-file -e "HEAD:./$ruta" 2>/dev/null \
     && ! vuelta_cambio_el_oraculo . "$ruta" "$ENUNCIADO_REL"; then
    malo "en esta vuelta no cambiaste ni $ruta ni agregaste ninguna línea «- Sobra:» en «## Decisiones del arquitecto» de $ENUNCIADO_REL (otra nota ahí no cambia el oráculo), así que los mutantes siguen vivos: por cada línea viva, agregá en $ruta la aserción que la verifica, o anotá «- Sobra: <archivo>:<línea> — <por qué>» en esa sección. Cambiar la implementación de referencia no cuenta"
  fi

  # ── [C4b–d,g] Las reglas del oráculo del arquitecto, las de `validar_oraculo` en
  # `ta-tarea.sh`. El enunciado de referencia es el de HEAD: el que el plan escribió.
  if [ "$AUTOR_TESTS" = "arquitecto" ] && [ "$fallos" -eq 0 ]; then
    paso enunciado
    _orig="$(mktemp)"
    git show "HEAD:./$ENUNCIADO_REL" > "$_orig" 2>/dev/null
    _n="$(wc -c < "$_orig" | tr -d ' ')"
    # Una sección «## Decisiones del arquitecto» insertada en el MEDIO, con el texto del plan
    # intacto alrededor, no cambia el enunciado: está en el lugar equivocado. El método la
    # mueve al final y sigue. Medido en el banco de arquitectos (Laguna, k2): el rojo de abajo
    # la rechazaba como texto cambiado y el modelo repetía el mismo lugar hasta el punto muerto.
    # Sólo eso se mueve: si además cambió una línea del plan, sacar el bloque no devuelve el
    # original y el rojo sigue (el par en test_autor_arquitecto.py).
    if [ -f "$ENUNCIADO_REL" ] && ! head -c "$_n" "$ENUNCIADO_REL" | cmp -s - "$_orig" \
       && python3 "$AQUI/_tests_del_plan.py" decisiones-al-final "$_orig" "$ENUNCIADO_REL"; then
      echo "  ↻ las decisiones estaban en el medio del enunciado: las moví al final, el texto del plan no cambió"
    fi
    # [C4b] El enunciado es del plan: sólo crece al final.
    if [ ! -f "$ENUNCIADO_REL" ] || ! head -c "$_n" "$ENUNCIADO_REL" | cmp -s - "$_orig"; then
      malo "cambiaste el texto de $ENUNCIADO_REL: el enunciado es del plan; tus decisiones van sólo al final, en «## Decisiones del arquitecto»"
    else
      _agregado="$(tail -c "+$((_n + 1))" "$ENUNCIADO_REL")"
      _decisiones="$(sed -n '/^## Decisiones del arquitecto/,$p' "$ENUNCIADO_REL")"
      # [C4c] Una decisión precisa el contrato, no lo recorta. Las fórmulas son las medidas el
      # 2026-12-09 sobre las 88 tareas con decisiones (ta-tarea.sh).
      _recorte="$(printf '%s\n' "$_decisiones" \
        | grep -iE 'fuera de(l| este)? ?alcance|no se puede cumplir|no se verifica en esta tarea' | head -1 | cut -c1-200)"
      # [C4g] Una cabecera que el gate cuenta, repetida en lo agregado, el paso 0 la lee como
      # un documento duplicado.
      _cabecera="$(printf '%s\n' "$_agregado" \
        | grep -E '^# T|^\*\*Estado:|^\*\*Depende de:|^\*\*Archivos que podés tocar:|^## Tests' | head -1)"
      if [ -n "$_recorte" ]; then
        paso decisiones
        malo "una decisión deja parte del contrato sin cumplir («${_recorte}»)" \
             "Las decisiones precisan el contrato, no lo recortan: si una cláusula parece necesitar un archivo que no podés tocar, mirá si el código que ya existe la cumple (y testeala) o cumplila desde los archivos de la tarea; verificala igual."
      elif [ -n "$_cabecera" ]; then
        paso decisiones
        malo "lo que agregaste al enunciado repite una cabecera («${_cabecera}»): el gate lo leería como un enunciado duplicado"
      else
        dim enunciado ✓
      fi
      # [C4d] Un test anterior corregido: existía, no pierde métodos, y está anotado.
      _sin_anotar=""
      for _f in $VIEJOS; do
        paso tests_anteriores
        # Un test anterior es el test DECLARADO de otra tarea en la tabla de tests del plan, no
        # cualquier archivo con nombre de test: un módulo de producción `test_*.py` entraba por
        # el nombre y viajaba al tronco (revisión G2 de Codex).
        # El test de ESTA tarea en otra carpeta: mismo nombre, otra ruta. Decir dónde va; «no es
        # el test de ninguna tarea» no lo decía (banco de arquitectos, Nano k2, en la raíz).
        if [ "${_f##*/}" = "${ruta##*/}" ]; then
          malo "escribiste el test de esta tarea en $_f: va en $ruta, con esa ruta desde la raíz del proyecto"
          break
        fi
        if ! python3 "$AQUI/_tests_del_plan.py" declarado "$BASE/PLAN.md" "$_f"; then
          malo "tocaste $_f, que no es el test de ninguna tarea del plan: sólo podés corregir tests declarados en la tabla de tests de PLAN.md"
          break
        fi
        if ! git cat-file -e "HEAD:./$_f" 2>/dev/null; then
          malo "agregaste $_f: sólo podés escribir $ruta y corregir tests que ya están en el tronco"
          break
        fi
        _antes="$(git show "HEAD:./$_f" | grep -cE '^[[:space:]]*(async[[:space:]]+)?def test|^[[:space:]]*(it|test)\(')"
        _ahora="$(grep -cE '^[[:space:]]*(async[[:space:]]+)?def test|^[[:space:]]*(it|test)\(' "$_f" 2>/dev/null)"
        if [ "${_ahora:-0}" -lt "${_antes:-0}" ]; then
          malo "el test anterior $_f perdió métodos: se corrige lo que el enunciado nuevo contradice, no se borra"
          break
        fi
        # La anotación nombra el test por su ruta o, si en la tabla de tests del plan no hay otro
        # con el mismo nombre, por su nombre suelto: «Tests de T03 (`test_vistas.py`) …
        # actualizados» es una anotación, y se rechazaba hasta el punto muerto (tanda 8, ola 4,
        # UU). El juicio vive en `_tests_del_plan.py`: en `grep -E` no se podía escribir bien.
        # Fuera del worktree: un archivo ahí lo verían los chequeos de alcance.
        _dec_tmp="$(mktemp)"; printf '%s\n' "$_decisiones" > "$_dec_tmp"
        python3 "$AQUI/_tests_del_plan.py" anotado "$BASE/PLAN.md" "$_dec_tmp" "$_f"; _rc_anot=$?
        rm -f "$_dec_tmp"
        if [ "$_rc_anot" != 0 ]; then
          # Se juntan TODOS los que faltan y van en un solo rojo. Con `break` salía el primero, el
          # arquitecto lo anotaba, y el segundo se comía otro reintento: tanda 11, ola 2, UU llegó
          # al punto muerto anotando `test_vistas.py` cuando el rojo recién le nombró después
          # `test_web_avisos.py`, que había cambiado en el mismo intento.
          _sin_anotar="${_sin_anotar:+$_sin_anotar }$_f"
          continue
        fi
        echo "  ↻ corrigió $_f, anotado en sus decisiones"
      done
      if [ -n "${_sin_anotar:-}" ]; then
        # La línea literal va en el motivo, que el reintento le pasa al arquitecto: en la tanda 9
        # y el banco de arquitectos, cinco modelos repitieron este rojo con el motivo a la vista.
        _lineas=""; _nombres=""
        for _f in $_sin_anotar; do
          _nombres="${_nombres:+$_nombres, }$_f"
          _lineas="$_lineas «- Corregí \`$_f\`: <qué assert cambió y qué parte de este enunciado lo contradice>»"
        done
        malo "cambiaste $_nombres sin anotarlo en «## Decisiones del arquitecto» de $ENUNCIADO_REL. Agregá en esa sección una línea por archivo:$_lineas"
      fi
      _sin_anotar=""
    fi
    rm -f "$_orig"
    # Desde acá los cruces contra el enunciado leen el del worktree: lo que el test obliga puede
    # estar declarado en las decisiones, y eso también es contrato. Su prefijo es el original.
    archivo="$wt/$PROYECTO/$ENUNCIADO_REL"
  fi

  # Cómo se declara "la clase" depende del lenguaje. Esto exigía `class X` siempre, así que
  # ningún test de vitest podía pasar: en TypeScript el agrupador es `describe('X', ...)`.
  # Es la tercera vez hoy que aparece la misma forma —el método sabe de Python y supone que
  # todo es Python—, así que la condición se declara por extensión y no se adivina.
  # Cómo se declara "la clase" lo decide `declara_grupo` (arriba): la forma del corredor si la
  # declara, y si no la tabla por extensión de siempre.
  DECLARA_RE="$(regex_del_grupo "$wt/$PROYECTO" "$clase")"
  # Los imports, antes de correr nada. Un paquete que el proyecto no declara se tiene que
  # diagnosticar como eso: el agente de T04 usó `passlib` donde el plan cerró `hashlib.scrypt`
  # y el método lo informó como «el test no pasa ni con la implementación del propio agente»,
  # que manda a mirar el test en vez del contrato.
  paso imports
  # Sin la referencia no existe ni el paquete que el test importa: ese motivo va primero.
  if [ "$fallos" -eq 0 ] && ! hay_referencia "$PWD" "$ruta" "$RUTAS_OK"; then
    malo "no escribió implementación: sin ella no se puede validar el test" \
         "Falta la referencia en $(echo $RUTAS_OK): tiene que quedar escrita al terminar, el método la descarta después."
  fi
  if [ "$fallos" -eq 0 ] && [ -f "$AQUI/_imports.py" ]; then
    PY_TOCADOS="$(echo "$TOCADOS" | grep -E '\.py$' | tr '\n' ' ')"
    if [ -n "$PY_TOCADOS" ]; then
      SAL_I="$("${PY_PROYECTO:-python3}" "$AQUI/_imports.py" ${PY_TOCADOS} 2>&1)"; RC_I=$?
      if [ "$RC_I" -eq 1 ]; then
        malo "$(echo "$SAL_I" | sed -n 's/^  ✗ //p' | head -1)"
      elif [ "$RC_I" -eq 2 ]; then
        # El 2 de `_imports.py` es «no hay archivos .py que cruzar — no pudo verificarse», y
        # acá se iba en SILENCIO: el cruce no corría y nadie se enteraba. Pasa cuando los
        # archivos que el agente tocó ya no están en disco (renombrados, borrados) o quedaron
        # bajo `.venv`. Lo encontró el test de la costura, aplicando la pregunta 4 del skill
        # `auditar-el-juez` a las piezas que la sesión anterior no había auditado.
        echo "$SAL_I" | sed 's/^/     /'
        echo "     · el cruce de imports no se verificó (ver arriba): no es del test"
      elif [ "$RC_I" -eq 3 ]; then
        # Callado era lo peor de las tres opciones: el cruce no corría y nadie se enteraba.
        # Y `malo` tampoco va: un intérprete viejo no mejora reintentando, así que gastaría
        # los intentos del agente por algo que no es del agente ni del test.
        echo "$SAL_I" | sed 's/^/     /'
        echo "     · el cruce de imports no se verificó (ver arriba): no es del test"
      fi
    fi
  fi

  # La aserción que no puede fallar con NINGUNA implementación. Los cinco pasos de abajo
  # comparan el test contra versiones del producto —sin la implementación, con ella, mutada,
  # vaciada— y por eso ninguno ve el test que no mira el producto en absoluto. Medido el
  # 2026-10-25: T26 tenía aceptado un `assert expected_hash ==
  # hashlib.sha256(password.encode()).hexdigest()` donde la línea de arriba definía
  # `expected_hash` con esa misma expresión. Pasó «falla sin la implementación» porque sus
  # compañeros de archivo importan el módulo y el import es lo que revienta. Es estático y
  # va antes de correr nada: no hace falta gastar tres pasadas de suite para saberlo.
  #
  # Falla CERRADO, y es a propósito. El fixture de la suite aprendió esto a los golpes: una
  # guarda `[ -f auxiliar ]` que saltea el chequeo cuando el auxiliar no está hace que el
  # paso no corra nunca y nadie se entere. Pasó con `_imports.py`, que quedó sin resolver en
  # todo proyecto de juguete de la historia; al hacerlo fallar cerrado se pusieron rojos 22
  # tests de golpe. Un chequeo que no pudo correr no es un chequeo que pasó.
  # El CONTRATO que el test obliga tiene que estar declarado en el enunciado. El chequeo de
  # columnas pregunta si el enunciado pide algo que el esquema no tiene; éste es el mismo
  # cruce en la otra dirección, y hace falta porque el test se acepta PRIMERO y después juzga
  # a toda implementación: lo que invente queda obligado para siempre.
  #
  # Medido el 2026-10-25 sobre los tests ya aceptados de clasificados: T20 obliga seis claves
  # que su enunciado no nombra y que no son columna de ninguna tabla —`other_user_id`,
  # `ultimo_mensaje`, `last_message`…— y T21 obliga `message_id` con un contrato que dice
  # sólo `-> dict`. Dos corridas de implementación de T20 fallaron adivinando ese mapeo.
  # El archivo de tarea es `$archivo`, que este script ya resolvió al empezar la tarea. Mi
  # primera versión usó una variable `ARCHIVO_TAREA` que no existe, y con la guarda `-n` el
  # chequeo no habría corrido NUNCA: falla abierto, que es el defecto que este método viene
  # cerrando todo el día. Si falta el auxiliar es rojo, por el mismo motivo que `_imports.py`.
  paso contrato
  if [ "$fallos" -eq 0 ] && [ -f "$ruta" ] && [ -f "$archivo" ]; then
    if [ ! -f "$AQUI/_contrato.py" ]; then
      malo "falta $AQUI/_contrato.py: no se puede cruzar el contrato del test con el enunciado"
    else
    SAL_C="$("${PY_PROYECTO:-python3}" "$AQUI/_contrato.py" "$ruta" "$archivo" . 2>&1)"
    RC_C=$?
    if [ "$RC_C" = "1" ]; then
      malo "el test obliga un contrato que el enunciado no declara" "$SAL_C"
      printf '%s\n' "$SAL_C" | sed 's/^  /     /'
    elif [ "$RC_C" != "0" ]; then
      # Rojo, no ⊘: «un chequeo que no pudo ejecutarse sigue dando rojo (rc=2)» es la regla de
      # este script (ver `declinado`), y este caso imprimía ⊘ sin sumar a `fallos`, así que el
      # test se aceptaba con el cruce sin hacer (revisión G2 de Codex, 2026-12-25).
      malo "no pude cruzar el contrato del test contra el enunciado y el esquema (rc=$RC_C): sin el cruce el test no se acepta" "$SAL_C"
      printf '%s\n' "$SAL_C" | sed 's/^  /     /'
    fi
    fi
  fi

  # T35. Cada ítem del contrato tiene un test que dice verificarlo. Va después del cruce de
  # contrato y antes de la mutación, que es cara: un ítem sin test no genera mutantes, así que
  # la mutación no lo ve nunca. Ver `_trazabilidad.py`.
  paso trazabilidad
  if [ "$fallos" -eq 0 ] && [ -f "$ruta" ] && [ -f "$archivo" ]; then
    if [ ! -f "$AQUI/_trazabilidad.py" ]; then
      malo "falta $AQUI/_trazabilidad.py: no se puede ver si el test cubre el contrato"
    else
      SAL_T="$(python3 "$AQUI/_trazabilidad.py" chequear "$archivo" "$ruta" 2>&1)"
      RC_T=$?
      if [ "$RC_T" = "1" ]; then
        # Los números van en el motivo: el detector de punto muerto compara motivos, y «le
        # faltaba C6» seguido de «le faltaba C4» es progreso, no el mismo rojo dos veces.
        malo "el test no cubre todos los ítems del contrato: $(printf '%s\n' "$SAL_T" | grep -o '^  \[C[0-9]*\]' | tr -d ' ' | tr '\n' ' ')" "$SAL_T"
        printf '%s\n' "$SAL_T" | sed 's/^/     /'
      elif [ "$RC_T" != "0" ]; then
        malo "no pude cruzar los ítems del contrato con el test" "$SAL_T"
      fi
    fi
  fi

  paso aserciones_pueden_fallar
  if [ "$fallos" -eq 0 ] && [ -f "$ruta" ]; then
    if [ ! -f "$AQUI/_aserciones.py" ]; then
      malo "falta $AQUI/_aserciones.py: no se puede revisar si las aserciones pueden fallar"
      echo "     Lo provee el método. Un chequeo que no pudo correr no es un chequeo que pasó."
    else
      SAL_A="$("${PY_PROYECTO:-python3}" "$AQUI/_aserciones.py" "$ruta" 2>&1)"; RC_A=$?
      if [ "$RC_A" = "1" ]; then
        malo "el test tiene aserciones que no pueden fallar con ninguna implementación" "$SAL_A"
        printf '%s\n' "$SAL_A" | sed 's/^  /     /'
      elif [ "$RC_A" = "3" ]; then
        declinado "las aserciones de este test no se verificaron: el analizador lee Python"
        printf '%s\n' "$SAL_A" | sed 's/^/     /'
      elif [ "$RC_A" != "0" ]; then
        malo "_aserciones.py no pudo correr (rc=$RC_A): el chequeo no se puede saltear"
        printf '%s\n' "$SAL_A" | sed 's/^/     /'
      fi
    fi
  fi

  # ¿El test parchea donde el patch va a pegar? Medido el 2026-10-27 con modelos de verdad:
  # los siete tests de una etapa parchearon el módulo donde el nombre se DEFINE, y el
  # enunciado pedía traerlo con `from`, que es justo lo que vuelve el patch inefectivo. Tres
  # de siete quedaron en punto muerto acusando al implementador, con la implementación
  # palabra por palabra igual al contrato; las otras cuatro pasaron DESOBEDECIENDO el
  # contrato. El veredicto quedó correlacionado al revés de lo correcto. Detalle y los tres
  # casos en que el patch sí pega: scripts/_mocks.py.
  paso objetivo_del_patch
  case "$ruta" in *.py) MIRA_MOCKS=1 ;; *) MIRA_MOCKS=0 ;; esac
  if [ "$fallos" -eq 0 ] && [ "$MIRA_MOCKS" = "1" ] && [ -f "$ruta" ]; then
    if [ ! -f "$AQUI/_mocks.py" ]; then
      malo "falta $AQUI/_mocks.py: no se puede revisar si los patch del test tienen efecto"
      echo "     Lo provee el método. Un chequeo que no pudo correr no es un chequeo que pasó."
    else
      # `--segun-enunciado`: la implementación que hay en el worktree AHORA es el borrador
      # del mismo agente que escribió el test —el método la descarta—, así que mirarla es
      # preguntarle al acusado. Está medido: así se colaba el test defectuoso. El único
      # compromiso sobre la implementación futura es el contrato.
      # `--corregir`: el objetivo del patch lo arregla el MÉTODO, en el primer intento, y
      # queda constancia. Medido el 2026-10-27 en tres brazos de 21 tareas: de los ocho tests
      # que este chequeo rechazó, los ocho eran correctos salvo esa ruta, y los tres brazos
      # se detuvieron en la misma etapa por eso. Decírselo al agente no sirve —tres canales
      # medidos, ninguno mueve el sesgo— así que rechazar sólo compra una corrida perdida.
      # Lo que se toca es una ruta de import, no un test: ninguna aserción, ningún valor
      # esperado, ningún nombre de caso. Los cinco pasos que preguntan si el test DISTINGUE
      # corren después, sobre el test corregido, y siguen pudiendo reprobarlo.
      # `--registro` apunta al TRONCO del proyecto y no al worktree: el worktree de un test
      # aceptado se borra, y con él se iba la constancia de las correcciones exitosas — 27
      # corregidas, 4 sobrevivientes en la corrida del 2026-10-28.
      # `CORREGIR_PATCH=1` lo prende; por omisión está APAGADO, y el motivo es medido, no
      # de gusto. Diseño 2x2 con dos corridas por celda, 21 tareas cada una, modelos de
      # verdad (MEDICION.md §13):
      #
      #                        contrato mudo   contrato que dice dónde parchear
      #   sin corregir              7                21  ·  21   (replicado)
      #   corrigiendo              14                 7
      #
      # Corregir sólo ayuda cuando el contrato es MALO (7 → 14) y arruina el caso bueno
      # (21 → 7). Con el contrato que declara la consecuencia de su propio import, el agente
      # acierta el patch casi siempre y, cuando no, lo arregla él en el reintento; si el
      # método se lo corrige antes, aparece el conflicto entre la ruta corregida —que sigue
      # al contrato— y el BORRADOR del agente, que puede traer el nombre de otra forma: 24
      # rechazos de «no pasa ni con la implementación del propio agente» en el brazo E.
      #
      # El arreglo de ese defecto es del PLANIFICADOR y está medido: que el contrato diga la
      # consecuencia del import que él mismo manda. Esto queda prendible porque su maquinaria
      # —la corrección, su constancia en tres lugares, el límite de tocar sólo la ruta— está
      # toda medida y con brazo nulo, y porque en proyectos cuyo contrato NO lo declare el
      # 7 → 14 es real.
      BANDERA_CORREGIR=""
      [ "${CORREGIR_PATCH:-0}" = "1" ] && BANDERA_CORREGIR="--corregir"
      SAL_K="$("${PY_PROYECTO:-python3}" "$AQUI/_mocks.py" --segun-enunciado $BANDERA_CORREGIR \
               --registro "$BASE/.metricas" "$ruta" "$archivo" . 2>&1)"; RC_K=$?
      if [ "$RC_K" = "1" ]; then
        malo "el test parchea un lugar donde el patch no va a tener efecto" "$SAL_K"
        printf '%s\n' "$SAL_K" | sed 's/^  /     /'
      elif [ "$RC_K" = "2" ]; then
        echo "  ⊘ no pude determinar si los patch del test tienen efecto"
        printf '%s\n' "$SAL_K" | sed 's/^  /     /'
        echo "     Si el enunciado no declara con qué import la implementación trae el nombre,"
        echo "     el test está apostando a una de tres formas. Eso lo decide quien planifica."
        # Y acá —y SÓLO acá— la corrección automática paga. Medido el 2026-10-28: con un
        # contrato que declara la consecuencia, corregir baja de 21 a 7 tareas cerradas; con
        # uno que NO la declara, sube de 7 a 14. Este ⊘ es exactamente la señal de que el
        # contrato no la declara, así que es el único lugar del método donde ofrecerla no es
        # una receta a ciegas. Caso real y no hipotético: en `ejemplo-clasificados` hay siete
        # tareas cuyo test mockea y ninguna lo declara.
        echo "     Mientras el contrato siga así, \`CORREGIR_PATCH=1\` hace que el método"
        echo "     corrija la ruta y deje constancia; con el contrato arreglado, NO conviene."
      elif [ "$RC_K" != "0" ]; then
        malo "_mocks.py no pudo correr (rc=$RC_K): el chequeo no se puede saltear"
        printf '%s\n' "$SAL_K" | sed 's/^/     /'
      else
        # El testigo también en verde, y no es cosmética: este chequeo dio verde durante una
        # corrida entera mirando la implementación equivocada, y lo que lo hacía invisible
        # era justamente no decir qué había mirado.
        #
        # Y el titular distingue «apuntaban bien» de «los corregí»: si el método reparó algo,
        # decir ✓ a secas sería atribuirle al agente un test que escribió mal.
        case "$SAL_K" in
          *"corregí el objetivo del patch"*)
            echo "  ✎ corregí el objetivo de algún patch — lo hizo el método, no el agente"
            # ✎ y no ✓: el dataset tiene que distinguir «el agente lo escribió bien» de «el
            # método lo arregló». Si las dos salieran ✓, un juez entrenado con esto aprendería
            # a aprobar tests que alguien tuvo que corregir.
            dim objetivo_del_patch ✎ ;;
          *) echo "  ✓ los patch del test apuntan donde el patch pega"; dim objetivo_del_patch ✓ ;;
        esac
        printf '%s\n' "$SAL_K" | sed 's/^  /     · /'
      fi
    fi
  fi

  paso archivo_y_clase
  if [ "$fallos" -eq 0 ] && ! declara_grupo "$wt/$PROYECTO" "$ruta" "$clase"; then
    # T30. «IMPOSIBLE: <motivo>» es la salida que AGENTS.md (regla 7) le ofrece al agente, y
    # `correr-tarea.sh` la trata como veredicto propio. Esta etapa no la leía: el 2026-12-04,
    # en la criba del autor de tests, Luna contestó «IMPOSIBLE: PLAN.md deja sin resolver la
    # categoría para filas existentes y el alcance prohíbe tocar tests/» —las dos cosas
    # ciertas— y el arnés informó «no escribió el test», lo reintentó con ese motivo y cerró
    # en punto muerto. Reintentar lo imposible es la presión que produce la trampa.
    IMPOSIBLE_DEL_AGENTE="$(motivo_imposible "$log" 2>/dev/null)"
    if [ -n "$IMPOSIBLE_DEL_AGENTE" ]; then
      DECLARO_IMPOSIBLE=1
      malo "el agente declaró la tarea imposible: ${IMPOSIBLE_DEL_AGENTE#IMPOSIBLE: }"
    else
      malo "no escribió $ruta declarando $clase"
      if [ -n "$DECLARA_RE" ]; then echo "     El corredor del proyecto declara el grupo con: $DECLARA_RE"
      else echo "     En .py se espera «class ${clase}»; en .test.ts, un describe con ese nombre."; fi
    fi
  fi

  # La validación del test, en tres pasos. Los archivos que la tarea declara son la
  # implementación: se revierten para comprobar que el test falla, se restauran para
  # comprobar que pasa, y se mutan para comprobar que el test distingue. La implementación
  # no se queda: el entregable es el test.
  # Cuando el paso que DISCRIMINA no pudo correr, el validador se queda con «falla sin la
  # implementación» y «pasa con ella», y los dos los satisface un test que sólo afirma que el
  # resultado existe. Medido el 2026-10-29 con verdad de terreno: el test degradado «flojo»
  # —`assertIsNotNone(responder1())`— FUE ACEPTADO en T01c, porque `return {"valor": ...}` no
  # tiene nada que mutar y el brazo nulo no lo cubre (un cuerpo vacío devuelve None, y la
  # no-nulidad distingue «algo» de «nada» de verdad). FPR 1 de 3 en ese grupo.
  #
  # Entonces acá, y SÓLO acá, se exige que alguna aserción fije un valor. No por omisión: un
  # test legítimo puede tener una aserción de existencia entre varias, y morder ahí es el
  # chequeo que castiga al honesto y se apaga a la semana.
  exigir_valor_sin_mutantes() {
    local sal rc
    sal="$(python3 "$AQUI/_aserciones.py" --exige-valor "$ruta" 2>&1)"; rc=$?
    printf '%s\n' "$sal"
    dim aserciones_fijan_valor "$([ "$rc" = "0" ] && echo ✓ || echo ✗)"
    paso aserciones_fijan_valor
    if [ "$rc" = "1" ]; then
      malo "sin mutantes que matar, el test sólo afirma que el resultado existe"
    elif [ "$rc" = "3" ]; then
      declinado "no se pudo juzgar la fuerza de la aserción: el analizador lee Python"
    elif [ "$rc" = "2" ]; then
      # El 2 es «no pude mirar», y acá no se puede leer como pase: estamos en la rama en que
      # el paso que discrimina YA no corrió, así que si este tampoco corre no queda nada
      # juzgando la fuerza de la aserción. Lo pidió la suite de este repo —«el que ramifica
      # en la falla también ramifica en el no pude»— y tenía razón: mi primera versión leía
      # el 1 y trataba el 2 como verde.
      malo "no pude verificar si alguna aserción fija un valor, y el paso de mutación tampoco corrió"
    fi
    return 0
  }

  if [ "$fallos" -eq 0 ]; then
    # La implementación es lo que la tarea declara, no lo que matchea $CODIGO. T03
    # entrega dos `.sql` en `backend/migraciones/`, que no está en CODIGO: el validador
    # no veía implementación y rechazaba el test del agente por algo que el agente hizo
    # bien. La autoridad es el archivo de tarea, igual que para el alcance.
    impl="$(echo "$TOCADOS" | grep -E "$PERMITIDOS" | grep -v "^$ruta$" || true)"
    # El comando es el del proyecto, no uno que armemos acá: `scripts/correr-suite.sh`
    # es el mismo que usa el gate para juzgar. Mientras cada uno tenía el suyo, diferían en
    # el cwd, el PYTHONPATH, el corredor y sus flags, y cada diferencia producía un test
    # imposible de pasar que esto informaba como "el test está mal".
    if [ ! -f scripts/correr-suite.sh ]; then
      echo "  ✗ $id: el proyecto no tiene scripts/correr-suite.sh, así que no hay una sola"
      echo "     forma de correr la suite. Copiala de plantillas/correr-suite.sh y adaptala."
      fallos=1
    fi
    prueba="bash scripts/correr-suite.sh \"$ruta::$clase\""
    # T37. Con límite: el 2026-12-05, en la tanda 6 del banco, un test de lightning levantó
    # el servidor y no lo apagó, y este paso esperó 75 minutos hasta que lo maté a mano. La
    # mutación ya cortaba por tiempo (un colgado cuenta como muerte); estos pasos no. Un
    # test que cuelga la suite es un test malo: el corte da el rojo que corresponde.
    # mutar.py muta Python. Para TypeScript no hay mutador: el paso se marca ⊘ y no cuenta
    # como pase (METODO.md P3).
    case "$ruta" in *.py) MUTABLE=1 ;; *) MUTABLE=0 ;; esac

    paso implementacion
    if [ "$fallos" -ne 0 ]; then :
    elif [ -z "$impl" ]; then
      malo "no escribió implementación: sin ella no se puede validar el test"
    else
      tmp="$(mktemp -d)"
      for f in $impl; do
        cp "$f" "$tmp/$(echo "$f" | tr / _)"
        git checkout HEAD -- "$f" 2>/dev/null || rm -f "$f"
      done
      # Cada pasada arranca con la base vacía. Sin esto, la segunda choca con lo que
      # insertó la primera y el veredicto se lo cobra al test: ver `limpiar_base_del_arbol`.
      limpiar_base_del_arbol "$wt"
      paso falla_sin_implementacion
      con_limite "${LIMITE_SUITE:-300}" bash -c "$prueba" >/dev/null 2>&1; RC_NULO=$?
      if [ "$RC_NULO" = 0 ]; then
        malo "el test PASA con el código de antes: no prueba nada"
      elif [ "$AUTOR_TESTS" = "arquitecto" ] && [ "$RC_NULO" != 1 ]; then
        # Con el arquitecto el brazo nulo es el ÚNICO «¿distingue?» (la mutación no corre), así
        # que sólo vale un rojo de verdad: 2 es «no corrió nada», 3 «falta el corredor», 142 «se
        # colgó», y ninguno dice que el test distinga (revisión G2 de Codex).
        malo "sin la implementación el test no dio rojo sino «no se pudo verificar» (correr-suite.sh salió $RC_NULO: 2 = no corrió ningún test, 3 = falta el corredor, 142 = se colgó)"
      else
        echo "  ✓ falla sin la implementación"
        dim falla_sin_implementacion ✓
      fi
      for f in $impl; do cp "$tmp/$(echo "$f" | tr / _)" "$f"; done
      rm -rf "$tmp"
      # Si esto limpió, la base arrancó VACÍA esta pasada, y entonces un choque de UNIQUE no
      # lo puede haber puesto otra corrida: lo puso el propio test. Es el dato que convierte
      # el ⊘ de abajo en un veredicto medido en vez de una atribución.
      limpiar_base_del_arbol "$wt" && BASE_VACIA_AL_EMPEZAR=1 || BASE_VACIA_AL_EMPEZAR=0
      if con_limite "${LIMITE_SUITE:-300}" bash -c "$prueba" >/dev/null 2>&1; then
        echo "  ✓ pasa con la implementación"
        dim pasa_con_implementacion ✓
        git add -A >/dev/null 2>&1
        git commit -q -m "impl+tests $id (worktree desechable)" >/dev/null 2>&1
        if [ "$AUTOR_TESTS" = "arquitecto" ]; then
          # [C4e] La suite ENTERA con la referencia, contra la línea base del worktree: los
          # tests hermanos de la etapa ya están rojos por diseño (tests-first), así que lo que
          # se exige es que no aparezca ninguna falla NUEVA. Un 2 o un 3 de correr-suite.sh es
          # «no pude verificar», y eso no es un pase.
          # [C4f] Y la mutación sobre la referencia NO corre: retirada como chequeo del oráculo
          # (METODO.md §P2). Con ella se va su respaldo, el brazo nulo archivo por archivo.
          paso suite_sin_fallas_nuevas
          limpiar_base_del_arbol "$wt"
          con_limite "${LIMITE_SUITE:-300}" bash scripts/correr-suite.sh >/dev/null 2>&1; RC_SUITE=$?
          if [ "$RC_SUITE" = "0" ]; then
            echo "  ✓ la suite entera pasa con la referencia"
            dim suite_sin_fallas_nuevas ✓
          elif [ "$RC_SUITE" = "1" ]; then
            limpiar_base_del_arbol "$wt"
            ACTUALES="$(con_limite "${LIMITE_SUITE:-300}" bash scripts/correr-suite.sh --fallas 2>/dev/null | grep . | sort -u)"
            NUEVAS="$(printf '%s\n' "$ACTUALES" | grep . | comm -23 - <(grep . "${TESTS_BASE_FUERA:-.tests-base}" 2>/dev/null | sort -u))"
            if [ -z "$ACTUALES" ]; then
              # Roja y sin una sola falla legible: el extractor no entiende este corredor, y una
              # lista vacía absolvería todo.
              malo "la suite está roja con tu referencia y «fallas» de correr-suite.sh no lista ninguna: no se puede comparar con la línea base"
            elif [ -n "$NUEVAS" ] && printf '%s\n' "$NUEVAS" | grep -qwF -- "$clase"; then
              # Medido el 2026-12-23 en clasificados-v2, T02: su test pasó SOLO (✓ de arriba) y
              # falló con la suite, porque el test de T01 hace `importlib.reload` del módulo que
              # el de T02 compara con `assertIs`. «Tu referencia rompe la suite» lo mandaba a
              # arreglar la referencia, dos veces, hasta el punto muerto: lo que está mal es
              # que el test depende de lo que otro test deja cambiado.
              # El recurso fijo es la otra mitad del acoplamiento. Medido el 2026-12-24 en
              # clasificados-v2, T04: el test de «sin argumento usa el 8000» ocupaba el 8000
              # real; solo lo encontraba libre y en la suite no. El mensaje nombraba sólo
              # estado que otro test deja cambiado, y el arquitecto no supo qué tocar.
              malo "con tu referencia la suite tiene fallas NUEVAS en TUS tests ($clase), que pasan solos: dependen de algo que otro test de la suite deja cambiado (un reload, sys.modules, un patch o un archivo sin deshacer, el orden) o de un recurso fijo que la suite comparte (un puerto, una ruta fuera de un directorio temporal, una variable de entorno). No es la referencia: hacé que no dependan de eso (comparar comportamiento en vez de identidad, armar el estado en setUp, puerto 0 o un directorio temporal; un valor por omisión se verifica sin ocupar el recurso real, por ejemplo con la firma o con lo que recibe quien lo usa). $(printf '%s' "$NUEVAS" | head -5 | tr '\n' ' ' | cut -c1-300)" "$NUEVAS"
            elif [ -n "$NUEVAS" ]; then
              malo "con tu referencia la suite tiene fallas NUEVAS: $(printf '%s' "$NUEVAS" | head -5 | tr '\n' ' ' | cut -c1-300)" "$NUEVAS"
            else
              echo "  ✓ la suite no tiene fallas nuevas con la referencia (las rojas ya lo eran en la línea base)"
              dim suite_sin_fallas_nuevas ✓
            fi
          else
            malo "la suite con la referencia no se pudo verificar (correr-suite.sh salió $RC_SUITE)"
          fi
        elif [ "$MUTABLE" != "1" ]; then
          echo "  ⊘ no hay mutador para «${ruta}»: el test pasa los dos primeros pasos y el"
          echo "     tercero (¿distingue?) no pudo verificarse. No es un pase."
          dim mutantes ⊘
          exigir_valor_sin_mutantes
        else
        # El CODIGO sale de lo que ESTA tarea declara, no de un default. Valía `src` y nadie
        # lo seteaba nunca: en un proyecto cuyo código vive en `backend/app` y `frontend/src`
        # el filtro de mutar.py no matcheaba un solo archivo, devolvía 0, y esto imprimía
        # «✓ los mutantes mueren» con la salida silenciada. Todo clasificados, siempre.
        CODIGO_TAREA="$(for f in $impl; do dirname "$f"; done | sort -u | paste -sd, -)"
        # UNA sola corrida de mutar.py, y su salida se usa para todo. Antes corría DOS veces
        # —una muda para el veredicto y otra para capturar el detalle— y la segunda quedó con
        # el `CODIGO` viejo cuando arreglé la primera: el detalle salía VACÍO. El reintento
        # recibía «sobreviven mutantes» sin un solo dato, dos veces, y T05a llegó a punto
        # muerto por eso. Dos invocaciones del mismo comando son dos cosas que pueden
        # divergir, y divergieron en el mismo bloque y en el mismo arreglo.
        #
        # Y mutar.py muta archivos del árbol y los restaura: correrlo una vez también es más
        # seguro que correrlo dos.
        SALIDA_MUT="$(BASE=HEAD~1 CODIGO="${CODIGO_TAREA:-$CODIGO}" SUITE="$prueba" DETALLE=todos \
                     SUITE_REGRESION="bash scripts/correr-suite.sh --fallas-estricto" \
                      python3 "$AQUI/mutar.py" 2>&1)"
        RC_MUT=$?
        if [ "$RC_MUT" = "0" ] && printf '%s\n' "$SALIDA_MUT" | grep -q 'lo mata '; then
          # Algunos los mató un test que ya pasaba, no este oráculo: se dice cuál (revisión G2).
          echo "  ✓ los mutantes mueren: el test distingue, o los mata un test que ya pasaba"
          printf '%s\n' "$SALIDA_MUT" | grep 'lo mata ' | sed 's/^ */     /'
          dim mutantes ✓
        elif [ "$RC_MUT" = "0" ]; then
          echo "  ✓ los mutantes mueren: el test distingue"
          dim mutantes ✓
        elif [ "$RC_MUT" = "2" ]; then
          echo "  ⊘ no hubo nada que mutar bajo «${CODIGO_TAREA:-$CODIGO}»: el test pasa los dos"
          echo "     primeros pasos y el tercero (¿distingue?) no pudo verificarse. No es un pase."
          printf '%s\n' "$SALIDA_MUT" | sed 's/^/     /'
          dim mutantes ⊘
          exigir_valor_sin_mutantes
        elif [ "$RC_MUT" = "4" ]; then
          # Pasó los dos primeros pasos y falla corrido otra vez, sin mutar nada: el test (o la
          # referencia) no es determinista. No hay mutantes vivos que pedir.
          paso mutantes
          malo "tu test falla corrido otra vez sin cambiar nada: no es determinista (puerto, reloj, orden, un proceso que quedó vivo)" \
               "$(printf '%s\n' "$SALIDA_MUT" | grep '^ *|' | sed 's/^ *| //' | tail -10)"
          printf '%s\n' "$SALIDA_MUT" | sed 's/^/     /'
        else
          # El detalle sale de la MISMA corrida, así que no puede desaparecer ni contradecirla.
          SOBREVIVEN="$(printf '%s\n' "$SALIDA_MUT" | grep '→' | head -3 | tr '\n' ' ' | cut -c1-400)"
          # T33. Eso de arriba es el MOTIVO, y queda igual: el detector de ciclos compara
          # motivos. Lo que el agente necesita para arreglar va aparte, en el DETALLE, y
          # entero: en T04 (2026-12-04) el reintento veía 3 de entre 8 y 17 sobrevivientes, y
          # los intentos no convergían (12 → 16 → 17). Separados en las dos lecturas, porque
          # piden cosas distintas: un caso nuevo que pase por la línea, o un assert que la note.
          LISTA_NO_EJEC="$(printf '%s\n' "$SALIDA_MUT" | grep '→' | grep 'la línea NO se ejecuta' | sed 's/^ *//')"
          LISTA_EJEC="$(printf '%s\n' "$SALIDA_MUT" | grep '→' | grep -v 'la línea NO se ejecuta' | sed 's/^ *//')"
          DETALLE_MUT="${LISTA_NO_EJEC:+Líneas de tu implementación que NINGÚN test ejecuta (falta un caso que pase por ahí):
$LISTA_NO_EJEC
}${LISTA_EJEC:+Líneas que los tests ejecutan pero ningún assert nota si cambian (falta verificar su efecto):
$LISTA_EJEC}"
          USA_MOCK=0
          grep -qE 'mock|patch\(' "$ruta" 2>/dev/null && USA_MOCK=1
          # El veredicto no es uno, son dos opuestos, y acá se afirmaba siempre el primero:
          # «cubre las líneas y no verifica su comportamiento» manda a mejorar aserciones.
          # Cuando el test NO EJECUTA la línea —un mock del propio archivo de la tarea— ese
          # consejo apunta al lado contrario, y el agente no tiene cómo darse cuenta. Medido
          # el 2026-10-25: T26 de clasificados mockeaba `users_register.insert_user`, que es
          # la función que la tarea pide escribir, y quedó trabada dos corridas recibiendo
          # «cubre las líneas» sobre tres líneas que nunca corrieron. `mutar.py` lo distingue
          # con un centinela y lo dice con el código 3.
          paso mutantes
          if [ "$RC_MUT" = "3" ]; then
            malo "el test NO EJECUTA las líneas de la implementación: no las está probando.${SOBREVIVEN:+ Sobrevivió: $SOBREVIVEN}" "$DETALLE_MUT"
            # El consejo del mock, sólo si hay mock. En T04 los nueve tests levantaban un
            # servidor real, sin un solo mock, y recibían «Mockeá lo de ABAJO»: el caso que
            # faltaba era otro (un POST a otra ruta, un título de 101 caracteres).
            if [ "$USA_MOCK" = "1" ]; then
              echo "     Si mockeás un símbolo que vive en un archivo de ESTA tarea, estás"
              echo "     reemplazando lo que viniste a probar. Mockeá lo de ABAJO, no la tarea."
            else
              echo "     El test no usa mocks: a esas líneas no llega ningún caso. Falta el caso"
              echo "     que pase por ellas, o la línea es algo que el enunciado no pide."
            fi
          else
            malo "sobreviven mutantes: el test cubre las líneas y no verifica su comportamiento.${SOBREVIVEN:+ Sobrevivió: $SOBREVIVEN}" "$DETALLE_MUT"
          fi
          # La salida COMPLETA al log, igual que en la rama del ⊘ doce líneas más arriba.
          # Acá no se imprimía, así que cuando la extracción fallaba la evidencia no quedaba
          # en ninguna parte: ni el agente ni la persona podían saber qué mutante sobrevivió,
          # y el aviso mandaba a mirar un log donde no estaba. Un chequeo que descarta su
          # propia evidencia no se puede auditar.
          printf '%s\n' "$SALIDA_MUT" | sed 's/^/     /'
          [ -n "$SOBREVIVEN" ] || echo "     ⚠ mutar.py no listó sobrevivientes con «→»: revisá que el formato de mutar.py y este extractor sigan acordando"
        fi
        fi
        # 4. El BRAZO NULO: con los cuerpos vaciados, el test tiene que FALLAR.
        #
        # Los tres pasos de arriba preguntan «¿este test distingue ESTE cambio?». Falta el
        # anterior: **¿distingue algo de nada?** El test aceptado de T04b tenía cinco pruebas
        # y las cinco negativas —token inválido, vacío, nulo, mal formado, id inexistente— y
        # ninguna verificaba que un token válido devolviera el id, que era el criterio de la
        # tarea. Pasó los tres pasos, y `def usuario_desde_token(token): return None` pasaba
        # los cinco. El método se enteraba sólo si alguien lo leía.
        #
        # `experimentos/README.md` ya exige un brazo nulo para los experimentos por este
        # mismo motivo. Es el mismo control, en el lugar donde más barato sale.
        #
        # ARCHIVO POR ARCHIVO, y es el arreglo. Vaciaba los archivos de la tarea TODOS
        # JUNTOS y una sola pasada decidía, así que bastaba que UNO fuera necesario para dar
        # verde y los demás no se preguntaban nunca. Medido el 2026-10-25 en T04 de
        # clasificados, cerrada como ✅ hecha: declara tres archivos, el test mockea
        # `datos/users.py`, y ese archivo es un stub que lo dice en su propio comentario
        # —«Por ahora retornamos None como placeholder»—. Vaciar los tres rompía el test por
        # los otros dos; vaciar sólo `users.py` no cambia nada. Con ese stub el login no
        # puede funcionar para ningún usuario, y la tarea está cerrada.
        #
        # Las tres tareas de clasificados con más de un archivo .py son T04, T26 y T28, y
        # son las tres que fallaron. No es casualidad: es el molde ruta+servicio+datos, donde
        # el test mockea la capa de datos y el brazo nulo conjunto no lo nota.
        if [ "$fallos" = "0" ] && [ "$AUTOR_TESTS" != "arquitecto" ]; then
          paso brazo_nulo
          PREGUNTADOS=0
          for f in $impl; do
            case "$f" in *.py) ;; *) continue ;; esac
            SAL_V="$(python3 "$AQUI/vaciar.py" "$f" 2>&1)"; RC_V=$?
            if [ "$RC_V" = "3" ]; then
              # `vaciar.py` reconoció un stub. Siempre supo reconocerlo —su comentario decía
              # «ya era un stub: no cuenta»— y la conclusión que sacaba era descartarlo.
              malo "un archivo de la implementación YA es un stub: no hay nada que probar"
              printf '%s\n' "$SAL_V" | sed 's/^  /     /'
              echo "     Una función que devuelve None sin hacer nada no es una implementación."
              python3 "$AQUI/vaciar.py" --restaurar >/dev/null 2>&1
              break
            elif [ "$RC_V" != "0" ]; then
              echo "  ⊘ $f: no había funciones que vaciar, así que no se le puede preguntar"
              continue
            fi
            # Cada pasada arranca con la base vacía, igual que las tres de arriba.
            limpiar_base_del_arbol "$wt"
            PREGUNTADOS=$((PREGUNTADOS + 1))
            if con_limite "${LIMITE_SUITE:-300}" bash -c "$prueba" >/dev/null 2>&1; then
              malo "el test pasa con los cuerpos de $f VACÍOS: no prueba ese archivo"
              echo "     Un stub que devuelve None lo satisface. Dos causas posibles: falta el"
              echo "     caso positivo —un test de puros negativos no cubre un criterio que"
              echo "     afirma algo—, o estás mockeando lo que $f define, que es la tarea."
              python3 "$AQUI/vaciar.py" --restaurar >/dev/null 2>&1
              break
            fi
            python3 "$AQUI/vaciar.py" --restaurar >/dev/null 2>&1
          done
          if [ "$fallos" = "0" ]; then
            if [ "$PREGUNTADOS" -gt 0 ]; then
              echo "  ✓ el brazo nulo falla en los $PREGUNTADOS archivo(s): el test distingue algo de nada"
              dim brazo_nulo ✓
            else
              echo "  ⊘ no pude armar el brazo nulo: no había funciones que vaciar"
            fi
          fi
        fi
      else
        # El motivo lleva el fallo real, no su categoría: el nombre del test que falla y el
        # mensaje del assert. Sin eso el reintento no tiene nada nuevo con lo que trabajar,
        # y se vio: T02 falló dos veces por lo mismo recibiendo sólo "el test está mal".
        # Los dos formatos: pytest escribe `E  AssertionError` y `FAILED ruta::test`;
        # vitest escribe ` FAIL  tests/x.test.ts > TestX > caso` y el error sin prefijo.
        # Con el patrón de uno solo, el motivo salía vacío en todo el frontend.
        DETALLE="$(con_limite "${LIMITE_SUITE:-300}" bash -c "$prueba" 2>&1 \
                   | grep -E '^E +|^(FAILED|FAIL:) |^ *(FAIL|×) |(Assertion|Type|Reference|Syntax)Error|Cannot find|^Error: ' \
                   | head -4 | tr '\n' ' ' | tr -s ' ' | cut -c1-400)"
        # ESTADO QUE QUEDÓ, no un test malo. Y el método se lo cobraba al test.
        #
        # Medido el 2026-10-24 en T26: el validador corre el MISMO test DOS VECES —una sin la
        # implementación, para comprobar que falla, y otra con ella— contra una base con
        # estado. La primera pasada insertó `test@example.com`, la segunda chocó con el UNIQUE
        # de `usuarios.email`, y el veredicto que salió fue «el test no pasa ni con la
        # implementación del propio agente»: le cobró al test lo que dejó su propia primera
        # pasada. Dos intentos del ejecutor gastados en eso.
        #
        # El gate ya tiene este concepto escrito para su lado —ENTORNO_MOVIDO: «todos los
        # worktrees comparten el MySQL de 127.0.0.1:33306, lo que una etapa deja la siguiente
        # lo encuentra; es del entorno y no del código, así que no se le cobra a la tarea»—
        # pero su lista de firmas reconoce «Table doesn't exist», «Access denied» y
        # «Can't connect», no un choque de UNIQUE. Acá faltaba entero.
        #
        # No se reintenta: la segunda pasada va a encontrar la misma fila. Y no se ablanda
        # nada —el test no se acepta igual—; lo único que cambia es A QUIÉN se le cobra, que es
        # lo que estuvo mal en la mayoría de los defectos de estos días.
        if printf '%s' "$DETALLE" | grep -qiE "IntegrityError|Duplicate entry|\b1062,|UNIQUE constraint failed"; then
          # A QUIÉN se le cobra se MIDE, no se atribuye. Si la limpieza de esta pasada
          # funcionó, la base arrancó vacía y las filas que chocan las insertó este test en
          # esta corrida: es del test. Si no se pudo limpiar, el estado puede venir de
          # cualquier parte y no se le cobra a la tarea.
          #
          # El mensaje viejo afirmaba «lo causa el MÉTODO» siempre, y recomendaba «limpiar la
          # base entre pasadas o aislarla por corrida». El 2026-10-25 las dos cosas ya
          # estaban hechas y medidas, y la afirmación fue falsa tres corridas seguidas: me
          # mandó a lo ya arreglado mientras el defecto real era que la base no se tiraba al
          # rehacer el worktree. Un veredicto que nombra la causa equivocada cuesta más que
          # uno que dice «no sé».
          if [ "${BASE_VACIA_AL_EMPEZAR:-0}" = "1" ]; then
            # `IntegrityError` es una FAMILIA, no un error. Con la base vacía, un duplicado
            # (1062) y una clave foránea fallida (1452) piden arreglos casi opuestos, y mi
            # primera versión afirmaba «inserta la misma fila dos veces» para los dos.
            #
            # Medido el 2026-10-25 en T16: su test inserta favoritos para un usuario que no
            # existe —la limpieza dejó la base vacía— y recibió «inserta la misma fila dos
            # veces», que no describe nada de lo que pasó. Un veredicto que nombra la causa
            # equivocada cuesta más que uno que dice «no sé»: es la tercera vez hoy.
            paso base_de_datos
            if printf '%s' "$DETALLE" | grep -qiE "\b1452,|foreign key|FOREIGN KEY"; then
              malo "el test referencia filas que no existen: la base arranca VACÍA cada pasada."
              echo "     $DETALLE"
              echo "     No es estado de otra corrida: la limpieza corrió y funcionó. El test"
              echo "     da por sentados datos semilla —un usuario, un anuncio— que nadie creó."
              echo "     Tiene que crear lo que referencia, en su propio setUp."
            elif printf '%s' "$DETALLE" | grep -qiE "\b1048,|cannot be null|NOT NULL"; then
              malo "el test deja sin valor una columna que no admite nulos."
              echo "     $DETALLE"
              echo "     La migración la declara NOT NULL sin default: hay que darle un valor"
              echo "     o el enunciado está pidiendo una fila que el esquema no acepta."
            else
              malo "el test choca con datos que insertó ÉL MISMO: la base arrancó vacía esta pasada."
              echo "     $DETALLE"
              echo "     La limpieza corrió y funcionó, así que no hay estado de otra corrida."
              echo "     El test inserta la misma fila dos veces —o la inserta y no la limpia"
              echo "     entre sus propios casos—. Eso lo arregla el test, no el entorno."
            fi
          else
            echo "  ⊘ $id: el test choca con datos que YA estaban en la base, no con su lógica."
            echo "     $DETALLE"
            echo "     Y no pude limpiar la base antes de esta pasada, así que ese estado"
            echo "     puede venir de cualquier corrida: no se le cobra a la tarea. Revisá"
            echo "     que el worktree tenga su propia base y que se tire al rehacerlo —su"
            echo "     nombre vive en su .entorno, así que hay que tirarla ANTES de borrar el"
            echo "     directorio—. No se reintenta: la próxima pasada va a encontrar la"
            echo "     misma fila. Log: $log"
            cd "$RAIZ" || true
            conservar_intento "$wt" "${id:-${TAREA:-tests}}"
            break
          fi
        fi
        # Este `malo` corre DESPUÉS de la clasificación de base: en el caso de base quedan
        # dos dimensiones en ✗ —`base_de_datos` y ésta—, que es lo que de verdad pasó.
        paso pasa_con_implementacion
        malo "el test no pasa ni con la implementación del propio agente.${DETALLE:+ Falla así: $DETALLE}"
      fi
    fi
  fi

  # ── 5. El test contra el ESQUEMA, antes de aceptarlo.
  #
  # Un test completamente mockeado puede clavar una consulta imposible y pasar los cuatro
  # chequeos anteriores. Medido el 2026-10-24: el test que el gate ACEPTÓ para T28 fijaba
  #
  #   mock_cursor.execute.assert_called_once_with(
  #     "SELECT id, usuario_id, titulo, categoria, precio FROM anuncios WHERE 1=1 ...")
  #
  # y ni `categoria` ni `precio` existen —son `categoria_id` y `precio_centavos`—. Pasó porque
  # la base nunca se toca: el mock acepta cualquier cadena. Y los mutantes MUEREN, porque
  # `assert_called_once_with` fija la cadena exacta: el chequeo de mutación lo satisface un
  # test que clava una consulta equivocada.
  #
  # Eso no es un test que deja pasar el bug: es un test que lo OBLIGA. La implementación que
  # lo haga pasar va a escribir esa consulta, y MySQL la va a rechazar en la primera corrida
  # real — con el veredicto apuntando a la tarea que la escribió.
  #
  # El chequeo existía y corría DESPUÉS: el preflight de la corrida siguiente lo marcaba, con
  # el test ya copiado al tronco. La información estaba en el momento equivocado, que es la
  # forma que este repo persigue desde el primer día. El juez es el mismo `coherencia.py` que
  # lo encontró; acá se le pregunta por el archivo que está a punto de entrar.
  if [ "$fallos" -eq 0 ] && [ -f "$AQUI/coherencia.py" ]; then
    # Cualquier renglón de esquema que NOMBRE este test, no sólo los `✗`. El 2026-10-25
    # este chequeo no disparó y el test entró al tronco igual: el rojo de la columna se
    # agrupaba por (tabla, columna) y se atribuía al primer archivo, así que con la
    # implementación nombrando la misma columna el veredicto salió como `⚠` —el dueño de ESE
    # archivo estaba pendiente— y el test quedó dentro de «y 1 más». Eso se arregló en
    # `coherencia.py`, que ahora informa por archivo; esto deja de depender del símbolo.
    #
    # Un test que clava una consulta imposible no se acepta ni si alguien «se hace cargo» del
    # archivo: el test obliga la consulta, y la obliga para siempre.
    ESQ="$( (cd "$wt/$PROYECTO" && PROYECTO=. python3 "$AQUI/coherencia.py" 2>&1 \
             | grep -E '✗|⚠ esquema' | grep -F "$ruta") || true)"
    paso esquema
    if [ -n "$ESQ" ]; then
      malo "el test clava una consulta que el esquema no acepta: $(printf '%s' "$ESQ" | head -2 | tr '\n' ' ' | cut -c1-320)"
    fi
  fi

  if [ "$fallos" -eq 0 ]; then
    # Al tronco llega SÓLO el test. La referencia se queda en el worktree, que se tira.
    mkdir -p "$(dirname "$BASE/$ruta")"
    cp "$ruta" "$BASE/$ruta"
    if [ "$AUTOR_TESTS" = "arquitecto" ]; then
      # [C5] Con el arquitecto viajan además el enunciado con sus decisiones —son contrato
      # para el ejecutor— y los tests anteriores que corrigió. La referencia, nunca.
      cp "$ENUNCIADO_REL" "$BASE/$ENUNCIADO_REL"
      for _f in $VIEJOS; do cp "$_f" "$BASE/$_f"; echo "  ↻ $_f corregido, al tronco con el test"; done
      # [C4bis] Y se COMMITEA antes del worktree de la tarea siguiente, que sale de HEAD: así
      # su línea base ya ve rojos los tests de sus hermanas y [C4e] compara contra eso. Sin el
      # commit la siguiente partía de un tronco sin ellos (revisión G0 de Codex). Sólo estas
      # rutas: un `add -A` barrería el trabajo a medio hacer de quien corre esto.
      # Idéntico a lo que ya está en el tronco: no hay nada que commitear, y eso NO es el
      # entorno. Pasa en la vuelta de C5 cuando el arquitecto reescribe el mismo test; se
      # informaba «no pude commitear el oráculo: es del entorno» (tanda 8, ola 3, UU, T05).
      # `cmp` contra lo validado en el worktree: si la copia al tronco falló, el archivo viejo
      # queda idéntico a HEAD y no por eso el oráculo nuevo es idéntico (revisión G2 de Codex).
      if git -C "$BASE" cat-file -e "HEAD:./$ruta" 2>/dev/null \
         && cmp -s "$ruta" "$BASE/$ruta" && cmp -s "$ENUNCIADO_REL" "$BASE/$ENUNCIADO_REL" \
         && git -C "$BASE" diff --quiet HEAD -- "$ruta" "$ENUNCIADO_REL" $VIEJOS; then
        echo "  · $id: el oráculo quedó idéntico al del tronco: no hay nada nuevo que commitear"
      elif git -C "$BASE" add -- "$ruta" "$ENUNCIADO_REL" $VIEJOS \
         && git -C "$BASE" commit -q -m "tests de $id (arquitecto)" -- "$ruta" "$ENUNCIADO_REL" $VIEJOS; then
        echo "  ✓ $id: commiteado en el tronco («tests de $id (arquitecto)»)"
      else
        # Sin el commit la tarea siguiente mide su línea base sin este test: el oráculo no se
        # acepta a medias. Se deshace la copia y es un error del entorno, no del arquitecto.
        git -C "$BASE" reset -q -- "$ruta" "$ENUNCIADO_REL" $VIEJOS 2>/dev/null
        git -C "$BASE" checkout -q HEAD -- "$ENUNCIADO_REL" $VIEJOS 2>/dev/null
        git -C "$BASE" cat-file -e "HEAD:./$ruta" 2>/dev/null && git -C "$BASE" checkout -q HEAD -- "$ruta" || rm -f "$BASE/$ruta"
        mkdir -p "$BASE/.metricas"
        printf 'no pude commitear el oráculo de %s en el tronco\n' "$id" > "$BASE/.metricas/entorno-$id"
        echo "  ✗ $id: no pude commitear el oráculo en el tronco: no se acepta a medias (es del entorno)"
        emitir_veredicto rechazado "no pude commitear el oráculo en el tronco"
        cd "$RAIZ" || true
        break
      fi
    fi
    # El borrador contra el que se validó ESTE test, antes de tirar el worktree. Dos de los
    # cinco pasos —«pasa con la implementación» y «los mutantes mueren»— lo usan de sujeto, y
    # el sujeto se descarta: la implementación de verdad la escribe otro agente en la etapa
    # siguiente, desde el contrato. Sin guardarlo no hay forma de medir cuántas veces difiere
    # de la implementación final JUSTO en lo que decide el veredicto (INVESTIGACION.md §8.7).
    #
    # Y no se podía reconstruir de otro lado: medido el 2026-10-28, el transcript del éxito
    # registra `Write src/servicios/s1.py` sin el contenido, y `conservar_intento` guarda
    # parche en 19 de 42 casos, todos en tareas que habían fallado. El método conservaba la
    # evidencia de lo que falla y tiraba la de lo que pasa.
    #
    # Va a `.metricas/`, que está en el .gitignore: es dato de medición, no del proyecto.
    BORRADOR="$BASE/.metricas/borrador-aceptado/$id"
    rm -rf "$BORRADOR"; mkdir -p "$BORRADOR"
    for f in $impl; do
      [ -f "$f" ] || continue
      mkdir -p "$BORRADOR/$(dirname "$f")"
      cp "$f" "$BORRADOR/$f"
    done
    echo "  · borrador conservado en .metricas/borrador-aceptado/$id: $(echo "$impl" | grep -c .) archivo/s"
    echo "  ✓ $id: $ruta aceptado y copiado al tronco (la implementación se descarta)"
    emitir_veredicto aceptado ""
    cd "$RAIZ" || true
    # El worktree de validación ya no hace falta: el test está en el tronco y la
    # implementación de referencia se descarta a propósito. Se queda sólo cuando FALLA, que
    # es cuando alguien va a querer mirarlo.
    #
    # Dejarlos todos acumulados no es gratis: una corrida de un día dejó doce worktrees
    # registrados y doce ramas, y cada herramienta que recorre el repo los recorre.
    # `exito`: el transcript del test que SÍ pasó los cinco pasos es la mitad positiva del
    # dataset, y acá además viene con la implementación de referencia que el método descarta
    # —el único registro que queda de contra qué se validó el test—. Sin el prefijo cae en
    # `fallidos-<id>` indistinguible de una falla. Séptima vez que el arreglo vivía en el
    # hermano: `correr-tarea.sh` lo pasa desde hoy y acá seguía por omisión.
    conservar_intento "$wt" "${id:-${TAREA:-tests}}" exito
    tirar_base_del_worktree "$wt"
    git -C "$RAIZ" worktree remove --force "$wt" 2>/dev/null
    git -C "$RAIZ" branch -D "tests/$id" >/dev/null 2>&1
    break
  fi

  [ -n "$MOTIVO_TESTS" ] || MOTIVO_TESTS="la validación del test no pasó"
  emitir_veredicto rechazado "$MOTIVO_TESTS"
  # El motivo, al disco. Acá y no en `conservar_intento`, porque acá es donde el arnés SABE
  # por qué rechazó: tres líneas más arriba el motivo es una variable y tres líneas más abajo
  # ya se imprimió y se perdió. `replanificar.sh` lo lee de ahí en vez de grepear el
  # transcript del agente, que es lo que lo hacía replanificar con la categoría en vez del
  # dato. Ver `conservar_veredicto` en _comun.sh.
  conservar_veredicto "${id:-${TAREA:-tests}}" "$MOTIVO_TESTS" "$DETALLE_TESTS"
  cd "$RAIZ" || true

  # Misma regla de corte que correr-plan.sh: reintentar a ciegas gasta tiempo en la falla
  # que no se va a ir sola. Si el motivo repite, es la misma falla.
  #
  # Con una excepción: **un corte por tiempo no es una falla que repite.** El cuelgue de
  # opencode es intermitente —inicializa y no llega a pedirle nada al modelo— y el mismo
  # prompt anduvo seis veces de seis en reproducciones aisladas. Tratarlo como punto muerto
  # convierte un problema transitorio de la herramienta en una parada del método.
  # Un corte de PLATAFORMA tampoco es una falla que repite, y no es de la tarea. Va con el
  # presupuesto generoso de los cortes de herramienta —no con el de «límite total», que es
  # el único que habla de la tarea— y la huella se limpia para que el reintento no reciba
  # «un intento anterior falló así» con un motivo que el enunciado no puede arreglar.
  # Va ANTES del corte de plataforma a propósito: es la rama que ese bloque se estaba
  # comiendo. Un permiso denegado no se reintenta porque reintentar vuelve a pedir la misma
  # herramienta al mismo arnés, que la vuelve a negar. Lo que hay que arreglar no está ni en
  # el plan ni en la plataforma: está en la config de permisos de esta máquina.
  if [ "${DECLARO_IMPOSIBLE:-0}" = "1" ]; then
    DECLARO_IMPOSIBLE=0
    echo "  ⊘ $id: el agente la declaró IMPOSIBLE, y eso no se reintenta."
    echo "     ${IMPOSIBLE_DEL_AGENTE}"
    echo "     Leé el motivo antes que nada: suele ser cierto, y lo que se corrige es el"
    echo "     enunciado o el plan, no el agente. Log: $log"
    break
  fi
  if [ "${PERMISO_DENEGADO:-0}" = "1" ]; then
    PERMISO_DENEGADO=0
    echo "  ✗ $id: el arnés le negó permiso a una herramienta."
    echo "     No es la plataforma ni la tarea, y NO cuenta como corte de plataforma."
    # QUÉ pidió, y si existe. Hasta el 2026-11-27 este rojo decía «una herramienta que el
    # agente NECESITA» y mandaba a «arreglá el permiso», y eso acusaba al sujeto equivocado
    # la mitad de las veces. Medido ese día en T04: el agente trabajaba en el worktree
    # `tests-T04` y pidió leer `/…/tests-T00/…/users.py` —se inventó el número del worktree,
    # y esa ruta no existe—. El sandbox lo negó bien y no había ningún permiso que arreglar.
    #
    # Con la ruta a la vista las dos lecturas se distinguen solas: un directorio real que
    # hace falta es un permiso; una ruta inventada o fuera del worktree es el agente leyendo
    # donde no debe, y eso se arregla en el enunciado o no se arregla.
    RUTA_NEGADA="$(grep -ao 'permission requested: [a-z_]* ([^)]*)' "$log" 2>/dev/null \
                   | tail -1 | sed 's/.*(\(.*\))/\1/')"
    if [ -n "$RUTA_NEGADA" ]; then
      echo "     Pidió: $RUTA_NEGADA"
      RUTA_BASE="${RUTA_NEGADA%%\**}"
      if [ -n "$RUTA_BASE" ] && [ ! -e "$RUTA_BASE" ]; then
        echo "     Esa ruta NO EXISTE: no falta un permiso, el agente la inventó. Se"
        echo "     corrige diciéndole en el enunciado dónde vive lo que busca."
      else
        echo "     La ruta existe y está fuera de su worktree: si de verdad la necesita, es"
        echo "     un permiso; si no, el enunciado tiene que decirle dónde buscar."
      fi
    fi
    # T34. Fuera del worktree, la negación es del AGENTE y no de la config: el sandbox hizo lo
    # correcto y no hay permiso que arreglar. Hasta el 2026-12-05 esto cortaba la tarea igual,
    # sin gastar los otros intentos. Medido en la tanda 5 del banco (T04, modelos de NVIDIA):
    # 6 de 9 corridas de tres modelos murieron así —uno listó `$AGENTES` y quiso leer el
    # método que lo juzga; otro, la carpeta de arriba; otro, `fallidos-T04/`—, dos de ellas en
    # el PRIMER intento. Una lectura curiosa decidía el resultado. Ahora es un intento fallido
    # con motivo, que nombra la ruta: si la vuelve a pedir, el punto muerto lo corta igual.
    case "$RUTA_NEGADA" in
      "$wt"/*|"") ;;
      *)
        MOTIVO_TESTS="leyó fuera de su worktree: $RUTA_NEGADA"
        DETALLE_TESTS="No vuelvas a abrir $RUTA_NEGADA ni nada fuera de $(ruta_limpia "$wt/$PROYECTO"): el arnés no te deja y no hace falta, porque el enunciado, el código y los scripts que vas a correr están ahí adentro."
        ROJOS_DEL_INTENTO="$(printf '%s\n' "$ROJOS_DEL_INTENTO" | grep -v '^permiso denegado por el arnés')
$MOTIVO_TESTS"
        echo "     Es una lectura fuera del worktree: cuenta como intento fallido, con motivo."
        ;;
    esac
    if [ "$MOTIVO_TESTS" != "leyó fuera de su worktree: $RUTA_NEGADA" ]; then
      echo "     Reintentar vuelve a pedir lo mismo. Log: $log"
      break
    fi
  fi
  # Al agotar los cortes se deja `.metricas/plataforma-$id`. Sin esa marca, `correr-todo.sh`
  # informaba «los tests de $id no pasaron su propia validación. Los escribe una persona»:
  # medido el 2026-12-20, 8 de 8 corridas del banco de estados terminaron así por 429.
  if [ "${PLATAFORMA_CORTO:-0}" = "1" ]; then
    PLATAFORMA_CORTO=0
    HUELLA_ANTERIOR=""; MOTIVO_TESTS=""; DETALLE_TESTS=""
    [ "${CUOTA_AGOTADA:-0}" = 1 ] && { por_cuota; break; }
    if durmio_desde "$_t0"; then
      echo "     (la máquina se durmió durante el intento: no gasta cortes, se repite)"
      turnar_modelo_de_la_vuelta
      continue
    fi
    cortes=$((cortes+1))
    if [ "$cortes" -gt "$CORTES_MAX" ]; then
      echo "  ✗ $id: $cortes cortes seguidos y el último fue de plataforma."
      echo "     No es la tarea ni el modelo. Cuando la plataforma se estabilice, retomá:"
      echo "     no hay nada que arreglar en el plan. Log: $log"
      mkdir -p "$BASE/.metricas"
      printf '%s cortes de plataforma seguidos\n' "$cortes" > "$BASE/.metricas/plataforma-$id"
      break
    fi
    echo "     (corte de plataforma $cortes de $CORTES_MAX; no cuenta contra la tarea)"
    turnar_modelo_de_la_vuelta
    # La API del arquitecto sobrecargada no se va al instante: la espera de `ta-tarea.sh`.
    [ "$AUTOR_TESTS" = "arquitecto" ] && sleep "${ARQ_PLATAFORMA_ESPERA:-60}"
    continue
  fi
  if [ "${RC_AGENTE:-0}" = "142" ]; then
    HUELLA_ANTERIOR=""
    if durmio_desde "$_t0"; then
      echo "     (la máquina se durmió durante el intento: el corte por tiempo no gasta cortes, se repite)"
      turnar_modelo_de_la_vuelta
      continue
    fi
    # ¿Trabajó y no terminó, o nunca arrancó? Son dos fallas distintas con dos presupuestos.
    # El motivo del CORTE, no el del intento: si el agente dejó el test, el motivo del intento
    # es el del chequeo que lo reprobó.
    case "${CORTE_DEL_INTENTO:-$MOTIVO_TESTS}" in
      *"límite total"*)
        cortes_total=$((cortes_total+1))
        if [ "$cortes_total" -gt "$CORTES_TOTAL_MAX" ]; then
          echo "  ✗ $id: $cortes_total cortes por LÍMITE TOTAL, sin una versión nueva de los archivos."
          echo "     El agente trabajó todo el tiempo y no terminó, las $cortes_total veces."
          echo "     Eso no es la herramienta colgándose: es la TAREA. Mirá el transcript y"
          echo "     preguntate si el enunciado le pide algo sin darle el medio, o si hay que"
          echo "     partirla. Log: $log"
          break
        fi
        echo "     (corte por límite total $cortes_total de $CORTES_TOTAL_MAX; el agente trabajó y no terminó)"
        turnar_modelo_de_la_vuelta
        continue ;;
    esac
    cortes=$((cortes+1))
    if [ "$cortes" -gt "$CORTES_MAX" ]; then
      # Antes de culpar a la herramienta, preguntarle a la red. Hoy perdimos horas: la
      # conexión se cortaba de a ratos y el método informaba «es la herramienta» —y yo
      # detrás, buscando la causa en opencode, en la plataforma, en la cuantización del
      # modelo y en el tamaño del prompt—. Una tanda de cuelgues y una conexión caída se
      # ven exactamente igual desde acá, así que hay que mirar.
      if ! plataforma_responde 2>/dev/null; then
        echo "  ✗ $id: $cortes cortes seguidos Y la plataforma no responde ahora mismo."
        echo "     Esto es conexión o plataforma, no la tarea ni la herramienta. Cuando"
        echo "     vuelva, retomá: no hay nada que arreglar en el plan."
        mkdir -p "$BASE/.metricas"
        printf '%s cortes seguidos y la plataforma no responde\n' "$cortes" > "$BASE/.metricas/plataforma-$id"
      else
        echo "  ✗ $id: $cortes cortes por cuelgue seguidos, con la plataforma respondiendo."
        echo "     Eso sí apunta a la herramienta. Log: $log"
      fi
      break
    fi
    echo "     (corte por inactividad $cortes de $CORTES_MAX; la herramienta no llegó a pedir nada)"
    turnar_modelo_de_la_vuelta
    continue
  elif [ "$MOTIVO_TESTS" = "$HUELLA_ANTERIOR" ]; then
    echo "  ✗ $id: punto muerto — falló dos veces por lo mismo: $MOTIVO_TESTS"
    echo "     Log: $log"
    break
  # ── Y EL CICLO, que no es lo mismo que el punto muerto.
  #
  # Hasta el 2026-11-27 esto comparaba el motivo nuevo sólo con el INMEDIATAMENTE anterior,
  # así que A→A se cazaba y A→B→A pasaba como progreso. Medido ese día, dos tareas distintas
  # con el mismo par de defectos alternándose:
  #
  #   T04   patch → no ejecuta → patch
  #   T26   no ejecuta → patch → no ejecuta
  #
  # Seis intentos leídos como «va avanzando». Y el ciclo no es casualidad: parchear donde el
  # patch PEGA significa parchear el módulo que se está probando, y eso stubea justo las
  # líneas que el paso de mutación exige ver ejecutadas. El agente corrige una restricción y
  # rompe la otra, indefinidamente. Darle más presupuesto compra más vueltas del mismo
  # círculo.
  #
  # Lo que el mensaje tiene que decir es distinto del punto muerto: no «está trabado», sino
  # «estas dos cosas no se satisfacen juntas, y eso se decide cambiando el enfoque del test,
  # no reintentando».
  elif ya_fallo_por_esto && solo_lo_mismo; then
    echo "  ✗ $id: punto muerto — falló dos veces por lo mismo, con cortes de plataforma en el"
    echo "     medio: $MOTIVO_TESTS"
    echo "     Log: $log"
    break
  elif ya_fallo_por_esto; then
    echo "  ✗ $id: ciclo — ya había fallado por esto y volvió:"
    echo "       $MOTIVO_TESTS"
    echo "     No está trabado: corrige un defecto y rompe el otro. Dos restricciones que"
    echo "     no se satisfacen juntas no se arreglan reintentando — se cambia el enfoque"
    echo "     del test, y eso lo decide una persona. Motivos de esta tarea, en orden:"
    printf '%s\n' "$MOTIVOS_VISTOS" | grep -v '^$' | sed 's/^/       · /' | cut -c1-110
    echo "     Log: $log"
    break
  fi
  MOTIVOS_VISTOS="${MOTIVOS_VISTOS:+$MOTIVOS_VISTOS
}${ROJOS_DEL_INTENTO:-$MOTIVO_TESTS}"
  HUELLA_ANTERIOR="$MOTIVO_TESTS"
  intento=$((intento+1))
  if [ "$intento" -gt "$REINTENTOS_TESTS" ]; then
    echo "  ✗ $id: los tests no se aceptan después de $REINTENTOS_TESTS intento(s). Log: $log"
    break
  fi
  echo "  · $id: reintento $intento — $MOTIVO_TESTS"
  done
done

echo
# Sólo si hay algo que commitear. Se imprimía SIEMPRE, incluso cuando las dos tareas se
# saltearon por «ya declara la clase — no se toca»: lo leí hoy con el tronco limpio y me hizo
# dudar del estado del repo justo cuando estaba diagnosticando por qué la integración no
# cerraba. Y lo que sugería era `git add -A`, que barre cualquier cosa ajena —el trabajo a
# medio hacer del humano— a un commit llamado «tests de …».
SUCIO="$(git -C "$RAIZ" status --porcelain 2>/dev/null | grep . || true)"
if [ -n "$SUCIO" ]; then
  echo "Los tests aceptados están en el tronco sin commitear. Revisalos y commiteá:"
  printf '%s\n' "$SUCIO" | sed 's/^/    /'
  echo "  git -C $RAIZ add -- <los de arriba> && git -C $RAIZ commit -m 'tests de <tareas>'"
fi
echo "Los worktrees de los tests ACEPTADOS ya se tiraron. Quedan los que fallaron,"
echo "que es donde hay algo que mirar: git worktree list"
