#!/usr/bin/env bash
# Auditoría de una tarea en punto muerto, ANTES de pasársela a la persona.
#
#   bash scripts/auditar-muerta.sh TNN "<huella de la falla>"
#
# Tomado de trellis (leído el 2026-12-21: `stuck_math_audit`, `confirm_need_input`): una tarea
# que falló dos veces por lo mismo no va directo al humano; un auditor la lee y dice POR QUÉ, y
# su salida tiene contrato. Acá el punto muerto llegaba con la huella y nada más: T01 de un
# juego en JavaScript murió dos veces porque el corredor del esqueleto sólo corría `.py`, y el
# diagnóstico —«el plan pide algo que el método no ejecuta»— lo tuvo que hacer una persona.
#
# Lo que hace y lo que NO:
#   · Lee el enunciado, los tests de la tarea y el log del último intento en una COPIA del
#     worktree: no puede tocar el trabajo, y no cambia el estado de ninguna tarea. Diagnostica.
#   · Su veredicto es uno de cuatro —plan, test, ejecutor, metodo— con un informe y evidencia
#     `archivo:línea` que el script verifica contra la copia: una cita que no existe invalida
#     el veredicto. Inválido, se le repregunta UNA vez con el motivo; si vuelve inválido,
#     falla cerrado («⊘ sin veredicto»): la persona decide sin diagnóstico, como antes.
#   · El informe queda en .metodo/auditorias/TNN.md. Con «metodo», también en
#     .metodo/defectos.jsonl (ver `registrar_defectos`).
#
# Sale 0 con veredicto válido, 2 sin él. Nunca 1: no juzga la tarea, la explica.
# AUDITAR_MUERTAS=0 lo apaga. AGENTE_AUDITOR / MODELO_AUDITOR eligen quién audita; por omisión,
# el agente arquitecto con el modelo del arquitecto, que NO es de otra familia: si hay uno
# disponible, conviene ponerlo ahí (revisión de otra familia, METODO.md).
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto   # RAIZ, PROYECTO, BASE: ver _comun.sh
cargar_entorno_colabhive

t="${1:?uso: auditar-muerta.sh TNN \"<huella>\"}"
huella="${2:-}"
[ "${AUDITAR_MUERTAS:-1}" = 0 ] && exit 2

wt="$RAIZ/../trabajo-$t"
dir="$wt/$PROYECTO"; [ -d "$dir" ] || dir="$wt"
log="$wt/.tarea.log"
# Exactamente UN enunciado: con dos, `head -1` elegía el primero en silencio (G2 de Qwen).
enunciado=""; n_enunciados=0
for f in "$dir"/tareas/"$t"-*.md; do [ -f "$f" ] && { enunciado="$f"; n_enunciados=$((n_enunciados+1)); }; done
if [ "$n_enunciados" -gt 1 ]; then
  echo "      ⊘ auditoría de $t: hay $n_enunciados enunciados tareas/$t-*.md; no elijo uno a ciegas"
  exit 2
fi
if [ ! -d "$dir" ] || [ -z "$enunciado" ]; then
  echo "      ⊘ auditoría de $t: sin worktree o sin enunciado ($dir): no hay qué leer"
  exit 2
fi

AGENTE="${AGENTE_AUDITOR:-arquitecto}"
MOD="${MODELO_AUDITOR:-${MODELO_ARQ:-${MODELO:-}}}"
COMO_MODELO=""; [ -n "$MOD" ] && COMO_MODELO="--model $(modelo_con_proveedor "$MOD")"

copia="$(mktemp -d "${TMPDIR:-/tmp}/auditoria.XXXXXX")" || { echo "      ⊘ auditoría de $t: sin directorio temporal"; exit 2; }
# Los intentos, aparte y fuera de su alcance. La evidencia se verifica contra el worktree
# ORIGINAL y contra esta carpeta, nunca contra la copia: la copia la puede editar el auditor, y
# validar ahí le dejaba fabricarse sus propias citas (lo encontró el test, 2026-12-21).
intentos="$(mktemp -d "${TMPDIR:-/tmp}/auditoria-intentos.XXXXXX")" || { rm -rf "$copia"; echo "      ⊘ auditoría de $t: sin directorio temporal"; exit 2; }
trap 'rm -rf "$copia" "$intentos"' EXIT
# Sin .metodo/ (auditorías viejas con líneas AUDITORIA: que el agente podía citar y que el
# validador tomaba como suyas) ni secretos: el auditor es un LLM externo (G2 de Qwen). Y una copia
# que falló a la mitad no se audita: el veredicto sería sobre otro árbol.
# Desde lo que GIT ve —versionado y lo nuevo sin ignorar—: lo que el .gitignore deja afuera
# (claves, .env, credenciales locales) no llega al LLM. Encima, la lista de nombres de secreto por
# si alguno no está ignorado (revisión G2 de Qwen: master.key, .npmrc, id_rsa…).
SECRETOS=(--exclude=.git --exclude=node_modules --exclude=.venv --exclude=.metodo
          --exclude='.env' --exclude='.env.*' --exclude='*.pem' --exclude='*.key' --exclude='*.p12'
          --exclude='*.pfx' --exclude='.npmrc' --exclude='.netrc' --exclude='.aws' --exclude='*_rsa'
          --exclude='*_ed25519' --exclude='*credentials*' --exclude='secrets*')
copiar() {
  if git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    ( cd "$dir" && git ls-files -co --exclude-standard -z -- . | tar "${SECRETOS[@]}" --null -T - -cf - )
  else
    ( cd "$dir" && tar "${SECRETOS[@]}" -cf - . )
  fi
}
if ! copiar | ( cd "$copia" && tar -xf - ); then
  echo "      ⊘ auditoría de $t: no pude copiar el worktree para auditarlo"
  exit 2
fi
[ -f "$log" ] && { parte_del_agente "$log" | tail -120 > "$intentos/.intento-agente.txt"
                   parte_del_gate "$log" | tail -80 > "$intentos/.intento-gate.txt"
                   :; }
# La forma del corredor, ya calculada: el auditor no tiene bash (medido el 2026-12-21: el pedido
# le decía «mirá correr-suite.sh --forma», el modelo insistió en ejecutarlo y OpenCode cortó la
# sesión por bucle, dos vueltas seguidas, sin veredicto).
( cd "$dir" && bash scripts/correr-suite.sh --forma ) > "$intentos/.intento-forma.txt" 2>&1 || true
cp "$intentos"/.intento-*.txt "$copia/" 2>/dev/null
rel_enunciado="tareas/$(basename "$enunciado")"

# $1 = ARCHIVO con la salida del agente (no el texto: `opencode run` con sus trazas puede pasar
# el límite de un argumento, y entonces no validaba nunca; G2 de Qwen) → imprime el JSON
# válido, o «✗ motivo» y sale 1.
validar() {
  PYTHONIOENCODING=utf-8 python3 - "$1" "$dir" "$intentos" <<'PY'
import json, os, re, sys
texto = open(sys.argv[1], encoding="utf-8", errors="replace").read()
raices = [os.path.realpath(r) for r in sys.argv[2:]]
cands = re.findall(r'AUDITORIA:\s*(\{.*\})\s*$', texto, re.M)
if not cands:
    print("✗ no hay ninguna línea «AUDITORIA: {…}» con el JSON en una sola línea"); sys.exit(1)
try:
    d = json.loads(cands[-1])
except ValueError as e:
    print(f"✗ el JSON de AUDITORIA no parsea: {e}"); sys.exit(1)
if d.get("veredicto") not in ("plan", "test", "ejecutor", "metodo"):
    print("✗ «veredicto» tiene que ser plan, test, ejecutor o metodo"); sys.exit(1)
inf = d.get("informe")
if not isinstance(inf, str) or not 80 <= len(inf) <= 4000:
    print("✗ «informe» tiene que ser un texto de 80 a 4000 caracteres"); sys.exit(1)
ev = d.get("evidencia")
if not isinstance(ev, list) or not ev:
    print("✗ «evidencia» tiene que ser una lista no vacía de «archivo:línea»"); sys.exit(1)
# Cada evidencia CITA lo que dice esa línea: «archivo:línea: fragmento». Con sólo archivo y
# número, cualquier línea de cualquier archivo servía de prueba de cualquier cosa (G2 de Qwen).
del_metodo = 0
for c in ev:
    m = re.fullmatch(r'\s*([^:]+):(\d+):\s*(.+?)\s*', str(c), re.S)
    if not m:
        print(f"✗ la evidencia «{c}» no tiene la forma «archivo:línea: fragmento citado»"); sys.exit(1)
    if len(m.group(3)) < 8:
        print(f"✗ el fragmento citado en «{c}» es muy corto: citá al menos 8 caracteres de la línea"); sys.exit(1)
    ruta = next((r2 for r in raices
                 for r2 in [os.path.realpath(os.path.join(r, m.group(1)))]
                 if r2.startswith(r + os.sep) and os.path.isfile(r2)), None)
    if ruta is None:
        print(f"✗ la evidencia «{c}» cita un archivo que no existe en el worktree"); sys.exit(1)
    with open(ruta, encoding="utf-8", errors="replace") as f:
        lineas = f.read().splitlines()
    n = len(lineas)
    if not 1 <= int(m.group(2)) <= n:
        print(f"✗ la evidencia «{c}» cita la línea {m.group(2)} y el archivo tiene {n}"); sys.exit(1)
    norma = lambda x: re.sub(r"\s+", " ", x).strip()
    if norma(m.group(3)) not in norma(lineas[int(m.group(2)) - 1]):
        print(f"✗ la línea {m.group(2)} de {m.group(1)} no dice «{m.group(3)[:60]}»"); sys.exit(1)
    rel = m.group(1)[2:] if m.group(1).startswith("./") else m.group(1)   # el prefijo, no los caracteres: lstrip("./") le sacaba el punto a .intento-gate.txt
    if rel.startswith(("scripts/", ".intento-gate.txt", ".intento-forma.txt")) or rel in ("AGENTS.md", "FORMA.md"):
        del_metodo += 1
# «metodo» acusa al método: exige al menos una cita de un archivo del método (G2 de Qwen).
if d["veredicto"] == "metodo" and not del_metodo:
    print("✗ el veredicto «metodo» necesita al menos una evidencia en scripts/, AGENTS.md, FORMA.md, .intento-gate.txt o .intento-forma.txt"); sys.exit(1)
print(json.dumps(d, ensure_ascii=False))
PY
}

pedido="La tarea $t quedó en PUNTO MUERTO: falló dos veces por lo mismo. Tu trabajo es diagnosticar por qué, no arreglarla: no modifiques ningún archivo.
La huella de la falla: ${huella:-(sin huella)}
Sólo podés LEER (read, grep, glob): no tenés bash ni hace falta ejecutar nada. Leé: el enunciado ${rel_enunciado}, los tests que nombra, lo que hizo el agente en el último intento (.intento-agente.txt), lo que dijo el gate (.intento-gate.txt) y la forma del corredor, ya calculada (.intento-forma.txt). Los archivos están en esta carpeta: no leas rutas fuera de ella.
Elegí UN veredicto:
- plan: el enunciado o el plan piden algo contradictorio, imposible, o que el método no puede verificar.
- test: los tests de aceptación están mal (no corresponden al enunciado, o no pueden pasar con una implementación correcta).
- ejecutor: el pedido es correcto y posible, y el agente no lo logró.
- metodo: lo que traba es un script o una plantilla del método, no esta tarea.
Tu respuesta TERMINA con una sola línea, con el JSON en una línea:
AUDITORIA: {\"veredicto\": \"…\", \"informe\": \"qué pasó y qué habría que cambiar, de 80 a 4000 caracteres\", \"evidencia\": [\"ruta/relativa:línea: fragmento copiado de esa línea\", …]}
Cada evidencia es un archivo de esta carpeta, un número de línea que existe y un fragmento (8 caracteres o más) copiado de esa línea; se verifican. Con «metodo», al menos una cita tiene que ser de scripts/, AGENTS.md, FORMA.md, .intento-gate.txt o .intento-forma.txt."

mkdir -p "$BASE/.metodo/auditorias" || { echo "      ⊘ auditoría de $t: no pude crear .metodo/auditorias"; exit 2; }
alog="$BASE/.metodo/auditorias/$t.log"
veredicto=""; motivo=""
# El worktree ANTES: si el auditor lo toca —por ruta absoluta, la copia no lo frena—, se nota y su
# veredicto no vale (G2 de Qwen). Se compara contenido, no sólo nombres.
foto() { ( cd "$dir" && find . -path ./.git -prune -o -path ./node_modules -prune -o -type f -print 2>/dev/null \
           | LC_ALL=C sort | while IFS= read -r f; do cksum "$f"; done ) | cksum; }
antes="$(foto)"
for vuelta in 1 2; do
  p="$pedido"
  [ -n "$motivo" ] && p="$p

Tu respuesta anterior fue rechazada: $motivo. Corregila."
  salida="$( cd "$copia" && AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} "$p" 2>&1 < /dev/null )"
  printf '=== vuelta %s ===\n%s\n' "$vuelta" "$salida" >> "$alog"
  printf '%s' "$salida" > "$intentos/.salida"
  if veredicto="$(validar "$intentos/.salida" 2>>"$alog")"; then break; fi
  motivo="${veredicto#✗ }"; [ -n "$motivo" ] || motivo="la validación falló sin mensaje (ver .metodo/auditorias/$t.log)"
  veredicto=""
done
if [ "$(foto)" != "$antes" ]; then
  echo "      ⊘ auditoría de $t: el auditor MODIFICÓ el worktree ($dir); su veredicto no vale. Revisalo con git status."
  exit 2
fi

if [ -z "$veredicto" ]; then
  echo "      ⊘ auditoría de $t: sin veredicto válido ($motivo). Log: .metodo/auditorias/$t.log"
  exit 2
fi

md="$BASE/.metodo/auditorias/$t.md"
PYTHONIOENCODING=utf-8 python3 - "$veredicto" "$md" "$t" <<'PY' || { echo "      ⊘ auditoría de $t: no pude escribir el informe ($md)"; exit 2; }
import json, sys, time
d, salida, t = json.loads(sys.argv[1]), sys.argv[2], sys.argv[3]
que = {"plan": "replanificar la tarea (bash scripts/replanificar.sh %s)" % t,
       "test": "volver a escribir sus tests de aceptación (vuelta al arquitecto)",
       "ejecutor": "reintentar, partir la tarea o probar otro modelo ejecutor",
       "metodo": "arreglar el método: quedó en .metodo/defectos.jsonl"}[d["veredicto"]]
with open(salida, "w", encoding="utf-8") as f:
    f.write(f"# Auditoría de {t} — {time.strftime('%Y-%m-%d %H:%M')}\n\n"
            f"Veredicto: **{d['veredicto']}** → {que}\n\n{d['informe']}\n\nEvidencia:\n"
            + "".join(f"- {e}\n" for e in d["evidencia"]))
print(f"      · auditoría de {t}: {d['veredicto']} → {que}")
print("        " + d["informe"].replace("\n", " ")[:400])
print("        evidencia: " + ", ".join(d["evidencia"][:5]))
PY
if [ "$(printf '%s' "$veredicto" | python3 -c 'import json,sys; print(json.load(sys.stdin)["veredicto"])')" = metodo ]; then
  printf 'DEFECTO-DEL-METODO: %s\n' "$(printf '%s' "$veredicto" | python3 -c 'import json,sys; print(json.load(sys.stdin)["informe"].replace("\n"," ")[:280])')" > "$intentos/.defecto.txt"
  registrar_defectos "$intentos/.defecto.txt" auditor "$t"
fi
exit 0
