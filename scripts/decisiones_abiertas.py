#!/usr/bin/env python3
"""Lista las decisiones abiertas de PLAN.md y frena si alguna bloquea una tarea pendiente.

    python3 scripts/decisiones_abiertas.py PLAN.md [OBJETIVO.md]

Sale con 1 si un ítem de «Decisiones abiertas» nombra una tarea (`T05`, `T06a`) que la tabla
de tareas no da por hecha; con 0 si no. En modo autónomo nadie firma G0, así que nadie cierra
esas decisiones: medido en el piloto 8, el plan decía «antes de lanzar T05» y T05 se lanzó
igual (T32).

Desde el 2026-12-10 mira también el ENCARGO: sale con 1 si «## Decisiones cerradas» de OBJETIVO.md
falta, está vacía o dice «pendiente». El OBJETIVO de la fase 2 del sitio de clasificados pasó G0
con «Decisiones cerradas: Pendientes de la revisión de G0», y seis de seis productos salieron sin
estilos ni formato de precio (experimentos/preregistro-tanda3-ta.md). Sin segundo argumento busca
OBJETIVO.md junto al plan; si no existe, sólo mira el plan, como antes.
"""
import os
import re
import sys
import unicodedata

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


def sin_acentos(texto: str) -> str:
    """Devuelve ``texto`` en minúsculas y sin tildes."""
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower())
                   if unicodedata.category(c) != "Mn")


def encargo_sin_cerrar(ruta: str) -> str:
    """Devuelve el motivo si el encargo tiene decisiones sin cerrar, o "" si está cerrado."""
    partes = secciones(open(ruta, encoding="utf-8").read())
    if "Decisiones cerradas" not in partes:
        return "el encargo no tiene «## Decisiones cerradas»"
    texto = " ".join(l.strip() for l in partes["Decisiones cerradas"] if l.strip())
    if not texto:
        return "el encargo tiene decisiones sin cerrar: la sección «Decisiones cerradas» está vacía"
    # La prosa es lo que no está dentro de una viñeta: una viñeta empieza con «- » o «* » y sigue
    # en las líneas sangradas que vienen después. Dentro de una decisión, «pendiente» puede ser
    # parte de lo decidido; en la prosa de la sección, dice que la sección no se cerró.
    prosa, en_vineta = [], False
    for l in partes["Decisiones cerradas"]:
        if re.match(r"\s*[-*] ", l):
            en_vineta = True
        elif not l.strip():
            en_vineta = False
        elif not (en_vineta and l[:1].isspace()):
            en_vineta = False
            prosa.append(l.strip())
    prosa = " ".join(prosa)
    if re.search(r"\bpendientes?\b", sin_acentos(prosa)):
        return f"el encargo tiene decisiones sin cerrar: {prosa[:160]}"
    return ""


def main() -> int:
    plan = sys.argv[1]
    if len(sys.argv) > 2 and not os.path.exists(sys.argv[2]):
        print(f"  ✗ no existe el encargo {sys.argv[2]}")
        return 1
    objetivo = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(plan) or ".", "OBJETIVO.md")
    motivo = encargo_sin_cerrar(objetivo) if os.path.exists(objetivo) else ""
    if motivo:
        print(f"  ✗ {motivo}")
    partes = secciones(open(plan, encoding="utf-8").read())
    abiertas = decisiones(partes.get("Decisiones abiertas", []))
    falta = pendientes(partes.get("Tareas", []))
    bloquean = [(d, sorted(set(TAREA.findall(d)) & falta)) for d in abiertas]
    bloquean = [(d, ts) for d, ts in bloquean if ts]
    for d, ts in bloquean:
        print(f"  ✗ la decisión abierta bloquea {', '.join(ts)}: {d}")
    for d in abiertas:
        if not any(d == b for b, _ in bloquean):
            print(f"  · decisión abierta, sin tarea pendiente que la espere: {d}")
    return 1 if bloquean or motivo else 0


if __name__ == "__main__":
    sys.exit(main())
