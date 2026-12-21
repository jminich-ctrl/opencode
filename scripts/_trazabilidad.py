#!/usr/bin/env python3
"""¿Cada requisito del contrato tiene un test que diga verificarlo?

T35. Medido el 2026-12-05 en la tanda 5 del banco del autor de tests (T04): el primer test de
T04 aceptado y válido atrapaba 5 de 13 defectos y NO verificaba el reinicio, aunque el
contrato dice «verifican un reinicio sobre el mismo archivo» y la persistencia es uno de los
tres requisitos del encargo. El gate lo aceptó: la mutación mide si el test nota cambios en
la implementación que escribió el mismo agente, no si cubre el contrato. Un requisito que la
implementación del agente no tiene no genera mutantes, así que su ausencia es invisible.

El arreglo es trazabilidad, no un juez: el pedido numera los ítems del contrato ([C1], [C2],
…) y cada test cita en su docstring o en un comentario el ítem que verifica. Este chequeo
exige que cada ítem aparezca citado al menos una vez y que no se cite uno que no existe. No
prueba que el test verifique lo que dice —eso lo siguen haciendo la mutación y el cruce de
contrato—, pero obliga a que ningún ítem quede sin un test que se haga cargo, y deja a la
vista cuál falta.

Aplica sólo si la sección «## Contrato» tiene al menos dos viñetas: un contrato que es una
firma en un bloque de código ya está cubierto por los chequeos de claves e imports, y numerar
su prosa no agrega nada. Cuando aplica, los ítems son las viñetas de primer nivel y los
párrafos de prosa fuera de bloques de código, en orden.

  python3 scripts/_trazabilidad.py listar   <archivo-de-tarea>
  python3 scripts/_trazabilidad.py chequear <archivo-de-tarea> <archivo-de-test>

Salida de `chequear`: 0 si cumple o si no aplica, 1 con la lista de lo que falta, 2 si no
pudo leer los archivos.
"""
import re
import sys

MIN_VINETAS = 2
RUTA_DE_TESTS = re.compile(r"`(?:[^`\s]*/)?tests/[^`\s]*`")


def items_del_contrato(texto):
    """Devuelve los ítems del contrato, en orden; lista vacía si el chequeo no aplica."""
    m = re.search(r"^## Contrato[^\n]*\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
    if not m:
        return []
    items, actual, vinetas = [], None, 0
    en_bloque = False
    for linea in m.group(1).split("\n"):
        if linea.strip().startswith("```"):
            en_bloque = not en_bloque
            actual = None
            continue
        if en_bloque or linea.startswith("    ") and actual is None:
            continue  # código: en bloque cercado o indentado sin ítem abierto
        if re.match(r"^[-*] ", linea):
            vinetas += 1
            actual = [linea[2:].strip()]
            items.append(actual)
        elif not linea.strip():
            actual = None
        elif actual is not None:
            actual.append(linea.strip())  # continuación del ítem abierto
        else:
            actual = [linea.strip()]
            items.append(actual)
    if vinetas < MIN_VINETAS:
        return []
    return [" ".join(i) for i in items]


def listar(texto):
    """Devuelve el texto numerado que va al pedido del agente, o vacío si no aplica."""
    items = items_del_contrato(texto)
    return "\n".join(f"[C{n}] {t}" for n, t in enumerate(items, 1))


def chequear(texto_tarea, texto_test):
    """Devuelve (rc, mensaje): 0 si cumple o no aplica, 1 con lo que falta o sobra."""
    items = items_del_contrato(texto_tarea)
    if not items:
        return 0, ""
    citados = {int(n) for n in re.findall(r"\[C(\d+)\]", texto_test)}
    # Un ítem que nombra archivos de `tests/` es una instrucción al arquitecto sobre OTROS
    # tests («Esta tarea reemplaza el HTML que fijan `tests/test_vistas.py`…»): ningún método
    # del test de la tarea lo puede verificar, y su cumplimiento lo juzga el chequeo de
    # «cambiaste tests/… sin anotarlo». Medido el 2026-12-20: el [C11] de T06a, el único ítem así
    # de 70 en el corpus, causó 12 rechazos en la fase 2 y frenó 4 de las 6 corridas rechazadas
    # del banco de estados. Se puede citar; no hace falta. Si el arquitecto no cumple la
    # instrucción, los tests viejos rompen contra su referencia y la suite de validación lo dice.
    # La ruta, en cualquier forma entre backticks: `tests/x.py`, `backend/tests/x.py` (G2).
    # Lo escribe el planificador, no el arquitecto juzgado: el evaluado no puede silenciarlo.
    faltan = [n for n in range(1, len(items) + 1)
              if n not in citados and not RUTA_DE_TESTS.search(items[n - 1])]
    sobran = sorted(n for n in citados if not 1 <= n <= len(items))
    if not faltan and not sobran:
        return 0, ""
    lineas = []
    if faltan:
        lineas.append("Ítems del contrato que ningún test cita (agregá un test que los "
                      "verifique y citá el ítem en su docstring):")
        lineas += [f"  [C{n}] {items[n - 1][:160]}" for n in faltan]
    if sobran:
        lineas.append(f"El test cita ítems que el contrato no tiene (hay {len(items)}): "
                      + ", ".join(f"[C{n}]" for n in sobran))
    return 1, "\n".join(lineas)


def main(argv):
    """Punto de entrada de la línea de comandos."""
    if len(argv) < 3 or argv[1] not in ("listar", "chequear"):
        print(__doc__.strip().split("\n\n")[-2], file=sys.stderr)
        return 2
    try:
        tarea = open(argv[2], encoding="utf-8").read()
        test = open(argv[3], encoding="utf-8").read() if argv[1] == "chequear" else ""
    except (OSError, IndexError) as e:
        print(f"no pude leer los archivos: {e}", file=sys.stderr)
        return 2
    if argv[1] == "listar":
        print(listar(tarea))
        return 0
    rc, mensaje = chequear(tarea, test)
    if mensaje:
        print(mensaje)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
