#!/bin/bash
# lanzar.sh: fase 2 del plan de reconsideración (metodo-agentes/experimentos/plan-reconsideracion-20261218.md).
# A = método tal cual; B = el mismo método con MUTACION=senal. Mismo worktree congelado AG, mismo plan
# (fase3-r1 7e2a3b6), mismo ejecutor, mismo arquitecto y objetor que la tanda 16. A en U1 en las olas
# impares, en U2 en las pares. Pre-registro: metodo-agentes/experimentos/preregistro-fase2.md.
# Aborta antes de cada ola si algún sha no coincide con el pre-registro.
set -u
T=/Users/jose/prueba-clasificados-metodo/fase2-ab-20261218
T3=/Users/jose/prueba-clasificados-metodo/tanda3-20261208
PLAN=/Users/jose/prueba-clasificados-metodo/fase1-plan-20261218/plan
MAPA=/Users/jose/prueba-clasificados-metodo/fase1-plan-20261218/mapa-final.json
J=/Users/jose/prueba-clasificados-metodo/juez-reservado-v2-20261210/juez.py
AG="${AG:?falta AG, el worktree congelado del método}"
# Tercera enmienda del pre-registro: el estrato fija los modelos, no el entorno suelto.
# ESTRATO=1 es el diseño; ESTRATO=2 son los reemplazos. Otro valor, o ninguno, no corre.
case "${ESTRATO:-}" in
  1) M=nvidia/nvidia/nemotron-3-ultra-550b-a55b; unset MODELO_ARQ_VUELTA OBJETOR_MODELOS ;;
  2) M=nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b
     export MODELO_ARQ_VUELTA=nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b
     export OBJETOR_MODELOS="z-ai/glm-5.3-flash qwen/qwen4-35b-a3b" ;;
  *) echo "falta ESTRATO (1 = diseño, 2 = reemplazos de la tercera enmienda)"; exit 1 ;;
esac
export PYTHONDONTWRITEBYTECODE=1
if [ -n "${ESPERAR_PID:-}" ]; then while kill -0 "$ESPERAR_PID" 2>/dev/null; do sleep 60; done; fi
# Los shas que fija el pre-registro. Uno distinto aborta: no se corre una ola contra otra cosa.
sha() { shasum -a 256 "$1" | cut -c1-16; }
verificar() {
  local mal=0
  [ "$(git -C "$AG" rev-parse --short=7 HEAD)" = "${SHA_AG:?}" ] || { echo "AG no es ${SHA_AG}"; mal=1; }
  [ -z "$(git -C "$AG" status --porcelain)" ] || { echo "AG tiene cambios sin commitear"; mal=1; }
  [ "$(git -C "$PLAN" rev-parse --short=7 fase3-r1)" = 7e2a3b6 ] || { echo "plan no es 7e2a3b6"; mal=1; }
  [ "$(sha "$MAPA")" = aa8eff145dd27f29 ] || { echo "mapa cambió"; mal=1; }
  [ "$(sha "$J")" = c374228dce641c33 ] || { echo "juez cambió"; mal=1; }
  [ "$(sha "$T3/config/ejecutor-nvidia.json")" = f88f1a3bc1fac430 ] || { echo "config ejecutor cambió"; mal=1; }
  [ "$(sha "$T3/config/arquitecto-nvidia.json")" = 577ee6d2667ab57c ] || { echo "config arquitecto cambió"; mal=1; }
  return $mal
}
INSTR_G0="$(sed -n 's/^    INSTRUCCION="\(Un revisor de otra familia.*\)" \\$/\1/p' "$AG/scripts/planificar.sh")"
[ -n "$INSTR_G0" ] || { echo "no encontré la instrucción del G0 en planificar.sh"; exit 1; }
for n in ${OLAS:-1 2 3 4 5 6}; do
  verificar || { echo "ola $n: abortada por sha"; exit 1; }
  # Intento: una ola anulada se repite completa en ola$n-r1, ola$n-r2 (pre-registro, anulación).
  D="$T/ola$n${REINTENTO:+-r$REINTENTO}"; [ -e "$D" ] && { echo "$D ya existe"; exit 1; }
  if [ $((n % 2)) = 1 ]; then ASIG="U1:A U2:B"; else ASIG="U1:B U2:A"; fi
  mkdir -p "$D"; { echo "ola $n: $ASIG"; date; git -C "$AG" rev-parse HEAD
    echo "estrato $ESTRATO; modelos: arq y respuesta G0=$M vuelta=${MODELO_ARQ_VUELTA:-minimax, respaldo super-vl} objetor=${OBJETOR_MODELOS:-minimax kimi}"; } > "$D/asignacion.txt"
  for ub in $ASIG; do
    u="${ub%%:*}"; O="$D/$u"; mkdir -p "$O"
    git clone -q "$PLAN" "$O/proyecto"; git -C "$O/proyecto" checkout -q -B main origin/fase3-r1
    cp "$AG/plantillas/gate.sh" "$AG/plantillas/correr-suite.sh" "$AG/plantillas/_arquitectura.py" "$O/proyecto/scripts/"
    git -C "$O/proyecto" -c user.name=metodo -c user.email=metodo@local commit -qam "método al día: plantillas del gate" || true
  done
  t0=$(date +%s); pids=""
  for ub in $ASIG; do
    u="${ub%%:*}"; b="${ub#*:}"; O="$D/$u"
    if [ "$b" = B ]; then MUT=senal; else MUT=""; fi
    ( cd "$O/proyecto"
      { echo "══ etapa 0: G0 adversarial"
        bash "$AG/scripts/objetar-plan.sh"; rc0=$?
        echo "=== objetar rc=$rc0"
        if [ "$rc0" = 0 ] && [ -f OBJECIONES-G0.md ]; then
          env AUTONOMO_LOCAL=1 SONDA_PLATAFORMA=0 AGENTES="$AG" OBJETANDO=1 INSTRUCCION="$INSTR_G0" \
              MODELO="$M" OPENCODE_CONFIG=$T3/config/arquitecto-nvidia.json \
              bash "$AG/scripts/planificar.sh"; rcp=$?
          echo "=== planificar rc=$rcp"
          git add -A PLAN.md OBJECIONES-G0.md tareas/ 2>/dev/null
          git -c user.name=metodo -c user.email=metodo@local commit -qm "G0 adversarial: objeciones y respuestas" || true
        fi
      } > "$O/g0.log" 2>&1
      if grep -q '^=== planificar rc=[1-9]' "$O/g0.log"; then
        echo "fin etapa0-rojo $(( $(date +%s) - t0 ))s" >> "$O/corrida.log"; exit 0
      fi
      mkdir -p "$O/mutacion"
      env -u METODO_TESTS -u AUTOR_TESTS MUTACION="$MUT" MUTACION_DIR="$O/mutacion" \
        AUTONOMO_LOCAL=1 SONDA_PLATAFORMA=0 AGENTES="$AG" \
        ARQ_MOTOR=opencode MODELO_ARQ="$M" ARQ_OPENCODE_CONFIG=$T3/config/arquitecto-nvidia.json \
        OPENCODE_CONFIG=$T3/config/ejecutor-nvidia.json CONFIG_OC=$T3/config/ejecutor-nvidia.json \
        bash "$AG/scripts/correr-todo.sh" > "$O/corrida.log" 2>&1; rc=$?
      echo "fin $(( $(date +%s) - t0 ))s rc=$rc brazo=$b" >> "$O/corrida.log" ) &
    pids="$pids $!"; sleep 20
  done
  wait $pids
  for ub in $ASIG; do
    u="${ub%%:*}"; b="${ub#*:}"; O="$D/$u"; git -C "$O/proyecto" checkout -q main 2>/dev/null
    rm -rf "$O/integrado"; mkdir -p "$O/integrado"
    git -C "$O/proyecto" archive HEAD | tar -x -C "$O/integrado"
    perl -e 'alarm 600; exec @ARGV' python3 -B "$J" "$O/integrado" > "$O/juez.txt" 2>&1
    # Testigo del interruptor: B tiene que mostrar el modo en algún gate de tarea; A, nunca.
    n_modo=$(cat "$O"/trabajo-T*/.tarea.log "$O"/corrida.log 2>/dev/null | grep -c "modo: MUTACION=senal")
    echo "ola $n $u=$b: $(tail -1 "$O/juez.txt") | líneas modo (no es el testigo, ver analizar_fase2.py): $n_modo"
  done
done
echo "fase 2 terminada"
