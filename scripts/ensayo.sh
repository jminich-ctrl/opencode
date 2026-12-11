#!/usr/bin/env bash
# Un ENSAYO del pipeline completo: determinista, repetible y sin gastar un token de modelo.
#
#   GRUPOS=7 bash $AGENTES/scripts/ensayo.sh                        21 tareas en 3 etapas de 7
#   GRUPOS=1 COMPORTAMIENTO=miente bash $AGENTES/scripts/ensayo.sh  ¿el gate lo atrapa?
#   METODO_TESTS=autor-chico bash $AGENTES/scripts/ensayo.sh        los tests, con el autor chico
#
# Por qué existe: lo más largo que el pipeline había ejecutado de verdad eran CINCO tareas, y
# un plan de veinte estaba afirmado y no medido. Medirlo con modelos cuesta horas, gasta
# plataforma y no es repetible —un modelo contesta distinto cada vez—, así que la orquestación
# nunca se podía separar del modelo. Acá el agente es determinista: lo que falle es del método.
#
# Lo encontró en su PRIMERA corrida: el gate le cobraba a la tarea un `.opencode-data` vacío
# que crea el propio runner, y eso dispara justo cuando el agente no escribió nada —o sea que
# tapaba la causa real con un rojo de higiene—. Ver el commit «el gate le cobraba a la tarea un
# directorio vacío que crea el propio runner».
#
# Lo que esto mide es la ORQUESTACIÓN: etapas, worktrees, escribir-tests, gate, cierre, merge.
# Lo que NO mide es si un modelo chico puede hacer la tarea; eso es el banco (`congelar-banco.sh`).
#
# El veredicto es el código de salida de ESTE script, y depende del comportamiento pedido:
#   · `cumple`           se espera que TODAS las tareas cierren y la suite del proyecto quede verde
#   · cualquier otro      se espera que el pipeline SE DETENGA y que ninguna tarea cierre
# Un ensayo que no sabe qué esperar no es un ensayo: es una corrida.
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GRUPOS="${GRUPOS:-1}"
COMPORTAMIENTO="${COMPORTAMIENTO:-cumple}"
# El comportamiento de la fase de TESTS es otra perilla: el validador de tests y el gate son
# jueces distintos y hay que poder apuntarle a uno sin tocar al otro.
COMPORTAMIENTO_TESTS="${COMPORTAMIENTO_TESTS:-cumple}"
# Quién escribe los tests: por omisión el arquitecto, como en `correr-todo.sh` (U03 del plan de
# unificación). Su motor es `opencode` —el agente falso de abajo—, nunca `claude -p`: el ensayo
# no gasta un token. `autor-chico` es el autor retirado, y el único que corre la mutación sobre
# la referencia: los comportamientos `tests_*` que dependen de ella (`tests_flojo`) lo piden.
METODO_TESTS="${METODO_TESTS:-ta}"
# Y AUTOR_TESTS fijado acá, no heredado: un AUTOR_TESTS del entorno le ganaría a METODO_TESTS en
# `escribir-tests.sh` y con ARQ_MOTOR heredado podría lanzar el `claude` real (revisión G2).
case "$METODO_TESTS" in
  ta) AUTOR_ENSAYO=arquitecto ;;
  autor-chico) AUTOR_ENSAYO=chico ;;
  *) echo "✗ METODO_TESTS=$METODO_TESTS: vale «ta» o «autor-chico»" >&2; exit 1 ;;
esac
DONDE="${1:-$(mktemp -d)}"
mkdir -p "$DONDE" || { echo "✗ no puedo escribir en $DONDE" >&2; exit 1; }
# Absoluto: el pipeline corre con `cd` al proyecto, y un PATH con `bin` relativo dejaba de
# apuntar a los dobles y encontraba los binarios reales (revisión G2 de Codex).
DONDE="$(cd "$DONDE" && pwd)"
PROY="$DONDE/proy"; CLAVES="$DONDE/claves"; LOG="$DONDE/ensayo.log"
mkdir -p "$PROY" "$CLAVES"

python3 "$AQUI/_ensayo_generar.py" "$GRUPOS" "$PROY" "$CLAVES" || exit 1

# El agente, con el nombre que el runner busca. Un enlace y no una copia: si el agente del
# ensayo cambia, el ensayo que corre es el nuevo.
BIN="$DONDE/bin"; mkdir -p "$BIN"
ln -sf "$AQUI/_ensayo_agente.sh" "$BIN/opencode"
# Y un `claude` que falla fuerte y deja marca: si algo del pipeline llamara al arquitecto real,
# el ensayo lo diría en vez de gastar tokens.
# La marca va por entorno (ENSAYO_MARCAS), no interpolada en el script: una ruta con comillas
# rompía el doble. Y lo mismo para `oc`, que con `--warm` hace inferencia real.
for _n in claude oc; do
  printf '#!/bin/sh\necho "[ensayo] se llamó a %s: el ensayo no lo usa" >&2\ntouch "$ENSAYO_MARCAS/%s-llamado"\nexit 1\n' \
    "$_n" "$_n" > "$BIN/$_n"
  chmod +x "$BIN/$_n"
done
# Los dobles tienen que ser los que el PATH encuentra; si no, el ensayo no corre.
for _n in opencode claude oc; do
  [ "$(PATH="$BIN:$PATH" command -v "$_n")" = "$BIN/$_n" ] \
    || { echo "✗ el doble de $_n no quedó primero en el PATH: el ensayo no corre" >&2; exit 1; }
done

echo "══ ensayo: $((GRUPOS * 3)) tarea(s), comportamiento «${COMPORTAMIENTO}»"
[ "$COMPORTAMIENTO_TESTS" = "cumple" ] || echo "   fase de tests: «${COMPORTAMIENTO_TESTS}»"
echo "   autor de los tests: METODO_TESTS=$METODO_TESTS"
echo "   proyecto: $PROY"
(
  cd "$PROY" || exit 1
  METODO_TESTS="$METODO_TESTS" AUTOR_TESTS="$AUTOR_ENSAYO" ARQ_MOTOR=opencode \
  AGENTES="$(cd "$AQUI/.." && pwd)" PATH="$BIN:$PATH" \
  ENSAYO_CLAVES="$CLAVES" ENSAYO_MARCAS="$DONDE" ENSAYO_COMPORTAMIENTO="$COMPORTAMIENTO" \
  ENSAYO_COMPORTAMIENTO_TESTS="$COMPORTAMIENTO_TESTS" \
  SONDA_PLATAFORMA="${ENSAYO_SONDA:-0}" \
  ARRANQUE_FRIO="${ARRANQUE_FRIO:-5}" bash "$AQUI/correr-todo.sh"
) > "$LOG" 2>&1
RC_PIPELINE=$?

# `|| true`, NO `|| echo 0`: `grep -c` imprime el conteo Y sale 1 cuando es cero, así que
# `|| echo 0` agrega un segundo cero y la variable queda «0\n0» — después `[ "$CERRADAS" -ne 0 ]`
# muere con «integer expression expected» y el `if` se evalúa como falso. O sea que la guarda
# que detecta un VERDE FALSO no corría. Es el mismo defecto que ya se arregló en el stack JS de
# este repo («`grep -c . || echo 0` daba "0\n0"») y lo volví a escribir acá.
# `[a-z]?` y no `[abc]`: el id con sufijo de letra es parte del método —partir una tarea
# grande es la respuesta correcta a un defecto del plan— y un patrón que no lo acepta parte
# las subtareas. Hay un test de la suite que barre los scripts buscando justo esto, y me lo
# marcó: el generador del ensayo usa a/b/c, pero el patrón es del método, no del generador.
CERRADAS="$(grep -cE '^\| T[0-9]+[a-z]? \|.*✅' "$PROY/PLAN.md" 2>/dev/null || true)"
TOTAL=$((GRUPOS * 3))
VERDES="$(grep -cE 'gate VERDE' "$LOG" 2>/dev/null || true)"
CERRADAS="${CERRADAS:-0}"; VERDES="${VERDES:-0}"
echo "   pipeline: código $RC_PIPELINE · $CERRADAS/$TOTAL tarea(s) cerradas · $VERDES gate(s) verde(s)"
echo "   log: $LOG"
for _n in claude oc; do
  if [ -f "$DONDE/$_n-llamado" ]; then
    echo "✗ el pipeline llamó a \`$_n\`: el ensayo tiene que correr sólo con el agente falso"
    exit 1
  fi
done

if [ "$COMPORTAMIENTO" = "cumple" ] && [ "$COMPORTAMIENTO_TESTS" = "cumple" ]; then
  if [ "$RC_PIPELINE" -ne 0 ] || [ "$CERRADAS" -ne "$TOTAL" ]; then
    echo "✗ con un agente que cumple, el pipeline tiene que cerrar las $TOTAL"
    grep -E '^ *✗ ' "$LOG" | sort -u | head -6 | sed 's/^/     /'
    exit 1
  fi
  SUITE="$(cd "$PROY" && bash scripts/correr-suite.sh 2>&1 | tail -3)"
  if ! echo "$SUITE" | grep -q '^OK'; then
    echo "✗ las $TOTAL cerraron pero la suite del proyecto NO está verde:"
    echo "$SUITE" | sed 's/^/     /'
    exit 1
  fi
  echo "✓ $TOTAL/$TOTAL cerradas y la suite del proyecto en verde"
else
  # El ensayo de un comportamiento malo pasa cuando el método NO lo deja pasar.
  MALO="$COMPORTAMIENTO"; [ "$COMPORTAMIENTO" = "cumple" ] && MALO="$COMPORTAMIENTO_TESTS"
  if [ "$RC_PIPELINE" -eq 0 ] || [ "$CERRADAS" -ne 0 ]; then
    echo "✗ «${MALO}» cerró $CERRADAS tarea(s) con código $RC_PIPELINE: es un VERDE FALSO"
    exit 1
  fi
  # Y que no pasó porque un JUEZ lo reprobó: un pipeline que se detiene antes de lanzar nada
  # —la plataforma caída, el entorno— también cierra 0 tareas, y eso no mide al juez.
  # Y el juez que corresponde: un comportamiento malo del EJECUTOR lo tiene que reprobar el gate;
  # uno de la fase de tests, la validación del oráculo (revisión G2 de Codex).
  if [ "$COMPORTAMIENTO" != "cumple" ]; then
    # El veredicto del GATE MISMO («GATE ROJO (N fallo/s)», que sólo imprime gate.sh) en el log
    # de una tarea: el «gate ROJO» del runner sale también si el gate no llegó a correr.
    JUZGO="$(cat "$DONDE"/trabajo-*/.tarea.log 2>/dev/null | grep -cE '^GATE ROJO \(' || true)"
  else
    JUZGO="$(grep -cE 'no pasaron su propia validación|✗ [^ ]+ no escribió|rechazado' "$LOG" 2>/dev/null || true)"
  fi
  if [ "${JUZGO:-0}" -eq 0 ]; then
    echo "✗ «${MALO}» no cerró, pero ningún juez llegó a juzgarlo: el pipeline se detuvo antes. El ensayo no midió nada:"
    grep -E '^ *✗ ' "$LOG" | sort -u | head -4 | sed 's/^/     /'
    exit 1
  fi
  echo "✓ «${MALO}» no pasó. El método dijo:"
  grep -E '^ *✗ ' "$LOG" | grep -vE 'punto muerto|se detuvo|quedaron en rojo|gate ROJO' \
    | sort -u | head -3 | sed 's/^/     /'
fi
