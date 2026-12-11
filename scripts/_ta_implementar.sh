#!/usr/bin/env bash
# Brazo TA de experimentos/plan-tests-del-arquitecto.md: el ejecutor implementa contra tests
# que escribió el arquitecto, sin verlos cambiar.
#
#   bash scripts/_ta_implementar.sh <checkout> <TNN> <objetivo> <archivo_de_test> <salida>
#
# <checkout> trae el código previo a la tarea y el test del arquitecto ya en su lugar. Se copia
# a <salida>/p, se commitea como punto de partida y el ejecutor (`opencode run --agent
# ejecutor`, el modelo de la config) implementa. Veredicto del intento, y nada más:
#   1. el test del arquitecto no cambió (sha256);
#   2. la suite entera verde (`python3 -m unittest discover -s tests -t .`);
#   3. lo que cambió ⊆ {objetivo}. Las bases `*.sqlite3` no cuentan: un test de T01 deja una
#      en la raíz cuando T04 está implementada, y no es del agente.
# Hasta 3 intentos. Desde el 2026-12-07 el reintento REANUDA: parte del código del intento
# anterior (se restauran sólo el test protegido y lo que tocó fuera de alcance) y recibe la
# lista completa de tests que fallan con su error. Medido en la ola 1 de la fase 2: con
# reintentos desde cero y la cola de 30 líneas, Qwen repitió el mismo rojo tres veces en T06a
# y T06b. La evidencia externa (Mathews y Nagappan 2024) dice que casi todo se arregla en la
# 1.ª o 2.ª corrección cuando el modelo ve qué falló. Desde la ola 3 (2026-12-07) el resumen
# de fallas lo hace ta_extraer_fallas.py, que incluye las excepciones del servidor. Deja en <salida>/impl.py
# la implementación del intento verde, y en <salida>/veredicto.txt el resultado.
# No usa nada de scripts/: el método no entra en este brazo.
set -u
export PYTHONDONTWRITEBYTECODE=1
ORIGEN="$(cd "${1:?falta el checkout}" && pwd)"; ID="${2:?falta la tarea}"
OBJ="${3:?falta el objetivo}"; TEST="${4:?falta el test}"; SAL="${5:?falta la salida}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
# Una falla de ColabHive (salida degenerada, error de API) no gasta un intento del agente.
# El techo de cada agente es `con_limite` del método (sólo el límite total: sin LOG_VIGILADO no
# vigila inactividad, igual que el `perl alarm` con que se midió). La diferencia es que mata el
# GRUPO de procesos: con `alarm` moría opencode y quedaban sus hijos —el 2026-12-11 había un
# servidor de prueba de un agente, huérfano desde hacía 5 días, al 84 % de CPU—.
. "$AQUI/_comun.sh"; unset LOG_VIGILADO
. "$AQUI/_plataforma.sh"
INTENTOS="${INTENTOS:-3}"; LIMITE="${LIMITE_AGENTE:-1200}"
# OBJETIVOS: todos los archivos de la tarea (coma o espacio), si son más de uno.
PERMITIDOS="$(printf '%s' "${OBJETIVOS:-$OBJ}" | tr ', ' '\n\n' | grep -v '^$')"
mkdir -p "$SAL"; SAL="$(cd "$SAL" && pwd)"; P="$SAL/p"
rm -rf "$P"; cp -R "$ORIGEN" "$P"; cd "$P" || exit 1
# --allow-empty: si <checkout> ya es un repo limpio (ta_brazo.sh), no hay nada que commitear.
git init -q && git add -A && git -c user.name=ta -c user.email=ta@local commit -q --allow-empty -m "punto de partida" || exit 1
SHA="$(shasum -a 256 "$TEST" | cut -d' ' -f1)"
MOD="$(printf '%s' "${TEST%.py}" | tr / .)"
# Línea base: qué fallaba antes de la tarea, para que el reintento distinga una REGRESIÓN (un
# test que andaba y el agente rompió) de lo que ya estaba rojo. Medido en la ola 4: Qwen
# rompió cuatro tests de T03 en T06a y tres veces los descartó como «no son de esta tarea».
perl -e 'alarm 600; exec @ARGV' python3 -m unittest discover -s tests -t . > "$SAL/linea-base.txt" 2>&1
ENUNCIADO="$(ls tareas/"$ID"-*.md | head -1)"

veredicto() {
  local salida fuera
  [ "$(shasum -a 256 "$TEST" | cut -d' ' -f1)" = "$SHA" ] || { echo "modificó el test del arquitecto ($TEST): está prohibido"; return 1; }
  if ! salida="$(perl -e 'alarm 600; exec @ARGV' python3 -m unittest discover -s tests -t . 2>&1)"; then
    lista="$(printf '%s\n' "$salida" | python3 "$AQUI/_ta_extraer_fallas.py" "$MOD" "$SAL/linea-base.txt" | head -40)"
    # Sin bloques FAIL/ERROR (p. ej. un import roto en el descubrimiento): va la cola cruda.
    [ -n "$lista" ] || lista="$(printf '%s' "$salida" | tail -15)"
    printf 'la suite no pasa. Tests que fallan, con su error:\n%s\n\nResumen: %s' "$lista" "$(printf '%s' "$salida" | tail -1)"
    return 1; fi
  fuera="$( { git diff --name-only; git ls-files --others --exclude-standard; } \
            | grep -vE '(^|/)__pycache__/|\.pyc$|\.sqlite3$' | sort -u | grep -vxF -f <(printf '%s\n' "$PERMITIDOS") || true)"
  [ -z "$fuera" ] || { printf 'tocó archivos fuera de la tarea:\n%s' "$fuera"; return 1; }
  return 0
}

# IMPOSIBLE (AGENTS.md regla 7) cuenta como respuesta del agente: si el log además trae algo que
# parece una falla de la plataforma, no se repite (revisión G2 de Codex, 2026-12-11).
dijo_imposible() {
  sed 's/\x1b\[[0-9;]*m//g' "$1" 2>/dev/null | grep -m1 -E '^[[:space:]]*IMPOSIBLE:' | sed -E 's/^[[:space:]]*IMPOSIBLE:[[:space:]]*//'
}
veredicto_o_imposible() { [ -n "$(dijo_imposible "$SAL/intento$intento.log")" ] || veredicto; }

motivo=""; ok=0
for intento in $(seq 1 "$INTENTOS"); do
  if [ "$intento" = "1" ]; then
    git checkout -q -- . ; git clean -qfd >/dev/null
  else
    # Reanudar: queda el código del intento anterior. Se restaura sólo lo que no es suyo.
    git checkout -q -- "$TEST"
    { git diff --name-only; git ls-files --others --exclude-standard; } \
      | grep -vxF -f <(printf '%s\n' "$PERMITIDOS") | grep -vE '\.sqlite3$' \
      | while IFS= read -r f; do git checkout -q -- "$f" 2>/dev/null || rm -f "$f"; done
  fi
  pedido="${motivo:+Tu intento anterior YA ESTÁ APLICADO en este directorio: partí de ese código, no lo reescribas desde cero. Falló así:
$motivo

Corregí eso. Para ver el detalle podés correr un módulo solo ('python3 -m unittest $MOD'), pero terminaste únicamente cuando la suite ENTERA pasa.

}Implementá la tarea de abajo. Podés tocar sólo: $(printf '%s' "$PERMITIDOS" | tr '\n' ' '). Los tests de aceptación ya están escritos en '$TEST' y NO se tocan. El criterio es la suite ENTERA verde: tus tests y también los de tareas anteriores, que tampoco se tocan; romper uno que andaba es una falla de tu código. Si el enunciado y los tests se contradicen, escribí IMPOSIBLE: <motivo> y pará. Al terminar corré 'python3 -m unittest discover -s tests -t .' y mostrá su salida real.

$(cat "$ENUNCIADO")"
  t0=$(date +%s)
  intento_de_agente "$SAL/intento$intento.log" veredicto_o_imposible \
    con_limite "$LIMITE" opencode run --agent ejecutor "$pedido" < /dev/null
  # IMPOSIBLE (AGENTS.md regla 7): el ejecutor dice que la tarea se contradice. No es una falla
  # y no se reintenta: reintentar le pide que haga pasar un test que él dice que no se puede.
  imp="$(dijo_imposible "$SAL/intento$intento.log")"
  if [ -n "$imp" ]; then
    echo "imposible: $imp" | tee "$SAL/veredicto.txt"; ok=imposible; break
  fi
  if motivo="$(veredicto)"; then
    echo "verde en el intento $intento ($(( $(date +%s) - t0 ))s)" | tee "$SAL/veredicto.txt"
    cp "$OBJ" "$SAL/impl.py"; ok=1; break
  fi
  printf '%s\n' "$motivo" > "$SAL/intento$intento.veredicto"
  echo "intento $intento rojo: $(printf '%s' "$motivo" | head -1)"
done
[ "$ok" = "1" ] || [ "$ok" = "imposible" ] || echo "rojo tras $INTENTOS intentos" | tee "$SAL/veredicto.txt"
