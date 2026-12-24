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


def nodos_internos_del_test(arbol):
    """Los nodos cuyas claves son datos del propio test y no un contrato de la tarea.

    Medido el 2026-12-02 en T07 del piloto de catálogo: el chequeo acusó `href`, `name`,
    `value` y `poll_interval`, y ninguna la obligaba el test a la implementación. Las tres
    primeras eran atributos del DOM que lee el `HTMLParser` del propio test
    (`attrs.get("href")`); la cuarta, un argumento de `serve_forever` pasado como
    `threading.Thread(..., kwargs={"poll_interval": 0.01})`. El rojo mandó a reescribir un
    parser correcto y costó una intervención.

    Se excluyen por FORMA, no por nombre: todo lo que está dentro de una clase que hereda de
    `HTMLParser`, y el diccionario literal que se entrega como argumentos con nombre —el
    valor de `kwargs=` o un `**{...}`—, cuyas claves son nombres de parámetro. Una lista de
    nombres de atributos HTML dejaría pasar un `name` o un `value` que sí sea de producto.
    """
    internos = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.ClassDef) and any(
                (getattr(b, "id", None) or getattr(b, "attr", "")) == "HTMLParser"
                for b in n.bases):
            internos.update(id(h) for h in ast.walk(n))
        if isinstance(n, ast.Call):
            for k in n.keywords:
                if (k.arg in (None, "kwargs")) and isinstance(k.value, ast.Dict):
                    internos.add(id(k.value))
            # T36. El diccionario que se codifica como formulario es lo que el test le MANDA
            # al servidor, no una clave que la implementación tenga que devolver. Medido el
            # 2026-12-05 en la tanda 6 del banco: el enunciado v2 de T04 dice que los campos
            # de más se ignoran, Luna y super escribieron el test correcto
            # —`urlencode({..., "campo_extra": "x"})` y esperar 303— y este chequeo lo rechazó
            # tres veces como contrato inventado. Lo que se pierde, un test que manda un campo
            # no declarado y espera un rechazo, tampoco se atrapaba antes: el de mini en la
            # tanda 4 armó el cuerpo como texto (`extra=sobra`) y pasó.
            if (getattr(n.func, "id", None) or getattr(n.func, "attr", "")) == "urlencode":
                internos.update(id(a) for a in n.args if isinstance(a, ast.Dict))
    # IDA Y VUELTA. Un dict que el test le DA a la implementación y después compara con lo que
    # vuelve no obliga claves: la implementación no tiene que conocerlas. Medido el
    # 2026-12-13 en la genericidad m4 (ola 1, T01): `datos = {"otra_cosa": 123}`,
    # `escribir(ruta, datos)`, `assertEqual(guardado, datos)` —«escribir no valida, escribe lo
    # que reciba»— y el chequeo lo acusó dos veces hasta el punto muerto. Sólo con las dos
    # condiciones: pasado como argumento Y comparado. Un dict sólo comparado es la salida que
    # se exige (T20); uno sólo pasado es la entrada que la implementación lee (los avisos de
    # `pagina_avisos`); el `return_value` de un mock no es un argumento.
    literales = {}
    for n in ast.walk(arbol):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Dict) \
                and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            literales.setdefault(n.targets[0].id, []).append(n.value)
    pasados, comparados = set(), set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call):
            nombre = getattr(n.func, "id", None) or getattr(n.func, "attr", "")
            args = list(n.args) + [k.value for k in n.keywords]
            nombres = {a.id for a in args if isinstance(a, ast.Name)}
            if nombre.startswith("assert"):
                comparados |= nombres
            else:
                pasados |= nombres
        if isinstance(n, ast.Compare):
            for lado in [n.left, *n.comparators]:
                if isinstance(lado, ast.Name):
                    comparados.add(lado.id)
    for v in pasados & comparados:
        internos.update(id(d) for d in literales.get(v, []))
    return internos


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


# Claves de acceso a un dict en el test: `x["clave"]`, y las que se afirman presentes.
def accesos_a_lo_que_arma_el_parser(arbol):
    """Los accesos `x["k"]` / `x.get("k")` sobre lo que armó un `HTMLParser` del propio test.

    Medido el 2026-12-24 en T04 de clasificados-v2: el parser del test junta cada formulario
    en `{"action": …, "campos": [], "etiquetas": {}}`, una función de módulo devuelve
    `f.forms` y otra, FUERA de la clase, lee `form["etiquetas"]`. La exclusión de
    `nodos_internos_del_test` cubre lo que pasa adentro de la clase, y el acceso de afuera se
    acusó como contrato inventado hasta el punto muerto.

    Por NODO y no por nombre de clave (G2 de Qwen sobre la primera versión): el mismo parser
    arma `{"name", "id", "placeholder"}`, y eximir `id` en todo el archivo dejaba pasar un
    `resultado["id"]` sobre lo que devuelve la implementación. Se sigue el dato: los atributos
    que el parser se asigna (`self.forms`), lo que se liga desde ahí por asignación o `for`,
    los parámetros que lo reciben y las funciones que lo devuelven, cada nombre dentro de su
    función. Lo que no se sigue —un `dict(...)`, un alias de la clase base— se sigue acusando:
    falla hacia el rojo, que es el lado que se ve."""
    # Segundo G2 de Qwen, cuatro falsos verdes cerrados hacia el rojo: el atributo cuenta sólo
    # sobre una INSTANCIA del parser (no cualquier `algo.forms`); un nombre que en su función
    # también recibe otra cosa no se exime; una función cuenta sólo si TODOS sus `return` dan
    # dato del parser; y en `a, b = x, y` cada nombre se liga con su par.
    clases, atributos = set(), set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.ClassDef) and any(
                (getattr(b, "id", None) or getattr(b, "attr", "")) == "HTMLParser"
                for b in n.bases):
            clases.add(n.name)
            for a in ast.walk(n):
                if isinstance(a, (ast.Assign, ast.AnnAssign)):
                    for t in (a.targets if isinstance(a, ast.Assign) else [a.target]):
                        if isinstance(t, ast.Attribute) and getattr(t.value, "id", "") == "self":
                            atributos.add(t.attr)
    if not atributos:
        return set()
    funciones = {f.name: f for f in arbol.body
                 if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    ambito = {}
    for f in ast.walk(arbol):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for x in ast.walk(f):
                ambito[id(x)] = id(f)
    for x in ast.walk(arbol):
        ambito.setdefault(id(x), 0)
    retornos = {nombre: [r for r in ast.walk(f) if isinstance(r, ast.Return)
                         and ambito[id(r)] == id(f)] for nombre, f in funciones.items()}
    instancias, nombres, que_devuelven, sucios = set(), set(), set(), set()

    def es_instancia(e):
        if isinstance(e, ast.Name):
            return (ambito[id(e)], e.id) in instancias
        return isinstance(e, ast.Call) and getattr(e.func, "id", None) in clases

    def marcado(e):
        if isinstance(e, ast.Name):
            clave = (ambito[id(e)], e.id)
            return clave in nombres and clave not in sucios
        if isinstance(e, ast.Attribute):
            return (e.attr in atributos and es_instancia(e.value)) or marcado(e.value)
        if isinstance(e, ast.Subscript):
            return marcado(e.value)
        # `[f for f in _formularios(p) if …]`: el elemento quedó ligado por el `for` de adentro.
        if isinstance(e, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            return marcado(e.elt)
        if isinstance(e, ast.Call):
            if isinstance(e.func, ast.Name):
                return e.func.id in que_devuelven
            if isinstance(e.func, ast.Attribute) and e.func.attr in ("get", "items", "values", "copy"):
                return marcado(e.func.value)
        return False

    def pares(t, v):
        if isinstance(t, (ast.Tuple, ast.List)) and isinstance(v, (ast.Tuple, ast.List)) \
                and len(t.elts) == len(v.elts):
            for a, b in zip(t.elts, v.elts):
                yield from pares(a, b)
        else:
            yield t, v

    # Iterar una colección marcada da elementos marcados: el `for` se liga con su `iter`.
    def ligaduras():
        for n in ast.walk(arbol):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    yield from pares(t, n.value)
            elif isinstance(n, (ast.For, ast.comprehension)):
                yield n.target, n.iter

    def argumentos():
        for n in ast.walk(arbol):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)                     and n.func.id in funciones:
                params = funciones[n.func.id].args.args
                for k, a in enumerate(n.args):
                    if k < len(params):
                        yield (id(funciones[n.func.id]), params[k].arg), a

    def nombres_de(t):
        return {(ambito[id(t)], x.id) for x in ast.walk(t) if isinstance(x, ast.Name)}

    for t, v in ligaduras():
        if isinstance(t, ast.Name) and es_instancia(v):
            instancias.add((ambito[id(t)], t.id))
    # Primero el punto fijo OPTIMISTA, que sólo agrega: termina porque todo crece y está
    # acotado. Los «sucios» se calculan una vez al final, con el estado ya quieto; calcularlos
    # en cada vuelta condenaba a un nombre que todavía no se había podido marcar.
    cambio = True
    while cambio:
        antes = (len(nombres), len(que_devuelven))
        for t, v in ligaduras():
            if marcado(v):
                nombres |= nombres_de(t)
        for clave, a in argumentos():
            if marcado(a):
                nombres.add(clave)
        for nombre, rs in retornos.items():
            if rs and all(r.value is not None and marcado(r.value) for r in rs):
                que_devuelven.add(nombre)
        cambio = (len(nombres), len(que_devuelven)) != antes
    for t, v in ligaduras():
        if not marcado(v):
            sucios |= nombres_de(t)
    for clave, a in argumentos():
        if not marcado(a):
            sucios.add(clave)
    eximidos = set()
    for n in ast.walk(arbol):
        if isinstance(n, ast.Subscript) and marcado(n.value):
            eximidos.add(id(n))
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get" \
                and marcado(n.func.value):
            eximidos.add(id(n))
    return eximidos


def claves_que_obliga(texto):
    try:
        arbol = ast.parse(texto)
    except SyntaxError:
        return set()
    claves = set()
    internos = nodos_internos_del_test(arbol) | accesos_a_claves_que_arma_el_test(arbol) \
        | accesos_a_lo_que_arma_el_parser(arbol)
    for n in ast.walk(arbol):
        if id(n) in internos:
            continue
        # `algo["clave"]`
        if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) \
                and isinstance(n.slice.value, str):
            claves.add(n.slice.value)
        # NO se usa `assert "clave" in algo`: ese `algo` puede ser un set, una lista o
        # cualquier colección, y entonces lo de la izquierda no es la clave de un contrato.
        # Medido el 2026-10-25: el test de T06b siembra módulos de prueba y afirma
        # `"prueba_router" in mod.app.state.routers_montados` — nombres de módulo, no claves,
        # y el chequeo los marcaba como contrato inventado. Se pierde algún `in` legítimo
        # sobre un dict, y es el precio de no morder al test honesto.
        # `.get("clave")`
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get" and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            claves.add(n.args[0].value)
        # Las claves de un DICCIONARIO LITERAL, que es la forma que de verdad usan estos
        # tests: construyen el dict que esperan —o el que el mock de `fetchall` devuelve— y
        # comparan. Mirando sólo los accesos `x["k"]`, el extractor no veía una sola clave en
        # el test de T20, que tiene diez. Y las del mock son las que CLAVAN los alias que el
        # SQL de la implementación tiene que devolver: el mismo mecanismo por el que el test
        # envenenado de T28 obligaba la columna `categoria`.
        if isinstance(n, ast.Dict):
            for k in n.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    claves.add(k.value)
    # Sólo las que PARECEN claves de un contrato: identificadores, no rutas ni frases.
    return {c for c in claves if re.fullmatch(r"[a-z][a-z0-9_]{2,}", c)}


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
ID_TAREA = re.compile(r"\bT\d+[a-z]?\b")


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
