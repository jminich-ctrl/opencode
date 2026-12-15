#!/usr/bin/env bash
#   bash objetor-nvidia.sh <pedido.txt>     # con el directorio del proyecto como cwd
#
# El objetor del G0 por la API de NVIDIA: lo llama `objetar-plan.sh`. Las objeciones salen por
# stdout. El pedido va en un archivo y no por stdin porque `con_limite` corre el comando en segundo
# plano, y en bash 3.2 eso le deja el stdin en EOF.
#
# Banco de objetores del 2026-12-14 (experimentos/preregistro-banco-objetores.md): MiniMax M3.1
# flash fue el único que respondió 2 de 2, con 5 y 5 objeciones verificables. Kimi K3.1 Pro queda
# de respaldo: si MiniMax no devuelve nada, una llamada a Kimi. Los dos son de otra familia que
# el arquitecto (Nemotron).
#
# El modelo no tiene acceso al disco: el pedido lleva el proyecto archivo por archivo, salvo
# scripts/ (el método, no el proyecto), lo oculto (.gitignore, .cobertura.json), lo que git
# ignora y lo que no es texto.
#
# OBJETOR_MODELOS: los modelos, en orden. LIMITE_LLAMADA_OBJETOR: segundos por llamada (1800).
#   Medido el 2026-12-15 sobre el plan de clasificados: MiniMax tardó 718 s con el pedido del banco
#   (53 KB) y 962 s con el proyecto entero (76 KB); con 1100 s, una corrida real se cortó.
# OBJETOR_NVIDIA_CHAT: el comando que hace la llamada (`<modelo> <pedido> <salida>`); los tests lo
#   reemplazan. Códigos: 0 hubo objeciones · 2 ningún modelo devolvió nada.
set -uo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
MODELOS="${OBJETOR_MODELOS:-minimaxai/minimax-m3.1-flash moonshotai/kimi-k3.1-pro}"
CHAT="${OBJETOR_NVIDIA_CHAT:-python3 -I \"$AQUI/nvidia_chat.py\"}"   # se corre con bash -c
# Un límite que no es un número no es un límite: `alarm` de perl lo leería como 0, sin plazo.
LIMITE="${LIMITE_LLAMADA_OBJETOR:-1800}"
case "$LIMITE" in ''|*[!0-9]*|0) echo "objetor-nvidia.sh: límite inválido «${LIMITE}»" >&2; exit 2 ;; esac
TOPE_ARCHIVO=200000   # bytes: un archivo más grande va nombrado, no copiado
TOPE_TOTAL=800000

P="$(mktemp)"; S="$(mktemp)"; trap 'rm -f "$P" "$S" "$S.meta"' EXIT
[ -f "${1:-}" ] || { echo "objetor-nvidia.sh: falta el archivo del pedido" >&2; exit 2; }
{ cat "$1"
  printf '\n\nEl proyecto, archivo por archivo (no tenés acceso al disco: esto es todo lo que hay; scripts/ omitido):\n'
  total=0
  while IFS= read -r f; do
    case "$f" in scripts/*|.*|*/.*|OBJECIONES-G0.md) continue ;; esac   # el método y lo oculto
    [ -f "$f" ] || continue
    grep -Iq . "$f" 2>/dev/null || continue          # vacío o binario
    tam=$(wc -c < "$f" | tr -d ' ')
    if [ "$tam" -gt "$TOPE_ARCHIVO" ] || [ $((total + tam)) -gt "$TOPE_TOTAL" ]; then
      printf '\n===== %s (omitido: %s bytes) =====\n' "$f" "$tam"; continue
    fi
    total=$((total + tam))
    printf '\n===== %s =====\n' "$f"; cat "$f"
  done < <({ git ls-files 2>/dev/null; git ls-files --others --exclude-standard 2>/dev/null; } | sort -u)
} > "$P"

for m in $MODELOS; do
  : > "$S"
  perl -e 'alarm shift; exec @ARGV' "$LIMITE" \
    bash -c "$CHAT"' "$@"' chat "$m" "$P" "$S" >&2
  if [ -s "$S" ] && grep -q '[^[:space:]]' "$S"; then
    echo "  · objetor: $m" >&2
    cat "$S"
    exit 0
  fi
  echo "  ↻ objetor: $m no devolvió nada" >&2
done
exit 2
