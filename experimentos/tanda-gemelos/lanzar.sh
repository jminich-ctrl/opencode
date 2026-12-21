#!/bin/bash
# Tanda del gemelo de estado (experimentos/preregistro-tanda-gemelos.md): 8 corridas de T06a desde
# 28a1145, 4 con el método tal cual (A) y 4 con GATE_GEMELOS=1 (G), de a 2, en orden de semilla.
# Uso: AG=<worktree congelado> SHA_AG=<sha> bash lanzar.sh
set -u
AG="${AG:?falta AG}"; T="${T:-/Users/jose/prueba-clasificados-metodo/tanda-gemelos-20261221}"
PARTIDA=/Users/jose/prueba-clasificados-metodo/fase2-ab-20261218/ola5/U1/proyecto
T3=/Users/jose/prueba-clasificados-metodo/tanda3-20261208
M=nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b
SEMILLA="${SEMILLA:-20261221}"; PARALELO="${PARALELO:-2}"; TOPE="${TOPE:-10800}"
CORRIDAS="${CORRIDAS:-A-1 A-2 A-3 A-4 G-1 G-2 G-3 G-4}"
export PYTHONDONTWRITEBYTECODE=1
[ "$(git -C "$AG" rev-parse --short=7 HEAD)" = "${SHA_AG:?}" ] || { echo "AG no es $SHA_AG"; exit 1; }
[ -z "$(git -C "$AG" status --porcelain)" ] || { echo "AG tiene cambios"; exit 1; }
[ -e "$T" ] && { echo "$T ya existe"; exit 1; }
mkdir -p "$T"
ORDEN=$(python3 -c "import random, sys; r=random.Random($SEMILLA); x=sys.argv[1:]; r.shuffle(x); print(' '.join(x))" $CORRIDAS)
{ echo "semilla $SEMILLA; orden $ORDEN; de a $PARALELO; tope ${TOPE}s"; echo "arquitecto y vuelta $M"
  echo "AG $(git -C "$AG" rev-parse HEAD)"; date; } > "$T/registro.txt"
una() {  # <corrida>
  local c="$1" O="$T/$1" GG=""
  case "$c" in G-*) GG=1 ;; esac
  mkdir -p "$O"
  git clone -q "$PARTIDA" "$O/proyecto"; git -C "$O/proyecto" checkout -q -B main 28a1145
  cp "$AG/plantillas/gate.sh" "$AG/plantillas/correr-suite.sh" "$AG/plantillas/_arquitectura.py" "$O/proyecto/scripts/"
  # La regla 16 de AGENTS.md (la del paso 4c) va a los DOS brazos: el método al día es el mismo.
  python3 - "$AG/plantillas/AGENTS.md" "$O/proyecto/AGENTS.md" <<'PY' || { echo "$c: no pude poner la regla 16"; return 1; }
import re, sys
plantilla, destino = (open(x, encoding="utf-8").read() for x in sys.argv[1:3])
r16 = re.search(r"\n16\. \*\*.*?(?=\n\n## |\n\d+\. )", plantilla, re.S).group(0)
ancla = re.search(r"\n15\. \*\*No dejes directorios vacíos\.\*\*.*?\n(?=\n)", destino, re.S)
assert ancla and "\n16. " not in destino, "sin ancla de la regla 15, o ya hay una 16"
open(sys.argv[2], "w", encoding="utf-8").write(destino[:ancla.end()] + r16 + "\n" + destino[ancla.end():])
PY
  git -C "$O/proyecto" -c user.name=metodo -c user.email=metodo@local commit -qam "método al día: plantillas del gate" || true
  local t0; t0=$(date +%s)
  ( cd "$O/proyecto" && exec perl -e 'setpgrp; alarm shift; exec @ARGV' "$TOPE" \
      env -u METODO_TESTS -u AUTOR_TESTS -u MUTACION GATE_GEMELOS="$GG" \
      AUTONOMO_LOCAL=1 SONDA_PLATAFORMA=0 AGENTES="$AG" \
      MODELO_ARQ_VUELTA="$M" ARQ_MOTOR=opencode MODELO_ARQ="$M" \
      ARQ_OPENCODE_CONFIG=$T3/config/arquitecto-nvidia.json \
      OPENCODE_CONFIG=$T3/config/ejecutor-nvidia.json CONFIG_OC=$T3/config/ejecutor-nvidia.json \
      bash "$AG/scripts/correr-todo.sh" ) > "$O/corrida.log" 2>&1 &
  local pid=$! motivo=""
  # Se corta apenas T06a queda hecha: T06b no cuenta (pre-registro).
  while kill -0 "$pid" 2>/dev/null; do
    if git -C "$O/proyecto" log --format=%s main 2>/dev/null | grep -qx "T06a: hecha"; then
      motivo="cortada tras «T06a: hecha»"; kill -TERM -- "-$pid" 2>/dev/null; sleep 5; kill -KILL -- "-$pid" 2>/dev/null
      break
    fi
    sleep 30
  done
  wait "$pid"; local rc=$?
  echo "fin rc=$rc $(( $(date +%s) - t0 ))s GATE_GEMELOS=${GG} ${motivo}" >> "$O/corrida.log"
}
n=0
for c in $ORDEN; do
  una "$c" & sleep 20
  n=$((n+1)); [ $((n % PARALELO)) -eq 0 ] && wait
done
wait
echo "tanda terminada $(date)" >> "$T/registro.txt"
