#!/usr/bin/env bash
# Declara el corredor de tests del proyecto para el stack que dice el encargo, y lo VERIFICA.
#
#   bash $AGENTES/scripts/declarar-corredor.sh            # desde la raíz del proyecto
#   SOLO_VERIFICAR=1 bash …/declarar-corredor.sh          # no llama a nadie: verifica lo que hay
#   0 declarado y verificado · 1 no se pudo declarar · 2 no pude verificar
#
# POR QUÉ EXISTE. El método sabía correr una sola cosa: `unittest`. El esqueleto de un proyecto
# nuevo traía ese corredor, y el 2026-12-21 un juego en JavaScript (OBJETIVO: «HTML5 + JS vanilla»)
# quedó en punto muerto en su primera tarea: el plan pedía `tests/test_modelo.js` y el corredor
# sólo ejecutaba `tests/test_*.py`. El arquitecto lo vio («el runner es Python unittest, pero el
# contrato pide un .js») y no tenía salida. Agregar un corredor por lenguaje es otra lista que se
# queda vieja: el siguiente stack haría falta otra vez.
#
# Lo genérico es el CONTRATO (scripts/correr-suite.sh: 0 verde, 1 rojo, 2 no corrió nada, 3 falta
# el corredor; `--fallas`; `--forma`), no el corredor. Así que el corredor lo escribe el arquitecto
# para el stack del encargo, y el método no le cree: lo verifica con un par discriminante. El
# arquitecto deja dos muestras —una que tiene que pasar, otra que tiene que fallar— y el método
# las copia, con nombres que elige al azar, en una COPIA del proyecto, y exige del corredor cada
# código del contrato. Un corredor que adivina por el nombre del archivo, que da verde con un
# filtro que no casa nada o cuyo `--fallas` no lee su propia salida, no pasa.
#
# Lo que el arquitecto puede tocar: scripts/correr-suite.sh (las tres funciones DECLARAR),
# scripts/corredor/ (las muestras) y archivos de soporte dentro de tests/ que NO sean tests según
# su propia forma (un cargador del código del producto, por ejemplo). Nada más.
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto   # RAIZ, PROYECTO, BASE: ver _comun.sh
cargar_entorno_colabhive

AGENTE="${AGENTE_CORREDOR:-${AGENTE:-arquitecto}}"
COMO_MODELO=""
[ -n "${MODELO:-}" ] && COMO_MODELO="--model $(modelo_con_proveedor "$MODELO")"
ENCARGO="${ENCARGO:-OBJETIVO.md}"
INTENTOS="${INTENTOS_CORREDOR:-3}"
TOPE_CORRIDA="${TOPE_CORREDOR:-180}"
CS="scripts/correr-suite.sh"

# Las líneas de una salida que EXPLICAN su código: errores y fallas primero (hasta 4), y después
# la cola. Medido el 2026-12-22 en arkanoid: las muestras de Node usaban `import` sin
# «type: module», cada corrida decía «SyntaxError: Cannot use import statement» en la línea 7 de
# 35, y la evidencia eran las 4 últimas —«# cancelled 0 … # duration_ms»—. El arquitecto no tiene
# bash: lo que no está en la evidencia no lo ve, y repitió el mismo rojo tres intentos.
# Cada línea marcada va con hasta 3 de contexto, porque la causa suele venir DESPUÉS del marcador:
# «error: |-» y en la siguiente «1 !== 2» (node:test), «1) Failure:» y después «Expected: 1»
# (minitest). Medido el mismo día contra salidas reales de node:test, minitest, pytest, unittest y
# cargo test, con fallas de carga, de sintaxis y de assert: con sólo la línea marcada, dos de diez
# casos no mostraban la causa; así, los diez.
EXPLICA='[Ee]rror|[Ee]xception|Traceback|not ok|FAIL|[Ff]ail(ed|ure)|panic|[Cc]annot|[Nn]o such|[Nn]ot found|✗'
evidencia() {
  local todo clave
  todo="$(cat)"
  clave="$(printf '%s\n' "$todo" | awk -v re="$EXPLICA" 'NF { if ($0 ~ re) quedan = 4; if (quedan > 0) { print; quedan-- } }' | head -10)"
  # Con tope de ancho: un error con un bundle minificado en una línea no va entero al pedido.
  { [ -n "$clave" ] && printf '%s\n' "$clave"; printf '%s\n' "$todo" | tail -2; } \
    | awk 'NF && !visto[$0]++' | cut -c1-300
}

# ── la verificación ────────────────────────────────────────────────────────────────────────
# Imprime un ✗ por cada parte del contrato que no se cumple y devuelve 1; 0 si se cumple entero;
# 2 si no pudo ni empezar. Corre en una copia: las muestras nunca tocan el proyecto.
verificar() {
  local C rc sal forma tests_glob agrupador p_rel f_rel fallos=0 g pat
  CHEQUEOS=0
  cd "$BASE" || return 2
  [ -f "$CS" ] || { echo "  ✗ no hay $CS"; return 1; }
  forma="$(con_limite 60 bash "$CS" --forma 2>/dev/null)"; rc=$?
  if [ "$rc" != 0 ]; then echo "  ✗ \`$CS --forma\` salió $rc: el corredor no está declarado"; return 1; fi
  tests_glob="$(printf '%s\n' "$forma" | sed -n 's/^tests=//p' | head -1)"
  agrupador="$(printf '%s\n' "$forma" | sed -n 's/^agrupador=//p' | head -1)"
  [ -n "$tests_glob" ] || { echo "  ✗ \`--forma\` no declara «tests=<patrón>»"; fallos=1; }
  case "$agrupador" in *"{GRUPO}"*) ;; *) echo "  ✗ \`--forma\` no declara «agrupador=<regex con {GRUPO}>»"; fallos=1 ;; esac
  local muestra_p muestra_f muestra_s
  muestra_p="$(ls scripts/corredor/muestra-pasa* 2>/dev/null | head -1)"
  muestra_f="$(ls scripts/corredor/muestra-falla* 2>/dev/null | head -1)"
  [ -n "$muestra_p" ] || { echo "  ✗ falta scripts/corredor/muestra-pasa.<ext> (grupo MuestraQuePasa)"; fallos=1; }
  [ -n "$muestra_f" ] || { echo "  ✗ falta scripts/corredor/muestra-falla.<ext> (grupo MuestraQueFalla)"; fallos=1; }
  # La tercera: un test que no puede cargar el código que prueba. Es el estado de TODO test del
  # arquitecto antes de su implementación, y el gate exige que ahí dé rojo («sin la
  # implementación el test da rojo»). Medido el 2026-12-22 en clasificados-v2: el corredor
  # declarado importaba el archivo para ver si el grupo existía, el import fallaba por el módulo
  # ausente y contestaba «no se encontró el grupo» (2). T01 cayó dos veces en «no se pudo
  # verificar» con un test correcto; ninguno de los catorce chequeos de antes miraba este caso.
  muestra_s="$(ls scripts/corredor/muestra-sin-codigo* 2>/dev/null | head -1)"
  if [ -z "$muestra_s" ]; then
    echo "  ✗ falta scripts/corredor/muestra-sin-codigo.<ext> (grupo MuestraSinCodigo, que carga el módulo __MODULO_AUSENTE__)"; fallos=1
  elif ! grep -q "__MODULO_AUSENTE__" "$muestra_s"; then
    echo "  ✗ $muestra_s no nombra __MODULO_AUSENTE__: tiene que cargar ese módulo, que el método reemplaza por uno que no existe"; fallos=1
  fi
  # Y la carga va en la CABECERA, antes del grupo, como en los tests reales. Medido el
  # 2026-12-22: el arquitecto puso el import adentro del método de test; el archivo cargaba, el
  # grupo existía, la muestra daba rojo y el corredor seguía con el defecto que la muestra existe
  # para atrapar. «Antes del grupo» se mide con el agrupador que el mismo corredor declara.
  if [ "$fallos" = 0 ] && [ -n "$muestra_s" ]; then
    local l_carga l_grupo
    l_carga="$(grep -n "__MODULO_AUSENTE__" "$muestra_s" | head -1 | cut -d: -f1)"
    l_grupo="$(grep -nE -- "${agrupador//\{GRUPO\}/MuestraSinCodigo}" "$muestra_s" | head -1 | cut -d: -f1)"
    # Sin grupo que el agrupador encuentre, el orden no se puede medir: ese rojo lo da, con su
    # mensaje, el chequeo del agrupador de más abajo.
    if [ -n "$l_grupo" ] && [ "$l_carga" -gt "$l_grupo" ]; then
      echo "  ✗ $muestra_s carga __MODULO_AUSENTE__ en la línea $l_carga, DESPUÉS de declarar el grupo (línea $l_grupo): los tests reales cargan el producto en la cabecera del archivo, antes de todo grupo, y es esa carga la que tiene que dar rojo. Movela arriba; si el corredor entonces contesta «grupo inexistente», el que se arregla es el corredor."
      fallos=1
    fi
  fi
  # Un patrón de tests que casa con las MUESTRAS hace que la suite del proyecto corra
  # muestra-falla para siempre: toda línea base roja, y toda tarea juzgada contra eso. Medido el
  # 2026-12-22 en arkanoid (HTML/JS, Super VL): «tests=tests/test_*.js scripts/corredor/*.js»,
  # y el verificador sólo avisaba con un ⊘ que el segundo patrón no tenía muestra.
  # Corre aunque otro chequeo ya haya fallado: si no, el arquitecto gasta un intento arreglando
  # lo otro y recién en el siguiente se entera de éste (G2 de Qwen). Y con `./` o `//` en el
  # patrón la ruta tiene que seguir casando.
  local m casa
  for m in $muestra_p $muestra_f $muestra_s; do
      for g in $tests_glob; do
        casa="$(cd "$BASE" && for x in $g; do x="$(printf '%s' "$x" | sed 's#//*#/#g; s#^\./##')"; [ "$x" = "$m" ] && echo si; done)"
        if [ -n "$casa" ]; then
          echo "  ✗ el patrón de tests «${g}» casa con la muestra ${m}: la suite del proyecto correría las muestras —muestra-falla da rojo siempre— y toda línea base quedaría roja. Las muestras no son tests del proyecto: sacá scripts/corredor/ de «tests=»; el método las copia con otro nombre, siguiendo tu patrón."
          fallos=1; break 2
        fi
      done
  done
  [ "$fallos" = 0 ] || return 1
  pat="${tests_glob%% *}"
  case "$pat" in *'*'*) ;; *) echo "  ✗ el patrón «${pat}» no tiene comodín: no puedo nombrar una muestra"; return 1 ;; esac

  # Nombres al azar, con el patrón del propio corredor: uno que adivine por el nombre no pasa.
  # INDEPENDIENTES: con un prefijo común y «p»/«f» al final, el nombre todavía decía cuál era cuál
  # (auditoría del juez, 2026-12-21).
  local azar_p azar_f
  azar_p="m${RANDOM}${RANDOM}"; azar_f="m${RANDOM}${RANDOM}"
  while [ "$azar_f" = "$azar_p" ]; do azar_f="m${RANDOM}${RANDOM}"; done
  p_rel="${pat/\*/${azar_p}}"; f_rel="${pat/\*/${azar_f}}"
  # Se verifica el PRIMER patrón; los demás no tienen muestra. No se rechazan —un proyecto con
  # dos stacks es legítimo—, pero validar-plan acepta sólo el verificado (revisión G2 de Qwen).
  local resto; resto="$(printf '%s' "${tests_glob#"$pat"}" | tr -s ' \t' ' ' | sed 's/^ //; s/ $//')"
  [ -n "$resto" ] && echo "  ⊘ sólo se verifica el patrón «${pat}»; «${resto}» no tiene muestra que lo pruebe, y el plan no lo puede usar"
  C="$(mktemp -d "${TMPDIR:-/tmp}/corredor.XXXXXX")" || return 2
  # La copia, sin .git (el corredor no lo necesita) y SIN los tests que ya hubiera: la suite
  # tiene que estar vacía para poder medir el «no corrió nada».
  ( tar -C "$BASE" --exclude=.git --exclude=.metodo -cf - . | tar -C "$C" -xf - ) 2>/dev/null \
    || { rm -rf "$C"; echo "  ⊘ no pude copiar el proyecto para verificar"; return 2; }
  for g in $tests_glob; do ( cd "$C" && for x in $g; do [ -f "$x" ] && rm -f "$x"; done ); done
  [ -e "$BASE/node_modules" ] && ln -s "$BASE/node_modules" "$C/node_modules" 2>/dev/null

  esperar() {  # <código esperado(s) separados por |> <descripción> <args…>
    local quiero="$1" que="$2"; shift 2
    CHEQUEOS=$((CHEQUEOS + 1))
    local r; r="$(cd "$C" && con_limite "$TOPE_CORRIDA" bash "$CS" "$@" 2>&1)"; local c=$?
    case "|$quiero|" in *"|$c|"*) return 0 ;; esac
    echo "  ✗ $que: \`correr-suite.sh $*\` salió $c, el contrato pide $quiero"
    printf '%s\n' "$r" | evidencia | sed 's/^/       │ /'
    # Qué pide el contrato para ese código, en términos del contrato y no de un stack. El
    # arquitecto real repitió tres veces el mismo rojo con sólo «salió 1, el contrato pide 2|3»
    # y sin poder correr nada (su agente no tiene bash): le faltaba saber QUÉ significa el 2.
    case "$quiero" in
      2|"2|3") echo "       → «no corrió ningún test» (suite vacía, archivo o grupo que no existe, filtro sin coincidencias) es 2: correr_suite devuelve 9 y la plantilla lo traduce. Miralo ANTES de llamar al runner (¿existe el archivo del selector?) y también en su salida, con la suite vacía Y con tests en ella." ;;
      0) echo "       → verde: lo seleccionado corrió y pasó entero → 0." ;;
      1) echo "       → rojo: lo seleccionado corrió y algo falló → 1." ;;
    esac
    fallos=1
  }
  esperar 2 "con la suite vacía no corrió nada"
  esperar "2|3" "un selector que no existe no es verde ni rojo" "tests/__no_existe_$$__::__Nada__"
  mkdir -p "$C/$(dirname "$p_rel")"
  cp "$BASE/$muestra_p" "$C/$p_rel"
  esperar 0 "la suite con sólo la muestra que pasa es verde"
  esperar 0 "el archivo de la muestra que pasa es verde" "$p_rel"
  esperar 0 "su grupo es verde" "$p_rel::MuestraQuePasa"
  esperar 2 "un grupo que no existe no corrió nada (muchos corredores dan 0 con un filtro vacío)" "$p_rel::GrupoQueNoExiste$$"
  # Y el selector imposible OTRA VEZ, ahora con tests en la suite: es como lo pregunta el gate
  # (_corredor.sh). Con la suite vacía, un corredor que corta con «no hay tests» antes de mirar
  # el selector contestaba 2 y pasaba; con tests, le pasaba el archivo inexistente al runner y
  # daba 1. Medido el 2026-12-21: punto muerto de T01 dos veces por eso (auditoría del juez).
  esperar "2|3" "un selector que no existe tampoco es rojo con tests en la suite" "tests/__no_existe_$$__::__Nada__"
  cp "$BASE/$muestra_f" "$C/$f_rel"
  esperar 1 "con la muestra que falla, la suite es roja"
  esperar 1 "el grupo que falla es rojo" "$f_rel::MuestraQueFalla"
  esperar 0 "y el que pasa sigue verde aunque el otro falle" "$p_rel::MuestraQuePasa"
  # El módulo ausente, con un nombre al azar: un corredor no puede reconocerlo por el nombre.
  local azar_s s_rel modulo_ausente
  azar_s="m${RANDOM}${RANDOM}"; modulo_ausente="ausente${RANDOM}${RANDOM}"
  s_rel="${pat/\*/${azar_s}}"
  sed "s/__MODULO_AUSENTE__/${modulo_ausente}/g" "$BASE/$muestra_s" > "$C/$s_rel"
  esperar 1 "un archivo de test que no puede cargar el código que prueba es rojo" "$s_rel"
  esperar 1 "y su grupo también es rojo, no «un grupo que no existe»" "$s_rel::MuestraSinCodigo"
  # El mismo veredicto k veces (pass^k). Un corredor que da verde una vez y rojo la siguiente
  # con el mismo test —un puerto que queda tomado, un orden que cambia, una caché— pasa el
  # contrato si se mira una sola vez, y después la línea base y el gate deciden al azar. Se
  # repiten los tres grupos discriminantes; los chequeos del contrato se cuentan una vez.
  local k=2 kmax="${REPETICIONES_CORREDOR:-3}" chequeos_contrato
  chequeos_contrato="$CHEQUEOS"
  while [ "$fallos" = 0 ] && [ "$k" -le "$kmax" ]; do
    esperar 0 "repetición $k de $kmax: el grupo que pasa sigue verde" "$p_rel::MuestraQuePasa"
    esperar 1 "repetición $k de $kmax: el que falla sigue rojo" "$f_rel::MuestraQueFalla"
    esperar 1 "repetición $k de $kmax: el que no carga su código sigue rojo" "$s_rel::MuestraSinCodigo"
    [ "$fallos" = 0 ] || echo "  ✗ el corredor no repite su veredicto: el mismo test dio otra cosa en la repetición $k. Es inestable, y un verde suyo no dice nada; buscá qué estado queda entre corridas (archivos, puertos, caché, orden)."
    k=$((k + 1))
  done
  CHEQUEOS="$chequeos_contrato"
  rm -f "$C/$s_rel"
  CHEQUEOS=$((CHEQUEOS + 4))   # --fallas nombra la falla y no la que pasa; el agrupador encuentra el grupo y no uno inexistente
  sal="$(cd "$C" && con_limite "$TOPE_CORRIDA" bash "$CS" --fallas 2>/dev/null)"
  if ! printf '%s\n' "$sal" | grep -q "MuestraQueFalla"; then
    echo "  ✗ \`--fallas\` no nombra la falla de MuestraQueFalla: la línea base saldría vacía con tests rojos"
    printf '%s\n' "$sal" | head -3 | sed 's/^/       │ /'; fallos=1
  elif printf '%s\n' "$sal" | grep -q "MuestraQuePasa"; then
    echo "  ✗ \`--fallas\` nombra a MuestraQuePasa, que pasa: acusaría tests verdes"; fallos=1
  fi
  local reg_p reg_n
  reg_p="${agrupador//\{GRUPO\}/MuestraQuePasa}"; reg_n="${agrupador//\{GRUPO\}/GrupoQueNoExiste}"
  grep -qE -- "$reg_p" "$C/$p_rel" 2>/dev/null \
    || { echo "  ✗ el agrupador «${agrupador}» no encuentra MuestraQuePasa en el CÓDIGO de su muestra ($muestra_p). Se aplica con grep -E al archivo de test, no a la salida del corredor, y sin comillas alrededor. La muestra declara el grupo así:"
         grep -n "MuestraQuePasa" "$BASE/$muestra_p" 2>/dev/null | head -2 | sed 's/^/       │ /'
         fallos=1; }
  ! grep -qE -- "$reg_n" "$C/$p_rel" 2>/dev/null \
    || { echo "  ✗ el agrupador «${agrupador}» encuentra un grupo que no existe"; fallos=1; }
  rm -rf "$C"
  [ "$fallos" = 0 ] && echo "  ✓ corredor verificado: $CHEQUEOS chequeos del contrato con un par discriminante de nombres al azar, y el mismo veredicto ${REPETICIONES_CORREDOR:-3} veces"
  return "$fallos"
}

testigo() {  # <salida de verificar>
  printf '%s\n' "$1" | grep '✓'
  (cd "$BASE" && bash "$CS" --forma 2>/dev/null) | sed 's/^/     /'
}

cd "$BASE" || exit 2
echo "── corredor de tests"

# Lo que deja un intento del arquitecto: scripts/ y tests/ como estaban antes del primero. El
# chequeo de abajo exige que estén limpios antes de lanzarlo, así que volver a HEAD no se lleva
# nada de nadie; lo sin seguir se borra sólo si no estaba antes (antes_sin_seguir).
deshacer_intentos() {
  local f
  # De a un archivo: `git checkout -- scripts tests` aborta ENTERO si uno de los dos no tiene
  # nada seguido (un tests/ vacío), y entonces no restaura ni el corredor. Lo encontró su test.
  while IFS= read -r f; do
    [ -n "$f" ] && git checkout -q -- "$f" 2>/dev/null
  done < <(git diff --name-only --relative HEAD -- scripts tests 2>/dev/null)
  while IFS= read -r f; do
    [ -n "$f" ] && ! printf '%s\n' "${antes_sin_seguir:-}" | grep -qxF -- "$f" && rm -f -- "$f"
  done < <(git ls-files --others --exclude-standard -- scripts tests)
}
# La marca de un declarador en curso. Medido el 2026-12-22 en arkanoid: el declarador murió a
# mitad de un intento (lo maté yo) con el corredor a medio escribir, y desde ahí cada
# `metodo planificar` decía «hay cambios sin commitear en scripts/ o tests/: no lanzo al
# arquitecto encima» y el agente del método le preguntaba a la persona qué hacer con un archivo
# que ella nunca tocó. Con la marca, la próxima vez se sabe de quién son esos cambios.
MARCA="$BASE/.metodo/corredor.en-curso"; ANTES="$BASE/.metodo/corredor.antes"
if [ -f "$MARCA" ]; then
  pid_previo="$(sed -n 's/^pid=//p' "$MARCA")"; head_previo="$(sed -n 's/^head=//p' "$MARCA")"
  if [ -n "$pid_previo" ] && ps -o command= -p "$pid_previo" 2>/dev/null | grep -q declarar-corredor; then
    echo "  ✗ hay otro declarador del corredor corriendo en este proyecto (pid $pid_previo): esperá a que termine"; exit 2
  fi
  sucio="$(git status --porcelain -- scripts tests 2>/dev/null)"
  if [ -n "$sucio" ] && [ "$head_previo" = "$(git rev-parse HEAD 2>/dev/null)" ]; then
    antes_sin_seguir="$(cat "$ANTES" 2>/dev/null)"
    deshacer_intentos
    echo "  ⊘ deshice lo que dejó un intento anterior del arquitecto que se cortó sin terminar (pid $pid_previo):"
    printf '%s\n' "$sucio" | sed 's/^/       /'
  elif [ -n "$sucio" ]; then
    echo "  ⊘ un intento anterior se cortó, pero desde entonces hubo commits: no deshago nada a ciegas"
  fi
  rm -f -- "$MARCA" "$ANTES"
fi

salida="$(verificar)"; rc=$?
if [ "$rc" = 0 ]; then testigo "$salida"; exit 0; fi
[ "$rc" = 2 ] && { printf '%s\n' "$salida"; exit 2; }
if [ "${SOLO_VERIFICAR:-0}" = 1 ]; then printf '%s\n' "$salida"; exit 1; fi
[ -s "$ENCARGO" ] || { echo "  ✗ no hay $ENCARGO: el stack lo dice el encargo"; exit 1; }
if [ -n "$(git status --porcelain -- scripts tests 2>/dev/null)" ]; then
  echo "  ✗ hay cambios sin commitear en scripts/ o tests/: no lanzo al arquitecto encima"
  git status --porcelain -- scripts tests 2>/dev/null | sed 's/^/       /'
  # Sin marca no se sabe de quién son, y no se tocan. Pero el caso común es uno solo: un
  # intento del arquitecto que se cortó antes de que existiera la marca, o con la Mac apagada.
  if git status --porcelain -- scripts tests 2>/dev/null | grep -qE "^.. ($CS|scripts/corredor/)"; then
    echo "     Si son de un intento anterior del arquitecto que se cortó (el corredor a medio escribir),"
    echo "     no son de nadie y se descartan así; si los escribiste vos, commitealos:"
    git diff --name-only HEAD -- scripts tests 2>/dev/null | sed 's/^/       git checkout -- /'
    git ls-files --others --exclude-standard -- scripts tests 2>/dev/null | sed 's/^/       rm -- /'
  fi
  exit 1
fi
# Antes de gastar intentos: ¿responden los modelos? Con NVIDIA no había ninguna sonda, y un
# modelo caído se veía como tres intentos fallidos del arquitecto (inventario del 2026-12-22).
if [ "${SONDA_NVIDIA:-0}" = 1 ] && ! modelos_nvidia_responden; then
  echo "  ⊘ no lanzo al arquitecto: un modelo de esta corrida no responde. No es el corredor ni el encargo; reintentá cuando vuelva."
  exit 2
fi

previo="$salida"
# Lo que ya estaba sin seguir ANTES DEL PRIMER intento. Tomado por intento, lo que dejaba el 1 se
# contaba como «ya estaba» en el 2 y sobrevivía a la limpieza final: medido el 2026-12-21, con
# el arquitecto real quedaron sueltos scripts/corredor/ y un cargador en tests/.
antes_sin_seguir="$(git ls-files --others --exclude-standard | sort)"
mkdir -p "$BASE/.metodo"
# La carpeta se ignora sola: sin esto, en un proyecto cuyo .gitignore no la nombra, el log contaba como
# «algo que tocó el agente» y se borraba, justo cuando había que leerlo.
[ -e "$BASE/.metodo/.gitignore" ] || echo '*' > "$BASE/.metodo/.gitignore"
printf 'pid=%s\nhead=%s\n' "$$" "$(git rev-parse HEAD 2>/dev/null)" > "$MARCA"
printf '%s\n' "$antes_sin_seguir" > "$ANTES"
# Si lo cortan (Ctrl-C, kill, se cierra la terminal), deshace como al final. Un SIGKILL o la
# Mac apagada no pasan por acá: para eso queda la marca, que la próxima corrida lee arriba.
TERMINO=0
al_salir() {
  [ "$TERMINO" = 1 ] || deshacer_intentos
  rm -f -- "$MARCA" "$ANTES"
}
trap al_salir EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
# Lo que el agente tocó fuera de lo que puede tocar, vuelve a como estaba ANTES DEL AGENTE, no a
# HEAD: lo que la persona tenía sin commitear es suyo. Medido el 2026-12-27 con su test (lo vio la
# G2 de Qwen): con el encargo recién editado y sin commitear, `git checkout -- OBJETIVO.md` borraba
# esa edición y el mensaje se la cargaba al agente. `git stash create` saca la foto sin tocar el
# árbol ni la lista de stashes; sin cambios no devuelve nada y la foto es HEAD.
# Un archivo sin seguir que ya estaba no se toca ni se nombra: no hay foto con qué compararlo.
FOTO="$(git -c user.name=metodo -c user.email=metodo@local stash create 2>/dev/null)"
[ -n "$FOTO" ] || FOTO=HEAD
deshacer_fuera() {
  local f fuera=""
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    case "$f" in "$CS"|scripts/corredor/*|tests/*|.metodo/*) continue ;; esac
    if git cat-file -e "$FOTO:./$f" 2>/dev/null; then
      git restore --source="$FOTO" --worktree -- "$f" || { echo "  ✗ no pude devolver $f a como estaba"; continue; }
    elif printf '%s\n' "$antes_sin_seguir" | grep -qxF -- "$f"; then continue
    else rm -rf -- "$f"; fi
    fuera="$fuera $f"
  done < <( { git diff --name-only --relative "$FOTO"; git ls-files --others --exclude-standard; } | sort -u)
  [ -n "$fuera" ] && echo "  ⊘ deshice lo que tocó fuera de su alcance:$fuera"
  return 0
}
commitear_declarado() {
  local forma g x f declarados
  # Los tests que haya dejado, salvo el soporte: un test acá no lo juzga nadie.
  forma="$(bash "$CS" --forma 2>/dev/null)"
  for g in $(printf '%s\n' "$forma" | sed -n 's/^tests=//p'); do
    for x in $g; do
      if [ -f "$x" ] && ! git ls-files --error-unmatch -- "$x" >/dev/null 2>&1; then rm -f -- "$x"; fi
    done
  done
  # Los archivos EXACTOS: un pathspec que no casa nada (`tests` sin soporte) hacía fallar el
  # commit, y el `2>/dev/null` lo tapaba. Lo encontró su test el 2026-12-21.
  declarados=()
  while IFS= read -r f; do [ -n "$f" ] && declarados+=("$f"); done \
    < <( { git diff --name-only --relative -- "$CS" scripts/corredor tests
           git ls-files --others --exclude-standard -- "$CS" scripts/corredor tests; } | sort -u)
  if [ "${#declarados[@]}" -gt 0 ]; then
    git add -- "${declarados[@]}" \
      && git -c user.name="${GIT_AUTHOR_NAME:-metodo}" -c user.email="${GIT_AUTHOR_EMAIL:-metodo@local}" \
           commit -qm "Corredor de tests declarado (arquitecto)" -- "${declarados[@]}" \
      || { echo "  ✗ el corredor se verificó pero no pude commitearlo"; return 1; }
  fi
  return 0
}

# ── Antes de escribir uno: ¿alguno de los ya resueltos es el de este encargo? ───────────────
# Medido el 2026-12-27 (Super VL, encargo en Python con biblioteca estándar): escribir el corredor
# de cero salió 4 de 7 veces, con las mismas trampas del contrato en todas. ELEGIR es una lectura;
# escribirlo, ochenta líneas de shell sin poder correrlas. Quién decide el stack no cambia —el
# arquitecto, leyendo el encargo— y quién juzga tampoco: el elegido pasa por el mismo verificador.
# Sin elección válida, o si el elegido no pasa, sigue el camino de siempre. No es una lista de
# lenguajes soportados: un stack que no está acá se declara como hasta ahora.
# CORREDORES_DIR vacía apaga este paso.
CORREDORES="${CORREDORES_DIR-$AQUI/../plantillas/corredores}"
elegir_corredor() {
  local d n opciones="" elegido ses rel dest
  [ -n "$CORREDORES" ] && [ -d "$CORREDORES" ] || return 1
  for d in "$CORREDORES"/*/; do
    [ -s "$d/cuando.txt" ] && [ -d "$d/arbol" ] || continue
    opciones="$opciones
- $(basename "$d"): $(tr '\n' ' ' < "$d/cuando.txt")"
  done
  [ -n "$opciones" ] || return 1
  echo "  ▶ $AGENTE elige entre los corredores ya resueltos"
  local log="$BASE/.metodo/corredor.log" desde tramo err seguidos=0
  while :; do
  ses="$(mktemp -d "${TMPDIR:-/tmp}/corredor-sesion.XXXXXX")" || return 1
  rm -f -- "$BASE/scripts/corredor/elegido.txt"   # la respuesta es la de esta vez
  desde=0; [ -f "$log" ] && desde="$(wc -l < "$log" | tr -d ' ')"
  ( cd "$BASE" && XDG_DATA_HOME="$ses" con_limite "${LIMITE_ELEGIR_CORREDOR:-300}" \
      opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} "Tu única tarea: decir con qué corredor de tests se prueba el producto que pide ${ENCARGO}. Leelo y elegí de esta lista el que corresponde al lenguaje y a las restricciones del encargo:
$opciones
- ninguno: si la lista no tiene el lenguaje del encargo, o si el encargo pide otra herramienta de pruebas o algo que la descripción excluye. Es una respuesta válida: después se escribe uno a medida.
Casi ningún encargo dice con qué se prueba. Si no lo dice, no es motivo para descartar: alcanza con que coincida el lenguaje. Da igual que el producto sea un sitio, un comando o una biblioteca.
Escribí en el archivo scripts/corredor/elegido.txt una sola palabra: el nombre tal cual está en la lista, o ninguno. No escribas nada más ni toques otro archivo." ) >> "$log" 2>&1 < /dev/null
  rm -rf -- "$ses"
  elegido=""
  [ -f "$BASE/scripts/corredor/elegido.txt" ] \
    && elegido="$(tr -d '[:space:]`' < "$BASE/scripts/corredor/elegido.txt")"
  [ -z "$elegido" ] || break
  # Sin respuesta porque la plataforma cortó no es «ninguno»: se vuelve a preguntar.
  tramo="$(mktemp "${TMPDIR:-/tmp}/corredor-tramo.XXXXXX")"
  tail -n +"$((desde + 1))" "$log" > "$tramo" 2>/dev/null
  err="$(error_del_agente "$tramo")"; rm -f -- "$tramo"
  corte_pasajero "$err" || break
  seguidos=$((seguidos + 1))
  echo "  ↻ la plataforma cortó la elección ($err): vuelvo a preguntar si queda margen ($seguidos de ${PLAN_CORTES_MAX:-2})"
  esperar_corte "$seguidos" || break
  done
  deshacer_fuera
  deshacer_intentos
  # Sólo un nombre de la lista: lo que escribe el agente no se usa como ruta.
  n=""
  for d in "$CORREDORES"/*/; do
    [ -s "$d/cuando.txt" ] && [ "$(basename "$d")" = "$elegido" ] && n="$elegido"
  done
  if [ -z "$n" ]; then
    echo "  · ninguno de los ya resueltos (contestó «$(printf '%s' "${elegido:-nada}" | cut -c1-40)»): lo escribe el arquitecto"
    return 1
  fi
  while IFS= read -r rel; do
    rel="${rel#./}"; dest="$BASE/$rel"
    # Lo que ya es del proyecto no se pisa; el corredor y las muestras son de este paso.
    case "$rel" in "$CS"|scripts/corredor/*) ;; *) [ -e "$dest" ] && continue ;; esac
    mkdir -p "$(dirname "$dest")" && cp -L "$CORREDORES/$n/arbol/$rel" "$dest"
  done < <(cd "$CORREDORES/$n/arbol" && find . \( -type f -o -type l \) | sort)
  salida="$(verificar)"; rc=$?
  if [ "$rc" = 0 ] && commitear_declarado; then
    echo "  ✓ corredor elegido: $n"
    return 0
  fi
  echo "  ⊘ el corredor «${n}» no pasa la verificación en este proyecto: lo escribe el arquitecto"
  printf '%s\n' "$salida" | grep '✗' | head -3 | sed 's/^/   /'
  deshacer_intentos
  return 1
}
if elegir_corredor; then
  TERMINO=1
  testigo "$salida"
  exit 0
fi

cortes=0; seguidos=0; intento=0
while [ "$intento" -lt "$INTENTOS" ]; do
  intento=$((intento + 1))
  echo "  ▶ intento $intento/$INTENTOS · $AGENTE declara el corredor para el stack del encargo"
  # El alcance que dice el pedido es el MISMO que se le permite abajo (`fuera`). Medido el 2026-12-27
  # (Super VL, Python): decía «no toques ningún otro archivo», el corredor necesitaba uno de soporte
  # en tests/ que el método sí aceptaba, y el arquitecto anunció 71 veces que lo iba a crear sin
  # crearlo. Se gastaron los tres intentos.
  pedido="Tu única tarea: declarar el corredor de tests de este proyecto para el stack que fija ${ENCARGO} (leelo: «Decisiones cerradas» dice lenguaje y cómo se usa; si no dice cómo se prueba, elegí el corredor que ya venga con ese lenguaje, sin instalar nada).
1. En ${CS}, escribí para este stack las TRES funciones correr_suite, fallas y forma (marcadas «DECLARAR» o «ADAPTAR»; si forma no existe, agregala con esa forma: imprime «tests=<patrón glob>» y «agrupador=<regex grep -E con {GRUPO}>»: el agrupador se aplica al CÓDIGO FUENTE del archivo de test, no a la salida del corredor, y va sin comillas alrededor). Lo demás del archivo no se toca. Leé sus comentarios: ahí está el contrato de códigos.
2. Escribí tres muestras en scripts/corredor/: muestra-pasa.<ext> con un grupo llamado exactamente MuestraQuePasa que tiene un test que pasa; muestra-falla.<ext> con un grupo MuestraQueFalla cuyo test falla; y muestra-sin-codigo.<ext> con un grupo MuestraSinCodigo que carga, como cargan los tests reales al código del producto, un módulo llamado literalmente __MODULO_AUSENTE__ (el método lo reemplaza por un nombre que no existe), en la cabecera del archivo y antes de declarar el grupo, donde los tests reales cargan el producto. Es el estado de todo test antes de que exista su implementación, y tiene que dar ROJO (1), por archivo y por grupo: un archivo de test que no puede cargar lo que prueba falló, no es «un grupo que no existe». Las dos primeras muestras no usan el código del producto. El método las copia con otros nombres, siguiendo tu patrón «tests=», y te juzga con ellas.
3. Si los tests de este stack necesitan cómo cargar el código del producto (por ejemplo funciones que viven dentro de un HTML), dejá ese cargador como archivo de soporte dentro de tests/, con un nombre que NO case con tu patrón de tests, y nombralo en una línea «nota=» que imprima forma. Las notas las lee el planificador.
4. Si el corredor necesita algún otro archivo para poder correr lo que hay en tests/ —uno vacío que haga importable la carpeta, una configuración—, creálo dentro de tests/, también con un nombre que NO case con tu patrón: está permitido, se commitea con el corredor y no hace falta preguntar.
Sólo podés usar lo que ya está instalado en esta máquina. No instales dependencias. Podés escribir en ${CS}, en scripts/corredor/ y en tests/ (soporte, no tests); nada más. Los scripts del método que nombran los comentarios (declarar-corredor.sh) NO están en este proyecto ni te hacen falta: no los busques afuera, el arnés rechaza leer fuera de este directorio y tu sesión termina ahí. La verificación la corre el método, no vos: si tenés bash podés probar antes (bash ${CS} --forma, y bash ${CS} con una copia de cada muestra en tests/, que borrás después); si no lo tenés, no lo busques ni lo intentes —el método te devuelve lo que encontró, chequeo por chequeo—. Para cambiar el archivo usá edit con un trozo copiado tal cual de lo que leíste, o reescribilo entero con write."
  if [ -n "$previo" ]; then
    pedido="$pedido
Lo que la verificación encontró la última vez:
$previo"
  fi
  log="$BASE/.metodo/corredor.log"; mkdir -p "$BASE/.metodo"
  # Una sesión que termina SIN escribir el corredor se sigue en la MISMA sesión (`--continue`), no
  # se gasta un intento entero en volver a leer. Medido el 2026-12-22 (clasificados, Super VL):
  # dos de tres intentos se fueron buscando los scripts del método fuera del proyecto y
  # terminaron sin tocar nada. Es el mismo arreglo que el arquitecto de tests tiene desde el
  # 2026-12-21 (escribir-tests.sh), que acá faltaba. Cada intento con sus propias sesiones, fuera
  # del proyecto y borradas al terminar, para que `--continue` siga la suya y no otra que esté
  # abierta. «No escribió» es el CONTENIDO igual al de antes (hash), no «git diff vacío»: un
  # archivo ya agregado al índice da diff vacío aunque haya cambiado (G2, Qwen, 2026-12-22).
  ses="$(mktemp -d "${TMPDIR:-/tmp}/corredor-sesion.XXXXXX")"
  ya_en_log=0; [ -f "$log" ] && ya_en_log="$(wc -l < "$log" | tr -d ' ')"
  (
    cd "$BASE" || exit 2
    huella() { cat -- "$CS" 2>/dev/null | git hash-object --stdin; }
    antes_cs="$(huella)"
    export XDG_DATA_HOME="$ses"
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} "$pedido" 2>&1 < /dev/null
    rc_ag=$?
    seguir=0
    while [ "$rc_ag" = 0 ] && [ "$seguir" -lt "${SEGUIMIENTOS_CORREDOR:-2}" ] \
          && [ "$(huella)" = "$antes_cs" ]; do
      seguir=$((seguir+1))
      echo "  ↻ seguimiento $seguir: la sesión terminó sin tocar $CS; sigue la MISMA sesión" | tee /dev/fd/3
      AVANCE_EN=. con_limite "${LIMITE_SEGUIMIENTO_CORREDOR:-$SIN_AVANCE_S}" opencode run --continue --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} \
        "Tu sesión terminó y ${CS} sigue sin las funciones declaradas. No vuelvas a leer lo que ya leíste ni busques nada fuera de este proyecto: lo que necesitás está acá. Escribí AHORA correr_suite, fallas y forma en ${CS}, y las tres muestras en scripts/corredor/, con edit o write." 2>&1 < /dev/null
      rc_ag=$?
    done
    exit "$rc_ag"
  ) 3>&1 >> "$log" 2>&1
  rm -rf -- "$ses"
  # Si la PLATAFORMA cortó el intento, el agente no llegó a trabajar y lo que la verificación
  # encuentre después no es suyo. Medido el 2026-12-22 en clasificados-v2: NVIDIA contestó
  # «input rejected by content safety screening» a los tres intentos, y el declarador informó
  # tres veces «falta scripts/corredor/muestra-sin-codigo» —cierto en la letra, falso en el
  # sujeto—, y además se lo pasaba al arquitecto como lo que tenía que arreglar. El detector es
  # el mismo de las tareas (`error_del_agente`, _comun.sh), sobre la parte del log de ESTE intento.
  corte=""; pedido_rechazado=""
  if [ -s "$log" ]; then
    tramo="$(mktemp "${TMPDIR:-/tmp}/corredor-tramo.XXXXXX")"
    tail -n +"$((ya_en_log + 1))" "$log" > "$tramo"
    corte="$(error_del_agente "$tramo")" || corte=""
    pedido_rechazado="$(sed 's/\x1b\[[0-9;]*m//g' "$tramo" \
              | sed -n 's/.*permission requested: \([A-Za-z_]*\) (\([^)]*\)).*/\1 \2/p' | head -1)"
    rm -f -- "$tramo"
  fi
  deshacer_fuera
  salida="$(verificar)"; rc=$?
  if [ "$rc" = 0 ]; then
    commitear_declarado || exit 1
    TERMINO=1
    testigo "$salida"
    exit 0
  fi
  # Un permiso que el arnés rechaza NO es un corte de la plataforma: lo pidió el agente, casi
  # siempre para leer fuera del proyecto, y la sesión terminó por eso. Medido el 2026-12-22 en
  # arkanoid: «external_directory (/…/metodo-agentes/*); auto-rejecting» y el declarador
  # informó «la plataforma cortó el intento 1 … el agente no llegó a trabajar». Es un intento
  # del agente, y el siguiente tiene que saber qué lo terminó.
  case "$corte" in "permiso denegado por el arnés"*)
    afuera="$pedido_rechazado"
    echo "  ✗ el intento $intento terminó porque el arnés rechazó un permiso que pidió el agente${afuera:+ ($afuera)}: no es la plataforma."
    case "$afuera" in
      external_directory*) consejo="no leas ni escribas fuera de este proyecto; lo que necesitás está acá" ;;
      doom_loop*) consejo="${corte#*bucle del agente: }. No repitas una llamada que ya falló igual: si la herramienta no existe, no va a aparecer; hacelo con las que tenés" ;;
      *) consejo="no vuelvas a pedirlo: hacé la tarea con las herramientas que tenés" ;;
    esac
    previo="$salida
  ✗ tu sesión anterior terminó porque pediste un permiso que el arnés rechaza${afuera:+ ($afuera)}: $consejo."
    corte=""; continue ;;
  esac
  if [ -n "$corte" ] && corte_pasajero "$corte"; then
    seguidos=$((seguidos + 1))
    if [ "$seguidos" -le "${PLAN_CORTES_MAX:-2}" ]; then
      echo "  ↻ la plataforma cortó la declaración: $corte. No cuenta como intento; espero y sigo ($seguidos de ${PLAN_CORTES_MAX:-2})"
      esperar_corte "$seguidos"
      intento=$((intento - 1)); continue
    fi
  else seguidos=0
  fi
  if [ -n "$corte" ]; then
    echo "  ⊘ la plataforma cortó el intento $intento: $corte. El agente no llegó a trabajar: no es un defecto del corredor."
    cortes=$((cortes + 1))
    continue
  fi
  printf '%s\n' "$salida"
  previo="$salida"
done
if [ "$cortes" = "$INTENTOS" ]; then
  echo "  ⊘ no pude declarar el corredor: la plataforma cortó los $INTENTOS intentos (último: $corte). Log: .metodo/corredor.log"
  rc_final=2
else
  echo "  ✗ el corredor no quedó declarado en $INTENTOS intentos. Log: .metodo/corredor.log"
  rc_final=1
fi
# Se deja el árbol como estaba: un corredor a medio declarar no se le pasa al planificador.
deshacer_intentos
TERMINO=1
exit "$rc_final"
