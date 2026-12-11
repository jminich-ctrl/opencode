#!/usr/bin/env bash
# G0 adversarial: un revisor de OTRA FAMILIA ataca el plan antes de producir.
#
#   bash $AGENTES/scripts/objetar-plan.sh        # en la raíz del proyecto (o con PROYECTO=…)
#
# Deja `OBJECIONES-G0.md` con hasta cinco objeciones y una respuesta «pendiente» por cada una.
# Las objeciones son INSUMO, no un veredicto: `planificar.sh` le pide al arquitecto que acepte o
# descarte cada una con su motivo, y G0 no da verde mientras quede alguna sin responder
# (`objeciones.py respuestas`). El objetor no frena nada por sí solo: un juez LLM como filtro
# está medido en contra (METODO.md, «Qué está medido y qué no»).
#
# Medido el 2026-12-11 (`experimentos/g0-adversarial-20261211/`): sobre el plan de la tanda 5,
# GPT marcó en 3/3 el defecto que costó tres olas, 0/3 en el control arreglado, y encontró tres
# defectos reales más que el G0 automático dejó pasar.
#
# OBJETOR_CMD: el comando, que recibe el pedido por stdin y deja las objeciones en stdout. Por
#   omisión, Codex (GPT) de sólo lectura sobre el proyecto. Los tests y el ensayo lo reemplazan.
# Códigos: 0 quedó el archivo con objeciones · 2 el objetor no corrió o no devolvió ninguna
#   (se dice con ⊘; el plan sigue sin objeciones, y G0 lo informa).
set -uo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto

DESTINO="$BASE/OBJECIONES-G0.md"
PEDIDO='Sos un revisor exigente de planes de desarrollo. En este directorio hay un proyecto ANTES de empezar a producir: el encargo (OBJETIVO.md), PLAN.md (las tareas, sus dependencias y los archivos de cada una), tareas/ (el enunciado de cada tarea, con sus «Archivos que podés tocar» y su contrato), AGENTS.md (las reglas del agente que implementa cada tarea: un modelo chico que NO puede tocar archivos fuera de los declarados en su tarea), y el código y los tests que ya existan.

Tu trabajo: atacar el plan antes de que se ejecute. Buscá lo que va a hacer fallar una tarea o dejar el producto sin armar aunque cada tarea cierre en verde: contratos que una tarea no puede cumplir con los archivos que se le permiten, dependencias que faltan, cosas que el encargo pide y ninguna tarea hace, contradicciones entre tareas o entre el plan y las pruebas de uso. Atacá el caso de error, no el camino feliz.

Devolvé como máximo 5 objeciones, ordenadas por gravedad, cada una EXACTAMENTE con esta forma (el número y la palabra «Problema» al principio de la línea):
1. Problema: … (citá archivo y, si podés, la línea)
Por qué importa: …
Cambio: … (concreto: qué archivo del plan cambia y cómo)

Si encontrás menos de 5 que valgan, devolvé menos. No implementes nada. Español.'

objetor_por_omision() {
  # El texto final de `codex exec` viene después de la línea «tokens used».
  command -v codex >/dev/null 2>&1 || { echo "⊘ no hay \`codex\` en el PATH" >&2; return 2; }
  local log
  log="$(mktemp)"
  con_limite "${LIMITE_OBJETOR:-1200}" codex exec --skip-git-repo-check --sandbox read-only \
    -c model_reasoning_effort=high -C "$BASE" - > "$log" 2>&1
  local rc=$?
  awk 'f{print} /^tokens used/{f=1}' "$log" | tail -n +2
  rm -f "$log"
  return "$rc"
}

if [ -f "$DESTINO" ]; then
  echo "· $DESTINO ya existe: no se vuelve a objetar (borralo para pedir objeciones nuevas)"
  exit 0
fi

SALIDA="$(mktemp)"
trap 'rm -f "$SALIDA"' EXIT
if [ -n "${OBJETOR_CMD:-}" ]; then
  MOTOR="$OBJETOR_CMD"
  printf '%s' "$PEDIDO" | (cd "$BASE" && bash -c "$OBJETOR_CMD") > "$SALIDA" 2>/dev/null
  RC=$?
else
  MOTOR="codex (GPT), sólo lectura"
  printf '%s' "$PEDIDO" | objetor_por_omision > "$SALIDA"
  RC=$?
fi
if [ "$RC" -ne 0 ] && [ ! -s "$SALIDA" ]; then
  echo "⊘ el objetor no corrió (código $RC): el plan sigue sin objeciones de otra familia"
  exit 2
fi
python3 "$AQUI/objeciones.py" armar "$SALIDA" "$DESTINO" "$MOTOR"
