# Para los brazos A y TA: separar la falla de la PLATAFORMA de la falla del agente.
#
# Medido el 2026-12-07 en la fase 2: el 20 % de los intentos de la ola 2 y el 30 % de los de
# la ola 3 no fueron del modelo razonando mal sino de ColabHive: 4000 «!» seguidos (el tope de
# salida entero en un solo token degenerado) o «upstream stream ended without a complete EOS
# handshake». Contados como intentos, gastaban los reintentos de la tarea sin que el agente
# hubiera trabajado: T05 de TA en la ola 3 perdió sus tres intentos así, y arrastró a T06b.
#
#   intento_de_agente <log> <chequeo> <comando...>
# Corre el comando con la salida en <log>. Si el log muestra una falla de plataforma Y el
# <chequeo> (una función o comando; 0 = verde) no pasa, espera y lo repite, hasta
# PLATAFORMA_REPITE veces (2); cada repetición queda en <log>.plataforma<n>. El chequeo hace
# falta porque la basura puede llegar DESPUÉS del trabajo: en la ola 3, A hizo verde T05 en
# un intento cuyo log termina en 4000 «!». El intento se cuenta una sola vez.

falla_de_plataforma() {  # $1 log; imprime el motivo y sale 0 si la falla es de la plataforma
  [ -f "$1" ] || return 1
  if grep -q '!\{200\}' "$1"; then echo "salida degenerada (≥200 «!» seguidos)"; return 0; fi
  if grep -q '"type":"api_error"' "$1"; then echo "error de la API: $(grep -o '"message":"[^"]*"' "$1" | head -1)"; return 0; fi
  # La base local de OpenCode bloqueada por otra instancia (los brazos corren en paralelo).
  if grep -q 'database is locked' "$1"; then echo "la base local de OpenCode estaba bloqueada"; return 0; fi
  # Sin una sola línea del modelo: sólo el encabezado de `opencode run` («> ejecutor · id»).
  # Medido en la tanda 3 (2026-12-08): el modelo del ejecutor quedó frío («cached») desde las
  # 16:59 y cada intento esperó los 20 min del tope sin recibir nada. Se contaban como rojos.
  if ! sed 's/\x1b\[[0-9;]*m//g' "$1" | grep -v '^> ' | grep -q '[^[:space:]]'; then
    echo "el modelo no respondió nada (¿frío en la plataforma?)"; return 0; fi
  return 1
}

intento_de_agente() {
  local log="$1" chequeo="$2"; shift 2
  local n motivo
  "$@" > "$log" 2>&1
  for n in $(seq 1 "${PLATAFORMA_REPITE:-2}"); do
    motivo="$(falla_de_plataforma "$log")" || return 0
    $chequeo >/dev/null 2>&1 && return 0
    mv "$log" "$log.plataforma$n"
    echo "  ⊘ falla de la plataforma ($motivo): repito sin contar el intento" >&2
    sleep "${PLATAFORMA_ESPERA:-60}"
    # Un modelo frío no se despierta solo con el pedido de opencode: se calienta antes.
    case "$motivo" in "el modelo no respondió"*)
      perl -e 'alarm 1800; exec @ARGV' bash "$(dirname "${BASH_SOURCE[0]}")/../colabhive/scripts/warm.sh" >&2 2>&1 || true ;; esac
    "$@" > "$log" 2>&1
  done
  return 0
}
