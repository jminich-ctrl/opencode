#!/bin/bash
# Banco de estados (experimentos/preregistro-banco-estados.md): 8 corridas de la etapa de tests de
# T06a, 4 con el pedido de siempre (P0) y 4 con ORACULO_ESTADOS=1 (P1), en paralelo y en un orden
# sacado de una semilla. Uso: AG=<worktree congelado> SHA_AG=<sha> bash lanzar.sh
set -u
AG="${AG:?falta AG}"; T="${T:-/Users/jose/prueba-clasificados-metodo/banco-estados-20261220}"
PARALELO="${PARALELO:-8}"
PARTIDA=/Users/jose/prueba-clasificados-metodo/fase2-ab-20261218/ola5/U1/proyecto
T3=/Users/jose/prueba-clasificados-metodo/tanda3-20261208
M=nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b
SEMILLA="${SEMILLA:-20261220}"
export PYTHONDONTWRITEBYTECODE=1
[ "$(git -C "$AG" rev-parse --short=7 HEAD)" = "${SHA_AG:?}" ] || { echo "AG no es $SHA_AG"; exit 1; }
[ -z "$(git -C "$AG" status --porcelain)" ] || { echo "AG tiene cambios"; exit 1; }
git -C "$PARTIDA" cat-file -e 28a1145 || { echo "no está la partida 28a1145"; exit 1; }
git -C "$PARTIDA" ls-tree -r --name-only 28a1145 | grep -q "test_vistas_catalogo" && { echo "la partida ya trae el test"; exit 1; }
[ -e "$T" ] && { echo "$T ya existe"; exit 1; }
mkdir -p "$T"
CORRIDAS="${CORRIDAS:-P0-1 P0-2 P0-3 P0-4 P1-1 P1-2 P1-3 P1-4}"
ORDEN=$(python3 -c "import random, sys; r=random.Random($SEMILLA); x=sys.argv[1:]; r.shuffle(x); print(' '.join(x))" $CORRIDAS)
{ echo "semilla $SEMILLA; orden $ORDEN; de a $PARALELO"; echo "arquitecto $M"; echo "AG $(git -C "$AG" rev-parse HEAD)"; date; } > "$T/registro.txt"
for c in $ORDEN; do
  O="$T/$c"; mkdir -p "$O"
  git clone -q "$PARTIDA" "$O/proyecto"; git -C "$O/proyecto" checkout -q -B main 28a1145
  case "$c" in P1-*) EST=1 ;; *) EST="" ;; esac
  ( cd "$O/proyecto"; t0=$(date +%s)
    env -u METODO_TESTS ORACULO_ESTADOS="$EST" AUTOR_TESTS=arquitecto AUTONOMO_LOCAL=1 SONDA_PLATAFORMA=0 \
      AGENTES="$AG" ARQ_MOTOR=opencode MODELO_ARQ="$M" ARQ_OPENCODE_CONFIG=$T3/config/arquitecto-nvidia.json \
      OPENCODE_CONFIG=$T3/config/ejecutor-nvidia.json PROYECTO=. \
      perl -e 'alarm 7200; exec @ARGV' bash "$AG/scripts/escribir-tests.sh" T06a > "$O/tests.log" 2>&1; rc=$?
    echo "fin rc=$rc $(( $(date +%s) - t0 ))s ORACULO_ESTADOS=${EST:-}" >> "$O/tests.log" ) &
  sleep 15
  n=$(( ${n:-0} + 1 )); [ $(( n % PARALELO )) -eq 0 ] && wait
done
wait
echo "banco terminado $(date)" >> "$T/registro.txt"
