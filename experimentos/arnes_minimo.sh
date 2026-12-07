#!/usr/bin/env bash
# El brazo A de experimentos/preregistro-metodo-vs-arnes-minimo.md: un arnés de tres chequeos.
#
#   [MODELO=openai/gpt-6-luna] bash experimentos/arnes_minimo.sh <proyecto>
#   (<proyecto> es un checkout con PLAN.md y tareas/; MODELO es el brazo de techo)
#
# Recorre las tareas pendientes de la tabla de PLAN.md en orden. Por cada una, el mismo agente
# del método (`opencode run --agent ejecutor`) escribe implementación Y tests en una sola
# corrida, en una rama propia. Veredicto, y nada más:
#   1. la suite entera verde (`python3 -m unittest discover -s tests -t .`);
#   2. el código compila (`python3 -m compileall -q src tests`): reemplaza a `ruff`, que no
#      está instalado; ver el desvío del pre-registro;
#   3. `git diff --name-only` ⊆ los archivos de la tarea + su archivo de test.
# Hasta 2 reintentos con la salida del chequeo que falló. Verde → merge al tronco y la tarea
# se marca hecha. Rojo después de los reintentos → la tarea queda y se sigue con la próxima.
# No usa nada de scripts/: es el brazo que NO tiene el método.
set -u
# Lo generado no es de nadie: ni se escribe ni se le cobra al agente.
export PYTHONDONTWRITEBYTECODE=1
P="$(cd "${1:?falta el proyecto}" && pwd)"
REINTENTOS="${REINTENTOS:-2}"; LIMITE="${LIMITE_AGENTE:-1200}"
cd "$P" || exit 1
git diff --quiet && git diff --cached --quiet || { echo "✗ el proyecto tiene cambios sin commitear" >&2; exit 1; }
TRONCO="$(git rev-parse --abbrev-ref HEAD)"
LOGS="$P/../arnes-logs"; mkdir -p "$LOGS"

tareas() {  # id<TAB>archivos<TAB>test, en el orden de la tabla, sólo las pendientes
  python3 - "$P/PLAN.md" <<'EOF'
import re, sys
texto = open(sys.argv[1], encoding="utf-8").read()
tests = dict(re.findall(r"^\|\s*(T\d+[a-z]?)\s*\|\s*(tests/\S+)\s*\|", texto, re.M))
for fila in re.findall(r"^\|\s*(T\d+[a-z]?)\s*\|(.*)$", texto, re.M):
    celdas = [c.strip() for c in fila[1].strip().strip("|").split("|")]
    if len(celdas) >= 4 and "hecha" not in celdas[-1].lower() and fila[0] in tests:
        print(f"{fila[0]}\t{celdas[-2]}\t{tests[fila[0]]}")
EOF
}

con_limite() { perl -e 'alarm shift; exec @ARGV' "$@"; }
# Una falla de ColabHive (salida degenerada, error de API) no gasta un intento del agente.
. "$(cd "$(dirname "$0")" && pwd)/_plataforma.sh"

veredicto() {  # $1 archivos permitidos (separados por coma o espacio), $2 test
  local permitidos fuera
  if ! salida="$(python3 -m unittest discover -s tests -t . 2>&1)"; then
    printf 'la suite no pasa:\n%s' "$(printf '%s' "$salida" | tail -25)"; return 1; fi
  if ! salida="$(python3 -m compileall -q src tests 2>&1)"; then
    printf 'no compila:\n%s' "$salida"; return 1; fi
  permitidos="$(printf '%s %s' "$1" "$2" | tr ', ' '\n\n' | grep -v '^$')"
  fuera="$( { git diff --name-only "$TRONCO"; git ls-files --others --exclude-standard; } \
            | grep -vE '(^|/)__pycache__/|\.pyc$' \
            | sort -u | grep -vxF -f <(printf '%s\n' "$permitidos") || true)"
  if [ -n "$fuera" ]; then printf 'tocó archivos fuera de la tarea:\n%s' "$fuera"; return 1; fi
  return 0
}

integradas=0; fallidas=0
while IFS=$'\t' read -r id archivos test; do
  [ -n "$id" ] || continue
  enunciado="$(ls tareas/"$id"-*.md 2>/dev/null | head -1)"
  echo "══ $id ($archivos; $test)"
  git checkout -q -B "arnes/$id" "$TRONCO"
  motivo=""; ok=0
  for intento in $(seq 1 $((REINTENTOS + 1))); do
    git checkout -q -- . ; git clean -qfd -e '*.sqlite3' >/dev/null
    pedido="${motivo:+Un intento anterior falló así: $motivo
No repitas ese camino.

}Implementá la tarea de abajo y escribí sus tests en '$test', con la clase que pide el enunciado. Podés tocar sólo: $archivos y $test. Al terminar corré 'python3 -m unittest discover -s tests -t .' y mostrá su salida real.

$(cat "$enunciado")"
    t0=$(date +%s)
    COMO=(--agent ejecutor); [ -n "${MODELO:-}" ] && COMO+=(--model "$MODELO")
    ya_verde() { veredicto "$archivos" "$test"; }
    intento_de_agente "$LOGS/$id-intento$intento.log" ya_verde \
      con_limite "$LIMITE" opencode run "${COMO[@]}" "$pedido" < /dev/null
    if motivo="$(veredicto "$archivos" "$test")"; then
      echo "  ✓ intento $intento verde en $(( $(date +%s) - t0 ))s"; ok=1; break
    fi
    echo "  ✗ intento $intento: $(printf '%s' "$motivo" | head -1)"
    printf '%s\n' "$motivo" > "$LOGS/$id-intento$intento.veredicto"
  done
  if [ "$ok" = "1" ]; then
    sed -i '' "s/^\(| $id |.*| \)pendiente |/\1✅ hecha |/" PLAN.md
    sed -i '' 's/^\*\*Estado:\*\* pendiente/**Estado:** ✅ hecha/' "$enunciado"
    git add -A && git commit -qm "arnés mínimo: $id" \
      && git checkout -q "$TRONCO" && git merge -q --no-ff "arnes/$id" -m "arnés mínimo: integrar $id" \
      && integradas=$((integradas + 1))
  else
    git checkout -q -- . ; git clean -qfd >/dev/null; git checkout -q "$TRONCO"
    fallidas=$((fallidas + 1))
  fi
done < <(tareas)
git checkout -q "$TRONCO"
echo "arnés mínimo: $integradas integrada(s), $fallidas sin integrar. Logs: $LOGS"
