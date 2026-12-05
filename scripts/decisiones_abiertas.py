#!/usr/bin/env python3
"""Lista las decisiones abiertas de PLAN.md y frena si alguna bloquea una tarea pendiente.

    python3 scripts/decisiones_abiertas.py PLAN.md

Sale con 1 si un ítem de «Decisiones abiertas» nombra una tarea (`T05`, `T06a`) que la tabla
de tareas no da por hecha; con 0 si no. En modo autónomo nadie firma G0, así que nadie cierra
esas decisiones: medido en el piloto 8, el plan decía «antes de lanzar T05» y T05 se lanzó
igual (T32).
"""
import re
import sys

TAREA = re.compile(r"\bT\d+[a-z]?\b")


def secciones(texto: str) -> dict:
    """Devuelve {título de sección ##: cuerpo}."""
    partes, actual = {}, None
    for linea in texto.splitlines():
        if linea.startswith("## "):
            actual = linea[3:].strip()
            partes[actual] = []
        elif actual is not None:
            partes[actual].append(linea)
    return partes


def decisiones(cuerpo: list) -> list:
    """Junta los ítems de lista, con sus líneas de continuación."""
    items = []
    for linea in cuerpo:
        if re.match(r"\s*[-*] ", linea):
            items.append(re.sub(r"^\s*[-*] ", "", linea).strip())
        elif linea.strip() and items:
            items[-1] += " " + linea.strip()
    return items


def pendientes(cuerpo: list) -> set:
    """Las tareas de la tabla cuya última columna no dice «hecha»."""
    res = set()
    for linea in cuerpo:
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) >= 2 and re.fullmatch(r"T\d+[a-z]?", celdas[0]) \
                and "hecha" not in celdas[-1].lower():
            res.add(celdas[0])
    return res


def main() -> int:
    partes = secciones(open(sys.argv[1], encoding="utf-8").read())
    abiertas = decisiones(partes.get("Decisiones abiertas", []))
    falta = pendientes(partes.get("Tareas", []))
    bloquean = [(d, sorted(set(TAREA.findall(d)) & falta)) for d in abiertas]
    bloquean = [(d, ts) for d, ts in bloquean if ts]
    for d, ts in bloquean:
        print(f"  ✗ la decisión abierta bloquea {', '.join(ts)}: {d}")
    for d in abiertas:
        if not any(d == b for b, _ in bloquean):
            print(f"  · decisión abierta, sin tarea pendiente que la espere: {d}")
    return 1 if bloquean else 0


if __name__ == "__main__":
    sys.exit(main())
