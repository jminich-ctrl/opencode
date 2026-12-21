#!/usr/bin/env python3
"""¿Algún ítem del contrato se prueba sólo con la lista vacía?

Medido el 2026-12-20 (experimentos/preregistro-banco-estados.md): los 8 tests de T06a que escribió
el arquitecto piden el enlace «Publicar» ([C6]) sólo con `pagina_avisos([])`. En la fase 2, la
implementación que puso el enlace sólo en la rama vacía pasó el gate y el juez la reprobó: un
falso verde. Una oración en el pedido no cambió ni un test. Esto es un rojo con motivo.

Cómo decide (preregistro-chequeo-estados.md):
- Las funciones del contrato son los `def` del bloque de código de «## Contrato». Los parámetros
  de estado son los anotados `list` o `list[...]`. Sin ninguno, no aplica.
- Cada argumento de estado de cada llamada se clasifica: vacía (`[]`, `list()` o un nombre
  asignado a eso), con elementos (lista no vacía, comprensión o un nombre asignado a eso en el
  método, en `setUp`, en la clase o en el módulo) o desconocido.
- Un ítem se marca si todas las llamadas de los métodos que lo citan son vacía, el ítem no
  habla del estado vacío («sin <parámetro>», «vací…», «no hay»), no es el ítem del import y no
  nombra archivos de `tests/`.
  Lo desconocido no se marca: un falso rojo frena al arquitecto.

  python3 scripts/_estados.py <archivo-de-tarea> <archivo-de-test>

Salida: 0 si cumple o no aplica, 1 con los ítems marcados, 2 si no pudo leer o parsear.
"""
import ast
import re
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from _trazabilidad import RUTA_DE_TESTS, items_del_contrato  # noqa: E402

VACIA, CON, DESCONOCIDO = "vacía", "con elementos", "desconocido"


def parametros_de_estado(texto_tarea):
    """Devuelve {función: [(posición, nombre), ...]} con los parámetros de lista del contrato."""
    m = re.search(r"^## Contrato[^\n]*\n(.*?)(?=^## |\Z)", texto_tarea, re.M | re.S)
    if not m:
        return {}
    res = {}
    for bloque in re.findall(r"```[a-z]*\n(.*?)```", m.group(1), re.S):
        try:
            arbol = ast.parse(bloque)
        except SyntaxError:
            continue
        for n in ast.walk(arbol):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                ps = []
                # Los keyword-only van con posición None: sólo se pasan por nombre (G2).
                todos = [(i, a) for i, a in enumerate(n.args.posonlyargs + n.args.args)]
                todos += [(None, a) for a in n.args.kwonlyargs]
                for i, a in todos:
                    ann = a.annotation
                    nom = ann.value if isinstance(ann, ast.Subscript) else ann
                    if isinstance(nom, ast.Name) and nom.id == "list":
                        ps.append((i, a.arg))
                if ps:
                    res[n.name] = ps
    return res


def _clase(nodo, nombres):
    """Clasifica un argumento de estado."""
    if isinstance(nodo, ast.List):
        return CON if nodo.elts else VACIA
    if isinstance(nodo, ast.ListComp):
        return CON
    if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == "list" \
            and not nodo.args:
        return VACIA
    if isinstance(nodo, ast.Name):
        return nombres.get(nodo.id, DESCONOCIDO)
    if isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name) \
            and nodo.value.id in ("self", "cls"):
        return nombres.get(nodo.attr, DESCONOCIDO)
    return DESCONOCIDO


def _asignaciones(cuerpo, nombres):
    """Agrega a `nombres` lo que se asigna en `cuerpo` a una lista: nombre o self.atributo."""
    for n in cuerpo:
        for sub in ast.walk(n):
            if isinstance(sub, ast.Assign) and len(sub.targets) == 1:
                t = sub.targets[0]
                clave = t.id if isinstance(t, ast.Name) else (
                    t.attr if isinstance(t, ast.Attribute) else None)
                if clave:
                    c = _clase(sub.value, {})
                    if c != DESCONOCIDO:
                        nombres[clave] = c


def _nombre_llamado(f):
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def estados_por_item(texto_test, params):
    """Devuelve {n° de ítem: set de clases} de las llamadas de los métodos que citan el ítem."""
    arbol = ast.parse(texto_test)
    modulo = {}
    _asignaciones([n for n in arbol.body if isinstance(n, ast.Assign)], modulo)
    res = {}
    for clase in [n for n in arbol.body if isinstance(n, ast.ClassDef)]:
        de_clase = dict(modulo)
        _asignaciones([n for n in clase.body if isinstance(n, ast.Assign)], de_clase)
        for n in clase.body:
            if isinstance(n, ast.FunctionDef) and n.name == "setUp":
                _asignaciones(n.body, de_clase)
        for m in clase.body:
            if not (isinstance(m, ast.FunctionDef) and m.name.startswith("test")):
                continue
            citas = {int(x) for x in re.findall(r"\[C(\d+)\]", ast.get_source_segment(texto_test, m) or "")}
            if not citas:
                continue
            locales = dict(de_clase)
            _asignaciones(m.body, locales)
            clases = set()
            for sub in ast.walk(m):
                if isinstance(sub, ast.Call) and _nombre_llamado(sub.func) in params:
                    for pos, nom in params[_nombre_llamado(sub.func)]:
                        arg = next((k.value for k in sub.keywords if k.arg == nom), None)
                        if arg is None and pos is not None and pos < len(sub.args):
                            arg = sub.args[pos]
                        if arg is not None:
                            clases.add(_clase(arg, locales))
            for c in citas:
                res.setdefault(c, set()).update(clases)
    return res


def _habla_del_vacio(texto, nombres_param):
    t = texto.lower()
    if re.search(r"vac[ií][oa]s?\b|\bno hay\b", t):
        return True
    return any(re.search(rf"\bsin {re.escape(p.lower())}\b", t) for p in nombres_param)


def chequear(texto_tarea, texto_test):
    """Devuelve (rc, mensaje): 0 si cumple o no aplica, 1 con los ítems marcados."""
    params = parametros_de_estado(texto_tarea)
    items = items_del_contrato(texto_tarea)
    if not params or not items:
        return 0, ""
    nombres = {p for ps in params.values() for _, p in ps}
    marcados = []
    for n, clases in sorted(estados_por_item(texto_test, params).items()):
        if not 1 <= n <= len(items) or clases != {VACIA}:
            continue
        texto = items[n - 1]
        if _habla_del_vacio(texto, nombres) or re.match(r"(usar|importar)\b.*`(from|import) ", texto, re.I):
            continue
        # Un ítem que nombra archivos de test habla de otros tests, no de la página (calibración,
        # ola2/U2 [C11]: «Esta tarea reemplaza el HTML que fijan `tests/test_vistas.py`…»).
        if RUTA_DE_TESTS.search(texto):
            continue
        marcados.append(n)
    if not marcados:
        return 0, ""
    lineas = ["Ítems que el test prueba sólo con la lista vacía, y el ítem no dice que valga sólo "
              "ahí: probalos también con al menos un elemento."]
    lineas += [f"  [C{n}] {items[n - 1][:160]}" for n in marcados]
    return 1, "\n".join(lineas)


def main(argv):
    """Punto de entrada de la línea de comandos."""
    if len(argv) != 3:
        print(__doc__.strip().split("\n\n")[-2], file=sys.stderr)
        return 2
    try:
        tarea = open(argv[1], encoding="utf-8").read()
        test = open(argv[2], encoding="utf-8").read()
        rc, mensaje = chequear(tarea, test)
    except (OSError, SyntaxError, ValueError) as e:
        print(f"no pude leer o parsear: {e}", file=sys.stderr)
        return 2
    if mensaje:
        print(mensaje)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
