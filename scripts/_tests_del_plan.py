#!/usr/bin/env python3
"""_tests_del_plan.py: qué tests declara el plan, y si una anotación nombra a uno de ellos.

  python3 _tests_del_plan.py declarado PLAN.md RUTA
      0 si RUTA es el test de alguna tarea en la tabla de tests de PLAN.md, 1 si no.
  python3 _tests_del_plan.py anotado PLAN.md DECISIONES.txt RUTA
      0 si las decisiones nombran RUTA: por la ruta entera, o por su nombre de archivo cuando ningún
      otro test del plan se llama igual. 1 si no.

Antes eran dos `grep -E` en `escribir-tests.sh` (revisión G2 de Codex, 2026-12-12): el escape
dejaba activos `+`, `?` y paréntesis, el conteo de homónimos leía cualquier fila de PLAN.md (un
título de tarea contaba), una ruta se aceptaba como subcadena de otra (`otros/tests/test_viejo.py`
anotaba `tests/test_viejo.py`) y `test_viejo.py.disabled` anotaba `test_viejo.py`.
"""
import os
import re
import sys

# Una fila de la tabla de tests: | T01a | tests/test_x.py | TestX | — el id de tarea, y en la
# celda siguiente una ruta de test (con o sin backticks).
FILA = re.compile(r"^\|\s*T\d+[a-z]?\s*\|\s*`?([^|`]+?)`?\s*\|", re.M)
ES_TEST = re.compile(r"(^|/)(test_[^/]*|[^/]*_test\.[^/]*|[^/]*\.(test|spec)\.[^/]*)$")


def tests_del_plan(plan):
    """Las rutas de test que declara la tabla de tests del plan, en orden y sin repetir."""
    rutas = [m.group(1).strip() for m in FILA.finditer(plan)]
    return list(dict.fromkeys(r for r in rutas if ES_TEST.search(r)))


def nombra(texto, nombre):
    """True si `nombre` aparece en `texto` como palabra entera: ni pegado a otra ruta por delante
    (`otros/tests/…`) ni continuado por detrás (`….py.disabled`, `….pyc`). Un punto final de
    oración sí vale."""
    patron = (r"(?<![\w./-])" + re.escape(nombre) + r"(?![\w])(?!\.[\w])")
    return re.search(patron, texto) is not None


def main(argv):
    """Resuelve el subcomando y devuelve el código de salida."""
    if len(argv) == 4 and argv[1] == "declarado":
        plan = open(argv[2], encoding="utf-8", errors="replace").read()
        return 0 if argv[3] in tests_del_plan(plan) else 1
    if len(argv) == 5 and argv[1] == "anotado":
        plan = open(argv[2], encoding="utf-8", errors="replace").read()
        dec = open(argv[3], encoding="utf-8", errors="replace").read()
        ruta = argv[4]
        if nombra(dec, ruta):
            return 0
        base = os.path.basename(ruta)
        homonimos = [r for r in tests_del_plan(plan) if os.path.basename(r) == base]
        return 0 if homonimos == [ruta] and nombra(dec, base) else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
