#!/usr/bin/env python3
"""¿Cada modelo razona DONDE la config dice que razona?

    python3 colabhive/scripts/medir_razonamiento.py            # todos los declarados
    python3 colabhive/scripts/medir_razonamiento.py a9aa41f2    # uno

Por qué existe. `opencode.json` declara `reasoning: true|false` por modelo, y eso decide si
OpenCode separa el pensamiento de la respuesta. Un modelo que razona INLINE —etiquetas
`<think>` dentro de `content`— y está declarado `reasoning: false` le entrega al consumidor su
pensamiento como si fuera la respuesta, y encima lo cobra contra `limit.output`.

Medido el 2026-12-01, pidiendo una respuesta de tres palabras:

    1af07b1f  Qwen3.8-27B FP8 · arquitecto   401 car, de los cuales 20 son la respuesta: 95%
                                             del presupuesto se va en pensamiento dentro de
                                             `content`. Declarado `reasoning: false`.
    a9aa41f2  Qwen3-8B · worker rápido        2523 car para un título de 35. Declarado
                                             `reasoning: false`.
    5d21e32a  gpt-oss-20b · orquestador       30 car de contenido y 621 en el campo
                                             `reasoning`, donde van. Declarado `true`.
    f5d76140  Qwen3-Coder-30B · ejecutor      20 car, sin `<think>`. Declarado `false`, bien.

Lo que esa tabla explica, y es el motivo de escribir esto: el arquitecto tiene
`limit.output: 4600` y el método venía midiendo que «el techo que ata es limit.output». Con el
95% de `content` ocupado por pensamiento, el presupuesto real para ESCRIBIR es una fracción de
4600 — y el bloque entre marcadores que la fase de decisión tenía que emitir nunca entraba.
Durante semanas eso se leyó como un perfil de modelo. Es una línea mal declarada en la config.

⊘ n=1 por modelo y un solo pedido. Alcanza para decidir el valor de una bandera booleana —o
emite `<think>` o no lo emite— y NO alcanza para nada cuantitativo: el 95% es de este pedido.
Volvé a correrlo si cambia un modelo o si el servidor cambia de plantilla de chat.

La clave no entra por argv: `printf` es builtin y no aparece en `ps`.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[2]
CFG = RAIZ / "colabhive" / "config" / "opencode.json"
PEDIDO = ("Contestá SOLO con las tres capas de una tarea de backend, una por línea, "
          "sin explicación: datos, servicio, rutas.")


def modelos():
    cfg = json.loads(CFG.read_text())
    for p in (cfg.get("provider") or {}).values():
        for mid, m in (p.get("models") or {}).items():
            yield mid, m.get("name", "?"), bool(m.get("reasoning"))


def preguntar(mid):
    """Devuelve (content, reasoning) o lanza. El shell recibe la clave por el entorno y la
    pasa por stdin a curl: nunca por la línea de comandos."""
    cuerpo = json.dumps({"model": mid, "max_tokens": 1024, "temperature": 0,
                         "messages": [{"role": "user", "content": PEDIDO}]})
    guion = (
        'set -u\n'
        'printf "Authorization: Bearer %s\\n" "$COLABHIVE_API_KEY" '
        '| curl -s --max-time 300 -H @- -H "Content-Type: application/json" '
        '--data-binary "$CUERPO" "$COLABHIVE_BASE_URL/chat/completions"\n')
    r = subprocess.run(["bash", "-c", guion], capture_output=True, text=True,
                       env=dict(os.environ, CUERPO=cuerpo))
    d = json.loads(r.stdout)
    if "error" in d:
        raise RuntimeError(str(d["error"])[:160])
    m = (d.get("choices") or [{}])[0].get("message") or {}
    return (m.get("content") or ""), (m.get("reasoning") or m.get("reasoning_content") or "")


def main():
    if not os.environ.get("COLABHIVE_BASE_URL") or not os.environ.get("COLABHIVE_API_KEY"):
        print("⊘ falta COLABHIVE_BASE_URL o COLABHIVE_API_KEY en el entorno: "
              "corré esto con `cargar_entorno_colabhive` ya hecho", file=sys.stderr)
        return 2
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    malos = 0
    for mid, nombre, declara in modelos():
        if filtro and not mid.startswith(filtro):
            continue
        t0 = time.time()
        try:
            cont, razon = preguntar(mid)
        except Exception as e:
            print(f"  ⊘ {mid[:8]}  {nombre[:40]:40s}  no contestó: {e}")
            continue
        seg = time.time() - t0
        inline = "<think>" in cont or "</think>" in cont
        util = cont.split("</think>", 1)[1].strip() if "</think>" in cont else cont.strip()
        # El veredicto: la bandera tiene que decir dónde razona de verdad.
        if inline and not declara:
            estado = "✗"
            malos += 1
            motivo = (f"razona INLINE y está declarado reasoning:false — su pensamiento le "
                      f"llega al consumidor como respuesta y se cobra contra limit.output "
                      f"({len(cont) - len(util)} de {len(cont)} car)")
        elif razon and not declara:
            estado, motivo = "✗", "usa el campo `reasoning` y está declarado reasoning:false"
            malos += 1
        elif not inline and not razon and declara:
            estado, motivo = "⊘", "declarado reasoning:true y en este pedido no razonó"
        else:
            estado = "✓"
            motivo = (f"{len(util)} car de respuesta"
                      + (f", {len(razon)} en el campo reasoning" if razon else ""))
        print(f"  {estado} {mid[:8]}  {nombre[:40]:40s}  {seg:5.1f}s  {motivo}")
    print()
    print(f"{'✗' if malos else '✓'} {malos} modelo(s) declaran mal dónde razonan")
    return 1 if malos else 0


if __name__ == "__main__":
    sys.exit(main())
