#!/usr/bin/env python3
"""¿El test obliga un contrato que el enunciado no declara?

El chequeo de columnas pregunta si el ENUNCIADO pide algo que el esquema no tiene. Este es
el mismo cruce en la otra dirección: si el TEST obliga claves que el enunciado no nombra, el
contrato lo inventó el test — y como el test se acepta primero y después juzga a toda
implementación, ese invento queda obligado para siempre.

Medido el 2026-10-25 en T20 de clasificados, con su test YA ACEPTADO en el tronco. Su
contrato dice:

    def send_message(sender_id: int, receiver_id: int, ad_id: int, content: str) -> dict:
        \"\"\"Inserta un mensaje y devuelve el registro creado.\"\"\"

`-> dict` y nada más. El test exige DIEZ claves en tres convenciones a la vez —`de_usuario_id`
y `a_usuario_id` como la tabla, `other_user_id` y `last_message` en inglés,
`fecha_ultimo_mensaje` y `ultimo_mensaje` en castellano— y ninguna está en el enunciado. Dos
corridas de la etapa de implementación fallaron adivinando el mapeo: una devolvió
`other_user_id` donde el test pedía `otro_usuario_id`, que es una ONCEAVA variante.

El gate lo aceptó porque sus cinco pasos preguntan si el test DISTINGUE, no si lo que obliga
está declarado. Es el mismo molde del test envenenado de T28, que clavaba `categoria`: un
test aceptado que obliga algo que el plan no dice.

Se cruzan TRES fuentes, y las tres hacen falta. Una clave que el enunciado no nombra puede
ser perfectamente legítima si es una columna —el test lee la fila que la base devuelve— así
que lo que se marca es la clave que NO está en el enunciado Y TAMPOCO es columna de ninguna
tabla: a ésa no la declaró nadie más que el test.

La primera versión de este chequeo exigía que el enunciado declarara CERO claves, por miedo
al ruido, y con eso NO atrapaba el caso que lo motivó: T20 declara 8 de 15. Las 7 que falta
son exactamente las del contrato inventado.

  python3 scripts/_contrato.py <archivo-de-test> <archivo-de-tarea> [proyecto]
"""
import ast
import os
import pathlib
import subprocess
import re
import textwrap
import sys
import unicodedata


def accesos_a_claves_que_arma_el_test(arbol):
    """Los accesos `x["k"]` / `x.get("k")` cuya clave armó el CÓDIGO que el test genera y corre.

    Medido el 2026-12-22 en T01 de clasificados-v2 (genericidad en Python): para probar que
    el aviso sobrevive un reinicio, el test escribe un script, lo corre en un proceso nuevo
    —`subprocess.run([sys.executable, "-c", script])`— y ese script imprime
    `json.dumps({'nuevo_id': nuevo['id'], 'lista': [...]})`. Después el test lee
    `datos["nuevo_id"]` y `datos["lista"]`. Esas dos claves las puso el test en su propio
    script: la implementación no las conoce ni tiene por qué. El chequeo las acusó como
    contrato inventado y rechazó un test correcto.

    Se reconocen por FORMA, y la forma es angosta a propósito (G2 de Qwen sobre la primera
    versión, que eximía de más):
      · una constante de texto de la MISMA función que es código Python válido (con
        `textwrap.dedent`, porque un script entre triples comillas viene con sangría);
      · adentro, un dict literal que es ARGUMENTO de una llamada —`print(...)`,
        `json.dumps(...)`—: lo que el script arma y emite. Un JSON esperado suelto o un dict
        que el script compara son contrato y no cuentan;
      · de ese dict, las claves que el script INVENTA: `"lista": nuevo["lista"]` reenvía una
        clave del producto y sigue siendo contrato;
      · se eximen sólo los accesos de esa función; las claves de un dict literal del test
        se siguen mirando.
    Segundo G2 de Qwen: el emisor es `print`/`dumps`/`dump`/`write` fuera de un `assert` o una
    comparación; la función tiene que correr algo (`subprocess`, `exec`) y el docstring no
    cuenta; una función anidada es otro alcance; se exime sólo el acceso sobre lo que salió de
    `json.loads`; y reenvía también `nuevo.get("k")` o `nuevo["k"].strip()`.
    Lo que no se reconoce —un script armado con `"\n".join`, un f-string— sigue acusándose:
    falla hacia el rojo, que es el lado que se ve.
    """
    eximidos = set()
    for f in ast.walk(arbol):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        propios = list(_nodos_de_la_funcion(f))
        # El script tiene que CORRER: una plantilla que se compara no es un script del test.
        if not any(isinstance(n, ast.Call) and _nombre(n.func) in _QUE_CORREN for n in propios):
            continue
        doc = f.body[0].value if f.body and isinstance(f.body[0], ast.Expr) else None
        propias = set()
        for n in propios:
            if n is doc or not (isinstance(n, ast.Constant) and isinstance(n.value, str)):
                continue
            try:
                sub = ast.parse(textwrap.dedent(n.value))
            except Exception:
                continue
            comparado = {id(x) for m in ast.walk(sub) if isinstance(m, (ast.Compare, ast.Assert))
                         for x in ast.walk(m)}
            for m in ast.walk(sub):
                if not (isinstance(m, ast.Call) and _nombre(m.func) in _QUE_EMITEN) \
                        or id(m) in comparado:
                    continue
                for d in list(m.args) + [k.value for k in m.keywords]:
                    if not isinstance(d, ast.Dict):
                        continue
                    for k, v in zip(d.keys, d.values):
                        if isinstance(k, ast.Constant) and isinstance(k.value, str) \
                                and k.value not in _claves_leidas(v):
                            propias.add(k.value)
        if not propias:
            continue
        # Sólo lo que salió del JSON que el script imprimió: `json.loads(...)` o el nombre
        # que lo recibe. Una fila de un fixture con la misma clave sigue siendo contrato.
        del_json = {t.id for n in propios if isinstance(n, ast.Assign)
                    and isinstance(n.value, ast.Call) and _nombre(n.value.func) == "loads"
                    for t in n.targets if isinstance(t, ast.Name)}

        def viene_del_json(x):
            return (isinstance(x, ast.Name) and x.id in del_json) or \
                   (isinstance(x, ast.Call) and _nombre(x.func) == "loads")
        for n in propios:
            if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) \
                    and n.slice.value in propias and viene_del_json(n.value):
                eximidos.add(id(n))
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get" and n.args \
                    and isinstance(n.args[0], ast.Constant) and n.args[0].value in propias \
                    and viene_del_json(n.func.value):
                eximidos.add(id(n))
    return eximidos


_QUE_CORREN = {"run", "Popen", "check_output", "check_call", "call", "exec"}
_QUE_EMITEN = {"print", "dumps", "dump", "write"}


def _nombre(func):
    return getattr(func, "id", None) or getattr(func, "attr", "")


def _nodos_de_la_funcion(f):
    """Los nodos de `f` sin bajar a funciones, lambdas ni clases anidadas: cada una es su
    propio alcance (G2 de Qwen: un helper anidado no presta su script al padre)."""
    pendientes = list(ast.iter_child_nodes(f))
    while pendientes:
        n = pendientes.pop()
        yield n
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            pendientes.extend(ast.iter_child_nodes(n))


def _claves_leidas(v):
    """Las claves que el valor lee de otro dict —`x["k"]`, `x.get("k")`—: si el script arma
    `{"k": nuevo["k"].strip()}`, la clave `k` la reenvía del producto, no la inventa."""
    leidas = set()
    for x in ast.walk(v):
        if isinstance(x, ast.Subscript) and isinstance(x.slice, ast.Constant):
            leidas.add(x.slice.value)
        if isinstance(x, ast.Call) and getattr(x.func, "attr", "") == "get" and x.args \
                and isinstance(x.args[0], ast.Constant):
            leidas.add(x.args[0].value)
    return leidas


def sin_tildes(texto):
    """El texto sin marcas diacríticas: «título» se lee como `titulo`.

    Un enunciado en castellano nombra el campo en prosa —«busca en título o descripción»—
    y el test lo escribe como identificador. Medido en el mismo T07: `titulo` y
    `descripcion` estaban declarados y se acusaron por la tilde.
    """
    return "".join(c for c in unicodedata.normalize("NFKD", texto)
                   if not unicodedata.combining(c))


import builtins as _builtins
import importlib as _importlib

_BUILTINS = set(dir(_builtins))
# Un builtin que es una CLASE construye un valor con lo que recibe (`dict(attrs)`, `zip(a, b)`);
# uno que es una función puede traer datos de afuera (`open`, `getattr`, `eval`).
_CONSTRUCTORES = {n for n in _BUILTINS if isinstance(getattr(_builtins, n), type)}
_STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
_MUTADORES = {"append", "extend", "insert", "add", "update", "setdefault", "appendleft"}


class Procedencia:
    """¿De dónde viene cada valor del test? Lo único que separa una clave de contrato de una
    clave del andamio.

    Una clave obliga a la implementación sólo si está en un valor que CRUZA la frontera
    entre el test y lo que se prueba: se LEE de algo que el test no armó (lo que devuelve la
    implementación, lo que llega por E/S), o es de un dict que el test armó y que se COMPARA
    con algo de afuera, se le PASA a código que no es del test ni de la biblioteca estándar,
    o se le ASIGNA a un objeto de afuera (`m.return_value = …`). Lo que el test arma y
    consume adentro —sus estructuras, sus clases, lo que le da a la biblioteca estándar— no
    obliga nada.

    Reemplaza cuatro excepciones con nombre propio que se fueron sumando de a un incidente
    (pedido de Jose del 2026-12-24: «sin hardcoding»), y cada una es un caso de la regla:
      · el `HTMLParser` del test (T07 del piloto; T04 de clasificados-v2, donde la estructura
        del parser se leía FUERA de la clase): lo que arman los métodos que sobrescriben una
        clase de la biblioteca estándar, con los datos que ella les pasa, es del test;
      · `kwargs={…}` de un `Thread` y `urlencode({…})` (T36): se le da a la biblioteca
        estándar, no a la implementación;
      · el dict de ida y vuelta (genericidad m4): se le pasa a la implementación Y se lo
        compara con lo que devuelve, así que las claves las puso el test.

    El dato se sigue por asignaciones (con tuplas par a par), `for`, comprensiones, `with`,
    mutaciones (`x.append(v)`, `x[k] = v`), parámetros, retornos y atributos de las clases
    del test. Optimista primero y después lo que no se puede asegurar se ensucia, hasta que
    no cambie: un nombre o una función con UNA ligadura de afuera deja de ser del test. Todo
    lo que no se reconoce cuenta como de afuera: falla hacia el rojo, que es el lado que se
    ve."""

    def __init__(self, arbol):
        self.arbol = arbol
        self.ambito, self.clase_de_funcion = {}, {}
        for f in ast.walk(arbol):
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                for x in ast.walk(f):
                    self.ambito[id(x)] = id(f)
        for x in ast.walk(arbol):
            self.ambito.setdefault(id(x), 0)
        self.clases = {c.name: c for c in ast.walk(arbol) if isinstance(c, ast.ClassDef)}
        self.metodos = {}
        for c in self.clases.values():
            for f in c.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.metodos[(c.name, f.name)] = f
                    self.clase_de_funcion[id(f)] = c.name
        self.funciones = {f.name: f for f in arbol.body
                          if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.del_stdlib = {}      # nombre ligado por un import de la biblioteca estándar → módulo
        self.importados = set()   # nombres ligados por un import de otra cosa
        for n in ast.walk(arbol):
            if isinstance(n, ast.Import):
                for a in n.names:
                    nombre = a.asname or a.name.split(".")[0]
                    if a.name.split(".")[0] in _STDLIB:
                        self.del_stdlib[nombre] = a.name if a.asname else a.name.split(".")[0]
                    else:
                        self.importados.add(nombre)
            elif isinstance(n, ast.ImportFrom):
                for a in n.names:
                    nombre = a.asname or a.name
                    if n.level == 0 and (n.module or "").split(".")[0] in _STDLIB:
                        self.del_stdlib[nombre] = f"{n.module}.{a.name}"
                    else:
                        self.importados.add(nombre)
        self._en_curso, self._clases_en_curso = set(), set()
        self.ligaduras = {}       # clave → [valor]
        self.fijos = set()        # claves que son del test por construcción
        self._ligar_todo()
        self._resolver()

    # ── claves ───────────────────────────────────────────────────────────────────────────
    def _clave_nombre(self, n):
        k = (self.ambito[id(n)], n.id)
        if k in self.ligaduras or k in self.fijos:
            return k
        if (0, n.id) in self.ligaduras:
            return (0, n.id)
        return None

    def clase_de(self, e):
        """La clase del test de la que `e` es instancia, o None."""
        if isinstance(e, ast.Name):
            f = self.ambito[id(e)]
            c = self.clase_de_funcion.get(f)
            fn = next((m for m in self.metodos.values() if id(m) == f), None)
            if c and fn is not None and fn.args.args and fn.args.args[0].arg == e.id:
                return c
            k = self._clave_nombre(e)
            if k is None or k in self._clases_en_curso:
                return None
            self._clases_en_curso.add(k)
            try:
                vals = self.ligaduras.get(k, [])
                clases = {self.clase_de(v) for v in vals}
            finally:
                self._clases_en_curso.discard(k)
            return clases.pop() if len(clases) == 1 and vals else None
        if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in self.clases:
            return e.func.id
        return None

    def raiz(self, e):
        """La clave de lo que una mutación cambia: el nombre o el atributo de la base."""
        while isinstance(e, ast.Subscript):
            e = e.value
        if isinstance(e, ast.Name):
            return (self.ambito[id(e)], e.id)
        if isinstance(e, ast.Attribute):
            c = self.clase_de(e.value)
            if c:
                return ("attr", c, e.attr)
            return self.raiz(e.value) if isinstance(e.value, (ast.Name, ast.Attribute, ast.Subscript)) else None
        return None

    def _ligar(self, t, v):
        if isinstance(t, (ast.Tuple, ast.List)) and isinstance(v, (ast.Tuple, ast.List)) \
                and len(t.elts) == len(v.elts):
            for a, b in zip(t.elts, v.elts):
                self._ligar(a, b)
            return
        if isinstance(t, ast.Starred):
            t = t.value
        if isinstance(t, ast.Name):
            self.ligaduras.setdefault((self.ambito[id(t)], t.id), []).append(v)
        elif isinstance(t, (ast.Tuple, ast.List)):
            for x in t.elts:
                self._ligar(x, v)
        elif isinstance(t, (ast.Attribute, ast.Subscript)):
            k = self.raiz(t)
            if k is not None:
                self.ligaduras.setdefault(k, []).append(v)

    def _base_de_la_stdlib(self, b):
        """La clase de la biblioteca estándar de la que hereda, importada, o None."""
        partes = []
        while isinstance(b, ast.Attribute):
            partes.insert(0, b.attr)
            b = b.value
        if not isinstance(b, ast.Name) or b.id not in self.del_stdlib:
            return None
        ruta = self.del_stdlib[b.id].split(".") + partes
        for corte in range(len(ruta) - 1, 0, -1):
            try:
                obj = _importlib.import_module(".".join(ruta[:corte]))
                for a in ruta[corte:]:
                    obj = getattr(obj, a)
                return obj if isinstance(obj, type) else None
            except Exception:
                continue
        return None

    def _ligar_todo(self):
        for n in ast.walk(self.arbol):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    self._ligar(t, n.value)
            elif isinstance(n, (ast.AnnAssign, ast.AugAssign)) and n.value is not None:
                self._ligar(n.target, n.value)
            elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
                self._ligar(n.target, n.iter)
            elif isinstance(n, (ast.With, ast.AsyncWith)):
                for it in n.items:
                    if it.optional_vars is not None:
                        self._ligar(it.optional_vars, it.context_expr)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                    and n.func.attr in _MUTADORES:
                k = self.raiz(n.func.value)
                if k is not None:
                    for a in list(n.args) + [kw.value for kw in n.keywords]:
                        self.ligaduras.setdefault(k, []).append(a)
            if isinstance(n, ast.Call):
                destino = self._funcion_llamada(n)
                if destino is not None:
                    f, saltar = destino
                    params = f.args.args[saltar:]
                    for p, a in zip(params, n.args):
                        self.ligaduras.setdefault((id(f), p.arg), []).append(a)
                    por_nombre = {p.arg: p for p in f.args.args + f.args.kwonlyargs}
                    for kw in n.keywords:
                        if kw.arg in por_nombre:
                            self.ligaduras.setdefault((id(f), kw.arg), []).append(kw.value)
        for f in list(self.funciones.values()) + list(self.metodos.values()):
            args = f.args.args + f.args.kwonlyargs
            for p, d in zip(f.args.args[len(f.args.args) - len(f.args.defaults):], f.args.defaults):
                self.ligaduras.setdefault((id(f), p.arg), []).append(d)
            for p, d in zip(f.args.kwonlyargs, f.args.kw_defaults):
                if d is not None:
                    self.ligaduras.setdefault((id(f), p.arg), []).append(d)
        # Lo que la biblioteca estándar le pasa a un método que el test sobrescribe: los
        # atributos del DOM que `HTMLParser` le da a `handle_starttag`, por ejemplo.
        for c in self.clases.values():
            bases = [self._base_de_la_stdlib(b) for b in c.bases]
            for f in c.body:
                if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and any(b is not None and hasattr(b, f.name) for b in bases):
                    for p in f.args.args[1:] + f.args.kwonlyargs:
                        self.fijos.add((id(f), p.arg))

    def _funcion_llamada(self, n):
        """La función del test a la que llama `n` y cuántos parámetros saltear (el `self`)."""
        if isinstance(n.func, ast.Name) and n.func.id in self.funciones:
            return self.funciones[n.func.id], 0
        # `Envoltorio(dato)`: lo que recibe el `__init__` de una clase del test (G2 de Qwen).
        if isinstance(n.func, ast.Name) and (n.func.id, "__init__") in self.metodos:
            return self.metodos[(n.func.id, "__init__")], 1
        if isinstance(n.func, ast.Attribute):
            c = self.clase_de(n.func.value)
            if c and (c, n.func.attr) in self.metodos:
                return self.metodos[(c, n.func.attr)], 1
        return None

    # ── procedencia ──────────────────────────────────────────────────────────────────────
    def _resolver(self):
        self.internos, self.sucios, self.funciones_sucias = set(self.fijos), set(), set()
        self.optimista = True
        cambio = True
        while cambio:
            antes = len(self.internos)
            for k, vals in self.ligaduras.items():
                if k not in self.internos and any(self.interno(v) for v in vals):
                    self.internos.add(k)
            cambio = len(self.internos) != antes
        self.optimista = False
        cambio = True
        while cambio:
            antes = (len(self.sucios), len(self.funciones_sucias))
            for k, vals in self.ligaduras.items():
                if k not in self.fijos and k not in self.sucios \
                        and not all(self.interno(v) for v in vals):
                    self.sucios.add(k)
            for f in list(self.funciones.values()) + list(self.metodos.values()):
                if id(f) not in self.funciones_sucias and not all(
                        r.value is None or self.interno(r.value) for r in self._retornos(f)):
                    self.funciones_sucias.add(id(f))
            cambio = (len(self.sucios), len(self.funciones_sucias)) != antes

    def _retornos(self, f):
        return [r for r in ast.walk(f) if isinstance(r, ast.Return) and self.ambito[id(r)] == id(f)]

    def _clave_interna(self, k):
        return k is not None and k in self.internos and k not in self.sucios

    def _devuelve_interno(self, f):
        if not self.optimista:
            return id(f) not in self.funciones_sucias
        if id(f) in self._en_curso:
            return True
        self._en_curso.add(id(f))
        try:
            return all(r.value is None or self.interno(r.value) for r in self._retornos(f))
        finally:
            self._en_curso.discard(id(f))

    def interno(self, e, _prof=0):
        """¿El valor lo armó el test (o se lo dio la biblioteca estándar a un método suyo)?"""
        if _prof > 60:
            return False
        r = lambda x: self.interno(x, _prof + 1)
        if isinstance(e, (ast.Constant, ast.JoinedStr, ast.Lambda)):
            return True
        if isinstance(e, ast.Dict):
            return all(r(v) for v in e.values)
        if isinstance(e, (ast.List, ast.Tuple, ast.Set)):
            return all(r(x) for x in e.elts)
        if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            return r(e.elt)
        if isinstance(e, ast.DictComp):
            return r(e.value)
        if isinstance(e, ast.Starred):
            return r(e.value)
        if isinstance(e, ast.Name):
            if self.clase_de(e):
                return True
            k = self._clave_nombre(e)
            if k is None:
                return e.id in self.funciones or e.id in self.clases
            return self._clave_interna(k)
        if isinstance(e, ast.Attribute):
            c = self.clase_de(e.value)
            if c:
                return self._clave_interna(("attr", c, e.attr)) or (c, e.attr) in self.metodos
            return r(e.value)
        if isinstance(e, ast.Subscript):
            return r(e.value)
        if isinstance(e, (ast.BinOp,)):
            return r(e.left) and r(e.right)
        if isinstance(e, ast.BoolOp):
            return all(r(x) for x in e.values)
        if isinstance(e, ast.UnaryOp):
            return r(e.operand)
        if isinstance(e, ast.IfExp):
            return r(e.body) and r(e.orelse)
        if isinstance(e, ast.Compare):
            return True
        if isinstance(e, ast.Await):
            return r(e.value)
        if isinstance(e, ast.Call):
            args = list(e.args) + [kw.value for kw in e.keywords]
            if isinstance(e.func, ast.Name):
                if e.func.id in self.clases:
                    return True
                if e.func.id in self.funciones:
                    return self._devuelve_interno(self.funciones[e.func.id])
                if e.func.id in _CONSTRUCTORES and self._clave_nombre(e.func) is None:
                    return all(r(a) for a in args)
                return False
            if isinstance(e.func, ast.Attribute):
                destino = self._funcion_llamada(e)
                if destino is not None:
                    return self._devuelve_interno(destino[0])
                return r(e.func.value) and all(r(a) for a in args)
        return False

    def es_de_la_frontera(self, func):
        """¿Llamar a esto es entregarle algo a la implementación? Lo del test, los builtins y
        la biblioteca estándar no; un import de otra cosa, o un nombre que el test no define
        ni importa, sí."""
        while isinstance(func, (ast.Attribute, ast.Subscript, ast.Call)):
            func = func.func if isinstance(func, ast.Call) else func.value
        # `''.join(...)`, `[].append(...)`: un método de un valor que escribió el test.
        if not isinstance(func, ast.Name):
            return not self.interno(func)
        if func.id in self.del_stdlib or func.id in self.funciones or func.id in self.clases:
            return False
        k = self._clave_nombre(func)
        if k is not None:
            return any(self._deriva_de_la_frontera(v) for v in self.ligaduras.get(k, []))
        if self.clase_de(func):
            return False
        return func.id not in _BUILTINS

    def _deriva_de_la_frontera(self, v, _prof=0):
        if _prof > 20:
            return True
        while isinstance(v, (ast.Attribute, ast.Subscript, ast.Call)):
            v = v.func if isinstance(v, ast.Call) else v.value
        if not isinstance(v, ast.Name):
            return False
        if v.id in self.importados:
            return True
        if v.id in self.del_stdlib or v.id in self.funciones or v.id in self.clases \
                or v.id in _BUILTINS:
            return False
        k = self._clave_nombre(v)
        return k is not None and any(self._deriva_de_la_frontera(x, _prof + 1)
                                     for x in self.ligaduras.get(k, []))

    def literales(self, e, vistos=None):
        """Los dicts literales que pueden SER `e`, no los que `e` usa para calcularse.

        Sólo por donde pasa el objeto mismo: un nombre y sus ligaduras, un elemento de un
        contenedor, una comprensión, una rama, lo que devuelve una función del test, una copia
        (`dict(x)`). `_normalizar(campo["name"])` es un texto sacado del dict, y seguirlo hasta
        el formulario entero acusaba la estructura del parser (T04, primera medición)."""
        vistos = set() if vistos is None else vistos
        r = lambda x: self.literales(x, vistos)
        if isinstance(e, ast.Dict):
            return [e] + [d for v in e.values for d in r(v)]
        if isinstance(e, (ast.List, ast.Tuple, ast.Set)):
            return [d for x in e.elts for d in r(x)]
        if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            return r(e.elt)
        if isinstance(e, ast.DictComp):
            return r(e.value)
        # `d["k"]` es el VALOR de esa clave, no el dict: de cada dict que puede ser `d`, lo que
        # tiene bajo `k`. Un índice que no es un texto fijo es un elemento: cualquiera.
        if isinstance(e, ast.Subscript) and isinstance(e.slice, ast.Constant) \
                and isinstance(e.slice.value, str):
            return [d for base in r(e.value)
                    for k, v in zip(base.keys, base.values)
                    if isinstance(k, ast.Constant) and k.value == e.slice.value
                    for d in r(v)]
        if isinstance(e, (ast.Subscript, ast.Starred, ast.Await)):
            return r(e.value)
        if isinstance(e, ast.IfExp):
            return r(e.body) + r(e.orelse)
        if isinstance(e, ast.BoolOp):
            return [d for x in e.values for d in r(x)]
        k = None
        if isinstance(e, ast.Name):
            k = self._clave_nombre(e)
        elif isinstance(e, ast.Attribute) and self.clase_de(e.value):
            k = ("attr", self.clase_de(e.value), e.attr)
        if k is not None:
            if k in vistos:
                return []
            vistos.add(k)
            return [d for v in self.ligaduras.get(k, []) for d in r(v)]
        if isinstance(e, ast.Call):
            destino = self._funcion_llamada(e)
            if destino is not None:
                if ("fn", id(destino[0])) in vistos:
                    return []
                vistos.add(("fn", id(destino[0])))
                return [d for ret in self._retornos(destino[0]) if ret.value is not None
                        for d in r(ret.value)]
            if isinstance(e.func, ast.Name) and e.func.id in _CONSTRUCTORES:
                return [d for a in e.args for d in r(a)]
        return []


class ClavesPropias:
    """¿La clave que se lee la ESCRIBIÓ el test, en un dict que NACIÓ en el test?

    `Procedencia` mira de dónde viene el valor. Un ayudante que guarda lo que responde la
    implementación —`capturado = {}` y `capturado["status"] = status` en el `start_response`, o
    `return {"status": r.status, "cuerpo": r.read()}`— junta valores de afuera bajo claves que
    eligió él: la implementación no las conoce. Medido el 2026-12-27 en turnos T03: se rechazó un
    test correcto por `headers` y `status`.

    Si el dict se le entrega a lo que se prueba, o se usa de una forma que no se reconoce, deja de
    ser sólo del test y la clave cuenta: falla hacia el rojo."""

    _LECTORES = {"get", "clear", "pop", "keys", "values", "items", "copy", "update", "setdefault"}

    def __init__(self, arbol, procedencia):
        self.p = procedencia
        self.padre_de_ambito, self.asignados, self.otros, self.usos = {}, {}, set(), {}
        padre = {id(h): n for n in ast.walk(arbol) for h in ast.iter_child_nodes(n)}
        funciones = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
        amb = self.p.ambito
        for x in ast.walk(arbol):
            if isinstance(x, funciones):
                self.padre_de_ambito[id(x)] = amb[id(padre[id(x)])] if id(x) in padre else 0
                a = x.args
                for arg in a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
                    if arg is not None:
                        self.otros.add((id(x), arg.arg))
            elif isinstance(x, (ast.Global, ast.Nonlocal)):
                self.otros |= {(amb[id(x)], n) for n in x.names}
            elif isinstance(x, ast.Name) and not isinstance(x.ctx, ast.Load):
                k, sube = (amb[id(x)], x.id), padre[id(x)]
                if isinstance(sube, ast.Assign) or (isinstance(sube, ast.AnnAssign) and sube.value):
                    self.asignados.setdefault(k, []).append(sube.value)
                else:
                    self.otros.add(k)
        self.escritas = {}
        for x in ast.walk(arbol):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load):
                k, sube = self._duenio(x), padre[id(x)]
                self.usos.setdefault(k, []).append((x, sube, padre))
                if isinstance(sube, ast.Subscript) and sube.value is x \
                        and isinstance(sube.ctx, ast.Store) and isinstance(sube.slice, ast.Constant):
                    self.escritas.setdefault(k, set()).add(sube.slice.value)

    def _duenio(self, n):
        """El ámbito que liga el nombre: el propio o el que lo encierra, como en Python."""
        amb = self.p.ambito[id(n)]
        while True:
            k = (amb, n.id)
            if k in self.asignados or k in self.otros or amb == 0:
                return k
            amb = self.padre_de_ambito.get(amb, 0)

    def _queda_en_el_test(self, k):
        for x, sube, padre in self.usos.get(k, []):
            if isinstance(sube, ast.Subscript) and sube.value is x:
                continue
            if isinstance(sube, ast.Attribute) and sube.attr in self._LECTORES:
                continue
            if isinstance(sube, (ast.Return, ast.Compare)):
                continue
            if isinstance(sube, ast.Call) and x in sube.args \
                    and not self.p.es_de_la_frontera(sube.func):
                continue
            return False
        return True

    def es_propia(self, e, clave, _prof=0):
        """¿`clave` la escribió el test en todos los dicts que pueden ser `e`?"""
        if _prof > 20:
            return False
        if isinstance(e, ast.Dict):
            return any(isinstance(c, ast.Constant) and c.value == clave for c in e.keys)
        if isinstance(e, ast.Call):
            destino = self.p._funcion_llamada(e)
            retornos = self.p._retornos(destino[0]) if destino else []
            return bool(retornos) and all(
                r.value is not None and self.es_propia(r.value, clave, _prof + 1) for r in retornos)
        if isinstance(e, ast.Name):
            k = self._duenio(e)
            valores = self.asignados.get(k, [])
            if not valores or k in self.otros or not self._queda_en_el_test(k):
                return False
            if clave in self.escritas.get(k, ()) and all(
                    isinstance(v, ast.Dict) or (isinstance(v, ast.Call) and not v.args
                                                and _nombre(v.func) == "dict") for v in valores):
                return True
            return all(self.es_propia(v, clave, _prof + 1) for v in valores)
        return False


def _comparaciones(arbol):
    """Los grupos de operandos que el test compara: `a == b`, `assert a`, `self.assertX(a, b)`."""
    for n in ast.walk(arbol):
        if isinstance(n, ast.Compare):
            yield [n.left, *n.comparators]
        elif isinstance(n, ast.Call) and _nombre(n.func).startswith("assert"):
            # El receptor también: `m.assert_called_with(d)` compara `d` con lo que la
            # implementación le pasó al mock; en `self.assertEqual(a, b)` el receptor es del test.
            receptor = [n.func.value] if isinstance(n.func, ast.Attribute) else []
            yield receptor + list(n.args[:2])


def claves_que_obliga(texto):
    try:
        arbol = ast.parse(texto)
    except SyntaxError:
        return set()
    p = Procedencia(arbol)
    exentos = accesos_a_claves_que_arma_el_test(arbol)
    propias = ClavesPropias(arbol, p)
    claves = set()
    # 1. Lo que el test LEE de algo que no armó.
    for n in ast.walk(arbol):
        if id(n) in exentos:
            continue
        if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) \
                and isinstance(n.slice.value, str) and not p.interno(n.value) \
                and not propias.es_propia(n.value, n.slice.value):
            claves.add(n.slice.value)
        # NO se usa `assert "clave" in algo`: ese `algo` puede ser un set, una lista o
        # cualquier colección (T06b, 2026-10-25: nombres de módulo, no claves).
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get" and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) \
                and not p.interno(n.func.value) \
                and not propias.es_propia(n.func.value, n.args[0].value):
            claves.add(n.args[0].value)
    # 2. Los dicts que el test arma y que CRUZAN la frontera. El caso que motivó todo (T20):
    # el test construye el dict que espera y lo compara con lo que devuelve la implementación.
    comparados, pasados, asignados = set(), set(), set()
    for grupo in _comparaciones(arbol):
        if any(not p.interno(x) for x in grupo):
            for x in grupo:
                if p.interno(x):
                    comparados |= {id(d) for d in p.literales(x)}
    por_id = {id(d): d for d in ast.walk(arbol) if isinstance(d, ast.Dict)}
    for n in ast.walk(arbol):
        # Un `assert*` compara, no entrega: si contara como pasado, la ida y vuelta eximía
        # el dict que se espera.
        if isinstance(n, ast.Call) and not _nombre(n.func).startswith("assert") \
                and p.es_de_la_frontera(n.func) and p._funcion_llamada(n) is None:
            for a in list(n.args) + [kw.value for kw in n.keywords]:
                pasados |= {id(d) for d in p.literales(a)}
        # Lo que se le asigna a un objeto de afuera: `cursor.fetchall.return_value = [...]`,
        # las filas que el SQL de la implementación tiene que devolver (el test envenenado de
        # T28 clavaba `categoria` así).
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, (ast.Attribute, ast.Subscript)) and not p.interno(t.value):
                    asignados |= {id(d) for d in p.literales(n.value)}
    # Ida y vuelta: se le pasa a la implementación Y se lo compara con lo que devuelve. Las
    # claves las puso el test; la implementación no tiene que conocerlas (genericidad m4).
    for i in (comparados | pasados | asignados) - (comparados & pasados):
        for k in por_id[i].keys:
            if isinstance(k, ast.Constant) and isinstance(k.value, str):
                claves.add(k.value)
    # Lo que el test le DA a la implementación como dato no es una clave que ella tenga que
    # conocer: `registrar_gasto(100.0, "comida")` y después `{"comida": 150.0}` es el total por
    # categoría de las categorías que el test mismo cargó. Medido el 2026-12-26 en usuario-1
    # (T02): el cruce rechazó dos veces, hasta el punto muerto, un test correcto por las claves
    # `comida` y `transporte`. Sólo los valores: una CLAVE de un dict que se pasa sigue siendo
    # la ida y vuelta de arriba. Límite: un dato que llega por una variable (un `for` sobre una
    # lista de categorías) no se sigue.
    # Sólo las llamadas a lo que el test IMPORTÓ (`f(...)`, `modulo.f(...)`): `algo.get("k")`
    # también cruza la frontera, pero lee una clave, no entrega un dato.
    importados = {(a.asname or a.name).split(".")[0] for i in ast.walk(arbol)
                  if isinstance(i, (ast.Import, ast.ImportFrom)) for a in i.names}

    def llama_a_lo_importado(f):
        return (isinstance(f, ast.Name) and f.id in importados) or (
            isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)
            and f.value.id in importados)

    datos = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and not _nombre(n.func).startswith("assert") \
                and llama_a_lo_importado(n.func) and p.es_de_la_frontera(n.func) \
                and p._funcion_llamada(n) is None:
            claves_de_dicts = {id(k) for a in ast.walk(n) if isinstance(a, ast.Dict)
                               for k in a.keys if k is not None}
            for a in list(n.args) + [kw.value for kw in n.keywords]:
                for c in ast.walk(a):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) \
                            and id(c) not in claves_de_dicts:
                        datos.add(c.value)
    # Sólo las que PARECEN claves de un contrato: identificadores, no rutas ni frases.
    return {c for c in claves - datos if re.fullmatch(r"[a-z][a-z0-9_]{2,}", c)}


def columnas_del_esquema(proyecto):
    """Las columnas que crean las migraciones, por la interfaz que `coherencia.py` ya expone.

    `coherencia.py --columnas` existe desde el 2026-10-24 y las imprime por tabla. Mi primera
    versión recortaba su árbol sintáctico para reusar la función sin ejecutar el módulo:
    frágil, y además devolvía un set vacío envuelto en `except Exception` — o sea FALLANDO
    ABIERTO, que es el defecto que este método viene cerrando todo el día. Con cero columnas
    leídas, este chequeo marcaba `anuncio_id`, que SÍ es columna de `mensajes`.

    Devuelve None cuando no pudo leer el esquema, y el llamador no afirma nada: un chequeo
    que cruza tres fuentes y perdió una no puede dar un veredicto.
    """
    aqui = pathlib.Path(__file__).resolve().parent
    r = subprocess.run([sys.executable, str(aqui / "coherencia.py"), "--columnas"],
                       cwd=proyecto, capture_output=True, text=True,
                       env={**os.environ, "PROYECTO": "."})
    if r.returncode != 0:
        return None            # no se pudo leer: el llamador no afirma nada
    cols = set()
    for linea in r.stdout.split("\n"):
        if ":" not in linea:
            continue
        cols.update(c.strip() for c in linea.split(":", 1)[1].split(",") if c.strip())
    # CERO columnas no es «no pude leer»: es un proyecto sin base de datos, y ahí ninguna
    # clave puede ser columna, así que todas las no declaradas las inventó el test. El rc de
    # `coherencia.py` ya distingue los dos casos y `cols or None` los confundía — con eso el
    # chequeo quedaba inútil en cualquier proyecto sin SQL, que son la mayoría. Medido el
    # 2026-10-25 corriéndolo en un proyecto nuevo sin migraciones: decía «no pude leer las
    # columnas del esquema» y no afirmaba nada sobre un test con tres defectos.
    return cols


# Con sangría también (G2 de Ultra): una línea «Depende de» que no se quita haría heredar.
DEPENDE = re.compile(r"^[ \t>*-]*\*\*Depende de:\*\*.*$", re.M)
ID_TAREA = re.compile(r"\bT\d+[a-z]*\b")


def enunciado_con_lo_que_hereda(tarea):
    """El texto de la tarea y el de las tareas que su texto NOMBRA, con la misma regla.

    Medido el 2026-12-13 en la tanda 10 (ola 1, brazo UU): T07a dice «Todo lo de T06a sigue
    valiendo», y su test arma avisos con `titulo`, `descripcion`, `precio_centavos` y
    `foto_url`. Las cuatro las declara T06a, pero este chequeo leía sólo el enunciado propio,
    y como el proyecto crea su tabla en Python y no en una migración, tampoco eran columna.
    Dos rechazos y punto muerto sobre un test correcto.

    Cuenta lo que el enunciado nombra en su TEXTO, no la línea «**Depende de:**». Seguir
    todas las dependencias es más ancho que el defecto: T21 de clasificados depende de T20,
    que nombra `message_id` sólo como parámetro de `get_message`, y su test obliga esa clave
    en un dict que ningún enunciado declara —hallazgo verificado a mano que se perdía—.
    Depender de una tarea no es heredar su contrato; decir «lo de T06a sigue valiendo», sí.
    """
    vistos, textos, pendientes = set(), [], [tarea]
    while pendientes:
        t = pendientes.pop()
        if t in vistos or not t.is_file():
            continue
        vistos.add(t)
        texto = t.read_text()
        textos.append(texto)
        propio = ID_TAREA.match(t.name)
        for ident in sorted(set(ID_TAREA.findall(DEPENDE.sub("", texto)))):
            if propio and ident == propio.group(0):
                continue
            pendientes.extend(sorted(t.parent.glob(f"{ident}-*.md")))
    return "\n".join(textos)


def main(ruta_test, ruta_tarea, proyecto="."):
    test = pathlib.Path(ruta_test)
    tarea = pathlib.Path(ruta_tarea)
    # Un archivo que no está NO es «nada que marcar»: es que no se pudo cruzar, y devolver 0
    # sería decir que el contrato está declarado sin haberlo mirado. Medido: con la ruta de la
    # tarea mal armada —lo más fácil de romper al enganchar esto en otro script— el chequeo
    # devolvía 0 y nadie se enteraba. Es el defecto que este método viene cerrando todo el
    # día, y éste es el último chequeo que escribí hoy.
    faltan = [str(f) for f in (test, tarea) if not f.exists()]
    if faltan:
        print("  ⊘ no pude cruzar el contrato: no encuentro " + ", ".join(faltan))
        print("     Sin el test o sin el enunciado, este chequeo no afirma nada.")
        return 2
    claves = claves_que_obliga(test.read_text())
    if not claves:
        return 0
    enunciado = sin_tildes(enunciado_con_lo_que_hereda(tarea))
    # Nombradas en el enunciado, en cualquier parte: entre backticks, en una firma, en prosa.
    # No se exige una forma porque lo que se mide es si la PALABRA está, no cómo se escribió.
    columnas = columnas_del_esquema(proyecto)
    if columnas is None:
        print("  ⊘ no pude leer las columnas del esquema: este chequeo cruza el test, el")
        print("     enunciado y el esquema, y sin una de las tres no afirma nada.")
        return 2
    # Sin distinguir mayúsculas, por la misma razón que sin tildes: se mide la PALABRA. El
    # extractor sólo toma claves en minúscula, y un enunciado escribe «responde 303 con
    # `Location: /`» como se escribe una cabecera. Medido el 2026-12-24 en clasificados-v2,
    # T04: el test leía `headers["location"]` —las cabeceras HTTP no distinguen mayúsculas—
    # y se rechazó dos veces, hasta el punto muerto, por una clave que el contrato declara.
    inventadas = sorted(c for c in claves
                        if not re.search(rf"\b{re.escape(c)}\b", enunciado, re.I)
                        and c not in columnas)
    if not inventadas:
        return 0
    print(f"  ✗ el test obliga {len(inventadas)} clave(s) que no declara el enunciado"
          f" ni son columna de ninguna tabla:")
    print("     " + ", ".join(inventadas[:12]))
    print("     El contrato lo está inventando el test, y una vez aceptado lo obliga para")
    print("     siempre: toda implementación tiene que adivinar ese mapeo exacto. Lo declara")
    print(f"     el enunciado ({tarea.name}, o una tarea que nombra), no el que escribe el test.")
    return 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]) if len(sys.argv) > 2 else 0)
