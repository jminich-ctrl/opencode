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
# OBJETOR_CMD: el comando, que recibe el pedido por stdin (y su ruta en OBJETOR_PEDIDO) y deja las
#   objeciones en stdout. Los tests lo reemplazan.
# OBJETOR_MOTOR, sin OBJETOR_CMD: `nvidia` (por omisión) es `objetor-nvidia.sh`, MiniMax M3.1
#   flash con Kimi de respaldo, ganador del banco de objetores del 2026-12-14; `codex` es Codex
#   (GPT) de sólo lectura, el objetor anterior. Plazo: LIMITE_OBJETOR, 3700 s con `nvidia` (dos
#   llamadas de hasta 1800 s) y 1200 s con los otros.
# Códigos: 0 quedó el archivo con objeciones · 2 el objetor no corrió o no devolvió ninguna
#   (se dice con ⊘; el plan sigue sin objeciones, y G0 lo informa) · 1 falló el método (no
#   pudo dejar la marca): planificar.sh da rojo.
set -uo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto

DESTINO="$BASE/OBJECIONES-G0.md"
# El log que vigila el guardián de `con_limite` es el del arquitecto que nos llamó: el objetor no
# lo hereda (revisión G2 de Codex).
unset LOG_VIGILADO
# Y la marca de que este plan YA tuvo objeciones: si el archivo desaparece, planificar.sh no lo
# toma por «nunca hubo» aunque el objetor no vuelva a correr.
MARCA="$BASE/.metricas/objeciones-g0"
PEDIDO='Sos un revisor exigente de planes de desarrollo. En este directorio hay un proyecto ANTES de empezar a producir: el encargo (OBJETIVO.md), PLAN.md (las tareas, sus dependencias y los archivos de cada una), tareas/ (el enunciado de cada tarea, con sus «Archivos que podés tocar» y su contrato), AGENTS.md (las reglas del agente que implementa cada tarea: un modelo chico que NO puede tocar archivos fuera de los declarados en su tarea), y el código y los tests que ya existan.

Tu trabajo: atacar el plan antes de que se ejecute. Buscá lo que va a hacer fallar una tarea o dejar el producto sin armar aunque cada tarea cierre en verde: contratos que una tarea no puede cumplir con los archivos que se le permiten, dependencias que faltan, cosas que el encargo pide y ninguna tarea hace, contradicciones entre tareas o entre el plan y las pruebas de uso. Atacá el caso de error, no el camino feliz.

Una regla del método que tu «Cambio» tiene que respetar: ninguna tarea puede tocar tests/ ni scripts/. Si un test que YA EXISTE contradice el contrato nuevo de una tarea, no propongas una tarea o una etapa aparte para actualizarlo (nadie la puede ejecutar): lo corrige el arquitecto de ESA tarea cuando escribe sus tests, anotándolo en «## Decisiones del arquitecto». El Cambio es decirlo en el enunciado de esa tarea, nombrando el archivo de test y qué assert contradice. Y `pruebas-de-uso/` es la aceptación de la persona: si un script de ahí contradice el encargo, tampoco lo arregla una tarea; el Cambio es anotarlo para la persona en el checklist de G3 del plan.

Devolvé como máximo 5 objeciones, ordenadas por gravedad, cada una EXACTAMENTE con esta forma (el número y la palabra «Problema» al principio de la línea):
1. Problema: … (citá archivo y, si podés, la línea)
Por qué importa: …
Cambio: … (concreto: qué archivo del plan cambia y cómo)

Si encontrás menos de 5 que valgan, devolvé menos. No implementes nada. Español.'

# El pedido va en un archivo y no por stdin: `con_limite` corre el comando en segundo plano, y en
# bash 3.2 eso le deja el stdin en EOF (revisión G2 de Codex). El entorno del objetor va sin las
# claves de la plataforma y sin LOG_VIGILADO, que es el log del arquitecto.
SALIDA="$(mktemp)"; PEDIDO_TXT="$(mktemp)"; ULTIMO="$(mktemp)"; LOG_OBJ="$(mktemp)"
trap 'rm -f "$SALIDA" "$PEDIDO_TXT" "$ULTIMO" "$LOG_OBJ"' EXIT
printf '%s' "$PEDIDO" > "$PEDIDO_TXT"
# Entorno mínimo, por lista blanca: el objetor no hereda ninguna clave (las de la plataforma,
# ANTHROPIC_API_KEY, las que sean). Codex se autentica con su propio ~/.codex.
SIN_CLAVES=(env -i HOME="$HOME" PATH="$PATH" USER="${USER:-}" LANG="${LANG:-es_AR.UTF-8}"
            TMPDIR="${TMPDIR:-/tmp}" TERM="${TERM:-dumb}" ${CODEX_HOME:+CODEX_HOME="$CODEX_HOME"}
            ${OBJETOR_NVIDIA_CHAT:+OBJETOR_NVIDIA_CHAT="$OBJETOR_NVIDIA_CHAT"}
            ${OBJETOR_MODELOS:+OBJETOR_MODELOS="$OBJETOR_MODELOS"}
            ${LIMITE_LLAMADA_OBJETOR:+LIMITE_LLAMADA_OBJETOR="$LIMITE_LLAMADA_OBJETOR"})
# Criterio de la lista: entra lo que el objetor necesita para configurarse, no «lo que no es
# secreto». Un proxy (HTTPS_PROXY, ALL_PROXY) NO entra: urllib le mandaría la clave en el
# encabezado. Las dos últimas son la configuración que objetor-nvidia.sh documenta; sin ellas en
# la lista blanca, cambiar el objetor no cambiaba nada: fase 2, ola 4-r1 (2026-12-19), con
# OBJETOR_MODELOS=GLM el objetor llamó igual a MiniMax y Kimi, caídos, y el G0 quedó sin objeciones.
OBJETOR_MOTOR="${OBJETOR_MOTOR:-nvidia}"
case "$OBJETOR_MOTOR" in
  nvidia|codex) ;;
  *) echo "✗ OBJETOR_MOTOR=$OBJETOR_MOTOR: vale «nvidia» o «codex»" >&2; exit 1 ;;
esac

if [ -f "$DESTINO" ]; then
  echo "· $DESTINO ya existe: no se vuelve a objetar (borralo para pedir objeciones nuevas)"
  exit 0
fi

if [ -n "${OBJETOR_CMD:-}" ]; then
  MOTOR="OBJETOR_CMD (comando propio)"
  ( cd "$BASE" && con_limite "${LIMITE_OBJETOR:-1200}" \
      "${SIN_CLAVES[@]}" OBJETOR_PEDIDO="$PEDIDO_TXT" bash -c "{ $OBJETOR_CMD
} < \"\$OBJETOR_PEDIDO\"" ) > "$SALIDA" 2>"$LOG_OBJ"
  RC=$?
elif [ "$OBJETOR_MOTOR" = nvidia ]; then
  # La clave la lee nvidia_chat.py de ~/.config/nvidia/api_key: el entorno sigue sin claves.
  if [ -z "${OBJETOR_NVIDIA_CHAT:-}" ] && [ ! -s "$HOME/.config/nvidia/api_key" ]; then
    echo "⊘ el objetor no corrió: no hay clave de NVIDIA en ~/.config/nvidia/api_key. El plan sigue sin objeciones de otra familia"
    exit 2
  fi
  ( cd "$BASE" && con_limite "${LIMITE_OBJETOR:-3700}" \
      "${SIN_CLAVES[@]}" bash "$AQUI/objetor-nvidia.sh" "$PEDIDO_TXT" ) > "$SALIDA" 2>"$LOG_OBJ"
  RC=$?
  MOTOR="NVIDIA, $(sed -n 's/^  · objetor: //p' "$LOG_OBJ" | tail -1)"
elif command -v codex >/dev/null 2>&1; then
  MOTOR="codex (GPT), sólo lectura"
  # `--output-last-message` y no el marcador «tokens used» de la consola, que es frágil.
  con_limite "${LIMITE_OBJETOR:-1200}" "${SIN_CLAVES[@]}" codex exec --ephemeral --skip-git-repo-check \
    --sandbox read-only -c model_reasoning_effort=high -C "$BASE" \
    --output-last-message "$ULTIMO" "$(cat "$PEDIDO_TXT")" > "$LOG_OBJ" 2>&1
  RC=$?
  cp "$ULTIMO" "$SALIDA"
else
  echo "⊘ el objetor no corrió: no hay \`codex\` en el PATH. El plan sigue sin objeciones de otra familia"
  exit 2
fi
# Un objetor que falló no deja objeciones, aunque haya escrito algo: una salida a medias que
# se volviera obligatoria convertiría al objetor en un filtro (revisión G2 de Codex).
if [ "$RC" -ne 0 ]; then
  echo "⊘ el objetor no corrió (código $RC): el plan sigue sin objeciones de otra familia"
  tail -3 "$LOG_OBJ" 2>/dev/null | sed 's/^/    /'
  exit 2
fi
python3 "$AQUI/objeciones.py" armar "$SALIDA" "$DESTINO" "$MOTOR"; RC=$?
if [ "$RC" -eq 0 ] && ! { mkdir -p "$(dirname "$MARCA")" && date -u +%FT%TZ > "$MARCA"; }; then
  # Sin la marca, borrar el archivo volvería a parecer «nunca hubo objeciones» (revisión G2).
  echo "✗ no pude dejar la marca $MARCA: sin ella, borrar OBJECIONES-G0.md no se notaría" >&2
  rm -f "$DESTINO"
  exit 1
fi
exit "$RC"
