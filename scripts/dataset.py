#!/usr/bin/env python3
"""Un registro por intento, con todo lo que un par de entrenamiento necesita.

    python3 scripts/dataset.py                 # a stdout, JSONL
    python3 scripts/dataset.py --salida x.jsonl
    python3 scripts/dataset.py --resumen       # qué hay y qué falta, sin escribir nada

POR QUÉ EXISTE. El método produce las cuatro piezas de un par y las guardaba en cuatro
lugares sin nada que las una:

    la ENTRADA     el pedido textual que el modelo vio      (desde el 2026-11-29)
    la SALIDA      el parche aplicable con `git apply`      119 en disco
    la ETIQUETA    el veredicto del gate y su motivo        44 VERDE / 87 ROJO / 25 ERROR
    el CONTEXTO    modelo, papel, huellas del instrumento   .metricas/intentos.csv

Esto las une. No copia ni mueve nada: lee lo que ya está y emite el índice, así que correrlo
dos veces da lo mismo y borrarlo no pierde nada.

PARA QUÉ. Destilación de contexto: que un modelo chico aprenda a producir la salida sin que
las reglas viajen en el prompt. Para eso el par tiene que traer la PREMISA que el pedido no
dice —qué versión de `FORMA.md` leyó— y hay que poder separar el positivo del negativo. Las
dos cosas están en el nombre del archivo: el prefijo (`exito`/`intento`) y el `.forma.sha`.

LO QUE ESTE ÍNDICE NO HACE, y conviene que se lea antes de entrenar con él:

  · no inventa la entrada que no se guardó. Los 194 transcripts anteriores al 2026-11-29 no
    tienen pedido, y salen con `pedido: null` y `completo: false`. Un par sin entrada no es un
    par: contarlo como ejemplo es entrenar contra ruido;
  · no decide qué destilar. Las reglas mecánicas de `FORMA.md` cambian —cuatro cambiaron el
    mismo día que esto se escribió— y los pesos no: lo que conviene al peso es el
    COMPORTAMIENTO (partir por capas, transcribir sin deliberar), no la regla que un validador
    hace cumplir y que se corrige con un commit.
"""
import argparse
import csv
import json
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def intentos_del_registro(raiz):
    """Las filas de `.metricas/intentos.csv`, de todos los proyectos que tengan uno."""
    filas = []
    for reg in sorted(raiz.glob("*/.metricas/intentos.csv")) + sorted(raiz.glob(".metricas/intentos.csv")):
        try:
            for r in csv.DictReader(reg.open()):
                r["_registro"] = str(reg.relative_to(raiz))
                filas.append(r)
        except OSError:
            continue
    return filas


def piezas_en_disco(raiz):
    """Lo que `conservar_intento` dejó, agrupado por (tarea, prefijo, timestamp).

    La clave es el nombre: el conservador escribe todas las piezas de un intento con el MISMO
    timestamp y el mismo prefijo justamente para que se puedan unir sin adivinar."""
    # LA CLAVE ES EL TIMESTAMP, NO EL PREFIJO. Las piezas de un intento son
    # `intento|exito-<ts>.log`, `parche-<ts>.diff` y `veredicto-<ts>.txt`: el prefijo cambia
    # según la PIEZA y sólo el log lleva la etiqueta. Agrupando por prefijo, un intento se
    # partía en tres «intentos» de una pieza cada uno —266 donde hay ~130— y ninguno tenía a
    # la vez entrada, salida y etiqueta: el índice informaba 0 pares completos por su propia
    # forma de contar, que es el defecto que este repo persigue.
    grupos = {}
    # Sólo las de este repo (ver `carpeta_fallidos` en _comun.sh): una carpeta con `.proyecto`
    # de otro dueño es evidencia de otro proyecto. Las viejas sin marca entran como siempre.
    yo = str(raiz.resolve())
    sufijo = ".p" + subprocess.run(["cksum"], input=yo, capture_output=True, text=True).stdout.split()[0]
    for d in sorted(raiz.parent.glob("fallidos-*")):
        marca = d / ".proyecto"
        if marca.is_file() and marca.read_text().strip() != yo:
            continue
        tarea = d.name[len("fallidos-"):]
        if tarea.endswith(sufijo):
            tarea = tarea[:-len(sufijo)]
        for f in sorted(d.iterdir()):
            m = re.match(r"^([a-z_]+)-(\d{8}T\d{6}Z|\d{6})\.(.+)$", f.name)
            if not m:
                continue
            pre, ts, resto = m.groups()
            g = grupos.setdefault((tarea, ts), {})
            if resto == "log":
                g["transcript"] = f
                # El prefijo del LOG es la etiqueta gruesa: `exito` cuando el gate dio verde.
                g["positivo"] = (pre == "exito")
            elif resto == "pedido.txt":
                g["pedido"] = f
                g.setdefault("positivo", pre == "exito")
            elif resto == "forma.sha":
                g["forma"] = f
            elif resto in ("patch", "diff"):
                g["parche"] = f
            elif resto == "txt" and pre == "veredicto":
                g["veredicto_txt"] = f
            else:
                g.setdefault("otros", []).append(f)
    return grupos


def registro(raiz, clave, piezas, fila):
    tarea, ts = clave
    pre = "exito" if piezas.get("positivo") else "intento"
    def leer(k, limite=None):
        f = piezas.get(k)
        if not f:
            return None
        try:
            t = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        return t[:limite] if limite else t
    pedido = leer("pedido")
    return {
        "tarea": tarea,
        "momento": ts,
        # El prefijo ES la etiqueta gruesa, y la fina viene del registro.
        "positivo": pre == "exito",
        "veredicto": (fila or {}).get("veredicto"),
        "motivo": (fila or {}).get("motivo") or None,
        "papel": (fila or {}).get("etapa") or None,
        "modelo": (fila or {}).get("modelo") or None,
        "segundos": (fila or {}).get("segundos") or None,
        "instrumento": (fila or {}).get("instrumento") or None,
        "contextos": (fila or {}).get("contextos") or None,
        "proyecto": (fila or {}).get("proyecto") or None,
        # La ENTRADA y su PREMISA. Sin las dos no hay par.
        "pedido": pedido,
        "forma_sha": (leer("forma") or "").strip() or None,
        # La SALIDA, por ruta: un parche puede pesar y el índice tiene que seguir siendo legible.
        "parche": str(piezas["parche"].relative_to(raiz.parent)) if piezas.get("parche") else None,
        "transcript": str(piezas["transcript"].relative_to(raiz.parent)) if piezas.get("transcript") else None,
        # Un par se usa para entrenar sólo si tiene entrada, salida y etiqueta. Lo decimos acá
        # y no lo dejamos para que lo deduzca quien entrene.
        "completo": bool(pedido) and bool(piezas.get("parche")) and bool((fila or {}).get("veredicto")),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida")
    ap.add_argument("--resumen", action="store_true")
    a = ap.parse_args()

    filas = intentos_del_registro(RAIZ)
    # Por tarea: el CSV no guarda el timestamp del archivo, así que la fila se asocia por
    # tarea y veredicto. Es una aproximación y se declara como tal: `fila_exacta: false`.
    por_tarea = {}
    for f in filas:
        por_tarea.setdefault(f.get("tarea"), []).append(f)

    grupos = piezas_en_disco(RAIZ)
    regs = []
    for clave, piezas in sorted(grupos.items()):
        tarea, _ = clave
        pre = "exito" if piezas.get("positivo") else "intento"
        cands = por_tarea.get(tarea, [])
        fila = next((c for c in cands
                     if (c.get("veredicto") == "VERDE") == (pre == "exito")), None)
        r = registro(RAIZ, clave, piezas, fila)
        r["fila_exacta"] = False      # se asocia por tarea+signo, no por timestamp
        regs.append(r)

    if a.resumen:
        comp = sum(1 for r in regs if r["completo"])
        pos = sum(1 for r in regs if r["positivo"])
        conped = sum(1 for r in regs if r["pedido"])
        print(f"intentos en disco:        {len(regs)}")
        print(f"  con pedido (entrada):   {conped}")
        print(f"  con parche (salida):    {sum(1 for r in regs if r['parche'])}")
        print(f"  con veredicto:          {sum(1 for r in regs if r['veredicto'])}")
        print(f"  positivos:              {pos}")
        print(f"  PARES COMPLETOS:        {comp}")
        if conped < len(regs):
            print(f"  ⊘ {len(regs) - conped} intento(s) sin la entrada: son de antes del "
                  f"2026-11-29, cuando el pedido no se guardaba. No son pares.")
        return 0

    salida = open(a.salida, "w") if a.salida else sys.stdout
    for r in regs:
        salida.write(json.dumps(r, ensure_ascii=False) + "\n")
    if a.salida:
        salida.close()
        print(f"{len(regs)} registro(s) en {a.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
