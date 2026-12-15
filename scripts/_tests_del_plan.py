#!/usr/bin/env python3
"""_tests_del_plan.py: qué tests declara el plan, y si una anotación nombra a uno de ellos.

  python3 _tests_del_plan.py declarado PLAN.md RUTA
      0 si RUTA es el test de alguna tarea en la tabla de tests de PLAN.md, 1 si no.
  python3 _tests_del_plan.py anotado PLAN.md DECISIONES.txt RUTA
      0 si las decisiones nombran RUTA: por la ruta entera, o por su nombre de archivo cuando ningún
      otro test del plan se llama igual. 1 si no.
  python3 _tests_del_plan.py decisiones-al-final ORIGINAL.md ENUNCIADO.md
      0 si ENUNCIADO es ORIGINAL con un bloque «## Decisiones del arquitecto» insertado en el
      medio: lo mueve al final y lo reescribe. 1 si no tiene esa forma, y no lo toca.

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


CABECERA_DECISIONES = "## Decisiones del arquitecto"


def _sumado_a_la_seccion(orig, nuevo):
    """Si `nuevo` es `orig` con líneas sumadas en un solo lugar, dentro de una sección «##
    Decisiones del arquitecto» que `orig` ya tenía en el medio, devuelve esas líneas; si no,
    None. Es la sección que deja el plan al responder una objeción del G0 (tanda 14, ola 2)."""
    if len(nuevo) <= len(orig):
        return None
    for i in range(len(orig) + 1):
        sumadas = len(nuevo) - len(orig)
        if nuevo[:i] == orig[:i] and nuevo[i + sumadas:] == orig[i:]:
            break
    else:
        return None
    # La última cabecera «## » antes del punto de inserción tiene que ser la de las decisiones.
    cabeceras = [l for l in orig[:i] if l.startswith("## ")]
    if not cabeceras or not cabeceras[-1].startswith(CABECERA_DECISIONES):
        return None
    bloque = "".join(nuevo[i:i + sumadas]).strip("\n")
    if not bloque or any(l.startswith("#") for l in bloque.splitlines()):
        return None
    return bloque


def decisiones_al_final(original, enunciado):
    """Si `enunciado` es `original` con un bloque contiguo que empieza en «## Decisiones del
    arquitecto» insertado entre dos de sus líneas —y, quizás, algo más agregado al final—,
    devuelve el texto con el original intacto, el bloque después y lo agregado al final al
    último. Si el original ya tenía la sección, el bloque se suma sin repetir la cabecera.
    Lo mismo si las líneas se sumaron adentro de la sección que el original ya tenía en el
    medio. Si no tiene ninguna de esas formas, None: cualquier otra diferencia es un cambio del
    texto del plan."""
    orig = original.splitlines(keepends=True)
    nuevo = enunciado.splitlines(keepends=True)
    sumado = _sumado_a_la_seccion(orig, nuevo)
    if sumado is not None:
        base = original if original.endswith("\n") else original + "\n"
        return base + "\n" + sumado + "\n"
    for k, linea in enumerate(nuevo):
        if not linea.startswith(CABECERA_DECISIONES):
            continue
        cola = orig[k:]
        if k == 0 or not cola or nuevo[:k] != orig[:k]:
            return None
        # La primera aparición de la cola del original después del bloque: lo que sigue a esa
        # cola es lo agregado al final.
        for fin in range(k + 1, len(nuevo) - len(cola) + 1):
            if nuevo[fin:fin + len(cola)] == cola:
                bloque = "".join(nuevo[k:fin]).strip("\n")
                extra = "".join(nuevo[fin + len(cola):]).strip("\n")
                if any(l.startswith(CABECERA_DECISIONES) for l in orig):
                    bloque = bloque.split("\n", 1)[1].strip("\n") if "\n" in bloque else ""
                base = original if original.endswith("\n") else original + "\n"
                partes = [p for p in (bloque, extra) if p]
                return base + "".join("\n" + p + "\n" for p in partes)
        return None
    return None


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
    if len(argv) == 4 and argv[1] == "decisiones-al-final":
        original = open(argv[2], encoding="utf-8").read()
        texto = decisiones_al_final(original, open(argv[3], encoding="utf-8").read())
        if texto is None:
            return 1
        with open(argv[3], "w", encoding="utf-8") as f:
            f.write(texto)
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
