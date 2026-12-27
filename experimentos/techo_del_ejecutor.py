"""Cuánto podría mejorar otro ejecutor: por qué no cerraron las tareas archivadas.

    python3 -I experimentos/techo_del_ejecutor.py <carpeta de corridas> [<carpeta> ...]

Lee cada `.metricas/intentos.csv` y cuenta, por tarea, si cerró y, si no, el motivo del último
intento de implementación que llegó al gate. Es una cota superior de lo que cambia otro ejecutor.
"""
import collections
import csv
import os
import sys


def filas(carpetas):
    """Los intentos de cada CSV, una vez cada uno, con el archivo del que salen."""
    vistos = set()
    for base in carpetas:
        for raiz, dirs, archivos in os.walk(base):
            dirs[:] = sorted(d for d in dirs
                             if d not in (".git", "node_modules") and not d.startswith("trabajo-"))
            if "intentos.csv" not in archivos:
                continue
            ruta = os.path.join(raiz, "intentos.csv")
            with open(ruta, encoding="utf-8") as f:
                for x in csv.DictReader(f):
                    clave = (x["fecha"], x["tarea"], x["etapa"], x["segundos"], x["veredicto"])
                    if clave not in vistos:
                        vistos.add(clave)
                        yield dict(x, archivo=ruta)


def clase(motivo):
    """El motivo de un rojo del gate, agrupado."""
    if "sobreviven mutantes" in motivo:
        return "mutantes vivos"
    if "siguen fallando" in motivo:
        return "no pasa los tests"
    if "fuera del alcance" in motivo:
        return "alcance"
    if "suprimidas" in motivo:
        return "señal suprimida"
    return "otro: " + (motivo[:60] or "sin motivo")


def main(carpetas):
    """Imprime las cuentas."""
    todas = list(filas(carpetas))
    tareas = collections.defaultdict(list)
    for x in todas:
        if x["etapa"] == "implementacion" and x["veredicto"] != "ERROR":
            tareas[x["archivo"], x["tarea"]].append(x)
    fin = collections.Counter()
    for intentos in tareas.values():
        intentos.sort(key=lambda x: x["fecha"])
        cerro = any(x["veredicto"] == "VERDE" for x in intentos)
        fin["cerró" if cerro else clase(intentos[-1]["motivo"])] += 1
    print(f"{len(todas)} intentos, {sum(fin.values())} tareas que llegaron al gate")
    for k, n in fin.most_common():
        print(f"  {n:4d}  {k}")
    for etapa in ("escribir-tests", "implementacion"):
        s = sum(int(x["segundos"] or 0) for x in todas if x["etapa"] == etapa)
        print(f"{etapa}: {s / 3600:.0f} h")


if __name__ == "__main__":
    main(sys.argv[1:])
