#!/usr/bin/env bash
# La ÚNICA forma de correr los tests de este proyecto. La usan el gate (para juzgar) y la
# validación de los tests del arquitecto. Que sea una sola no es prolijidad: todo lo que difiera
# entre quien valida y quien juzga produce un test imposible de pasar.
#
# Corredor de `node --test`, de la biblioteca del método (plantillas/corredores/node-test).
#
#   bash scripts/correr-suite.sh                       # toda la suite
#   bash scripts/correr-suite.sh <archivo>             # un archivo de test
#   bash scripts/correr-suite.sh <archivo>::<Grupo>    # un grupo de ese archivo
#   bash scripts/correr-suite.sh --fallas              # las fallas actuales, una por línea
#   bash scripts/correr-suite.sh --forma               # cómo se escriben los tests acá
#
# **Los códigos de salida son contrato**, y nada fuera de él sale de acá:
#   0  verde
#   1  rojo: corrió al menos un test y alguno falló
#   2  no corrió ningún test (suite vacía, archivo o grupo que no existe). Una suite vacía
#      pasa siempre, así que «no pude verificar» no puede parecerse a «verifiqué»
#   3  falta el corredor
#
# El cwd es siempre la raíz del proyecto. Para todos.
set -uo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || exit 3
[ -f .entorno ] && . ./.entorno

SEL="${1:-}"

# DECLARAR. Corre la suite, o el selector `<archivo>` / `<archivo>::<Grupo>`, e imprime la
# salida del corredor. Devuelve 0 verde, 1 rojo, 9 si no corrió NINGÚN test (ojo: muchos
# corredores devuelven 0 con un filtro que no casa nada; eso es 9, no 0), 8 si falta el corredor.

# DECLARAR. Las fallas de la suite entera, normalizadas, UNA POR LÍNEA, cada una con el grupo
# y el nombre del test que falló. No es un veredicto: es una consulta. El gate culpa a una
# tarea sólo por las fallas NUEVAS, así que una lista vacía con tests rojos absuelve todo lo
# que ya estaba roto: el patrón tiene que leer la salida real de este corredor.

# DECLARAR. Cómo se escriben los tests en este proyecto, en dos líneas `clave=valor`:
#   tests=<patrón glob de los archivos de test, desde la raíz; varios separados por espacio>
#   agrupador=<regex extendida (grep -E) que encuentra, en el CÓDIGO FUENTE del archivo de test,
#             la línea donde se declara el grupo; {GRUPO} es su nombre. Se aplica al archivo, NO
#             a la salida del corredor. Se imprime tal cual, sin comillas alrededor>
# Por ejemplo, para unittest:  tests=tests/test_*.py  y  agrupador=^class {GRUPO}\b
# El planificador nombra los tests con el patrón, y el método busca el grupo con el regex.

correr_suite() {
  local sel="${1:-}" salida rc f g pass fail
  command -v node >/dev/null 2>&1 || return 8
  if [ -z "$sel" ]; then
    ls tests/*.test.js >/dev/null 2>&1 || return 9
    salida="$(node --test tests/*.test.js 2>&1)"; rc=$?
  else
    f="${sel%%::*}"; g="${sel#*::}"; [ "$g" = "$sel" ] && g=""
    [ -f "$f" ] || return 9
    salida="$(node --test ${g:+--test-name-pattern="^$g\$"} "$f" 2>&1)"; rc=$?
  fi
  echo "$salida"
  pass="$(printf '%s\n' "$salida" | sed -n 's/^# pass //p' | tail -1)"
  fail="$(printf '%s\n' "$salida" | sed -n 's/^# fail //p' | tail -1)"
  [ "${pass:-0}" = 0 ] && [ "${fail:-0}" = 0 ] && return 9
  [ "$rc" = 0 ] && [ "${fail:-0}" = 0 ] && return 0
  return 1
}
fallas() {
  correr_suite 2>&1 | sed -nE 's/^ *not ok [0-9]+ - (.*)$/\1/p' | sort -u
  return 0
}
forma() {
  echo 'tests=tests/*.test.js'
  echo "agrupador=describe\\(['\"]{GRUPO}['\"]"
  echo 'nota=los tests cargan el producto con require'
}

# Traduce los sentinelas al contrato y sale. Es el único punto de salida del script.
salir() {
  case "$1" in
    8) echo "FALTA_CORREDOR — scripts/correr-suite.sh no está declarado para este stack (lo declara scripts/declarar-corredor.sh)"
       exit 3 ;;
    9) exit 2 ;;
    0|1|2|3) exit "$1" ;;
    *) exit 1 ;;
  esac
}

case "$SEL" in
  --forma)   forma; salir $? ;;
  --fallas)  fallas; rc=$?; [ "$rc" = 8 ] && salir 8; exit 0 ;;
  # Lo mismo que --fallas, pero sale 3 si la suite NO CORRIÓ: una suite que no arrancó da una
  # lista vacía, y eso se leía como «limpia». Lo usa la mutación.
  --fallas-estricto)
    correr_suite >/dev/null 2>&1; rc=$?
    case "$rc" in 0|1) ;; *) exit 3 ;; esac
    fallas; exit 0 ;;
esac

correr_suite "$SEL"
salir $?
