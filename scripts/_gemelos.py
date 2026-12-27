#!/usr/bin/env python3
"""Gemelos de estado: el mismo test, con la lista no vacía.

Medido el 2026-12-20 (experimentos/preregistro-chequeo-estados.md): los tests que escribe el
arquitecto piden casi todo lo de la página con `pagina_avisos([])`, y en la fase 2 la
implementación que puso el enlace «Publicar» sólo en la rama vacía pasó el gate. Pedirle al
arquitecto que pruebe cada ítem en los dos estados le cuesta validación; el gemelo, en cambio, le
pregunta a la implementación.

Por cada método que llama a una función del contrato sólo con la lista vacía —y cuyos ítems no
hablan del estado vacío, del import ni de `tests/`—, se agrega a la misma clase una copia
`<método>__con_elementos` con la lista reemplazada por una que el mismo test le pasa a esa función. Si el original pasa y el gemelo falla, la implementación cumple el ítem
sólo con la lista vacía.

  python3 scripts/_gemelos.py <archivo-de-tarea> <archivo-de-test>  →  test con gemelos, a stdout
  python3 scripts/_gemelos.py --correr <archivo-de-tarea> <archivo-de-test>

Con `--correr` (lo usa el paso 4c del gate, desde la raíz del proyecto) corre cada original y su
gemelo contra la implementación de hoy e imprime un rojo por gemelo que falla con su original
pasando. Salida: 0 sin rojos, 1 con rojos, 3 si revisó y ningún método pide un ítem sólo con la
lista vacía (no hace falta gemelo), 5 si hacía falta y no pudo probar ninguno, 2 si no pudo leer,
parsear o cargar el test, 4 si falló este programa.
"""
import ast
import copy
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from _estados import (VACIA, _asignaciones, _clase, _habla_del_vacio, _nombre_llamado,  # noqa: E402
                      parametros_de_estado)
from _trazabilidad import RUTA_DE_TESTS, items_del_contrato  # noqa: E402

SUFIJO = "__con_elementos"


def _exento(texto, nombres):
    """¿El ítem habla del estado vacío, del import o de otros tests? Entonces no lleva gemelo."""
    return (_habla_del_vacio(texto, nombres)
            or re.match(r"(usar|importar)\b.*`(from|import) ", texto, re.I) is not None
            or RUTA_DE_TESTS.search(texto) is not None)


def _es_lista_de_dicts(n):
    """¿Es un literal de lista no vacía de dicts constantes?"""
    if not (isinstance(n, ast.List) and n.elts and all(isinstance(e, ast.Dict) for e in n.elts)):
        return False
    try:
        ast.literal_eval(n)
    except ValueError:
        return False
    return True


def _fijacion(arbol, funcion, pos, nom):
    """La lista con que llenar ese parámetro de esa función, o None si el test no trae ninguna.

    Sólo vale un literal que el test ya le pasa a ESE parámetro, directo o por un nombre (el del
    mismo método antes que el de otro lado). Con dos funciones en el contrato, los datos de una no
    son los de la otra: tomar cualquier literal del archivo daba un rojo por forma de los datos y
    no por la implementación (G2 de Qwen, 2026-12-26)."""
    funciones = [n for n in ast.walk(arbol) if isinstance(n, ast.FunctionDef)]
    por_nombre = []
    for ambito in funciones + [arbol]:
        for n in ast.walk(ambito):
            if not (isinstance(n, ast.Call) and _nombre_llamado(n.func) == funcion):
                continue
            kw = next((k.value for k in n.keywords if k.arg == nom), None)
            arg = kw if kw is not None else (
                n.args[pos] if pos is not None and pos < len(n.args) else None)
            if _es_lista_de_dicts(arg):
                return arg
            if isinstance(arg, (ast.Name, ast.Attribute)):
                por_nombre.append((ambito, getattr(arg, "id", None) or arg.attr))
    for ambito, nombre in por_nombre:
        for donde in (ambito, arbol):
            for n in ast.walk(donde):
                if (isinstance(n, ast.Assign) and len(n.targets) == 1 and _es_lista_de_dicts(n.value)
                        and nombre in (getattr(n.targets[0], "id", None),
                                       getattr(n.targets[0], "attr", None))):
                    return n.value
    return None


def _llamadas_de_estado(metodo, params, locales):
    """[(llamada, posición o nombre, nodo del argumento, clase)] de las llamadas al contrato."""
    res = []
    for sub in ast.walk(metodo):
        if isinstance(sub, ast.Call) and _nombre_llamado(sub.func) in params:
            for pos, nom in params[_nombre_llamado(sub.func)]:
                kw = next((k for k in sub.keywords if k.arg == nom), None)
                if kw is not None:
                    res.append((sub, nom, kw.value, _clase(kw.value, locales)))
                elif pos is not None and pos < len(sub.args):
                    res.append((sub, pos, sub.args[pos], _clase(sub.args[pos], locales)))
    return res


def gemelos(texto_tarea, texto_test, cuenta=None):
    """Devuelve (texto del test con gemelos, [(clase, gemelo, original, ítems)]).

    Si le pasan un dict en `cuenta`, anota cuántos métodos que citan el contrato revisó
    (`revisados`), si el contrato declara una lista (`con_lista`) y qué métodos necesitaban gemelo
    y no lo tienen porque el test no trae con qué llenar la lista (`sin_datos`)."""
    cuenta = {} if cuenta is None else cuenta
    cuenta.update(revisados=0, con_lista=False, sin_datos=[])
    params = parametros_de_estado(texto_tarea)
    items = items_del_contrato(texto_tarea)
    if not params or not items:
        return texto_test, []
    cuenta["con_lista"] = True
    nombres = {p for ps in params.values() for _, p in ps}
    arbol = ast.parse(texto_test)
    # Por función y por parámetro: (función, posición o nombre) → lista con que llenarlo.
    fij = {}
    for f, ps in params.items():
        for pos, nom in ps:
            fij[f, nom] = _fijacion(arbol, f, pos, nom)
            if pos is not None:
                fij[f, pos] = fij[f, nom]
    modulo = {}
    _asignaciones([n for n in arbol.body if isinstance(n, ast.Assign)], modulo)
    hechos = []
    for clase in [n for n in arbol.body if isinstance(n, ast.ClassDef)]:
        de_clase = dict(modulo)
        _asignaciones([n for n in clase.body if isinstance(n, ast.Assign)], de_clase)
        for n in clase.body:
            if isinstance(n, ast.FunctionDef) and n.name == "setUp":
                _asignaciones(n.body, de_clase)
        nuevos = []
        for m in clase.body:
            if not (isinstance(m, ast.FunctionDef) and m.name.startswith("test")):
                continue
            citas = sorted({int(x) for x in re.findall(
                r"\[C(\d+)\]", ast.get_source_segment(texto_test, m) or "")})
            if not citas or any(not 1 <= c <= len(items) for c in citas):
                continue
            cuenta["revisados"] += 1
            if any(_exento(items[c - 1], nombres) for c in citas):
                continue
            # El método que se llama o se describe como del estado vacío tampoco (G2, y P0-4
            # de la calibración: `test_sin_avisos_no_tiene_article` citaba [C2]).
            if _habla_del_vacio(m.name.replace("_", " ") + " " + (ast.get_docstring(m) or ""), nombres):
                continue
            locales = dict(de_clase)
            _asignaciones(m.body, locales)
            llamadas = _llamadas_de_estado(m, params, locales)
            if not llamadas or {c for *_, c in llamadas} != {VACIA}:
                continue
            if any(fij[_nombre_llamado(sub.func), donde] is None for sub, donde, *_ in llamadas):
                cuenta["sin_datos"].append(m.name)
                continue
            g = copy.deepcopy(m)
            g.name = m.name + SUFIJO
            for sub, donde, _, _ in _llamadas_de_estado(g, params, locales):
                llena = copy.deepcopy(fij[_nombre_llamado(sub.func), donde])
                if isinstance(donde, str):
                    next(k for k in sub.keywords if k.arg == donde).value = llena
                else:
                    sub.args[donde] = llena
            nuevos.append(g)
            hechos.append((clase.name, g.name, m.name, [f"C{c}" for c in citas]))
        clase.body.extend(nuevos)
    if not hechos:
        return texto_test, []
    return ast.unparse(ast.fix_missing_locations(arbol)) + "\n", hechos


def correr(texto_tarea, ruta_test):
    """Devuelve (rc, líneas): corre original y gemelo contra el código del directorio actual."""
    import importlib.util
    import os
    import pathlib
    import unittest
    ruta = pathlib.Path(ruta_test)
    cuenta = {}
    texto, hechos = gemelos(texto_tarea, ruta.read_text(encoding="utf-8"), cuenta)
    if not hechos:
        # «No hacía falta» y «no pude» no son lo mismo: con un código solo, todo gate verde decía
        # que un chequeo no había podido correr, y el que de veras no pudo no se distinguía.
        if cuenta["sin_datos"]:
            return 5, ["el test no le pasa a esa función ninguna lista con elementos: "
                       + ", ".join(cuenta["sin_datos"])]
        if not cuenta["con_lista"]:
            return 3, ["el contrato no declara ningún parámetro de lista"]
        if not cuenta["revisados"]:
            return 5, ["ningún método del test cita un ítem del contrato ([Cn])"]
        return 3, [f"{cuenta['revisados']} método(s) revisado(s), ninguno pide un ítem sólo con la "
                   "lista vacía"]
    sys.path.insert(0, os.getcwd())
    nombre = ".".join(ruta.with_suffix("").parts) + "__gemelos"
    spec = importlib.util.spec_from_loader(nombre, loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = str(ruta.resolve())
    sys.modules[nombre] = mod
    try:
        exec(compile(texto, str(ruta), "exec"), mod.__dict__)
    except Exception as e:  # noqa: BLE001 — el test no carga: no se puede juzgar
        return 2, [f"no pude cargar el test con sus gemelos: {e!r}"[:300]]

    def uno(clase, metodo):
        # Por TestSuite y no `TestCase.run`: así corren `setUpClass` y `tearDownClass` (G2).
        r = unittest.TestResult()
        unittest.TestSuite([getattr(mod, clase)(metodo)]).run(r)
        malos = r.failures + r.errors
        if r.skipped and not malos:
            return "saltado", ""
        if not malos:
            return "ok", ""
        ult = [l for l in malos[0][1].strip().splitlines() if l.strip()][-1]
        return ("falla" if r.failures else "error"), ult.strip()[:200]

    rojos, juzgados = [], 0
    for clase, g, o, its in hechos:
        eo, _ = uno(clase, o)
        if eo != "ok":
            continue
        eg, motivo = uno(clase, g)
        if eg == "saltado":
            continue
        juzgados += 1
        if eg != "ok":
            rojos.append(f"  [{' '.join(its)}] {o}: pasa con la lista vacía y {eg} con elementos "
                         f"({g}) — {motivo}")
    if not juzgados:
        return 5, ["ningún original pasa hoy, o se saltearon"]
    lineas = [f"{juzgados} gemelo(s) de estado corridos, {len(rojos)} rojo(s)"] + rojos
    return (1 if rojos else 0), lineas


def main(argv):
    """Punto de entrada de la línea de comandos."""
    if len(argv) == 4 and argv[1] == "--correr":
        try:
            rc, lineas = correr(open(argv[2], encoding="utf-8").read(), argv[3])
        except (OSError, SyntaxError, ValueError) as e:
            print(f"no pude leer o parsear: {e}")
            return 2
        print("\n".join(lineas))
        return rc
    if len(argv) != 3:
        print(__doc__.strip().split("\n\n")[-2], file=sys.stderr)
        return 2
    try:
        tarea = open(argv[1], encoding="utf-8").read()
        test = open(argv[2], encoding="utf-8").read()
        texto, hechos = gemelos(tarea, test)
    except (OSError, SyntaxError, ValueError) as e:
        print(f"no pude leer o parsear: {e}", file=sys.stderr)
        return 2
    if not hechos:
        return 3
    sys.stdout.write(texto)
    for c, g, o, its in hechos:
        print(f"gemelo {c}.{g} de {o} ({' '.join(its)})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    # Un traceback sale con 1, que el gate lee como «hay rojos»: todo error no previsto es 4 (G2).
    try:
        sys.exit(main(sys.argv))
    except Exception as e:  # noqa: BLE001
        print(f"no pude correr los gemelos: {e!r}"[:300])
        sys.exit(4)
