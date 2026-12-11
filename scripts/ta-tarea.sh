#!/usr/bin/env bash
# El camino por omisión del método (METODO.md §P2) desde T07 del plan de ajuste: el arquitecto escribe los tests, se valida el
# oráculo, el ejecutor implementa. Portado el 2026-12-10 de experimentos/ta_brazo.sh v6 (ea8f5f3),
# que queda para reproducir las tandas; cambian las rutas y una conducta: si el ejecutor escribe
# `IMPOSIBLE: <motivo>`, la tarea se marca ⚑ y no se reintenta (METODO.md, AGENTS.md regla 7).
#
#   bash scripts/ta-tarea.sh <proyecto>
#   (<proyecto> es un checkout con PLAN.md y tareas/, con el plan ya congelado)
#
# Por cada tarea pendiente de la tabla de PLAN.md, en orden:
#   1. ARQUITECTO (`claude -p`, Opus, por API) en una copia aislada del proyecto: lee el
#      enunciado, DECIDE las ambigüedades y las escribe en el enunciado («## Decisiones del
#      arquitecto»), escribe el archivo de test de la tarea y una implementación de referencia.
#   2. VALIDACIÓN del oráculo, mecánica: la suite entera pasa con la referencia, y el test de
#      la tarea falla con el código previo (brazo nulo). Si no, hasta 2 reintentos con motivo.
#   3. Al tronco van SÓLO el test y el enunciado con las decisiones; la referencia no sale de
#      la copia. El EJECUTOR (ColabHive) implementa con `ta_implementar.sh`: test protegido
#      por hash, suite verde, alcance ⊆ archivos de la tarea, hasta 3 intentos.
#   4. Verde → merge y la tarea se marca hecha. Rojo → queda, y se sigue con la próxima.
# Desde el 2026-12-08 (tanda 3, experimentos/preregistro-tanda3-ta.md):
#   - el arquitecto puede corregir un test de una tarea ANTERIOR que el enunciado nuevo vuelve
#     obsoleto (T06a: un test de T03 fija `<li>` y la tarea pide tarjetas `<article>`). Lo
#     anota en sus decisiones; ese test viaja al tronco con el suyo y no puede perder métodos;
#   - la validación exige que la referencia no toque nada fuera de la tarea: si la necesita,
#     el oráculo pide algo que el ejecutor no puede hacer (T08b);
#   - ARQ_MOTOR=opencode corre el arquitecto con `opencode run --model $MODELO_ARQ` (p. ej. un
#     modelo de NVIDIA con ARQ_OPENCODE_CONFIG, que vale sólo para el arquitecto); por
#     omisión, `claude -p`. Esa config debe poner `"external_directory": "deny"`: con `ask`,
#     `opencode run` rechaza el permiso y CORTA la sesión (Nemotron Ultra en el piloto).
# Desde el 2026-12-09 (tras la tanda 3):
#   - la validación rechaza una decisión que recorta el contrato («fuera de alcance», «no se
#     verifica en esta tarea»): Opus y Nemotron dejaron así sin verificar el enlace de T08b;
#   - si la plataforma no responde en ninguna repetición, la tarea queda ⊘ «sin medir», no ✗.
# Desde el 2026-12-10 (tras la tanda 5, experimentos/preregistro-tanda5-ta.md):
#   - TRAZABILIDAD: si el contrato está en viñetas, el pedido le pasa al arquitecto los ítems
#     numerados ([C1], [C2], …) y la validación exige que cada uno lo cite algún test. La guarda
#     por frases atrapa el recorte que se confiesa; ésta, el que se calla (tanda 5, ola 2 TAS:
#     T08b sin verificar el enlace y sin ninguna decisión que lo dijera);
#   - el arquitecto no reescribe el enunciado: sólo agrega sus decisiones al final.
# Del método usa sólo scripts/_trazabilidad.py, que no juzga nada: lista y cruza ítems. El
# gate y sus chequeos no entran en este brazo.
set -u
export PYTHONDONTWRITEBYTECODE=1
AQUI="$(cd "$(dirname "$0")" && pwd)"
# El techo de cada agente es `con_limite` del método (sólo el límite total: sin LOG_VIGILADO no
# vigila inactividad, igual que el `perl alarm` con que se midió). La diferencia es que mata el
# GRUPO de procesos: con `alarm` moría opencode y quedaban sus hijos —el 2026-12-11 había un
# servidor de prueba de un agente, huérfano desde hacía 5 días, al 84 % de CPU—.
. "$AQUI/_comun.sh"; unset LOG_VIGILADO
P="$(cd "${1:?falta el proyecto}" && pwd)"
REINTENTOS_ARQ="${REINTENTOS_ARQ:-2}"; LIMITE_ARQ="${LIMITE_ARQ:-1800}"
ARQ_MOTOR="${ARQ_MOTOR:-claude}"; MODELO_ARQ="${MODELO_ARQ:-claude-opus-5-5}"
cd "$P" || exit 1
git diff --quiet && git diff --cached --quiet || { echo "✗ el proyecto tiene cambios sin commitear" >&2; exit 1; }
TRONCO="$(git rev-parse --abbrev-ref HEAD)"
LOGS="$P/../ta-logs"; mkdir -p "$LOGS"; LOGS="$(cd "$LOGS" && pwd)"

tareas() {  # id<TAB>archivos<TAB>test, en el orden de la tabla, sólo las pendientes
  python3 - "$P/PLAN.md" <<'EOF'
import re, sys
texto = open(sys.argv[1], encoding="utf-8").read()
# La ruta con o sin comillas invertidas, como la acepta validar-plan.py: sin esto una tarea con
# `tests/x.py` en la tabla pasaba G0 y este lector la salteaba (revisión G2 de Codex).
tests = dict(re.findall(r"^\|\s*(T\d+[a-z]?)\s*\|\s*`?([^\s`|]*test[^\s`|]*\.py)`?\s*\|", texto, re.M))
for fila in re.findall(r"^\|\s*(T\d+[a-z]?)\s*\|(.*)$", texto, re.M):
    celdas = [c.strip() for c in fila[1].strip().strip("|").split("|")]
    if len(celdas) >= 4 and "hecha" not in celdas[-1].lower() and fila[0] in tests:
        print(f"{fila[0]}\t{celdas[-2]}\t{tests[fila[0]]}")
EOF
}

suite() { perl -e 'alarm 600; exec @ARGV' python3 -m unittest discover -s tests -t . 2>&1; }

cambios_de() {  # $1 copia: archivos que difieren del tronco (cambiados o nuevos), sin generados
  { git --git-dir="$P/.git" --work-tree="$1" diff --name-only HEAD
    git --git-dir="$P/.git" --work-tree="$1" ls-files --others --exclude-standard; } \
    | grep -vE '(^|/)__pycache__/|\.pyc$|\.sqlite3$' | sort -u
}

tests_tocados() {  # $1 copia, $2 test de la tarea: tests ANTERIORES que el arquitecto cambió
  cambios_de "$1" | grep '^tests/.*\.py$' | grep -vxF "$2"
}

validar_oraculo() {  # $1 copia con referencia, $2 test, $3 archivos; imprime el motivo si falla
  local salida previo m fuera f
  # Alcance de la referencia: lo que el ejecutor no puede tocar, la referencia tampoco.
  fuera="$(cambios_de "$1" | grep -vxF -e "$2" -e "$enunciado" $(printf '%s' "$3" | tr ', ' '\n\n' | grep -v '^$' | sed 's/^/-e /') \
          | grep -v '^tests/' || true)"
  [ -z "$fuera" ] || { printf 'tu referencia toca %s, fuera de la tarea (sólo puede cambiar %s): el ejecutor no puede tocarlo, así que tus tests no pueden necesitarlo' "$(printf '%s' "$fuera" | tr '\n' ' ')" "$3"; return 1; }
  for f in $(tests_tocados "$1" "$2"); do
    [ -f "$P/$f" ] || { printf 'agregaste %s: sólo podés escribir %s y corregir tests existentes' "$f" "$2"; return 1; }
    [ "$(grep -c '^ *def test' "$1/$f")" -ge "$(grep -c '^ *def test' "$P/$f")" ] \
      || { printf 'el test anterior %s perdió métodos: se corrige lo que el enunciado nuevo contradice, no se borra' "$f"; return 1; }
    grep -q "$f" "$1/$enunciado" || { printf 'cambiaste %s sin anotarlo en «## Decisiones del arquitecto» de %s' "$f" "$enunciado"; return 1; }
  done
  # Una decisión precisa el contrato, no lo recorta. Medido el 2026-12-09 sobre las 88 tareas con
  # decisiones de la fase 2 y la tanda 3: dos declaran fuera de alcance «cada tarjeta enlaza a
  # GET /avisos/<id>» (T08b, Opus en la fase 2 y Nemotron Ultra en la tanda 3); el oráculo quedó
  # más débil que la tarea y el juez lo reprobó. Ninguna otra decisión usa estas fórmulas.
  m="$(sed -n '/^## Decisiones del arquitecto/,$p' "$1/$enunciado" \
        | grep -iE 'fuera de(l| este)? ?alcance|no se puede cumplir|no se verifica en esta tarea' | head -1 | cut -c1-200)"
  [ -z "$m" ] || { printf 'una decisión tuya deja parte del contrato sin cumplir («%s»). Las decisiones precisan el contrato, no lo recortan: si una cláusula parece necesitar un archivo que no podés tocar, mirá si el código que ya existe la cumple (y testeala) o cumplila desde %s; verificala igual' "$m" "$3"; return 1; }
  # El enunciado es del plan: el arquitecto sólo AGREGA decisiones al final.
  [ "$(head -c "$(wc -c < "$P/$enunciado")" "$1/$enunciado")" = "$(cat "$P/$enunciado")" ] \
    || { printf 'cambiaste el texto de %s: el enunciado es del plan; tus decisiones van sólo al final, en «## Decisiones del arquitecto»' "$enunciado"; return 1; }
  # Trazabilidad contra el enunciado ORIGINAL (no la copia): cada ítem del contrato, citado.
  if [ -n "$(python3 "$AQUI/_trazabilidad.py" listar "$P/$enunciado" 2>/dev/null)" ]; then
    m="$(python3 "$AQUI/_trazabilidad.py" chequear "$P/$enunciado" "$1/$2" 2>&1)" \
      || { printf 'tu test no se hace cargo de todo el contrato:\n%s' "$m"; return 1; }
  fi
  if ! salida="$(cd "$1" && suite)"; then
    printf 'la suite no pasa con tu implementación de referencia:\n%s' "$(printf '%s' "$salida" | tail -25)"; return 1; fi
  previo="$(mktemp -d)"; cp -R "$P/." "$previo/"; cp "$1/$2" "$previo/$2"
  m="$(printf '%s' "${2%.py}" | tr / .)"
  if (cd "$previo" && perl -e 'alarm 300; exec @ARGV' python3 -m unittest "$m" >/dev/null 2>&1); then
    rm -rf "$previo"; printf 'el test %s pasa con el código previo a la tarea: no verifica nada nuevo' "$2"; return 1; fi
  rm -rf "$previo"; return 0
}

integradas=0; fallidas=0; anuladas=0; imposibles=0
while IFS=$'\t' read -r id archivos test; do
  [ -n "$id" ] || continue
  enunciado="$(ls tareas/"$id"-*.md 2>/dev/null | head -1)"
  echo "══ $id ($archivos; $test)"
  motivo=""; ok=0
  for intento in $(seq 1 $((REINTENTOS_ARQ + 1))); do
    copia="$(mktemp -d)/p"; cp -R "$P" "$copia"; rm -rf "$copia/.git"
    items="$(python3 "$AQUI/_trazabilidad.py" listar "$P/$enunciado" 2>/dev/null)"
    traza="${items:+
El contrato tiene estos ítems, numerados:
$items
Cada ítem tiene que tener al menos un test que lo verifique de verdad, y cada test cita en su docstring el ítem que verifica, por ejemplo [C2]. Ningún ítem queda sin test: si uno parece necesitar un archivo que no podés tocar, mirá si el código que ya existe lo cumple y testealo igual.}"
    pedido="${motivo:+Un intento anterior tuyo falló la validación así:
$motivo

}Sos el arquitecto. Escribí los TESTS DE ACEPTACIÓN de la tarea $id ($enunciado) antes de que exista su implementación: otro agente, un modelo chico, va a implementar contra tus tests sin poder cambiarlos.
1. Leé el enunciado entero, AGENTS.md, src/ y tests/. Si el enunciado deja algo ambiguo que un implementador podría resolver de dos formas, DECIDILO: agregá al final de $enunciado una sección «## Decisiones del arquitecto» con cada decisión en una línea, y testeala. No dejes requisitos sin verificar por ambiguos.
2. Escribí $test con la clase que pide el enunciado. Verificá cada ítem del contrato y de tus decisiones; cada test cita en su docstring el ítem. No exijas nada que ni el enunciado ni tus decisiones fijen (nombres internos, atributos, textos no dados). Tests sin cuelgues: timeouts y cierre de servidores.
3. Escribí una implementación de referencia en $archivos que pase tus tests y la suite entera. Es sólo para validarte: no se entrega.
4. Si un test de una tarea ANTERIOR contradice este enunciado (fija algo que esta tarea cambia a propósito), corregí ese assert en su archivo, sin borrar métodos, y anotá en tus decisiones el archivo y por qué. Nunca para tapar un bug de tu referencia. El implementador va a seguir tus DECISIONES, no tu referencia: un assert viejo que exige una estructura que tus decisiones reemplazan (p. ej. «<li>» cuando las tarjetas pasan a ser «<article>») también es obsoleto aunque tu referencia lo cumpla, así que corregilo igual.
5. Corré 'python3 -m unittest discover -s tests -t .' y verificá que todo pase. No toques otros archivos: tu referencia sólo puede cambiar $archivos.
No leas nada fuera de este directorio.$traza"
    # Una caída de la API (sobrecarga, 429, error de API) no gasta un intento del arquitecto:
    # se repite hasta ARQ_PLATAFORMA_REPITE veces si no llegó a escribir el test. Medido en el
    # piloto del 2026-12-08: Kimi por NVIDIA cortó con «Service temporarily overloaded».
    for rep in $(seq 0 "${ARQ_PLATAFORMA_REPITE:-3}"); do
      [ "$rep" = 0 ] || { rm -rf "${copia:?}"; cp -R "$P" "$copia"; rm -rf "$copia/.git"; }
      if [ "$ARQ_MOTOR" = "opencode" ]; then
        # ARQ_OPENCODE_CONFIG vale sólo para el arquitecto: el ejecutor sigue con su config.
        ( cd "$copia" && con_limite "$LIMITE_ARQ" \
            env ${ARQ_OPENCODE_CONFIG:+OPENCODE_CONFIG="$ARQ_OPENCODE_CONFIG"} opencode run --agent build \
            --model "$MODELO_ARQ" "$pedido" < /dev/null > "$LOGS/$id-arquitecto$intento.log" 2>&1 )
      else
        ( cd "$copia" && con_limite "$LIMITE_ARQ" claude -p "$pedido" \
            --model "$MODELO_ARQ" --permission-mode acceptEdits \
            --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3:*)" "Bash(ls:*)" \
            < /dev/null > "$LOGS/$id-arquitecto$intento.log" 2>&1 )
      fi
      [ ! -f "$copia/$test" ] && grep -qE 'Service Unavailable|overloaded|Too Many Requests|rate limit|"type":"api_error"|ECONNRESET|socket hang up|Cannot connect to API|Unable to connect|database is locked' "$LOGS/$id-arquitecto$intento.log" || break
      mv "$LOGS/$id-arquitecto$intento.log" "$LOGS/$id-arquitecto$intento.plataforma$rep.log"
      echo "  ⟳ arquitecto, intento $intento: falla de la plataforma, se repite sin contarlo"; sleep "${ARQ_PLATAFORMA_ESPERA:-60}"
    done
    # Si la última repetición también fue de la plataforma, el arquitecto no llegó a trabajar:
    # «no pude medir» (⊘), no «el arquitecto falló» (✗). Medido en la tanda 3 (ola 2, TAN, T08a):
    # ocho 503 seguidos de NVIDIA se contaban como dos intentos del arquitecto.
    if [ ! -f "$copia/$test" ] && [ -f "$LOGS/$id-arquitecto$intento.plataforma${ARQ_PLATAFORMA_REPITE:-3}.log" ]; then
      ok=plataforma; break; fi
    find "$copia" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null
    if [ -f "$copia/$test" ] && motivo="$(validar_oraculo "$copia" "$test" "$archivos")"; then
      ok=1; break; fi
    [ -f "$copia/$test" ] || motivo="no escribiste $test"
    echo "  ✗ oráculo, intento $intento: $(printf '%s' "$motivo" | head -1)"
  done
  if [ "$ok" = plataforma ]; then
    echo "  ⊘ $id: la plataforma no respondió en $(( ${ARQ_PLATAFORMA_REPITE:-3} + 1 )) repeticiones; sin medir"
    anuladas=$((anuladas + 1)); continue; fi
  if [ "$ok" != "1" ]; then echo "  ✗ $id: el arquitecto no produjo un oráculo válido"; fallidas=$((fallidas + 1)); continue; fi
  echo "  ✓ oráculo válido (intento $intento)"
  git checkout -q -B "ta/$id" "$TRONCO"
  mkdir -p "$(dirname "$test")"; cp "$copia/$test" "$test"; cp "$copia/$enunciado" "$enunciado"
  viejos="$(tests_tocados "$copia" "$test")"
  for f in $viejos; do cp "$copia/$f" "$f"; echo "  ↻ el arquitecto corrigió $f"; done
  git add "$test" "$enunciado" $viejos && git commit -qm "TA: oráculo de $id"
  objetivo="$(printf '%s' "$archivos" | tr ', ' '\n\n' | grep -v '^$' | head -1)"
  sal="$LOGS/$id-ejecutor"; rm -rf "$sal"
  OBJETIVOS="$archivos" bash "$AQUI/_ta_implementar.sh" "$P" "$id" "$objetivo" "$test" "$sal"
  if grep -q '^imposible' "$sal/veredicto.txt" 2>/dev/null; then
    git checkout -q -- . ; git clean -qfd >/dev/null; git checkout -q "$TRONCO"
    imposibles=$((imposibles + 1)); echo "  ⚑ $id: el ejecutor dice $(sed 's/^imposible: /IMPOSIBLE: /' "$sal/veredicto.txt" | head -1)"
  elif grep -q '^verde' "$sal/veredicto.txt" 2>/dev/null; then
    for f in $(printf '%s' "$archivos" | tr ',' ' '); do mkdir -p "$(dirname "$f")"; cp "$sal/p/$f" "$f"; done
    sed -i '' "s/^\(| $id |.*| \)pendiente |/\1✅ hecha |/" PLAN.md
    sed -i '' 's/^\*\*Estado:\*\* pendiente/**Estado:** ✅ hecha/' "$enunciado"
    if git add -A && git commit -qm "TA: $id" && git checkout -q "$TRONCO" \
       && git merge -q --no-ff "ta/$id" -m "TA: integrar $id"; then
      integradas=$((integradas + 1)); echo "  ✓ $id integrada"
    else
      git merge --abort 2>/dev/null; git checkout -q "$TRONCO"
      fallidas=$((fallidas + 1)); echo "  ✗ $id verde pero el merge falló: sin integrar"
    fi
  else
    git checkout -q -- . ; git clean -qfd >/dev/null; git checkout -q "$TRONCO"
    fallidas=$((fallidas + 1)); echo "  ✗ $id sin integrar"
  fi
done < <(tareas)
git checkout -q "$TRONCO"
echo "brazo TA: $integradas integrada(s), $fallidas sin integrar, $imposibles IMPOSIBLE, $anuladas sin medir por la plataforma. Logs: $LOGS"
