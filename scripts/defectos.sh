#!/usr/bin/env bash
# Los DEFECTO-DEL-METODO de TODOS los proyectos, agrupados por huella (ver `registrar_defectos`
# en _comun.sh). Es la regla que tomamos de ECC (continuous-learning-v2) el 2026-12-22: un
# defecto sube al método sólo si apareció en DOS proyectos o más; el que vio uno solo necesita
# antes un test genérico, porque un arreglo que nace de un proyecto tiende a quedar a su medida.
#
#   bash scripts/defectos.sh [carpeta-de-proyecto…]
#
# Sin argumentos busca `.metodo/defectos.jsonl` hasta dos niveles debajo de METODO_PROYECTOS
# (por omisión, la carpeta personal). Las huellas de `.metodo/defectos-ack` de cada proyecto se
# cuentan igual y se marcan como conocidas. Sólo lee: no cambia nada.
set -uo pipefail

if [ "$#" -gt 0 ]; then
  archivos=()
  for p in "$@"; do [ -f "$p/.metodo/defectos.jsonl" ] && archivos+=("$p/.metodo/defectos.jsonl"); done
else
  raiz="${METODO_PROYECTOS:-$HOME}"
  archivos=()
  while IFS= read -r f; do archivos+=("$f"); done < <(
    find "$raiz" -maxdepth 4 -path '*/.metodo/defectos.jsonl' -type f 2>/dev/null | sort)
fi

if [ "${#archivos[@]}" -eq 0 ]; then
  echo "⊘ ningún proyecto tiene .metodo/defectos.jsonl: ningún agente reportó un defecto del método."
  exit 0
fi

PYTHONIOENCODING=utf-8 python3 -I - "${archivos[@]}" <<'PY'
import json, os, sys
grupos = {}
for ruta in sys.argv[1:]:
    proyecto = os.path.dirname(os.path.dirname(os.path.abspath(ruta)))
    try:
        ack = set(open(os.path.join(proyecto, ".metodo", "defectos-ack"), encoding="utf-8").read().split())
    except OSError:
        ack = set()
    for n, linea in enumerate(open(ruta, encoding="utf-8"), 1):
        try:
            d = json.loads(linea)
            h = d["huella"]
        except (ValueError, KeyError, TypeError):
            print(f"  ⊘ {ruta}:{n}: no es un registro de defecto, lo salteo")
            continue
        g = grupos.setdefault(h, {"texto": d.get("texto", ""), "rol": d.get("rol", ""),
                                  "proyectos": set(), "veces": 0, "conocido": False})
        g["proyectos"].add(proyecto)
        g["veces"] += 1
        g["conocido"] |= h in ack
orden = sorted(grupos.items(), key=lambda kv: (-len(kv[1]["proyectos"]), -kv[1]["veces"], kv[0]))
varios = [kv for kv in orden if len(kv[1]["proyectos"]) >= 2]
uno = [kv for kv in orden if len(kv[1]["proyectos"]) < 2]
print(f"{len(grupos)} defecto(s) distinto(s) en {len(sys.argv) - 1} proyecto(s).")
def fila(h, g):
    marca = " (conocido)" if g["conocido"] else ""
    print(f"  [{h}] {len(g['proyectos'])} proyecto(s), {g['veces']} vez/veces, {g['rol']}{marca}: {g['texto']}")
    for p in sorted(g["proyectos"]):
        print(f"      · {p}")
if varios:
    print("\n✓ en 2 proyectos o más: sube al método")
    for h, g in varios:
        fila(h, g)
if uno:
    print("\n⊘ en un solo proyecto: antes de subirlo, un test genérico que no nombre ese proyecto")
    for h, g in uno:
        fila(h, g)
PY
