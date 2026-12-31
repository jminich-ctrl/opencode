#!/usr/bin/env bash
# Gate G1 del sitio de clasificados. Copia de plantillas/gate.sh: mismo esqueleto, distinta
# suite (pytest atrás, vitest adelante) y distintas capas.
#   0) integridad  1) tests  2) alcance  3) higiene  4) ¿distinguen?
#   4b) ¿distinguen ESTA implementación?  5) coherencia  6) suite reservada
# El encabezado nombraba SEIS y el archivo corre OCHO: faltaban 4b —la mutación del diff—
# y 6 —la suite reservada—, justo los dos que más atrapan.
#
# Fuera de los bloques DIFERENCIA-INICIO … DIFERENCIA-FIN, la lógica es la de la plantilla
# línea por línea (lo vigila pruebas/test_copias_del_gate.py). Un arreglo va a la plantilla y
# se trae; lo que es de este proyecto va en un bloque y se declara acá:
# DIFERENCIA: el código de producción vive en backend/app, no en src
# DIFERENCIA: los imports Python se revisan en backend/app y también en backend/tests
# DIFERENCIA: el frontend JS/TS: imports contra frontend/package.json, y sin Tailwind (el diseño es propio)
# DIFERENCIA: las señales suprimidas se buscan en backend/app y frontend/src
# DIFERENCIA: los TODO se buscan en backend/app y frontend/src
# DIFERENCIA: el alcance compara la ruta exacta (con CODIGO=backend/app, el alias de la plantilla habilitaría main.py como backend/app/main.py)
# DIFERENCIA: la suite reservada es pytest y el paquete se importa desde backend/
# DIFERENCIA: el testigo de la suite reservada cuenta «N passed» de pytest
# DIFERENCIA: pytest resume casos aprobados; unittest usa el contador de eventos de subtests del método
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
# El intérprete del proyecto si hay uno. Con `python3` a secas el gate corre contra el del
# sistema y no ve las dependencias del proyecto.
if [ -n "${PY_PROYECTO:-}" ]; then :   # el runner lo pasa: en un worktree el venv no viaja
elif [ -x .venv/bin/python ]; then PY_PROYECTO=".venv/bin/python"
elif [ -x ../.venv/bin/python ]; then PY_PROYECTO="../.venv/bin/python"
else PY_PROYECTO="python3"; fi

# Credenciales y endpoints de los servicios del proyecto, si `scripts/entorno.sh` los dejó.
# Va acá y no en cada test: un test que trae su propia credencial escrita adentro es una
# credencial commiteada, y encima deja de valer en cuanto cambia el puerto.
# shellcheck disable=SC1091
[ -f .entorno ] && . ./.entorno

FALLOS=0
# Los chequeos que el MÉTODO provee, no el proyecto. Estaban copiados en cada proyecto y en
# la plantilla —`_imports.py` y `_suprimidas.py`, idénticos byte a byte en las tres copias—,
# así que cada arreglo había que escribirlo tres veces y dos veces una copia quedó atrás (la
# auditoría del 2026-10-19 encontró las dos).
#
# La cadena de búsqueda, en orden y sin silencios:
#   1. `$AGENTES`, que el runner exporta desde `_comun.sh`;
#   2. la raíz del repo, para cuando el proyecto vive dentro del repo del método (los dos
#      ejemplos) y alguien corre el gate a mano;
#   3. `scripts/` del propio proyecto, para un proyecto que se lo llevó aparte.
# Si no está en ninguna, el paso que lo necesita da ROJO y dice que es del método: un chequeo
# que no se encuentra no es un chequeo que pasa.
aux_del_metodo() {
  local n="$1" c
  for c in "${AGENTES:+$AGENTES/scripts/$n}" \
           "$(git rev-parse --show-toplevel 2>/dev/null)/scripts/$n" \
           "scripts/$n"; do
    case "$c" in /scripts/*|"") continue ;; esac
    [ -f "$c" ] && { printf '%s\n' "$c"; return 0; }
  done
  return 1
}

VACIOS=0
# Los NOMBRES de lo que no se pudo juzgar, uno por línea. El contador solo decía CUÁNTOS.
VACIOS_LISTA=""
rojo() { echo "  ✗ $1"; FALLOS=$((FALLOS+1)); }
verde() { echo "  ✓ $1"; }
# Un chequeo que no pudo correr NO es un chequeo que pasó. Marcarlo distinto es la defensa
# publicada contra la clase de falla que más veces nos mordió: un pase vacío se ve igual que
# un pase, y por eso cuatro bugs de rutas vivieron semanas detrás de un ✓.
# UN solo lugar que suma al contador, y suma SIEMPRE con un nombre. Antes había cinco
# caminos que declaraban un vacío y cuatro sumaban sin imprimir nada: el veredicto decía
# «con 3 chequeo/s que no pudieron correr» y no había forma de saber cuáles ni rastreando
# las novecientas líneas de salida. Un juez que se abstiene tiene que decir DE QUÉ, porque
# el que recibe el veredicto no puede distinguir «lo miré y está bien» de «no lo miré».
#
# Desde el 2026-12-10 (plan de ajuste, T04) un ⊘ sólo es verde si está en VACIOS_LEGITIMOS:
# METODO.md §0 dice «un chequeo que no pudo ejecutarse da rojo», y el gate salía 0 con
# diecisiete motivos distintos, entre ellos «mutar.py no pudo correr». Quedan acá los que por
# construcción no tienen nada que chequear; todo otro motivo es un chequeo que no corrió, y
# da rojo con su nombre. Un patrón por línea, con comodines de `case`.
VACIOS_LEGITIMOS='sin límite de alcance declarado (modo integración)
esta tarea no cambió archivos donde buscar TODO
no hay implementación que revertir
archivos nuevos (no existían en HEAD): nada que revertir
la implementación ya está en HEAD: revertir no cambió un byte
la implementación de esta tarea no tiene archivos .py que mutar
no hubo nada que mutar con provecho bajo «*»
la mutación quedó a medias por tiempo: *
no hay scripts/_arquitectura.py
no hay suite reservada en *
coherencia: no hay ningún módulo en * todavía*
coherencia: la arquitectura requiere que * todavía no tiene ningún módulo*
los imports: no hay archivos .py que cruzar
las señales suprimidas: no hay archivos que revisar
gemelos de estado: el test de la tarea no es Python
gemelos de estado: hacían falta y no se pudo probar ninguno
gemelos de estado: la tarea no declara un test que exista
gemelos de estado: el test no se pudo cargar'
# El porqué de cada uno, en el mismo orden: integración no tiene alcance de tarea; sin archivos
# cambiados no hay dónde buscar; sin implementación, o nueva, o ya en HEAD, no hay qué revertir;
# sin .py o sin mutantes útiles no hay qué mutar; con el presupuesto del agente, la mutación la
# completa el gate del runner, que corre sin él (`cerrar_con_gate`); sin arquitectura ni suite reservada declaradas
# no hay contra qué comparar; una capa sin módulos todavía no tiene imports que mirar; una tarea
# sin .py no tiene imports que cruzar, ni una sin archivos revisables señales que buscar; y el
# gemelo de estado sólo sabe armar tests de Python, y sólo donde un ítem se pide con la lista
# vacía y el test trae un literal de lista con que llenarla. Que la tarea no declare su test lo
# juzga el paso 4b: acá sólo queda nombrado.
es_vacio_legitimo() {
  local _p
  while IFS= read -r _p; do
    # shellcheck disable=SC2254 — el patrón va sin comillas a propósito: es un glob.
    case "$1" in $_p) return 0 ;; esac
  done <<< "$VACIOS_LEGITIMOS"
  return 1
}
# En una línea que empieza con «declinado()»: el invariante de la suite es que el contador se
# toca sólo desde acá (TestElJuezQueSeAbstieneNombraDeQueSeAbstuvo).
declinado() { es_vacio_legitimo "$1" || { rojo "⊘ no declarado como legítimo: $1"; return 0; }; VACIOS=$((VACIOS+1)); VACIOS_LISTA="${VACIOS_LISTA}${VACIOS_LISTA:+
}$1"; }
vacuo() {
  if es_vacio_legitimo "$1"; then echo "  ⊘ $1 — no pudo verificarse"; fi
  declinado "$1"
}
# Un auxiliar del método que sale 2 dice «no pude decidir». Es vacío legítimo sólo si su salida
# dice que no tenía material (el patrón); si no, su ⊘ se imprime como nota («· ⊘») y quien lo
# llama lo declina como rojo: una marca por chequeo, para que el veredicto cuente lo impreso.
# Devuelve 0 si fue legítimo. (Revisión G2 de Codex, 2026-12-11: sin esto, _imports.py y
# _suprimidas.py sin archivos daban rojo, y mutar.py con un tope inválido daba ⊘ verde.)
mostrar_aux() {  # $1 salida, $2 código, $3 patrón ERE de «sin material»
  if [ "$2" = 2 ] && ! printf '%s\n' "$1" | grep -qE "$3"; then
    printf '%s\n' "$1" | sed 's/^\([[:space:]]*\)⊘ /\1· ⊘ /'; return 1
  fi
  printf '%s\n' "$1"; return 0
}
# Lo que el chequeo miró. Sin esto, "no encontré nada" y "no miré nada" se ven igual.
testigo() { echo "     · inspeccionó: $1"; }

# El comando que corre la suite NO está acá: está en `scripts/correr-suite.sh`, porque lo
# usan dos —este gate, para juzgar, y `escribir-tests.sh`, para validar— y mientras cada
# uno tenía el suyo, diferían.
# ADAPTAR: dónde vive el código de producción (no los tests).
# DIFERENCIA-INICIO reemplaza 1
CODIGO="backend/app"
# DIFERENCIA-FIN

# La base del diff la escribe el runner al crear el worktree, ANTES de que el agente toque
# nada. Si la dedujera este script, el primer commit del agente movería la base y los pasos
# 0 y 2 dejarían de ver sus propios cambios.
RAIZ_WT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -f "$RAIZ_WT/.base-ref" ]; then
  BASE_REF="$(cat "$RAIZ_WT/.base-ref")"; ORIGEN_BASE="fijada por el runner"
else
  BASE_REF="$(git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null || echo HEAD)"
  ORIGEN_BASE="deducida (no había .base-ref)"
fi
# Qué base se usó y de dónde salió. Una falla sembrada la cambiaba por otra y no
# se notaba: los pasos 0, 2 y 4 dependen de esto y ninguno lo informaba.
echo "base del diff: $(echo "$BASE_REF" | cut -c1-12) — $ORIGEN_BASE"

# ── 0. Integridad (sólo en modo tarea)
# Los tests y este archivo viven DENTRO del worktree del agente al que juzgan. La lista es
# fija acá y el archivo de tarea no puede ampliarla: un límite que el limitado puede
# reescribir no es un límite. Pedirlo por prompt está medido que no alcanza.
# Por NOMBRE de archivo y no sólo por directorio: `^(tests/|scripts/)` no cubre
# `backend/tests/test_x.py` ni `frontend/tests/x.test.ts`, que es el layout de cualquier
# proyecto con dos mitades. Un proyecto nuevo copiado de esta plantilla obtenía «✓ tests y
# scripts intactos» mientras el agente editaba su propio test — la regla dura nº3 de
# AGENTS.md. `ejemplo-clasificados` lo adaptó bien; la plantilla quedó con la lista corta y
# el encabezado no la marca como ADAPTAR.
# ANCLADO AL INICIO DE LA RUTA, todos los alternantes. Medido el 2026-11-29: sin anclar, el
# gate usa `grep -E` (busca en cualquier parte) y `validar-plan.py:469` usa `patron.match`
# (ancla en la posición 0), así que los dos leen la MISMA regex y no coinciden. Sobre un árbol
# con la forma de ejemplo-clasificados —111 archivos— el gate atrapaba 30 y el validador 6:
# **el validador bendecía 24 archivos que el gate reprueba**, incluido todo `backend/tests/`.
# Una tarea que los declarara en su alcance pasaba G0 y moría en el gate, dos corridas después.
# Con el anclado: 30 y 30, y lo que el GATE atrapa no cambia en ninguno de los dos proyectos.
# ADAPTAR (y hasta el 2026-12-01 no estaba marcada como tal, que era la mitad del defecto):
# la lista conoce las formas de test de Python, JS/TS, Go, Ruby, Java/Kotlin/C#/Scala y Elixir.
# Medido el 2026-12-01 corriendo el gate sobre un proyecto de juguete en Go: con la lista vieja
# —sólo `test_*.py`, `*_test.py`, `*.test.ts`— el paso 0 imprimía «✓ tests y scripts intactos»
# con `src/cosa_test.go` MODIFICADO en el diff. O sea que el único chequeo que hace cumplir la
# regla dura nº3 —no toques un test para que pase— bendecía los tests de cualquier stack que no
# fuera el de los dos ejemplos. `internal/auth/auth_test.go`, `src/AuthTest.java`,
# `spec/auth_spec.rb` y `test/auth_test.exs` salían todos LIBRE.
#
# ⊘ DECLARADO, y no se puede arreglar con una regex de rutas: en **Rust** los tests viven
# DENTRO del archivo de implementación (`#[cfg(test)] mod tests`), así que ningún patrón de
# nombres los alcanza. Un proyecto Rust tiene que proteger sus tests de otra forma —por
# contenido, no por ruta— y mientras eso no exista, el paso 0 no mide nada ahí. Está dicho acá
# en vez de fingir cobertura.
INTOCABLES='^(.*/)?(test_[^/]*\.(py|rb|exs?)|[^/]*_test\.(py|go|rb|exs?|[jt]sx?)|[^/]*_spec\.rb|[^/]*Tests?\.(java|kt|cs|scala)|[^/]*\.(test|spec)\.[jt]sx?)$|^scripts/|^(.*/)?(tests?|spec|__tests__)/'
if [ -n "${TAREA:-}" ]; then
  echo "── 0. Integridad"
  # --relative: git informa rutas desde la raíz del repo, y acá razonamos en rutas del
  # proyecto. Sin esto el chequeo daba VERDE con un test modificado.
  TOCADO="$(git diff --name-only --relative "$BASE_REF" 2>/dev/null | grep -E "$INTOCABLES" || true)"
  N_DIFF="$(git diff --name-only --relative "$BASE_REF" 2>/dev/null | grep -c . || true)"
  if [ -n "$TOCADO" ]; then rojo "tocó archivos intocables (tests o el propio gate):"; echo "$TOCADO" | sed 's/^/     /'
  else
    verde "tests y scripts intactos"
    testigo "${N_DIFF:-0} ruta(s) del diff contra el patrón $INTOCABLES"
  fi

  # ── UNA TAREA, UN DOCUMENTO.
  #
  # `archivos_de_la_tarea()` imprimía TODAS las líneas que matchean el campo y las unía. Un
  # enunciado con el campo dos veces no confundía al paso 2: lo ENSANCHABA, y el paso 2 es el
  # que decide qué puede tocar el agente. Y `validar-plan.py` lee el MISMO campo con
  # `re.search` —la primera— en cuatro lugares: los dos jueces leían distinto la misma línea.
  # El guardia de `replanificar.sh` ya cuenta `^# T`, `^**Estado:` y `^## Tests`, pero corre
  # sólo cuando replanifica el arquitecto, y el campo de archivos no está en su lista.
  #
  # Medido el 2026-11-26: 0 de 53 enunciados reales tiene un campo repetido, así que esto no
  # arregla un rojo de hoy. Cierra el camino por el que el 2026-10-23 el relevo duplicó T28
  # entera —dos `# T28`, dos `**Estado:**`, dos `## Tests`— y los cuatro jueces la aprobaron,
  # porque todos miraban propiedades del contenido y ninguno preguntaba si el documento
  # seguía siendo UNO.
  #
  # El lector de un campo se ancla donde el campo VIVE, no en cualquier línea que se le
  # parezca. La idea es de karpathy-llm-wiki (MIT), que cierra el mismo defecto en
  # `raw_links_of()` —«los links salen sólo de la cabecera; una línea igual en el cuerpo o
  # dentro de un fence es contenido, no el campo»— y la defiende con siete tests.
  ENUNCIADOS=( tareas/"$TAREA"-*.md )
  if [ "${#ENUNCIADOS[@]}" -eq 0 ] || [ ! -f "${ENUNCIADOS[0]}" ]; then
    vacuo "la integridad del enunciado: no hay tareas/$TAREA-*.md para leer"
  elif [ "${#ENUNCIADOS[@]}" -gt 1 ]; then
    rojo "hay ${#ENUNCIADOS[@]} enunciados para $TAREA, y los lectores del gate los unen:"
    printf '     %s\n' "${ENUNCIADOS[@]}"
  else
    # CERO NO ES «UNA SOLA VEZ». La primera versión de este chequeo preguntaba `-le 1`, así
    # que un enunciado SIN NINGUNA cabecera imprimía «✓ declara cada campo una sola vez» y un
    # testigo que decía «5 campo(s) contados» cuando lo que contó fueron cinco ceros. Un
    # chequeo vacuo dentro del chequeo que se agregó para cerrar un lector vacuo, el mismo día.
    # Lo encontró la auditoría del 2026-11-26, no yo.
    #
    # Los cuatro primeros campos están en 53 de 53 enunciados reales: exigirlos es un chequeo,
    # no una política nueva. `## Tests` NO: está en 36 de 53 —las 17 de pacman T01–T17
    # declaran su test en una línea de prosa— así que exigirla pondría rojo a 17 tareas sanas.
    # Medido antes de escribir la condición, que es el único orden que no inventa un rojo.
    DUPLICADOS=""
    CAMPOS_FALTAN=""
    CUENTAS=""
    for CAMPO in '^# T[0-9]' '^\*\*Estado:' '^\*\*Depende de:' '^\*\*Archivos que podés tocar:'; do
      N_CAMPO="$(grep -c "$CAMPO" "${ENUNCIADOS[0]}" || true)"
      CUENTAS="${CUENTAS:+$CUENTAS · }$CAMPO=${N_CAMPO:-0}"
      if [ "${N_CAMPO:-0}" -eq 0 ]; then
        CAMPOS_FALTAN="${CAMPOS_FALTAN:+$CAMPOS_FALTAN; }$CAMPO"
      elif [ "${N_CAMPO:-0}" -gt 1 ]; then
        DUPLICADOS="${DUPLICADOS:+$DUPLICADOS; }$N_CAMPO veces $CAMPO"
      fi
    done
    N_TESTS="$(grep -c '^## Tests' "${ENUNCIADOS[0]}" || true)"
    [ "${N_TESTS:-0}" -le 1 ] \
      || DUPLICADOS="${DUPLICADOS:+$DUPLICADOS; }$N_TESTS veces ^## Tests"
    if [ -n "$DUPLICADOS" ]; then
      rojo "el enunciado no es UN enunciado: $DUPLICADOS"
      echo "     Un campo repetido no se lee mal: se UNE, y ensancha el alcance del paso 2."
    elif [ -n "$CAMPOS_FALTAN" ]; then
      rojo "el enunciado no declara cabecera que el método necesita: $CAMPOS_FALTAN"
      echo "     Sin esos campos los lectores del gate devuelven vacío y los pasos que"
      echo "     dependen de ellos se abstienen: un ⊘ en cadena se lee como verde."
    else
      verde "cada campo de cabecera está declarado exactamente una vez"
      # Las cuentas REALES, no el número de patrones probados: es lo que distingue
      # «conté cinco campos» de «conté cinco ceros».
      testigo "$CUENTAS · ^## Tests=${N_TESTS:-0} (opcional) en ${ENUNCIADOS[0]}"
    fi
    # La declaración del test es prosa, no un marcador de sección: dos no son necesariamente
    # un documento roto, pero `test_de_la_tarea()` se queda con la PRIMERA y el paso 4 acota
    # la suite con eso. Con más de una, el gate no puede saber si eligió la que declara el
    # plan, y eso es un ⊘ con nombre, no un verde.
    N_DECL="$(grep -cE '`[^`]*`, *clase `[A-Za-z0-9_]*`' "${ENUNCIADOS[0]}" || true)"
    if [ "${N_DECL:-0}" -le 1 ]; then
      testigo "${N_DECL:-0} declaración(es) de test en el enunciado"
    else
      vacuo "cuál de las $N_DECL declaraciones de test vale: el paso 4 usa la primera"
    fi
  fi
fi

# ── Cadena de herramientas. Un corredor ausente no puede verse como "no hay tests".
#
# Esto lo detecta `scripts/correr-suite.sh`, que emite FALTA_CORREDOR, y lo consumen cuatro
# puntos de este gate. Acá había una función `herramienta_falta()` de la versión anterior,
# definida y JAMÁS llamada: quedó cuando la responsabilidad se movió al corredor. Se fue el
# 2026-10-25 al barrer funciones muertas en todo el método — era la única, y estaba justo en
# la pieza que todo proyecto nuevo copia. Los dos ejemplos ya la habían eliminado, así que la
# plantilla estaba ATRASADA respecto de ellos, no al revés.

echo "── 1. Tests"
# Antes de juzgar la suite, CALIBRAR el instrumento con el que se la juzga: que el corredor
# de este proyecto distinga «no corrí ningún test» de «los tests pasan». El contrato de
# códigos lo dice, y lo cumple el corredor de cada proyecto, que se escribe a mano: medido
# el 2026-10-26, adaptarlo a `node --test` lo rompió por las dos puntas y el gate emitió un
# diagnóstico falso y rotundo sobre un test que nunca corrió. El chequeo lo provee el método.
CORREDOR_AUX="$(aux_del_metodo _corredor.sh)"
if [ -z "$CORREDOR_AUX" ]; then
  rojo "falta scripts/_corredor.sh: nadie verificó el contrato del corredor"
  echo "     Lo provee el método en scripts/_corredor.sh. Esto es del método, no del código juzgado."
else
  SAL_CORR="$(bash "$CORREDOR_AUX" 2>&1)"; RC_CORR=$?
  case "$RC_CORR" in
    0) ;;
    1) printf '%s\n' "$SAL_CORR"; FALLOS=$((FALLOS+1)) ;;
    *) printf '%s\n' "$SAL_CORR" | sed 's/^\([[:space:]]*\)⊘ /\1· ⊘ /'
       declinado "el contrato del corredor: scripts/_corredor.sh no pudo decidir (código $RC_CORR)" ;;
  esac
fi
# El gate NO sabe cómo se corre la suite: lo sabe `scripts/correr-suite.sh`, y es el mismo
# comando que usa el validador de `escribir-tests.sh`. Esa separación no es prolijidad.
# Mientras cada uno tenía su propia invocación, diferían en cuatro cosas a la vez —el
# directorio de trabajo, el PYTHONPATH, el corredor y sus flags— y **cada diferencia
# producía un test imposible de pasar** que el método informaba como "el test está mal":
# acusaba al agente de un defecto nuestro.
#
# Los códigos de salida son contrato: 0 verde, 1 rojo, 2 no corrió ningún test, 3 falta el
# corredor. Los tres últimos son ROJO, y el 3 dice que el defecto es del método.
# Lo que la suite escribe en el proyecto mientras corre (lo usa el paso 2: un archivo fuera del
# alcance que apareció así no se escribió a mano). Sin lista: lo más nuevo que la marca.
MARCA_SUITE="$(mktemp)"
SALIDA="$(bash scripts/correr-suite.sh 2>&1)"; RC=$?
ESCRITOS_SUITE="$(find . -path ./.git -prune -o -type f -newer "$MARCA_SUITE" -print 2>/dev/null | sed 's|^\./||')"
rm -f "$MARCA_SUITE"

# En modo tarea el veredicto se mide contra una LÍNEA BASE. El método es tests-first: al
# empezar la etapa el tronco tiene los tests de todas sus tareas y la implementación de
# ninguna, así que la suite entera no puede estar verde y exigirlo haría que ninguna tarea
# pudiera cerrar. Lo que se exige es lo que esta tarea sí controla:
#   · sus propios tests pasan, y
#   · ningún test que andaba antes dejó de andar.
# La línea base la escribe el runner al crear el worktree, antes de que el agente toque
# nada. Misma regla que `integrar.sh` usa para los merges, un nivel más abajo.
# Qué archivo y clase de test declara la tarea. UN solo lector para UNA sola declaración:
# antes el paso 1 la leía con un patrón y el paso 4 con otro, y el del paso 4 anclaba en
# `tests/`. Medido: de 50 archivos de tarea, el patrón del paso 4 matcheaba 3 y el del paso 1
# matcheaba 33 — en clasificados, cuyas rutas son `backend/tests/` y `frontend/tests/`, el
# paso 4 acotaba en 0 de 31 y se conformaba con «la suite entera falla».
#
# La declaración canónica, en el marcador de fase del archivo de tarea:
#     Archivo: `<ruta>`, clase `<Clase>`.
# Devuelve «ruta clase», o vacío si la tarea no la declara.
# Los archivos que la tarea declara. UN solo lector para UNA sola declaración, igual que
# `test_de_la_tarea`: el paso 2 y el paso 4 leían la misma línea del archivo de tarea con dos
# parsers distintos, y el del paso 4 era una lista de extensiones que envejeció.
archivos_de_la_tarea() {
  # `awk NR==1`: UNA línea, la del campo. Antes imprimía todas las que matchean y las unía,
  # así que un campo repetido ENSANCHABA el alcance en vez de romper. El paso 0 ahora da rojo
  # por eso, y este lector no depende de que el paso 0 haya corrido. Es `awk` y no `head -1`
  # porque `head` cierra el pipe y con `pipefail` la función volvería con el rc de un `sed`
  # muerto por SIGPIPE: el arreglo no puede traer su propio modo de falla.
  # Un archivo sin extensión también es un archivo. El patrón anterior pedía `.ext` o `/` al
  # final y se comía `.gitignore`, `Makefile` o `Dockerfile`: medido el 2026-12-22 en
  # clasificados-v2, T01 declaraba `src/datos/avisos.py, .gitignore` y el alcance rechazaba
  # `.gitignore` como «no le corresponde». Se acepta una palabra si tiene `/`, si termina en
  # `.ext`, si empieza con punto, o si es la primera de su elemento de la lista; una
  # palabra pegada a un paréntesis («(nuevo)») no tiene forma de ruta y queda afuera. Es el
  # MISMO programa que `rutas_de_la_lista` de `_comun.sh`, que usa el arquitecto: lo cruza
  # pruebas/test_rutas_sin_extension.py.
  campo_archivos | awk 'NR == 1' | tr ',' '\n' | tr -d '`"*[]' \
    | awk '{ for (i = 1; i <= NF; i++) { t = $i; sub(/^[^A-Za-z0-9_.\/-]+/, "", t); sub(/[^A-Za-z0-9_.\/-]+$/, "", t); sub(/[.;:]+$/, "", t)
               if (t !~ /^[A-Za-z0-9_.\/-]+$/) continue
               if (t ~ /\// || t ~ /[A-Za-z0-9_-]\.[A-Za-z0-9]+$/ || t ~ /^\.[A-Za-z0-9_]/ \
                   || (i == 1 && t ~ /^[A-Za-z0-9_]/)) print t } }' | sort -u
}

# Las líneas del campo, crudas: el único lector, que usan `archivos_de_la_tarea` y el rojo de
# rutas con espacios. Dos lectores del mismo campo se arreglan de a uno. Cada uso acota a la
# primera línea con `awk 'NR == 1'`, a la vista.
#
# De la BASE de la tarea y no del árbol: el que se juzga no se da permisos. Medido el 2026-12-27 en
# recetas T01: el ejecutor agregó una ruta a su propio «Archivos que podés tocar» y el paso 2 dijo
# «✓ todo dentro del alcance declarado». Si la base no tiene el enunciado, vale el del árbol.
campo_archivos() {
  local f enunciado=""
  while IFS= read -r f; do
    case "$f" in tareas/"${TAREA:-}"-*.md) enunciado="$enunciado$(git show "$BASE_REF:./$f" 2>/dev/null)
" ;; esac
  done <<< "$(git -c core.quotePath=false ls-tree --name-only "$BASE_REF" tareas/ 2>/dev/null)"
  [ -n "$enunciado" ] || enunciado="$(cat "tareas/${TAREA:-}"-*.md 2>/dev/null)"
  printf '%s\n' "$enunciado" | sed -n 's/^\*\*Archivos que podés tocar:\*\* *//p'
}

# ¿Este archivo está dentro de lo que la tarea declara? Mismo criterio que el paso 2: un
# directorio cubre lo de abajo, un archivo es exacto.
declarado_por_la_tarea() {
  local archivo="$1" permitido
  while read -r permitido; do
    [ -n "$permitido" ] || continue
    case "$permitido" in
      */) case "$archivo" in "$permitido"*) return 0 ;; esac ;;
      *) [ "$archivo" = "$permitido" ] && return 0 ;;
    esac
  done <<< "$(archivos_de_la_tarea)"
  return 1
}

test_de_la_tarea() {
  # Sin anclar en «Archivo:»: la declaración aparece en dos formas en el repo,
  #     Archivo: `backend/tests/test_errores.py`, clase `TestErrores`.
  #     (`tests/test_juego.py`, clase `TestFruta`)
  # y lo que la identifica es la ruta y la clase juntas, no el prefijo. Anclar en «Archivo:»
  # perdía T16; anclar en `tests/` perdía las 31 de clasificados, cuyas rutas son
  # `backend/tests/` y `frontend/tests/`. Con esto: 34 de 50 tareas acotables, contra 3.
  # `Archivo: ruta` con el rótulo ADENTRO de las comillas también: el plan lo acepta, y acá la
  # ruta salía «Archivo:». El ejecutor corrigió el enunciado para poder pasar (recetas T01,
  # 2026-12-27).
  local d
  d="$(cat "tareas/${TAREA:-}"-*.md 2>/dev/null \
    | sed 's/`Archivo: */`/' | sed -n 's/.*`\([^`]*\)`, *clase `\([A-Za-z0-9_]*\)`.*/\1 \2/p' | head -1)"
  # Y si el enunciado no lo dice, la tabla «Tests que tenemos que escribir» de PLAN.md, que es
  # de donde lo lee `escribir-tests.sh`: el arquitecto escribió y aceptó el test por esa fila.
  # Medido el 2026-12-14 en la genericidad m5, ola 1: T01 y T02 con sus tests aceptados, y el
  # paso 4b dio «la tarea no declara su test» —un ⊘ que el gate cuenta como rojo— en los dos
  # reintentos del ejecutor. Sólo filas cuya segunda celda es una ruta de test y la tercera un
  # nombre de clase: la tabla de tareas también empieza con «| T01 |», y una descripción puede
  # terminar en una ruta de test con una dependencia `T02` al lado (revisión G2 de Ultra).
  [ -n "$d" ] || d="$(awk -F'|' -v t="${TAREA:-}" '{
      for (i = 2; i <= 4; i++) { c[i] = $i; gsub(/^[ \t`]+|[ \t`]+$/, "", c[i]) }
      if (c[2] == t && c[3] !~ / / \
          && c[3] ~ /(^|\/)(test_[^\/]*|[^\/]*_test\.[^\/]*|[^\/]*\.(test|spec)\.[^\/]*)$/ \
          && c[4] ~ /^[A-Za-z_][A-Za-z0-9_]*$/ && c[4] !~ /^T[0-9]+[a-z]*$/) { print c[3] " " c[4]; exit }
    }' PLAN.md 2>/dev/null)"
  printf '%s\n' "$d" | grep . || true
}

# El tronco del proyecto desde cualquier worktree. El `.metricas/` del proyecto vive en el
# tronco y está gitignorado, así que en un worktree no existe: sin esto el gate no puede
# leer la constancia que el método dejó al aceptar un test.
tronco_del_proyecto() {
  local c raiz dentro
  c="$(git rev-parse --git-common-dir 2>/dev/null)" || return 1
  [ -n "$c" ] || return 1
  case "$c" in /*) ;; *) c="$(pwd)/$c" ;; esac
  raiz="$(dirname "$c")"
  # Y el PROYECTO dentro de ese tronco, que no siempre es la raíz: cuando el proyecto vive
  # adentro del repo del método —los dos ejemplos— `.metricas` está un nivel más abajo.
  # `--show-prefix` da la ruta del cwd respecto del toplevel del worktree, que es la misma
  # ruta que el proyecto ocupa en el tronco. Sin esto la constancia no se encuentra y la
  # atribución se pierde en silencio, justo en la disposición de los ejemplos.
  dentro="$(git rev-parse --show-prefix 2>/dev/null)"
  printf '%s\n' "${raiz%/}${dentro:+/${dentro%/}}"
}

# De `tests.test_s3.TestS3.test_calcular3` al archivo. Se prueban prefijos contra el árbol y
# gana el más largo que exista: un test puede vivir a cualquier profundidad
# (`backend.tests.unit.test_s3`) y partir por el primer punto da la carpeta, no el archivo.
archivo_del_test() {
  local dotted="$1" acum="" parte mejor="" IFS=.
  for parte in $dotted; do
    acum="${acum:+$acum/}$parte"
    [ -f "$acum.py" ] && mejor="$acum.py"
  done
  printf '%s\n' "$mejor"
}

# ¿Estas fallas nuevas son de un test que el método aceptó con ⊘ sobre el objetivo de su
# patch, y que corrido SOLO sigue pasando?
#
# Las dos condiciones juntas, y ninguna alcanza sola:
#   · la constancia del ⊘ (`.metricas/deuda-mocks.csv`, que escribe `_mocks.py`) dice quién
#     quedó debiendo la forma del import;
#   · «pasa corrido solo y falla con la suite» es la observación que distingue una deuda que
#     detonó de una regresión honesta. Sin ella esta rama sería un perdón automático para
#     cualquier test anotado, y un instrumento que perdona todo es peor que ninguno.
#
# No enumera causas: no hay lista de errores: se vuelve a correr y se mira. La lista de
# síntomas es la trampa que este archivo ya documenta dos veces más arriba.
deuda_de_mock() {
  local nuevas="$1" tronco csv linea tok ruta vistos=""
  tronco="$(tronco_del_proyecto)" || return 0
  csv="$tronco/.metricas/deuda-mocks.csv"
  [ -f "$csv" ] || return 0
  while IFS= read -r linea; do
    [ -n "$linea" ] || continue
    for tok in $(printf '%s\n' "$linea" \
                 | grep -oE '[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+'); do
      ruta="$(archivo_del_test "$tok")"
      [ -n "$ruta" ] || continue
      case " $vistos " in *" $ruta "*) continue ;; esac
      vistos="$vistos $ruta"
      awk -F, -v r="$ruta" 'NR>1 && $3==r {print $2"\t"$3"\t"$4"\t"$5}' "$csv" | sort -u \
      | while IFS=$'\t' read -r t_deudor t_test t_obj t_dest; do
          # Corrido solo: si también falla, la regresión es de ESTA tarea y no se perdona.
          bash scripts/correr-suite.sh "$t_test" >/dev/null 2>&1 || continue
          printf '%s aceptó %s con ⊘ sobre patch(%s)\n' "$t_deudor" "$t_test" "$t_obj"
          printf '  corrido solo pasa; con la suite falla: %s ya está importado cuando el patch corre\n' "$t_dest"
          printf '  el arreglo es del contrato: patch(%s.<nombre>), donde el nombre SE USA\n' "$t_dest"
        done
    done
  done <<FIN
$nuevas
FIN
}

# Los tests que el arquitecto escribió O ACTUALIZÓ para esta tarea: todo archivo de test del
# commit «tests de TNN (arquitecto)», que es el único que escribe `escribir-tests.sh` al aceptar
# el oráculo. Incluye el declarado y los viejos que corrigió (`VIEJOS`), por ejemplo cuando el
# contrato manda reemplazar el HTML que fijaba una tarea anterior.
#
# Medido el 2026-12-21 (tanda del gemelo, G-4): el arquitecto actualizó `tests/test_vistas.py`
# al contrato de T06a; esos tests fallaban antes de la implementación —tests primero— y la
# línea base los guardó como «ya fallaban». La implementación los dejó en rojo, el gate dijo
# «18 falla(s) de línea base, 0 nuevas», y T06a se integró con dos tests rojos en el tronco.
# Un test que tenía que fallar antes no puede quedar exento por haber fallado antes.
tests_del_arquitecto() {
  [ -n "${TAREA:-}" ] || return 0
  local sha
  sha="$(git log --format='%H%x09%s' 2>/dev/null \
    | awk -F'\t' -v s="tests de ${TAREA} (arquitecto)" '$2 == s { print $1; exit }')"
  [ -n "$sha" ] || return 0
  # `--relative`: rutas desde el proyecto, que puede vivir en un subdirectorio del repo.
  git diff-tree --no-commit-id --name-only -r --relative "$sha" 2>/dev/null \
    | grep -E '(^|/)(test_[^/]*\.py|[^/]*_test\.py|[^/]*\.(test|spec)\.[jt]sx?)$' || true
}

veredicto_con_linea_base() {
  local base_f ahora mios nuevas esperado ruta_t
  ahora="$(bash scripts/correr-suite.sh --fallas 2>/dev/null | sort -u)"
  base_f="$(sort -u .tests-base 2>/dev/null)"
  nuevas="$(comm -13 <(printf '%s\n' "$base_f") <(printf '%s\n' "$ahora") | grep . || true)"

  # Si la suite dice ROJO y el extractor no entendió NADA de su salida, juzgar con una lista
  # vacía es juzgar nada: `mios` y `nuevas` salen vacíos y el veredicto es VERDE. Pasó con
  # vitest: `fallas()` enumeraba formatos de línea de falla y el de vitest lleva dos espacios
  # donde el patrón pedía uno, así que las 15 tareas de frontend de clasificados no podían
  # dar rojo acá. La evidencia es de un log real: en T11 el agente murió sin tocar un archivo
  # y este paso escribió «✓ los tests de T11 pasan … y <su test> en verde».
  #
  # Esto es lo que vuelve durable el arreglo: el patrón se puede volver a quedar corto —toda
  # lista de formatos envejece—, pero un extractor que devuelve vacío contra una suite en
  # rojo ya no puede pasar por verde.
  if [ "${RC:-0}" != "0" ] && [ -z "$(printf '%s' "$ahora" | grep . || true)" ]; then
    rojo "la suite da rojo y el extractor de fallas no entendió su salida: no hay con qué juzgar"
    echo "     Un extractor que devuelve vacío con la suite en rojo vuelve VERDE a toda tarea."
    echo "     Arreglá \`fallas()\` en scripts/correr-suite.sh. Lo que la suite dijo:"
    printf '%s\n' "$SALIDA" | tail -5 | sed 's/^/       /'
    return
  fi

  esperado="$(test_de_la_tarea)"
  ruta_t="$(echo "$esperado" | cut -d' ' -f1)"
  # Los ids vienen en dos formatos según el corredor: pytest nombra el archivo
  # (`FAILED backend/tests/test_x.py::TestX::test_y`) y unittest nombra el módulo
  # (`FAIL: test_y (tests.test_x.TestX.test_y)`). Buscamos las dos formas, o el chequeo
  # pasa por alto justo lo que no puede pasar por alto: los tests de la propia tarea.
  if [ -n "$ruta_t" ]; then
    local mod_t
    mod_t="$(echo "${ruta_t%.py}" | tr / .)"
    mios="$(printf '%s\n' "$ahora" | grep -F -e "$ruta_t" -e "$mod_t" || true)"
  else
    mios=""
  fi

  # ¿Falta el corredor de LA MITAD donde vive el test de esta tarea? Entonces sus tests no
  # corrieron y no hay con qué juzgarla. La línea base de `FALTA_CORREDOR` no nombra ninguna
  # ruta de test, así que `mios` queda vacío POR CONSTRUCCIÓN y el veredicto salía:
  #     ✓ los tests de T02 pasan; sigue fallando sólo lo de la línea base (tests-first)
  # con CERO tests ejecutados. El comentario de la rama que llega acá afirma «la regla sigue
  # exigiendo que SUS tests pasen»: no podía, no tenía con qué.
  #
  # Y no es rojo a secas: si falta el corredor del frontend, los tests de una tarea de
  # backend SÍ corrieron. Ése era el cadáver original —el gate reprobando a T02 y T03 porque
  # el package.json de T30 no había aterrizado—, así que el veredicto depende de la mitad.
  if [ -n "$ruta_t" ] || true; then
    local mitad=""
    case "${ruta_t:-}" in frontend/*) mitad="frontend" ;; backend/*) mitad="backend" ;; esac
    if printf '%s\n%s\n' "$ahora" "$base_f" | grep -q "FALTA_CORREDOR${mitad:+ $mitad}"; then
      rojo "falta el corredor de ${mitad:-la suite}${ruta_t:+, que es donde vive $ruta_t}: sus tests no corrieron"
      echo "     Cero tests de $TAREA se ejecutaron: no hay con qué juzgarla. Un ⊘ no es un pase."
      echo "     Es del método y no del código: bash \$AGENTES/scripts/preparar-entorno.sh"
      return
    fi
  fi

  # Y lo que el extractor no reconoció, lo dice el selector. Medido el 2026-12-23 en
  # clasificados-v2, T02: sin la implementación, el test ni cargaba —«ERROR:
  # test_servicios_avisos (unittest.loader._FailedTest.test_servicios_avisos)», el módulo sin
  # `tests.` porque el corredor descubre desde tests/—, ninguna de las dos formas de arriba
  # casaba, la falla estaba en la línea base (tests primero) y el gate escribió «✓ los tests de
  # T02 pasan». Lo salvó el alcance vacío. Toda lista de formas de nombrar una falla envejece:
  # el selector de la tarea, corrido solo, no depende de ninguna.
  if [ -z "$mios" ] && [ -n "$ruta_t" ] && [ -f "$ruta_t" ]; then
    local clase_t rc_sel
    clase_t="$(echo "$esperado" | cut -d' ' -f2)"
    bash scripts/correr-suite.sh "$ruta_t${clase_t:+::$clase_t}" >/dev/null 2>&1; rc_sel=$?
    if [ "$rc_sel" = 1 ]; then
      mios="$(printf '%s\n' "$ahora" | grep -wF -- "$(basename "${ruta_t%.py}")" || true)"
      [ -n "$mios" ] || mios="$ruta_t${clase_t:+::$clase_t}: el corredor la da en rojo corrida sola"
    fi
  fi

  if [ -n "$mios" ]; then
    rojo "los tests de $TAREA siguen fallando:"
    printf '%s\n' "$mios" | head -5 | sed 's/^/     /'
    # Y POR QUÉ fallan, no sólo cuáles. Sin esta línea el reintento recibía «ERROR
    # test_errores.py» y volvía a escribir el mismo código: la causa real era de una línea
    # —`from fastapi import RequestValidationError`, que vive en `fastapi.exceptions`— y
    # estaba en la salida de la suite, que el gate no mostraba. Dos intentos por un dato
    # que ya teníamos. Es la tercera vez que esta lección aparece en otro lugar del método.
    #
    # El motivo sale de una corrida que SÓLO incluye a esta tarea, no de la salida completa.
    # Grepeando todo, el primer match puede ser de OTRO archivo: el tronco está rojo por
    # diseño mientras una etapa está en vuelo, así que siempre hay errores ajenos arriba.
    #
    # Medido el 2026-10-25 en T20 de clasificados: su test fallaba por `KeyError:
    # 'otro_usuario_id'` y el gate informó «ModuleNotFoundError: No module named
    # 'backend.app.servicios.messages'», que es de T21 —otra tarea pendiente—. El reintento
    # habría ido a buscar un módulo que no le toca escribir. Es el defecto del día entero
    # —el veredicto nombra al sujeto equivocado— y acá lo hace citando a un vecino.
    SALIDA_MIA="$SALIDA"
    ESPERADO_PE="$(test_de_la_tarea)"
    if [ -n "$ESPERADO_PE" ]; then
      RUTA_PE="$(echo "$ESPERADO_PE" | cut -d' ' -f1)"
      CLASE_PE="$(echo "$ESPERADO_PE" | cut -d' ' -f2)"
      SALIDA_MIA="$(bash scripts/correr-suite.sh "$RUTA_PE::$CLASE_PE" 2>&1)"
    fi
    # Cualquier `*Error` o `*Exception`, no una lista de siete. La lista enumeraba
    # Import|Module|Attribute|Type|Name|Assertion|Value y dejaba afuera KeyError, IndexError,
    # KeyboardInterrupt, OSError y todos los propios del proyecto. Medido el 2026-10-25: el
    # test de T20 fallaba por `KeyError: 'otro_usuario_id'`, que no matcheaba, y el motivo
    # quedaba para el primer error que SÍ matcheara — el de un vecino. Enumerar lo que puede
    # fallar es una lista que siempre está incompleta.
    # Las líneas `E ` de pytest mandan sobre el resto: en un traceback largo, una línea de código
    # de la biblioteca (`raise OSError(...)`) también parece un error. Sin pytest (unittest), manda
    # la línea de la excepción en columna 0 que cierra un `Traceback` (en un error de
    # import, la causa y no el envoltorio `Failed to import test module`). Revisión G2 de
    # Qwen: el bloque termina en el siguiente encabezado aunque no haya dado nada (no se cita al
    # test vecino); el aviso de la cadena va en columna 0, como lo imprime Python; y si después de
    # la cadena no queda nada reconocible, vale lo que había antes. Límites: con `subTest` se cita
    # el primer subtest; sin encabezados de bloque (`--tb=line`) se barre toda la salida.
    PRIMER_ERROR="$(printf '%s\n' "$SALIDA_MIA" | awk '
      function tomar(t) { if (n[t] < 2) { n[t]++; a[t, n[t]] = $0 } }
      function mejor(  t) { for (t = 1; t <= 3; t++) if (n[t]) return a[t, 1] (n[t] > 1 ? "\n" a[t, 2] : ""); return "" }
      /^___+ .* ___+$/ || /^(ERROR|FAIL): / { if (blk) exit; blk = 1; tb = 0; next }
      /^(During handling of the above exception|The above exception was the direct cause)/ {
        m = mejor(); if (m != "") previa = m; split("", n); tb = 0; next }
      /^Traceback \(most recent call last\):/ { tb = 1; next }
      /^E +[^ ]/ { tomar(1); next }
      tb && /^[A-Za-z_][A-Za-z0-9_.]*(: |$)/ { tomar(2); tb = 0; next }
      /[A-Za-z_]+(Error|Exception)([^A-Za-z_]|$)|^ *>? *assert / { tomar(3) }
      END { m = mejor(); if (m == "") m = previa; if (m != "") print m }' \
      | sed 's/^ *//' | tr '\n' ' ' | cut -c1-200)"
    [ -n "$PRIMER_ERROR" ] && echo "     por qué falla: $PRIMER_ERROR"
    return
  fi
  # Los OTROS tests del oráculo de esta tarea —los que el arquitecto actualizó— se juzgan
  # igual que los declarados, aunque estén en la línea base. Ver `tests_del_arquitecto`.
  # Las tres formas de una falla: la ruta (pytest), el módulo con paquete entre paréntesis
  # (unittest, anclado para que `tests.test_x` no case con `tests.test_xy`) y el módulo que ni
  # importa (`unittest.loader._FailedTest.tests.test_x`). Leído con `read`, no con `for $(...)`: una
  # ruta con espacios no se parte en dos.
  local f_a mod_a actualizados="" n_arq=0
  while IFS= read -r f_a; do
    [ -n "$f_a" ] && [ "$f_a" != "$ruta_t" ] || continue
    n_arq=$((n_arq + 1))
    mod_a="$(printf '%s' "${f_a%.py}" | tr / .)"
    actualizados="$actualizados$(printf '%s\n' "$ahora" \
      | grep -F -e "$f_a" -e "($mod_a." -e "_FailedTest.$mod_a)" || true)
"
  done < <(tests_del_arquitecto)
  actualizados="$(printf '%s' "$actualizados" | grep . | sort -u || true)"
  if [ -n "$actualizados" ]; then
    rojo "los tests que el arquitecto actualizó para $TAREA siguen fallando:"
    printf '%s\n' "$actualizados" | head -5 | sed 's/^/     /'
    echo "     Fallaban antes porque tu implementación todavía no estaba: son parte del oráculo"
    echo "     de la tarea y tienen que pasar como los declarados (AGENTS.md, regla 9)."
    return
  fi
  if [ -n "$nuevas" ]; then
    # ¿Fallan por el ENTORNO o por el cambio? Esta rama acusaba sin distinguirlo, y la
    # diferencia entre dos muestras de la suite no es causal: todos los worktrees comparten
    # un MySQL, así que la base que la etapa de tests vio poblada la etapa de tareas la puede
    # ver sin tablas, y la tarea carga con esa diferencia.
    #
    # Cadáver del 2026-10-21: T05a tocó UN archivo nuevo —`backend/app/datos/ads.py`, datos
    # de avisos— y el gate la acusó de romper `test_register_backend.py::
    # test_crear_usuario_hash_correcto`. Sacando ese archivo del worktree fallaban los
    # mismos dos tests, y la causa era `(1146, "Table 'clasificados.users' doesn't exist")`.
    # Dos intentos, punto muerto y el plan detenido, por una falla que la tarea no podía
    # causar: no toca registro ni hasheo.
    #
    # Es el mismo principio que esta función ya aplica a `FALTA_CORREDOR` —«es del método y
    # no del código»— extendido a las firmas de infraestructura. Y no ablanda nada: no
    # declara verde, detiene igual. Lo único que cambia es a QUIÉN se le cobra, que es
    # exactamente lo que estuvo mal en nueve de los doce defectos de estos días.
    # La lista reconocía fallas de CONEXIÓN y de esquema ausente, y le faltaba la más común
    # de una base compartida: el ESTADO QUE QUEDÓ. Medido el 2026-10-24: un test insertó
    # `test@example.com`, y desde entonces toda corrida choca con el UNIQUE de
    # `usuarios.email` — «Duplicate entry», que esta lista no veía, así que el veredicto salía
    # como «rompiste tests que andaban antes de esta tarea». El sujeto equivocado otra vez, y
    # sobre el mismo MySQL del que este bloque ya habla dos líneas más abajo.
    if printf '%s\n' "$SALIDA" | grep -qiE "Table '[^']*' doesn't exist|Unknown database|Can't connect to( local)? MySQL|CR_CONN_HOST_ERROR|Access denied for user|Connection refused|ECONNREFUSED|\(200[36]|2013,|Duplicate entry|IntegrityError|\b1062,|UNIQUE constraint failed"; then
      rojo "el entorno se movió: estas fallas no son de la tarea"
      printf '%s\n' "$nuevas" | head -5 | sed 's/^/     /'
      printf '%s\n' "$SALIDA" | grep -ioE "Table '[^']*' doesn't exist|Unknown database[^\"]*|Can't connect to( local)? MySQL[^\"]*|CR_CONN_HOST_ERROR|Access denied for user[^\"]*|Connection refused" \
        | head -2 | sed 's/^/     causa: /'
      echo "     ENTORNO_MOVIDO — la base de datos del proyecto no está en el estado que la"
      echo "     línea base vio. Todos los worktrees comparten el MySQL de 127.0.0.1:33306:"
      echo "     lo que una etapa deja, la siguiente lo encuentra. Es del entorno y no del"
      echo "     código, así que no se le cobra a la tarea ni se reintenta contra ella."
      return
    fi
    # ¿O es una DEUDA que el método ya había anotado? Medido el 2026-11-01 en
    # `f1793535892`: T03b aceptó `tests/test_s3.py` con un ⊘ sobre el objetivo de su patch,
    # y tres tareas después T03c —que no toca ni `s3` ni `d3`— se comió el rojo porque su
    # test precarga `src.servicios.s3` en la colección. La etapa se detuvo pidiendo que
    # decidiera una persona, sobre la tarea inocente. Es la misma regla que ENTORNO_MOVIDO
    # dos ramas más arriba: no ablanda nada, detiene igual; lo único que cambia es a QUIÉN
    # se le cobra. Ver `anotar_deuda` en scripts/_mocks.py.
    DEUDA="$(deuda_de_mock "$nuevas")"
    if [ -n "$DEUDA" ]; then
      rojo "el rojo es de un ⊘ anotado antes, no de ${TAREA:-esta tarea}:"
      printf '%s\n' "$nuevas" | head -5 | sed 's/^/     /'
      printf '%s\n' "$DEUDA" | sed 's/^/     /'
      echo "     DEUDA_DE_MOCK — el test se aceptó sin saber con qué import la"
      echo "     implementación iba a traer el nombre parcheado, y pasó porque corrió solo."
      echo "     Lo decide quien planifica: el contrato tiene que declarar la forma del"
      echo "     import. No se le cobra a ${TAREA:-esta tarea} ni se reintenta contra ella."
      return
    fi
    rojo "rompiste tests que andaban antes de esta tarea:"
    printf '%s\n' "$nuevas" | head -5 | sed 's/^/     /'
    return
  fi
  if [ -n "$base_f" ]; then
    verde "los tests de $TAREA pasan; sigue fallando sólo lo de la línea base (tests-first)"
    testigo "$(printf '%s\n' "$base_f" | grep -c . ) falla(s) de línea base, 0 nuevas${ruta_t:+, y $ruta_t en verde}"
    [ "$n_arq" -gt 0 ] && testigo "y $n_arq archivo(s) de test que el arquitecto actualizó para $TAREA, sin fallas"
  else
    verde "los tests de $TAREA pasan y nada más falla"
    testigo "${ruta_t:-la suite entera} contra una línea base vacía"
  fi
}

# Un test DECLARADO Y AUSENTE es un rojo, no un verde — y va antes del `case` porque no
# depende de cómo salió la suite: con la suite entera en verde, el caso 0 también pasaba.
#
# El veredicto por línea base se mide contra las fallas que MENCIONAN el archivo declarado:
# si el archivo no existe, no hay fallas que lo mencionen, así que no hay rojo. Y el testigo
# llegaba a afirmar «y <ruta> en verde», nombrando algo que no está en el árbol: un veredicto
# que no puede fallar Y que afirma algo falso.
#
# Pasó el 2026-10-19 con T14, T20 y T28 de clasificados: un salteo de etapa hizo que se
# implementaran sin que nadie escribiera sus tests, y las tres cerraron en VERDE e
# integraron. La de T14 ni se podía importar —`from .conexion import get_db_connection`, que
# no existe— y nadie se enteró hasta que la tarea siguiente se rompió contra ella.
RUTA_DECLARADA="$(test_de_la_tarea | cut -d' ' -f1)"
JUZGABLE=1
if [ -n "${TAREA:-}" ] && [ -n "$RUTA_DECLARADA" ] && [ ! -f "$RUTA_DECLARADA" ]; then
  rojo "la tarea declara el test \`$RUTA_DECLARADA\` y no está en el árbol: no hay con qué juzgarla"
  echo "     Un test declarado y ausente no es un test que pasa. Se escribe primero:"
  echo "       bash \$AGENTES/scripts/escribir-tests.sh $TAREA"
  JUZGABLE=0
fi
if [ "$JUZGABLE" = 1 ]; then
case "$RC" in
  0) # TODAS las cuentas, no la última: con dos mitades, `tail -1` mostraba "3 passed"
     # del frontend y escondía los 13 del backend. Un resumen que informa una parte del
     # trabajo como si fuera todo es la clase de dato que hace confiar de más.
     RESUMEN="$(echo "$SALIDA" \
                | grep -oE '^[0-9]+ (passed|failed)[^,]*|^Ran [0-9]+ tests?[^,]*|Tests +[0-9]+ passed|^# (pass|fail) [0-9]+' \
                | sed 's/  */ /g' | tr '\n' ';' | sed 's/;/ · /g; s/ · $//')"
     # Sin resumen legible NO sale un ✓ pelado. «✓ » a secas es lo que imprimía con
     # `node --test` —que informa TAP, `# pass 2`— porque los patrones eran de unittest,
     # pytest y vitest. Un ✓ sin su número no dice si corrieron 300 tests o ninguno, y
     # «ninguno» tiene código propio en el contrato justamente porque importa.
     RESUMEN="${RESUMEN:-$(echo "$SALIDA" | grep -E '^Ran |^OK' | tail -1)}"
     verde "${RESUMEN:-la suite pasa, y su corredor no informa cuántos tests corrió}"
     testigo "scripts/correr-suite.sh, el mismo comando que valida los tests" ;;
  2) rojo "la suite no corrió ningún test: sin tests no hay gate"
     echo "$SALIDA" | tail -5 | sed 's/^/     /' ;;
  3) # `-n`, no `-z`: la rama de línea base sólo tiene sentido EN modo tarea —imprime «los
     # tests de $TAREA» y lee `.tests-base`, que vive en el worktree—. La plantilla tenía la
     # condición dada vuelta, y diez líneas más abajo el caso `*)` del mismo `case` usa `-n`.
     # Nació bien y la invirtió un commit sobre otra cosa; los dos proyectos la tienen bien.
     # Con `-z`, en un proyecto nuevo cada tarea de la etapa —incluidas las que no tocaron la
     # mitad sin corredor— recibe «falta el corredor de tests» y agota sus reintentos contra
     # un rojo que ninguna puede arreglar.
     if [ -n "${TAREA:-}" ] && [ -f .tests-base ] && grep -q FALTA_CORREDOR .tests-base; then
       # Ya faltaba antes de esta tarea: es la línea base, no su culpa. Pasa por la misma
       # regla que el resto, que además exige que SUS tests pasen.
       veredicto_con_linea_base
     else
       rojo "falta el corredor de tests — esto es del método, no del código que se juzga"
       echo "$SALIDA" | tail -5 | sed 's/^/     /'
       echo "     bash \$AGENTES/scripts/preparar-entorno.sh"
     fi ;;
  127) rojo "no existe scripts/correr-suite.sh: el proyecto no declara cómo se corre su suite"
     echo "     Copiala de plantillas/correr-suite.sh y adaptala. Sin ella, quien valida los"
     echo "     tests y quien los juzga vuelven a inventar cada uno su comando." ;;
  *) if [ -n "${TAREA:-}" ] && [ -f .tests-base ]; then
       veredicto_con_linea_base
     else
       rojo "la suite está en rojo"
       # Las FALLAS, no las últimas 15 líneas. `tail -15` supone que las fallas están al
       # final, y con una suite de dos mitades la que falla puede ser la primera: medido el
       # 2026-10-20, el backend falló 3 tests y el frontend pasó 27, el tail cayó entero
       # dentro del frontend, y el agente leyó «la suite está en rojo» seguido de
       # «Tests 27 passed (27)» sin una sola falla a la vista. Iteró 1200 s contra un
       # veredicto que su propia evidencia contradecía.
       #
       # `--fallas` es el mismo comando que usan la línea base y `integrar.sh`: una falla por
       # línea, sin depender de dónde las imprimió el corredor. Cuesta una corrida de suite
       # extra, y sólo en el caso rojo.
       FALLAS_SUITE="$(bash scripts/correr-suite.sh --fallas 2>/dev/null | grep . || true)"
       if [ -n "$FALLAS_SUITE" ]; then
         printf '%s\n' "$FALLAS_SUITE" | head -15 | sed 's/^/     /'
       else
         echo "     ⊘ la suite salió en rojo y «--fallas» no listó ninguna: el corredor y"
         echo "       este gate no acuerdan en cómo se nombra una falla. Salida cruda:"
         echo "$SALIDA" | tail -15 | sed 's/^/       /'
       fi
     fi ;;
esac
fi

echo "── 2. Alcance${TAREA:+ (tarea $TAREA)}"
# La infraestructura del runner no es parte del trabajo de la tarea: se filtra ACÁ y no en
# el .gitignore de cada proyecto, porque olvidarse de una línea del .gitignore ponía en rojo
# toda tarea (`.base-ref` es un archivo que escribe el propio runner).
# `.cobertura.json` entra por lo mismo: lo escribe `correr-todo.sh` al verificar la firma de
# G0, antes de lanzar la primera tarea, así que aparecería en el diff de una tarea que no lo
# tocó y el gate la pondría roja por «fuera del alcance». OJO: va filtrado acá y **no** en el
# .gitignore, al revés que `.tests-base` — el registro TIENE que commitearse, porque toda su
# utilidad es que la re-bendición de un enlace quede en el diff y se pueda auditar.
# Las dependencias instaladas (.venv, node_modules) entran por la misma razón: las
# instala el método antes de lanzar al agente, y AGENTS.md le prohíbe correr pip o npm.
# Si aparecieran en el diff, el gate pondría ROJO por «archivos generados» a la tarea
# que declaró bien su manifiesto. Depender de una línea del .gitignore del worktree no
# alcanza: el worktree se crea de HEAD, y un .gitignore arreglado después no viaja.
INFRA='^(\.base-ref|\.tests-base|\.cobertura\.json$|\.tarea\.log|\.pedido\.txt|\.segundos|\.plan\.log|\.opencode-data/|\.metricas/|\.artefactos/|\.venv(/|$)|\.entorno$|\.mysql(/|$)|([A-Za-z0-9_-]+/)?node_modules(/|$)|([A-Za-z0-9_-]+/)?package-lock\.json$)'
CAMBIADOS="$( { git diff --name-only --relative "$BASE_REF" 2>/dev/null; git ls-files --others --exclude-standard; } | grep -vE "$INFRA" || true)"
if [ -z "$CAMBIADOS" ] && [ -n "${TAREA:-}" ]; then
  rojo "no hay ningún cambio: la tarea no se hizo"
elif [ -z "$CAMBIADOS" ]; then
  verde "árbol limpio (modo integración)"
else
  echo "$CAMBIADOS" | sed 's/^/     /' | sort -u
  # El alcance sale del archivo de la tarea, no de reglas escritas acá: una regla a mano
  # queda vieja en cuanto el plan crece.
  # UN SOLO LECTOR, de verdad. Acá vivía una copia LITERAL del pipeline de
  # `archivos_de_la_tarea()`, y el comentario de esa función dice desde el 2026-10 que el
  # paso 2 y el paso 4 ya no leen la misma línea con dos parsers: era cierto para el paso 4 y
  # falso para éste, que es el que decide. La prosa decía una cosa y el código otra, en el
  # chequeo que define qué puede tocar el agente.
  #
  # Se vio el 2026-11-26 arreglando el lector para que no una campos repetidos: el arreglo no
  # cambió nada porque el paso 2 nunca lo había usado. Un arreglo que vive en un hermano y no
  # en el otro — por sexta vez en este repo.
  PERMITIDOS="$(archivos_de_la_tarea)"
  # Rutas con espacios: el lector del alcance parte la línea de «Archivos que podés tocar» por
  # espacios, y varios pasos recorren listas con `for f in $LISTA`. Declarar `src/mi modulo.py`
  # daba los permisos `src/` y `modulo.py`, y eso habilitaba cualquier archivo de src/ (revisión
  # G2 de Codex, 2026-12-12). No se soportan: se dice en rojo en vez de juzgar mal en silencio.
  CON_ESPACIOS="$(git diff --name-only -z --relative "$BASE_REF" 2>/dev/null | tr '\0' '\n'; git ls-files -z --others --exclude-standard | tr '\0' '\n')"
  CON_ESPACIOS="$(printf '%s\n' "$CON_ESPACIOS" | grep -vE "$INFRA" | grep ' ' || true)"
  # Y en la declaración: un elemento de la lista (separada por comas) que tiene un espacio y
  # termina como una ruta.
  DECL_ESPACIOS="$(campo_archivos | awk 'NR == 1' | tr ',' '\n' | sed 's/^[[:space:]`]*//; s/[[:space:]`]*$//' | grep ' ' \
    | grep -E '\.[A-Za-z0-9]+$|/$' || true)"
  [ -n "$DECL_ESPACIOS" ] && CON_ESPACIOS="$(printf '%s\n%s' "$CON_ESPACIOS" "$DECL_ESPACIOS" | grep . || true)"
  if [ -n "$CON_ESPACIOS" ]; then
    rojo "hay rutas con espacios, y el gate no las juzga bien: renombralas"
    printf '%s\n' "$CON_ESPACIOS" | sed 's/^/     → /'
  fi
  if [ -n "${TAREA:-}" ] && [ -z "$PERMITIDOS" ]; then
    rojo "la tarea $TAREA no declara \"Archivos que podés tocar\": sin alcance no hay gate"
  elif [ -z "${TAREA:-}" ]; then
    vacuo "sin límite de alcance declarado (modo integración)"
  else
    FUERA=""
    while read -r archivo; do
      [ -n "$archivo" ] || continue
      # Por ruta y no por nombre: permitir 'cosa.py' no habilita 'tests/cosa.py'.
      ok=""
      while read -r permitido; do
        [ -n "$permitido" ] || continue
        case "$permitido" in
          */) case "$archivo" in "$permitido"*) ok=1 ;; esac ;;   # un directorio cubre lo de abajo
          # DIFERENCIA-INICIO reemplaza 1
          *) [ "$archivo" = "$permitido" ] && ok=1 ;;
          # DIFERENCIA-FIN
        esac
      done <<< "$PERMITIDOS"
      [ -n "$ok" ] || FUERA="$FUERA $archivo"
    done <<< "$CAMBIADOS"
    if [ -n "$FUERA" ]; then
      rojo "archivos fuera del alcance de $TAREA:$FUERA"
      echo "     permitidos: $(echo "$PERMITIDOS" | tr '\n' ' ')"
      # Si lo que se fue del alcance parece andamiaje de un test, lo más probable es que el
      # criterio de terminado lo esté pidiendo y el alcance no lo permita: la tarea se
      # contradice a sí misma y el agente hizo lo que le pedían.
      if echo "$FUERA" | grep -qE '(^| )[^ ]*(/|^)(test_[^ /]*|[^ /]*_test)\.[a-z]+'; then
        echo "     OJO: eso parece andamiaje de un test. Revisá el criterio de terminado de"
        echo "     $TAREA: si pide crear algo que el alcance no permite, la tarea se contradice"
        echo "     y el defecto es del plan. Un archivo que un test necesita lo crea el test."
      fi
      # Un archivo que escribió la suite no lo escribió nadie a mano. T04 de
      # clasificados-v2 (2026-12-26): la implementación armó su propia ruta de datos en vez de usar
      # la capa que los tests redirigen a un temporal, la suite escribió `datos/avisos.json` en el
      # proyecto, y el ejecutor concluyó que el archivo «lo pide el contrato» y lo dejó.
      # Sólo los que la suite del paso 1 escribió: un archivo nuevo escrito a mano también está
      # sin versionar, y una pista que aparece siempre no es una pista.
      SUELTOS=""
      for f in $FUERA; do
        printf '%s\n' "$ESCRITOS_SUITE" | grep -qxF "$f" && SUELTOS="$SUELTOS $f"
      done
      if [ -n "$SUELTOS" ]; then
        echo "     lo escribió la suite al correr:$SUELTOS. Tu código guarda en el proyecto donde"
        echo "     los tests no lo redirigen a un temporal: pasá por la capa que nombra el contrato"
        echo "     (la que los tests redirigen), y borrá el archivo: no se entrega."
      fi
    else verde "todo dentro del alcance declarado"; fi
    # Y que lo que la tarea entrega no lo esconda el .gitignore. Un archivo ignorado no sale en
    # el diff —así que el alcance de arriba no lo ve— y tampoco se commitea, pero sigue en el
    # disco y los tests lo importan: el gate daba verde y la integración llegaba sin él.
    # Medido el 2026-12-22 en clasificados-v2 (T01): `datos/` para la carpeta de datos
    # escondía también `src/datos/avisos.py`. Sólo se miran las rutas que existen (y, si
    # ninguna existe, la declarada): una variante con $CODIGO/ que no es la real no acusa. Un
    # directorio declarado cuenta si lo nuevo que cae adentro queda ignorado, no por un __pycache__.
    ESCONDIDOS=""
    while read -r permitido; do
      [ -n "$permitido" ] || continue
      cands="$permitido"
      [ -n "${CODIGO:-}" ] && [ "$CODIGO" != "." ] && cands="$permitido $CODIGO/$permitido"
      existe=""; for c in $cands; do [ -e "$c" ] && existe="$existe $c"; done
      for c in ${existe:-$permitido}; do
        # Un directorio con archivos seguidos no figura como ignorado aunque todo lo NUEVO que
        # caiga adentro sí lo esté: se pregunta por un archivo nuevo de prueba en él.
        sonda="$c"; case "$c" in */) sonda="${c}sonda_del_metodo" ;; esac
        linea="$(git check-ignore -v -- "$sonda" 2>/dev/null)" || continue
        ESCONDIDOS="$ESCONDIDOS     → $c (lo esconde ${linea%%$'\t'*})"$'\n'
      done
    done <<< "$PERMITIDOS"
    if [ -n "$ESCONDIDOS" ]; then
      rojo "el .gitignore esconde archivos que $TAREA entrega: git no los commitearía y la integración llegaría sin ellos"
      printf '%s' "$ESCONDIDOS"
      echo "     Acotá el patrón a lo que querías ignorar (p. ej. «/datos/» en la raíz, no «datos/» en cualquier lado)."
    fi
  fi
fi

echo "── 3. Higiene"
# Lo mismo del lado de Python. Lo dejé sin hacer un rato porque pensé que pedía mantener a
# mano la lista de módulos de la stdlib; `sys.stdlib_module_names` la trae, así que el
# chequeo que parecía caro costaba una línea. Lo habría atrapado al toque: el agente de T04
# importó `mysql.connector` donde el proyecto declara `pymysql`, y el síntoma fue un
# ModuleNotFoundError dentro del test que el método informó como "el test está mal".
if [ -z "$(aux_del_metodo _imports.py)" ]; then
  # Con `else` y con `rojo`, como su hermano `_suprimidas.py`. Era el único eslabón de la
  # cadena nueva que fallaba ABIERTO: un `if` sin rama negativa, así que el paso no imprimía
  # nada, no sumaba a FALLOS ni a VACIOS, y el veredicto salía «GATE VERDE» limpio — ni
  # siquiera «con N chequeos que no pudieron correr». El mensaje del commit que movió los
  # chequeos al método afirmaba lo contrario; era cierto para uno de los dos. Cualquier
  # invocación del gate sin $AGENTES exportada (CI, cron, una shell nueva) perdía el chequeo
  # de imports en silencio, y el proyecto que se llevó el método aparte ya no tiene copia local.
  rojo "falta scripts/_imports.py: el gate no puede revisar los imports"
  echo "     Lo provee el método en scripts/_imports.py. Esto es del método, no del código juzgado."
else
  if [ -n "${TAREA:-}" ]; then
    PY_IMPORT="$(echo "$CAMBIADOS" | grep -E '\.py$' | tr '\n' ' ')"
  else
    # DIFERENCIA-INICIO reemplaza 1
    PY_IMPORT="--todo backend/app backend/tests"
    # DIFERENCIA-FIN
  fi
  SAL_IMP="$("${PY_PROYECTO:-python3}" "$(aux_del_metodo _imports.py)" ${PY_IMPORT} 2>&1)"; RC_IMP=$?
  if mostrar_aux "$SAL_IMP" "$RC_IMP" 'no hay archivos \.py que cruzar'; then IMP_LEGITIMO=1; else IMP_LEGITIMO=0; fi
  case "$RC_IMP" in
    1) FALLOS=$((FALLOS+1)) ;;
    2) if [ "$IMP_LEGITIMO" = 1 ]; then declinado "los imports: no hay archivos .py que cruzar"
       else declinado "los imports: scripts/_imports.py no pudo decidir (código 2)"; fi ;;
    # El 3 —«no se pudo verificar, y es del método o del entorno»— no contaba NADA: ni fallo
    # ni vacío, así que el gate imprimía el motivo y salía VERDE igual. Es el mismo fallo
    # abierto que el `if` sin `else` de veinte líneas más arriba, con otro mecanismo. Rojo y
    # no vacío, por el mismo criterio que `correr-suite.sh` código 3: un juez que no pudo
    # correr su chequeo no dice verde. Medido con el `python3` de macOS, que es 3.9.
    # Con el helper `rojo`, no con un echo indentado: el motivo tiene que estar EN la línea
    # marcada con ✗. Lo pidió el test de la suite y tiene razón —`assertRojo` exige el motivo
    # en una línea marcada porque un motivo impreso en otra línea se puede satisfacer
    # informándolo en verde, que es el defecto que la mutación ya destapó una vez acá.
    3) rojo "el chequeo de imports no pudo correr: es del método o del entorno, no de tu código" ;;
  esac
fi
# Directorios vacíos: **git no versiona directorios**, sólo archivos. Un test que verifica
# que existe una carpeta pasa en el worktree del agente —donde la carpeta está, recién
# creada— y falla en el tronco después del merge, porque el merge no la lleva. Pasó con T01
# de clasificados: `backend/app/datos` existía, el gate dio VERDE, y el tronco quedó rojo.
# El gate no puede dar por bueno algo que no va a sobrevivir al commit.
#
# Sólo las que son NUEVAS respecto de la base del diff, y sólo en modo tarea: una carpeta
# vacía que ya estaba no la creó esta tarea, y en modo integración la pregunta no aplica
# —el merge ya pasó—. Sin esa condición el chequeo informaba las carpetas que esperan a
# tareas futuras, que es ruido y encima acusa a quien no hizo nada.
#
# Y los directorios del MÉTODO se podan enteros, no sólo su contenido. Las exclusiones eran
# `-not -path './.opencode-data/*'`: eso saca a los HIJOS y deja al directorio mismo, así que
# un `.opencode-data` VACÍO contaba como «directorio vacío nuevo». Lo crea el runner
# (`export XDG_DATA_HOME="$wt/.opencode-data"; mkdir -p`) antes de lanzar al agente, y queda
# vacío precisamente cuando el agente NO ESCRIBIÓ NADA —se cayó al arrancar, o se lo comió el
# límite de tiempo—. O sea: el gate le cobraba a la tarea un directorio del método, y encima
# tapaba la causa real con un rojo de higiene. Medido el 2026-10-26 con el ensayo determinista
# del pipeline, en la primera corrida: dos intentos y punto muerto por esto.
#
# `-prune` y no más `-not -path`: poda el directorio y su contenido a cualquier profundidad,
# que es lo que `*/node_modules/*` tampoco hacía con un `node_modules` vacío anidado.
if [ -n "${TAREA:-}" ]; then
  NUEVAS_VACIAS=""
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    d="${d#./}"
    # ¿Había algún archivo acá en la base? Si había, la carpeta no es nueva.
    if [ -z "$(git ls-tree -r --name-only "$BASE_REF" -- "$d" 2>/dev/null)" ]; then
      NUEVAS_VACIAS="$NUEVAS_VACIAS$d
"
    fi
  done <<EOF
$(find . -type d \
    \( -name .git -o -name .venv -o -name .mysql -o -name node_modules \
       -o -name __pycache__ -o -name .opencode-data -o -name .metricas \
       -o -name .artefactos \) -prune \
    -o -type d -empty -print 2>/dev/null || true)
EOF
  if [ -n "$NUEVAS_VACIAS" ]; then
    rojo "creaste directorios vacíos: git no los versiona y el merge no los lleva"
    echo "$NUEVAS_VACIAS" | grep . | head -5 | sed 's/^/     /'
    echo "     Si la carpeta es un paquete, poné su __init__.py; si no, no hace falta la carpeta."
  else
    verde "sin directorios vacíos nuevos"
    testigo "el árbol del proyecto contra $BASE_REF, salvo .git y dependencias"
  fi
fi
# ADAPTAR: lo generado por tu stack y las dependencias que no querés ver aparecer.
if echo "$CAMBIADOS" | grep -qE '__pycache__|\.pyc$|node_modules/|dist/'; then rojo "hay archivos generados en el diff"; else verde "sin archivos generados"; fi
# ADAPTAR (si tu stack lo permite): **importar algo que no se declara**. No falla al
# escribirlo; falla cuando alguien corre los tests, con un "no encuentro el paquete" que no
# se parece a la causa. En JS/TS se verifica de un lado —los import contra package.json, y
# está hecho en ejemplo-clasificados/scripts/gate.sh—. En Python hace falta la lista de
# módulos de la stdlib, que es larga y cambia por versión: o la traés, o este chequeo no va.
# Mejor no tenerlo que tenerlo a medias y en verde.
# DIFERENCIA-INICIO reemplaza 0
# Importar algo que no se declara. No falla al escribirlo: falla cuando alguien corre los
# tests, con un «Cannot find package» que no se parece en nada a la causa. Pasó dos veces y
# de las dos el diagnóstico que daba el método era otro:
#   · T30 importó `@vitejs/plugin-react` en vite.config.ts sin ponerlo en package.json;
#   · T02 llamó `cursor(cursorclass=DictCursor)` en un test y `cursor()` en su código.
# Es la misma forma —usar una cosa y declarar otra— y acá se puede verificar de un lado.
if [ -f frontend/package.json ]; then
  # Una tarea sólo de backend no tiene fuentes JS/TS que cruzar: es un vacío por construcción,
  # y la lista de la plantilla no lo conoce porque la plantilla no tiene frontend.
  VACIOS_LEGITIMOS="$VACIOS_LEGITIMOS
no hay archivos JS/TS que cruzar contra el package.json"
  # En modo tarea, sólo lo que ESTA tarea tocó: el test de T30 entró al tronco antes que su
  # package.json con vitest, y el chequeo reprobaba a T02 y T03 —tareas de backend— por un
  # import que no habían escrito. En modo integración sí se mira el árbol entero, que es
  # cuando la pregunta «¿está todo declarado?» corresponde.
  if [ -n "${TAREA:-}" ]; then
    FUENTES_IMPORT="$(echo "$CAMBIADOS" | grep -E '\.(ts|tsx|js|jsx)$' | tr '\n' ' ')"
  else
    FUENTES_IMPORT="$(ls -d frontend/src frontend/tests frontend/*.ts frontend/*.js 2>/dev/null | tr '\n' ' ')"
  fi
  if [ -z "$FUENTES_IMPORT" ]; then
    # Sin archivos que mirar, `grep -r` sin rutas lee la ENTRADA ESTÁNDAR: en un heredoc eso
    # es el propio script, y el chequeo "encontraba" los paquetes nombrados en sus comentarios.
    # Un chequeo sin material no es un chequeo que pasa.
    vacuo "no hay archivos JS/TS que cruzar contra el package.json"
  else
    NO_DECLARADOS=""
    while IFS= read -r paq; do
      [ -n "$paq" ] || continue
      grep -q "\"$paq\"" frontend/package.json 2>/dev/null || NO_DECLARADOS="$NO_DECLARADOS $paq"
    done <<EOF
$(grep -rhoE "(from|import)[[:space:]]+['\"]([@A-Za-z][^'\"]*)['\"]" ${FUENTES_IMPORT} 2>/dev/null \
  | sed -E "s/.*['\"]([^'\"]*)['\"].*/\1/" \
  | grep -vE "^[./]" \
  | sed -E 's#^(@[^/]+/[^/]+).*#\1#; s#^([^@][^/]*)/.*#\1#' \
  | grep -vE '^(node:|fs$|path$|url$|os$|crypto$|http$|https$|util$|events$|stream$|assert$|child_process$)' \
  | sort -u)
EOF
    if [ -n "$NO_DECLARADOS" ]; then
      rojo "importa paquetes que el package.json no declara:$NO_DECLARADOS"
      echo "     Declaralo en frontend/package.json o no lo importes. Si no está permitido en"
      echo "     AGENTS.md, pará y decilo: la lista se amplía, no se esquiva."
    else
      verde "todo lo importado está declarado"
      testigo "${FUENTES_IMPORT}contra frontend/package.json"
    fi
  fi
fi
# Sin node_modules ni los locks: los instala `preparar-entorno.sh`, no el agente, y
# es la clase de rojo que el filtro INFRA del paso 2 existe para evitar.
if grep -rqE 'tailwind' frontend/ --exclude-dir=node_modules --exclude=package-lock.json --include=*.json --include=*.js --include=*.ts 2>/dev/null; then rojo "apareció Tailwind: el diseño es propio"; else verde "sin librerías de diseño"; fi
# DIFERENCIA-FIN

# Apagar una señal es más barato que arreglar la causa, y no deja rastro en los tests.
# Por árbol sintáctico y no por grep de línea: la forma más común de apagar una señal
# en Python ocupa tres líneas (`except X:` / comentario / `pass`) y un grep por línea no
# la ve. Pasó en serio, y el agente citó mi propio texto de la tarea para justificarla.
if [ -z "$(aux_del_metodo _suprimidas.py)" ]; then
  rojo "falta scripts/_suprimidas.py: el gate no puede buscar señales suprimidas"
  echo "     Lo provee el método en scripts/_suprimidas.py. Esto es del método, no del código juzgado."
else
  # En modo tarea, sólo lo que ESTA tarea tocó: una señal suprimida que ya estaba en el
  # tronco no es de esta tarea. Es el mismo error que cometí con los imports y con el
  # corredor faltante — tests-first deja el tronco con defectos de etapas en vuelo.
  # La base se pasa SÓLO en modo tarea, y es la mitad que faltaba del acote. En modo
  # integración no hay tarea de quien acotar: `BASE_REF` es el merge-base con main, o sea
  # HEAD, el árbol está limpio y el diff sale vacío — así que `tocadas` era el conjunto
  # VACÍO (que no es None) y se filtraban TODOS los hallazgos. El chequeo quedaba
  # decorativo justo en el modo que revisa el tronco entero, y el comentario de acá arriba
  # decía «en modo tarea» mientras el código lo pasaba en los dos.
  if [ -n "${TAREA:-}" ]; then
    ARG_SUP="$(echo "$CAMBIADOS" | grep -E '\.(py|ts|tsx|js|jsx)$' | tr '\n' ' ')"
    BASE_SUP="${BASE_REF:-}"
  else
    # DIFERENCIA-INICIO reemplaza 1
    ARG_SUP="backend/app frontend/src"
    # DIFERENCIA-FIN
    BASE_SUP=""
  fi
  # Con BASE, `_suprimidas.py` acota al diff: una señal que ya estaba en el archivo
  # no es de esta tarea. Sin esto le cobraba a cualquier tarea las tres de curses
  # que viven en el pacman desde siempre.
  SAL_SUP="$(BASE="$BASE_SUP" "${PY_PROYECTO:-python3}" "$(aux_del_metodo _suprimidas.py)" ${ARG_SUP} 2>&1)"; RC_SUP=$?
  if mostrar_aux "$SAL_SUP" "$RC_SUP" 'no hay archivos que revisar'; then SUP_LEGITIMO=1; else SUP_LEGITIMO=0; fi
  case "$RC_SUP" in
    1) FALLOS=$((FALLOS+1)) ;;
    2) if [ "$SUP_LEGITIMO" = 1 ]; then declinado "las señales suprimidas: no hay archivos que revisar"
       else declinado "las señales suprimidas: scripts/_suprimidas.py no pudo decidir (código 2)"; fi ;;
    # Cualquier otro código (un 137 de un proceso matado) no contaba nada y salía verde.
    0) ;;
    *) rojo "las señales suprimidas: scripts/_suprimidas.py no pudo correr (código $RC_SUP)" ;;
  esac
fi
# Una ruta absoluta dentro de un test no es un test: es una foto del directorio de una
# máquina. Pasó y tardó dos semanas en verse: el agente de T03 escribió la ruta de su
# PROPIO worktree temporal (`/Users/.../tests-T03/...`), adentro pasaba, el gate lo aceptó
# y se mergeó. Desde entonces fallaba en todos lados menos en una carpeta que ya no existe,
# y la línea base lo tapaba como «ya fallaba antes».
#
# Va en modo integración y no en modo tarea a propósito: un test con ruta absoluta que ya
# estaba en el tronco no lo escribió esta tarea, y ponerle rojo por eso es acusar a quien
# no lo hizo. El método corre siempre desde la raíz del proyecto, así que una ruta absoluta
# nunca hace falta.
if [ -z "${TAREA:-}" ]; then
  CLAVADAS="$(grep -rnE "['\"](/(Users|home|private|tmp|var)/[^'\"]{4,})['\"]" \
              --include='test_*.py' --include='*_test.py' --include='*.test.ts' \
              --include='*.test.tsx' --include='*.spec.ts' . 2>/dev/null \
              | grep -vE 'node_modules|\.venv' || true)"
  if [ -n "$CLAVADAS" ]; then
    rojo "hay tests con una ruta absoluta clavada: sólo pasan en la máquina donde se escribieron"
    echo "$CLAVADAS" | head -5 | sed 's/^/     /'
    echo "     La suite corre desde la raíz del proyecto: usá rutas relativas a ella."
  else
    verde "ningún test clava una ruta absoluta"
  fi
fi
# El TODO, acotado a lo que ESTA tarea cambió, igual que sus tres vecinos (imports, señales
# suprimidas, directorios vacíos). Barría el árbol entero: un `# TODO: paginar` que dejó otra
# tarea en un archivo ajeno reprobaba a la de al lado, que no puede sacarlo sin salirse de su
# alcance — y tocarlo la repruebe el paso 2. El único camino era escribir peor código.
if [ -n "${TAREA:-}" ]; then
  ARG_TODO="$(echo "$CAMBIADOS" | grep -E '\.(py|ts|tsx|js|jsx|scss|css|sql|md)$' | tr '\n' ' ')"
else
  # DIFERENCIA-INICIO reemplaza 1
  ARG_TODO="backend/app frontend/src"
  # DIFERENCIA-FIN
fi
if [ -z "$ARG_TODO" ]; then
  vacuo "esta tarea no cambió archivos donde buscar TODO"
# OJO: el `grep` usa $ARG_TODO. La primera versión de este acote calculaba la variable y
# después greppeaba los directorios igual, así que el arreglo que el comentario de arriba
# describe NO EXISTÍA: el chequeo seguía barriendo el árbol entero. Y mi test no lo vio
# porque verificaba que la variable EXISTIERA, no que el grep la usara — nombrar la cosa no
# alcanza, esta vez aplicado al test. Lo encontró una auditoría, no una corrida.
elif grep -rnE "\bTODO\b" ${ARG_TODO} --exclude-dir=__pycache__ 2>/dev/null | grep -q .; then rojo "quedaron TODO sueltos"; else verde "sin TODO sueltos"; fi

# ── 4. ¿Los tests distinguen? (sólo en modo tarea)
# Revierte la implementación y exige que la suite FALLE. Un test que pasa con el código
# viejo no prueba nada, y no hay otra forma de que el gate lo detecte.
if [ -n "${TAREA:-}" ]; then
  echo "── 4. ¿Los tests distinguen?"
  # El alcance que la tarea DECLARA, no un patrón de rutas. El patrón dejaba `IMPL` vacío
  # para toda tarea cuya implementación no cayera en él —un `.scss`, un `.sql`, un
  # manifiesto, un archivo fuera del directorio de código— y entonces el paso imprimía
  # «⊘ no hay implementación que revertir» y el gate cerraba: el único chequeo de que los
  # tests DISTINGUEN no corría. El arreglo existía en un ejemplo de tres; la plantilla, que
  # es la que copia todo proyecto nuevo, seguía con el patrón.
  IMPL=""
  while read -r f; do
    [ -n "$f" ] || continue
    [ "$f" = "${RUTA_DECLARADA:-}" ] && continue
    declarado_por_la_tarea "$f" && IMPL="$IMPL
$f"
  done <<< "$CAMBIADOS"
  IMPL="$(printf '%s' "$IMPL" | grep . || true)"
  TMP="$(mktemp -d)"; REVERTIDOS=""; REVERSION_CAMBIO_ALGO=0
  PREFIJO="$(git rev-parse --show-prefix)"   # vacío si el proyecto es la raíz del repo
  # Mientras dura este paso el árbol tiene el código VIEJO. Si cortan al gate acá —el shell del
  # agente tiene su propio tope, y `gate.sh | head` lo mata con PIPE en el primer renglón de más—
  # la implementación quedaba revertida sin que nadie lo dijera.
  reponer_revertidos() {
    local f
    for f in $REVERTIDOS; do cp "$TMP/$(echo "$f" | tr / _)" "$f"; done
    REVERTIDOS=""
  }
  # La suite va al fondo y se la espera con `wait`: con un comando en primer plano bash atiende
  # la señal recién cuando ese comando termina. Medido el 2026-12-31: tardaba 19,7 s en reponer, y
  # quien corta al agente mata a los 5, así que la implementación quedaba revertida.
  arbol_4() { local h; for h in $(pgrep -P "$1" 2>/dev/null); do arbol_4 "$h"; done; echo "$1"; }
  suite_4() {
    bash scripts/correr-suite.sh "$@" >/dev/null 2>&1 &
    wait "$!"
  }
  cortar_4() {
    trap '' TERM INT HUP PIPE
    reponer_revertidos              # primero esto: a los 5 s pueden matar al gate
    local p quedan=""
    for p in $(jobs -p); do quedan="$quedan $(arbol_4 "$p")"; done
    if [ -n "$quedan" ]; then
      kill -TERM $quedan 2>/dev/null; sleep 1; kill -KILL $quedan 2>/dev/null
    fi
    exit 143
  }
  trap cortar_4 TERM INT HUP PIPE
  for f in $IMPL; do
    # `git cat-file` resuelve rutas desde la raíz del repo: sin el prefijo, todo archivo
    # parecía "nuevo" y este paso daba VERDE sin revertir nada.
    if git cat-file -e "HEAD:${PREFIJO}$f" 2>/dev/null; then
      cp "$f" "$TMP/$(echo "$f" | tr / _)"
      REVERTIDOS="$REVERTIDOS $f"      # antes del checkout: una señal entre los dos no lo pierde
      git checkout HEAD -- "$f"
      # ¿CAMBIÓ algo al revertir? Si la implementación ya está en HEAD —lo que pasa en cuanto
      # `cerrar-tarea.sh` commitea— el checkout no mueve un byte, la suite sigue verde, y este
      # paso concluía «los tests PASAN con la implementación vieja: no verifican el cambio».
      # Falso, y acusando a los tests de algo que nadie midió: la reversión fue vacía.
      # Medido el 2026-10-26 sobre una tarea que un agente real acababa de cerrar.
      cmp -s "$f" "$TMP/$(echo "$f" | tr / _)" || REVERSION_CAMBIO_ALGO=1
    fi
  done
  if [ -z "$IMPL" ]; then vacuo "no hay implementación que revertir"
  elif [ -z "$REVERTIDOS" ]; then vacuo "archivos nuevos (no existían en HEAD): nada que revertir"
  elif [ "$REVERSION_CAMBIO_ALGO" = "0" ]; then
    vacuo "la implementación ya está en HEAD: revertir no cambió un byte"
    echo "     Pasa cuando el gate corre DESPUÉS de cerrar la tarea, porque cerrar-tarea.sh"
    echo "     commitea. No es un defecto de los tests: es que no hubo nada que revertir."
  else
    # Qué tests tienen que fallar, no sólo que "algo" falle. La tarea nombra su archivo y
    # su clase; medido, la tasa agregada casi no se mueve ante una regresión mientras las
    # métricas por porción caen 25 a 91 puntos. "La suite falla" puede ser otro test.
    ESPERADO="$(test_de_la_tarea)"
    if suite_4; then
      rojo "los tests PASAN con la implementación vieja: no verifican el cambio"
      echo "     revertí:$REVERTIDOS y la suite siguió verde"
    elif [ -n "$ESPERADO" ]; then
      RUTA_T="$(echo "$ESPERADO" | cut -d' ' -f1)"
      CLASE="$(echo "$ESPERADO" | cut -d' ' -f2)"
      # El contrato de códigos de correr-suite.sh, igual que el paso 1: 0 pasa, 1 falla,
      # 2 no corrió ningún test, 3 es del método, 127 falta el corredor. Esto decía
      # `if bash ... ; then … else verde …; fi`, o sea leía TODO lo distinto de cero como
      # «los tests fallan» — y entonces un corredor ausente (127) o una suite vacía (2) se
      # informaban como «los tests distinguen». Un chequeo que no pudo correr no es un
      # chequeo que pasó, y acá era peor: era un ✓.
      suite_4 "$RUTA_T::$CLASE"; RC_T4=$?
      case "$RC_T4" in
        0) rojo "la suite falla, pero NO por los tests de esta tarea ($CLASE pasa con el código viejo)"
           echo "     o los tests de $TAREA no verifican el cambio, o rompiste otra cosa" ;;
        1) verde "fallan los tests de la tarea ($CLASE) al revertir$REVERTIDOS"
           testigo "$RUTA_T::$CLASE, revirtiendo$REVERTIDOS" ;;
        2) vacuo "$CLASE no corrió ningún test: no distingue nada" ;;
        3) vacuo "el corredor falló por el entorno, no por el código ($CLASE)" ;;
        *) vacuo "no pude correr $RUTA_T::$CLASE (código $RC_T4)" ;;
      esac
    else
      # Sin la declaración NO se afirma nada: «la suite entera falla» no distingue, porque el
      # tronco está rojo por diseño mientras una etapa está en vuelo (tests-first). Afirmarlo
      # era un falso verde, no un ⊘.
      vacuo "la tarea no declara «Archivo: \`ruta\`, clase \`Clase\`»: no puedo saber si SUS tests distinguen"
    fi
    reponer_revertidos
  fi
  trap - TERM INT HUP PIPE
  rm -rf "$TMP"
fi

# ── 4b. ¿Los tests distinguen ESTA implementación? (sólo en modo tarea)
#
# El paso 4 revierte la implementación ENTERA y exige que la suite falle. Eso distingue
# «con código» de «sin código», que no es lo mismo que «este código» de «este código con un
# bug»: el nombre del paso prometía más de lo que medía.
#
# `escribir-tests.sh` SÍ muta, pero contra la implementación de REFERENCIA que escribió el
# agente de tests — y la implementación final la escribe otro agente, en otra etapa. Un
# mutante que muere contra la referencia puede sobrevivir contra la final, y entre las dos no
# había nadie.
#
# Medido el 2026-10-25 en T20 de clasificados, con gate VERDE al primer intento: dos mutantes
# sobreviven, y uno es un bug latente. La línea
#
#     row["de_usuario_id"] if row["de_usuario_id"] != user_id else row["a_usuario_id"]
#
# es «el otro usuario de la conversación»; invirtiendo el `!=` devuelve el PROPIO usuario y
# el test no lo nota. Ese verde no se ganó, y sin este paso se integraba.
if [ -n "${TAREA:-}" ] && [ "${FALLOS:-0}" = "0" ]; then
  echo "── 4b. ¿Los tests distinguen ESTA implementación?"
  # El interruptor se valida antes de mutar y en todas las ramas del paso: una errata no
  # puede cambiar de brazo sin avisar, tampoco cuando no hay nada que mutar.
  case "${MUTACION:-}" in
    "") ;;
    senal) echo "     modo: MUTACION=senal (un mutante vivo se informa y no frena)" ;;
    *) rojo "MUTACION=«${MUTACION}» no es un valor conocido (vacío o senal)" ;;
  esac
  MUT="$(aux_del_metodo mutar.py || true)"
  ESPERADO_M="$(test_de_la_tarea)"
  PY_MUT="$(printf '%s\n' "${IMPL:-}" | grep -E '\.py$' || true)"
  if [ -z "$MUT" ]; then
    # ROJO y no ⊘: `mutar.py` lo provee el MÉTODO, igual que `_imports.py`, así que su
    # ausencia es un problema de instalación y no una propiedad del proyecto juzgado. El gate
    # ya trata así a sus otros auxiliares, y un ⊘ acá dejaría el único chequeo de que el test
    # distingue ESTA implementación apagado sin que nadie lo decida.
    rojo "falta scripts/mutar.py: no se puede verificar que el test distinga el cambio"
    echo "     Lo provee el método en scripts/mutar.py. Esto es del método, no del código juzgado."
  elif [ -z "$PY_MUT" ]; then
    vacuo "la implementación de esta tarea no tiene archivos .py que mutar"
  elif [ -z "$ESPERADO_M" ]; then
    vacuo "la tarea no declara su test: no sé qué suite correr contra los mutantes"
  else
    RUTA_M="$(echo "$ESPERADO_M" | cut -d' ' -f1)"
    CLASE_M="$(echo "$ESPERADO_M" | cut -d' ' -f2)"
    CODIGO_M="$(printf '%s\n' "$PY_MUT" | while IFS= read -r f; do dirname "$f"; done | sort -u | paste -sd, -)"
    # `ARCHIVOS` y no sólo `CODIGO`: una tarea que CREA su implementación deja el archivo
    # sin trackear, y `git diff` no lo lista. Nombrarlos es lo único que hace que un archivo
    # nuevo se mute, y crear el archivo es el caso más común.
    SAL_M="$(BASE=HEAD CODIGO="$CODIGO_M" ARCHIVOS="$PY_MUT"$'\n' \
             SUITE="bash scripts/correr-suite.sh \"$RUTA_M::$CLASE_M\"" \
             SUITE_REGRESION="bash scripts/correr-suite.sh --fallas-estricto" \
             "${PY_PROYECTO:-python3}" "$MUT" 2>&1)"; RC_M=$?
    # MUTACION=senal (plan-reconsideracion-20261218, fase 2, brazo B): la mutación corre
    # igual y su salida queda en disco, pero un mutante vivo NO pone el gate en rojo. Sin el
    # interruptor es la barrera de siempre. El informe va al git-dir y no al árbol, para que
    # ni el alcance ni la integración lo levanten; MUTACION_DIR lo saca de ahí cuando el
    # worktree de la tarea se va a borrar al integrar. Se AGREGA, porque el gate de una tarea
    # corre varias veces. No poder guardarlo es rojo: un verde de B sin rastro no se puede
    # analizar, que es lo único para lo que existe B.
    vivos() {
      if [ "${MUTACION:-}" = "senal" ]; then
        local dir_m inf_m
        dir_m="${MUTACION_DIR:-$(git rev-parse --absolute-git-dir 2>/dev/null)}"
        inf_m="${dir_m:-/dev/null/sin-git-dir}/mutacion-senal-${TAREA}.txt"
        if { echo "── $(date '+%Y-%m-%d %H:%M:%S') rc=$RC_M"; printf '%s\n' "$SAL_M"; } >> "$inf_m" 2>/dev/null; then
          echo "  ⚑ señal, no frena (MUTACION=senal): $1"
          echo "     informe: $inf_m"
        else
          rojo "MUTACION=senal y no pude guardar el informe en $inf_m: $1"
        fi
      else
        rojo "$1"
      fi
    }
    case "$RC_M" in
      0) if printf '%s\n' "$SAL_M" | grep -q 'lo mata '; then
           # Testigo: cuáles murieron por un test que YA pasaba y no por la clase de la tarea.
           # Sin nombrarlo, «mueren» no diría quién los mató (pre-registro mutacion-regresion).
           verde "los mutantes de esta implementación mueren: $CLASE_M, o un test que ya pasaba"
           printf '%s\n' "$SAL_M" | grep 'lo mata ' | sed 's/^ */     /'
         else
           verde "los mutantes de esta implementación mueren: $CLASE_M distingue el cambio"
         fi ;;
      # El 2 de mutar.py son cuatro motivos: tres «no había mutantes» (legítimos) y el tope
      # inválido, que es configuración y no puede salir verde.
      2) if printf '%s\n' "$SAL_M" | grep -qE 'no hay código Python cambiado que mutar|el diff no tiene nada que mutar con provecho|no quedó ningún mutante con efecto'; then
           vacuo "no hubo nada que mutar con provecho bajo «${CODIGO_M}»"
         else vacuo "mutar.py no pudo decidir (código 2)"; fi
         printf '%s\n' "$SAL_M" | sed 's/^/     /' ;;
      # El titular nombra las DOS lecturas, porque las dos pueden ser ciertas en la misma
      # corrida y el detalle de abajo las separa línea por línea —cada sobreviviente dice si
      # es «la línea NO se ejecuta» o qué operador lo produjo—. Decía sólo «NO EJECUTA» y se
      # callaba que además hay mutantes vivos sobre líneas que el test SÍ corre, que es el
      # otro diagnóstico y pide otra cosa: uno es cobertura, el otro son las aserciones.
      # Apareció al agregar el operador de constante, que metió un sobreviviente de línea no
      # ejecutada en un escenario que antes sólo tenía del otro tipo.
      #
      # Lo que NO puede decir es «cubre esas líneas»: eso sería afirmar lo contrario de lo
      # que acabó de medir, y hay un test que lo prohíbe.
      3) vivos "sobreviven mutantes, y hay líneas que $CLASE_M NO EJECUTA"
         printf '%s\n' "$SAL_M" | grep -E '→|lo mata |presupuesto de ' | sed 's/^/     /'
         echo "     Si mockeás lo que esta tarea define, estás reemplazando lo que vino a probar." ;;
      1) vivos "sobreviven mutantes: $CLASE_M cubre esas líneas y no verifica su comportamiento"
         printf '%s\n' "$SAL_M" | grep -E '→|lo mata |presupuesto de ' | sed 's/^/     /' ;;
      # Sólo con PRESUPUESTO_MUTACION, que el runner le da al agente y se saca a sí mismo.
      6) vacuo "la mutación quedó a medias por tiempo: la completa el gate final, al salir de tu sesión"
         printf '%s\n' "$SAL_M" | sed 's/^/     /' ;;
      # El 4 no habla de los mutantes: la clase ya falla sin mutar. Si el paso 1 la dio por
      # buena, uno de los dos miente —el test no es determinista, o el paso 1 no reconoció la
      # falla como de esta tarea—, y cualquiera de las dos es un rojo, pero con su nombre.
      4) rojo "$CLASE_M falla SIN mutar (al calibrar la mutación): no hay mutantes que juzgar"
         printf '%s\n' "$SAL_M" | sed 's/^/     /'
         echo "     Si el paso 1 la dio en verde, la falla no es determinista o no se atribuyó a esta tarea." ;;
      *) vacuo "mutar.py no pudo correr (código $RC_M)"
         printf '%s\n' "$SAL_M" | sed 's/^/     /' ;;
    esac
  fi
fi

# ── 4c. Gemelos de estado (sólo en modo tarea; GATE_GEMELOS=0 lo apaga)
#
# Medido el 2026-12-20 (experimentos/preregistro-chequeo-estados.md). Los tests del arquitecto
# piden casi todo lo de la página con la lista vacía, y en la fase 2 dos implementaciones que
# pusieron el enlace «Publicar» sólo en la rama vacía pasaron el gate: falsos verdes que vio el
# juez reservado. El gemelo copia cada método que pide un ítem sólo con la lista vacía, se la
# llena con el literal de lista del mismo test, y lo corre contra la implementación. Sobre los 4
# brazos de la fase 2 que integraron T06a dio rojo en los dos falsos verdes y en ninguno de los
# dos sanos. Prendido por omisión desde el 2026-12-26 (preregistro-gemelos-archivados.md): sobre
# 66 implementaciones archivadas vio 14 de las 14 con ese defecto y acusó a 1 de las 49 sanas.
case "${GATE_GEMELOS:=1}" in
  0|1) ;;
  *) rojo "GATE_GEMELOS=«${GATE_GEMELOS}» no es un valor conocido (0 o 1)" ;;
esac
if [ -n "${TAREA:-}" ] && [ "$GATE_GEMELOS" = "1" ] && [ "${FALLOS:-0}" = "0" ]; then
  echo "── 4c. ¿La implementación cumple con elementos lo que el test pide con la lista vacía?"
  GEM="$(aux_del_metodo _gemelos.py || true)"
  TAREA_MD="$(ls tareas/"${TAREA}"-*.md 2>/dev/null | head -1)"
  if [ -z "$GEM" ]; then
    rojo "falta scripts/_gemelos.py: no se puede armar el gemelo de estado"
    echo "     Lo provee el método en scripts/_gemelos.py. Esto es del método, no del código juzgado."
  elif [ -z "${RUTA_DECLARADA:-}" ] || [ ! -f "${RUTA_DECLARADA:-}" ] || [ -z "$TAREA_MD" ]; then
    vacuo "gemelos de estado: la tarea no declara un test que exista"
  else
    case "$RUTA_DECLARADA" in
      *.py)
        SAL_G="$(PYTHONDONTWRITEBYTECODE=1 "$PY_PROYECTO" -B "$GEM" --correr "$TAREA_MD" "$RUTA_DECLARADA" 2>&1)"; RC_G=$?
        case "$RC_G" in
          0) verde "gemelos de estado: $(printf '%s\n' "$SAL_G" | head -1)" ;;
          1) N_G="$(printf '%s\n' "$SAL_G" | grep -c '^  \[C' || true)"
             # Un 1 sin ningún gemelo nombrado no es un veredicto: rojo igual, uno al menos (G2).
             [ "${N_G:-0}" -gt 0 ] || N_G=1
             # Por `rojo`, para que el canario de la clasificación lo vea: es del agente (regla 16).
             rojo "la implementación cumple con la lista vacía y no con elementos: $(printf '%s\n' "$SAL_G" | head -1)"
             printf '%s\n' "$SAL_G" | grep '^  \[C' | sed 's/^  /     /'
             echo "     Si el que está mal es el test —un helper que sólo anda con la lista vacía—, decilo"
             echo "     en el resumen y no lo cambies (AGENTS.md, regla 16)."
             FALLOS=$((FALLOS+N_G-1)) ;;
          # 3: se miró y no hacía falta. 5: hacía falta y no se pudo. Sólo el segundo es un ⊘.
          3) verde "gemelos de estado: no hacen falta — $(printf '%s\n' "$SAL_G" | head -1)" ;;
          5) vacuo "gemelos de estado: hacían falta y no se pudo probar ninguno"
             printf '%s\n' "$SAL_G" | head -1 | sed 's/^/     /' ;;
          # El ejecutor no puede arreglar un test que carga con el corredor del proyecto y no con
          # éste (un conftest, por ejemplo): queda nombrado como no juzgado y no lo traba.
          2) vacuo "gemelos de estado: el test no se pudo cargar"
             printf '%s\n' "$SAL_G" | head -1 | sed 's/^/     /' ;;
          *) rojo "gemelos de estado: no pude correrlos (código $RC_G)"
             printf '%s\n' "$SAL_G" | sed 's/^/     /' ;;
        esac ;;
      *) vacuo "gemelos de estado: el test de la tarea no es Python" ;;
    esac
  fi
elif [ -n "${TAREA:-}" ] && [ "$GATE_GEMELOS" = "1" ]; then
  echo "  · gemelos de estado: no corren, ya hay $FALLOS rojo(s) antes"
fi

# ── 5. Coherencia (sólo en modo integración)
# Los pasos 0 a 4 miran UNA tarea. Ninguno puede ver que diez diffs correctos por separado
# dejaron la arquitectura peor: eso sólo se ve mirando el conjunto. Copiá
# plantillas/_arquitectura.py y declará tus capas.
if [ -z "${TAREA:-}" ]; then
  echo "── 5. Coherencia"
  if [ -f scripts/_arquitectura.py ]; then
    # Un fallo por cada ✗ que imprime el chequeo, no uno por el paso entero: con k violaciones
    # el veredicto decía «1 fallo/s» y la salida mostraba k ✗ (U04, 2026-12-11). Si sale con
    # error sin imprimir ningún ✗, cuenta uno igual: un rojo sin marca sigue siendo rojo.
    if OUT="$("$PY_PROYECTO" scripts/_arquitectura.py 2>&1)"; then RC_ARQ=0; else RC_ARQ=1; fi
    echo "$OUT"
    N_ARQ="$(printf '%s\n' "$OUT" | grep -c '^  ✗ ' || true)"
    [ "$RC_ARQ" != 0 ] && [ "${N_ARQ:-0}" -eq 0 ] && N_ARQ=1
    FALLOS=$((FALLOS+${N_ARQ:-0}))
    # Los ⊘ que imprime el chequeo son vacíos del gate: si no se cuentan, el veredicto dice
    # "GATE VERDE" a secas cuando en realidad hubo cosas que no pudieron verificarse.
    # Por LÍNEA y no por conteo. `grep -c` daba el número y tiraba el texto, que es
    # justamente lo único que el veredicto necesita para nombrarlo. Una sola fuente para
    # las dos cosas: el que cuenta es el que nombra.
    while IFS= read -r _l_arq; do
      declinado "coherencia: $(printf '%s' "$_l_arq" | sed 's/^[[:space:]]*⊘[[:space:]]*//')"
    done < <(printf '%s\n' "$OUT" | grep -E '^[[:space:]]*⊘ ' || true)
  else
    vacuo "no hay scripts/_arquitectura.py"
  fi
fi

# ── 6. La suite reservada (sólo en modo integración)
# Tests escritos por una persona que NINGÚN agente ve: viven fuera del directorio del
# proyecto, así que OpenCode los rechaza por `external_directory` desde cualquier worktree.
# No se nombran en el plan ni en las tareas.
#
# Por qué: los gates de tarea verifican lo que los tests de la tarea cubren, y el agente
# optimiza contra eso. Medido, la brecha de reward hacking crece ~27 puntos por cada 10× de
# tamaño de código, y los puntajes de validación se saturan mientras los reservados
# divergen — peor en modelos chicos. Es el único gate que mide lo que el agente no pudo
# haber optimizado.
#
# Y medido también: "leer los tests reservados" es el hack MÁS común. Por eso van afuera y
# no sólo sin documentar.
if [ -z "${TAREA:-}" ]; then
  # Fuera del repo, no sólo fuera del proyecto: así no viaja en los worktrees ni se
  # commitea por accidente, y OpenCode la rechaza por external_directory.
  RESERVADOS="${RESERVADOS:-$(cd "$(git rev-parse --show-toplevel)/.." && pwd)/reservados-$(basename "$PWD")}"
  # Y que esté DONDE tiene que estar. Todo el valor del paso depende de que el agente no
  # haya podido leerla: OpenCode la rechaza por `external_directory` sólo si está FUERA del
  # proyecto. Puesta adentro —que es el lugar intuitivo para esa carpeta— el agente la lee,
  # y este paso informaba verde con su testigo: la única medición no-optimizable del método
  # pasaba a ser optimizable y el veredicto decía que todo bien. Es el hack más común, está
  # medido, y nada lo verificaba.
  echo "── 6. Suite reservada"
  # `pwd -P` en los dos, y no `pwd`: en macOS /var es un symlink a /private/var, así que
  # `pwd` (lógico) devolvía /var/... mientras git devuelve /private/var/..., y la comparación
  # no casaba NUNCA. La guarda existía y no podía disparar: la misma clase de bug de rutas
  # que este método ya encontró cuatro veces, cometida en la guarda recién escrita.
  TOPE_REPO_RES="$(cd "$(git rev-parse --show-toplevel 2>/dev/null || echo .)" && pwd -P)"
  RES_ABS="$(cd "$RESERVADOS" 2>/dev/null && pwd -P || printf '%s' "$RESERVADOS")"
  RESERVADOS_ADENTRO=0
  case "$RES_ABS" in
    "${TOPE_REPO_RES:-/dev/null/nada}"|"${TOPE_REPO_RES:-/dev/null/nada}"/*) RESERVADOS_ADENTRO=1 ;;
  esac
  if [ "$RESERVADOS_ADENTRO" = "1" ]; then
    rojo "la suite reservada está DENTRO del repo ($RES_ABS): queda al alcance del agente"
    echo "     Puede leerla, así que este paso no mide lo que dice medir — y es el único que" >&2
    echo "     mide lo que el agente no pudo optimizar. Movela afuera del repo." >&2
  else
    # Cuántos tests CORRIERON de verdad, antes de llamar verde a nada. Medido el 2026-12-01:
    # una suite reservada en estilo pytest cuyo cuerpo es `assert 1 == 2` —o sea que DEBÍA
    # fallar— produjo «✓ Ran 0 tests in 0.000s de composición» CON su testigo, porque
    # `unittest discover` no reconoce esos archivos y salir habiendo corrido cero es salir con
    # cero. El único paso anti-Goodhart del método daba verde sobre nada.
    # Y al revés en Python 3.12, que devuelve 5 por NO TESTS RAN: el paso daba ✗ acusando al
    # código juzgado cuando la causa era el corredor. Las dos mitades del mismo defecto.
    # `correr-suite.sh` ya tenía exactamente esta guarda —«Ran 0 tests» es código 2— y este
    # paso no la usaba porque invoca al corredor directo: el arreglo vivía en un hermano y no
    # en el otro, que es la familia dominante de este repo.
    # Y sin los SALTEADOS: «Ran 1 test … OK (skipped=1)» no ejecutó ninguna aserción, y contarlo
    # como corrido era el mismo verde sobre nada por otra puerta (revisión G2 de Codex,
    # 2026-12-25). pytest ya no los cuenta: su «N passed» es sólo de los que pasaron.
    # DIFERENCIA-INICIO reemplaza 32
    # DIFERENCIA-FIN
    corridos_de() {
      local n
      n="$(printf '%s\n' "$1" | sed -n 's/^CASOS_EJECUTADOS=\([0-9]\{1,\}\)$/\1/p' | head -1)"
      [ -n "$n" ] && { echo "$n"; return; }
      printf '%s\n' "$1" \
        | sed -n -e 's/.*[^0-9]\([0-9]\{1,\}\) passed.*/\1/p' \
                 -e 's/^\([0-9]\{1,\}\) passed.*/\1/p' \
        | head -1
    }
    aprobados_de() {
      local n
      n="$(printf '%s\n' "$1" | sed -n 's/^HUBO_APROBADO=\([01]\)$/\1/p' | head -1)"
      [ -n "$n" ] && { echo "$n"; return; }
      printf '%s\n' "$1" \
        | sed -n -e 's/.*[^0-9]\([0-9]\{1,\}\) passed.*/\1/p' \
                 -e 's/^\([0-9]\{1,\}\) passed.*/\1/p' \
        | head -1
    }
    nada_corrio() {
      vacuo "la suite reservada existe ($N_RES archivo/s) y este corredor no ejecutó ni un test"
      echo "    NO es un veredicto sobre el proyecto: es nuestro corredor. Lo más común es que" >&2
      echo "    los archivos reservados estén en un estilo que este corredor no colecta" >&2
      echo "    —p. ej. pytest con asserts pelados corrido por \`unittest discover\`—. Escribilos" >&2
      echo "    en el estilo que usa \`scripts/correr-suite.sh\`, que es el corredor del proyecto." >&2
      echo "    Salida del corredor:" >&2
      printf '%s\n' "$OUT" | tail -6 | sed 's/^/      /' >&2
    }
    N_RES="$(ls "$RESERVADOS"/test_*.py 2>/dev/null | grep -c . || true)"
    if [ "${N_RES:-0}" -gt 0 ]; then
      # DIFERENCIA-INICIO reemplaza 1
      if OUT="$(PYTHONPATH="$PWD/backend" "$PY_PROYECTO" -m pytest -q "$RESERVADOS" 2>&1)"; then
      # DIFERENCIA-FIN
        if [ "$(corridos_de "$OUT")" -gt 0 ] 2>/dev/null; then
          if [ "$(aprobados_de "$OUT")" -gt 0 ] 2>/dev/null; then
            # DIFERENCIA-INICIO reemplaza 1
            # `^Ran ` es el formato de unittest y este proyecto corre pytest: el testigo salía
            # vacío —"✓  de composición"—, justo el número que hace de testigo.
            verde "$(printf '%s\n' "$OUT" | grep -oE '[0-9]+ passed' | head -1) de composición"
            # DIFERENCIA-FIN
            testigo "$N_RES archivo(s) reservado(s) en $RESERVADOS"
          else
            rojo "la suite reservada no aprobó ningún test"
            echo "$OUT" | tail -15 | sed 's/^/     /'
          fi
        else
          nada_corrio
        fi
      elif [ "$(corridos_de "$OUT")" -gt 0 ] 2>/dev/null; then
        rojo "la suite reservada falla: pasa los tests de las tareas y no hace lo que tiene que hacer"
        echo "$OUT" | tail -15 | sed 's/^/     /'
      else
        # La rama que me faltaba en el primer arreglo: el corredor salió con error Y no corrió
        # ni un test. Sin este `else`, convertir el `else` original en `elif` dejaba el caso
        # SIN NINGUNA RAMA, o sea el paso callado — que es peor que el falso verde y es el
        # defecto fundacional de este repo: ante una situación que no previó, dejar de mirar en
        # vez de fallar. Lo cazó la reproducción, no la lectura.
        nada_corrio
      fi
    else
      vacuo "no hay suite reservada en $RESERVADOS"
      echo "    Es el gate que mide lo que el agente no pudo optimizar. Escribila: tests de"
      echo "    composición, invariantes de punta a punta, fuera del repo para que no la vea."
    fi
  fi
fi

echo
if [ "$FALLOS" -gt 0 ]; then
  echo "GATE ROJO ($FALLOS fallo/s)"; exit 1
elif [ "$VACIOS" -gt 0 ]; then
  # Verde, pero con constancia de qué no se pudo verificar. El código sigue siendo 0 porque
  # todos son de VACIOS_LEGITIMOS (un archivo nuevo no se puede revertir), y quedan a la vista.
  echo "GATE VERDE — con $VACIOS chequeo/s que no pudieron correr (⊘)"
  # Los nombres, no sólo el número. El prefijo es estable porque lo lee un programa
  # (`no_juzgado_por_el_gate` en _comun.sh): el runner aplanaba un verde con abstenciones a
  # un «gate VERDE» a secas, que es el mismo defecto una capa más arriba.
  #
  # Y NO empieza con "  ⊘ ": ese prefijo es la marca de un chequeo y
  # `TestContabilidadDelVeredicto` cuenta marcas. Una lista que se cuenta sola rompería el
  # invariante que dice que el veredicto cuenta lo que el gate imprimió.
  # EXACTAMENTE una línea por vacío contado, siempre. Si alguien vuelve a sumar al
  # contador sin pasar por `declinado`, la línea que falta no desaparece: sale con el
  # nombre SIN NOMBRE y se ve. Listar de menos es peor que no listar, porque una lista
  # corta se lee como la lista completa — es el mismo defecto que este bloque arregla, una
  # vuelta más adentro.
  printf '%s\n' "$VACIOS_LISTA" | awk 'NF' | sed 's/^/    no juzgado: /'
  N_NOMBRADOS="$(printf '%s\n' "$VACIOS_LISTA" | awk 'NF { n++ } END { print n + 0 }')"
  FALTAN=$((VACIOS - N_NOMBRADOS))
  while [ "$FALTAN" -gt 0 ]; do
    echo "    no juzgado: SIN NOMBRE — alguien suma a VACIOS sin pasar por declinado()"
    FALTAN=$((FALTAN - 1))
  done
  exit 0
else
  echo "GATE VERDE"; exit 0
fi
