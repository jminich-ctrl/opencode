#!/usr/bin/env python3
"""¿Los tests distinguen de verdad? Muta el código cambiado y exige que la suite lo note.

El paso 4 del gate revierte **todo** el cambio y pide que la suite falle. Eso atrapa el test
vacuo grosero y deja pasar el caso fino: una implementación con cinco condiciones donde los
tests verifican una. Mutar contesta la pregunta por pieza.

  BASE=HEAD~1 python3 scripts/mutar.py        # sale 0 si todos los mutantes mueren

Códigos: 0 mueren todos · 1 sobreviven · 3 sobreviven y hay líneas que la suite no ejecuta ·
2 no se pudo decidir (nada que mutar, tope inválido) · 4 la suite ya falla SIN mutar ·
5 mutar.py se cayó. El 4 es
propio porque no dice nada de los mutantes: compartía el 1 y el gate lo informaba como
«sobreviven mutantes», sin una sola línea viva (clasificados-v2, T04, 2026-12-25).

Las decisiones de diseño salen de los dos sistemas de mutación medidos a escala —el de
Google sobre 16,9 millones de mutantes en 10 lenguajes, y el estudio de acoplamiento a
fallas reales de FSE 2014— y no de lo que hacen las librerías de mutación de Python:

1. **Borrar una sentencia (SBR) es el operador principal.** Es el 68% de los mutantes de
   Google, está entre los tres más acoplados a fallas reales ("debería usarse siempre") y
   produce *menos* mutantes equivalentes. Las tres librerías de Python más usadas **no lo
   tienen**, o lo marcan experimental: es exactamente la prioridad al revés.
2. **Un mutante por línea, como máximo.** Medido: "en más del 90% de los casos, o todos los
   mutantes de una línea mueren, o ninguno". Generar cinco por línea es gastar cinco
   corridas de la suite para enterarse de lo mismo.
3. **Nodos áridos.** El 85% de los mutantes sin filtrar son improductivos —triviales o
   imposibles de testear con sentido— contra el ~3% que son equivalentes. El presupuesto va
   acá y no a un oráculo de equivalencia. Las heurísticas de abajo son las publicadas para
   Python: `__main__`, logging, `print`, chequeos de versión, excepciones de contrato,
   funciones cuyas hojas son todas `return`, y comparaciones contra `len()`, `0` o `None`
   —`len(x) == 0 → len(x) <= 0` es equivalente garantizado—.
4. **Sin ABS y sin UOI.** Google desactivó ABS en todos los lenguajes; UOI es el peor de los
   suyos en las dos dimensiones (74,5% productivo, 9,5% de supervivencia) y aporta el 18,5%
   del volumen. Reemplazo de constantes tampoco: es donde vive el ruido de `mutmut`.
5. **Sólo líneas cambiadas, y sólo del código de producto** (`CODIGO`, por defecto `src`).
   Mutar el repo entero cuesta horas; mutar las herramientas del método da ruido puro,
   porque no tienen suite y entonces todo sobrevive.

Nunca imprime un puntaje de mutación. Google se niega a calcularlo y tiene razón: lo que
sirve es **qué** mutante sobrevivió, no un porcentaje que se puede subir sin mejorar nada.
"""
import ast
import os
import pathlib
import signal
import re
import subprocess
import sys
import time
from contextlib import contextmanager

BASE = os.environ.get("BASE", "HEAD~1")
SUITE = os.environ.get("SUITE", "python3 -m unittest discover -s tests -t . -q")
LIMITE = int(os.environ.get("LIMITE", "40"))
# Sólo el código de producto. Mutar los scripts del método da ruido puro: no tienen suite,
# así que todo sobrevive y tapa la señal del código que sí importa.
# Uno o varios prefijos separados por coma: el contrato que `escribir-tests.sh` declara en su
# comentario desde siempre («un proyecto con back y front tiene dos») y que acá se leía como
# UN solo directorio. Con `CODIGO=backend/app,frontend/src` el `startswith` no matcheaba
# nunca, en ningún proyecto.
CODIGO = [c.strip().rstrip("/") for c in os.environ.get("CODIGO", "src").split(",") if c.strip()]
# Archivos explícitos, separados por espacios. `git diff --name-only` NO lista los archivos
# sin trackear, y una tarea que CREA su implementación —el caso más común— deja el archivo
# así: el filtro no veía nada y esto devolvía 2 («nada que mutar»). Es el mismo agujero que
# el paso 4 del gate ya documenta para su reversión, «archivos nuevos: nada que revertir».
# Con `ARCHIVOS` el llamador dice cuáles son y no se adivina del índice de git.
# Uno por línea; si no hay saltos de línea, separados por espacios (los llamadores viejos). Por
# línea es lo único que deja pasar una ruta con espacios (revisión G2 de Codex, 2026-12-12).
_ARCHIVOS = os.environ.get("ARCHIVOS", "")
ARCHIVOS = [a.strip() for a in (_ARCHIVOS.splitlines() if "\n" in _ARCHIVOS else _ARCHIVOS.split())
            if a.strip()]
# Cuántos sobrevivientes se listan: un número, o "todos" (lo que pide la auditoría).
DETALLE = os.environ.get("DETALLE", "10").strip() or "10"
# Los tests que YA PASABAN también matan mutantes. `SUITE` es la clase de la tarea; esto es un
# comando que imprime las fallas de TODA la suite, una por línea (en un proyecto del método,
# `bash scripts/correr-suite.sh --fallas-estricto`). Medido en la tanda 8 (ola 2, T06b, los dos brazos):
# el ejecutor reescribió la validación que T04 ya entregaba, `TestWebAvisos` la verifica y
# pasaba, pero el gate corría sólo `TestWebCatalogo`, y los mutantes de esas líneas «sobrevivían»
# porque nadie corría el test que los mata. Pre-registro:
# `experimentos/preregistro-mutacion-regresion.md`.
#
# Sólo se consulta para los sobrevivientes, y cuenta sólo una falla NUEVA contra la lista que se
# toma una vez sin mutar: en tests-first el tronco tiene tests de hermanas que fallan antes y
# después, y ésos no matan a nadie.
SUITE_REGRESION = os.environ.get("SUITE_REGRESION", "").strip()

# Heurísticas de aridez publicadas para Python, más las generales que aplican.
ARIDAS_NOMBRE = re.compile(r"^(log|print|debug|warn|error|info|trace)", re.I)
ARIDAS_TEXTO = re.compile(
    r"__main__|sys\.version_info|NotImplementedError|abstractmethod|"
    r"timeout|deadline|backoff|sleep|retry|\bflag", re.I)


def arido_simple(nodo, fuente_linea):
    """La función `expert` del algoritmo publicado: reglas a mano sobre un nodo simple.

    Improductivo = trivialmente equivalente, o detectable pero sin que agregar un test para
    él mejore la suite. Son heurísticas y no son sólidas, a propósito: el sistema medido
    reporta que las heurísticas *no* sólidas dieron las mejoras más importantes.
    """
    if ARIDAS_TEXTO.search(fuente_linea):
        return True
    # Logging y print: la regla con 99 de 100 aciertos en el muestreo publicado.
    if isinstance(nodo, ast.Call):
        nombre = getattr(nodo.func, "id", None) or getattr(nodo.func, "attr", "")
        objeto = getattr(getattr(nodo.func, "value", None), "id", "")
        if ARIDAS_NOMBRE.match(nombre or "") or "log" in objeto.lower():
            return True
    # Comparaciones contra len(), 0 o None: mutar el operador da un equivalente garantizado.
    if isinstance(nodo, ast.Compare):
        lados = [nodo.left] + list(nodo.comparators)
        for lado in lados:
            if isinstance(lado, ast.Call) and getattr(lado.func, "id", "") in ("len", "size"):
                return True
            if isinstance(lado, ast.Constant) and lado.value in (0, None, True, False):
                return True
    # Excepciones de contrato: cambiar el mensaje o la condición no mejora ninguna suite.
    if isinstance(nodo, ast.Raise):
        return True
    return False


def es_arido(nodo, fuente):
    """La regla recursiva publicada:

        arido(N) = expert(N)                        si N es simple
                   todos los hijos son áridos       si no

    Sin la recursión el filtro no sirve: el candidato que se elige para borrar una sentencia
    es la sentencia, y la razón por la que es árida vive en sus hijos. `logging.info(...)` es
    un `Expr` cuyo único hijo es la llamada árida, y `if x is None: raise ...` es un `If`
    cuyos dos hijos son áridos.
    """
    linea = getattr(nodo, "lineno", 0)
    texto = fuente[linea - 1] if 0 < linea <= len(fuente) else ""
    if arido_simple(nodo, texto):
        return True
    hijos = list(ast.iter_child_nodes(nodo))
    if not hijos:
        return False
    return all(es_arido(h, fuente) for h in hijos)


def hojas_todas_return(nodo):
    """Patrón publicado: una función cuyas hojas son todas `return` no se muta con provecho."""
    if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    cuerpo = [c for c in nodo.body if not (isinstance(c, ast.Expr)
                                           and isinstance(c.value, ast.Constant))]
    return bool(cuerpo) and all(isinstance(c, ast.Return) for c in cuerpo)


OPERADORES_ROR = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
                  ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}


class Mutador(ast.NodeTransformer):
    """Aplica UNA mutación, la del nodo elegido, y deja el resto intacto.

    Con `centinela=True` no muta: reemplaza la sentencia por una excepción que nadie
    atrapa. Eso contesta otra pregunta —¿el test llega a ejecutar esta línea?— y es la que
    hay que contestar ANTES de culpar a las aserciones. Ver `nunca_se_ejecuta`.
    """

    def __init__(self, objetivo, centinela=False):
        self.objetivo = objetivo
        self.centinela = centinela
        self.aplicada = False

    def generic_visit(self, nodo):
        nodo = super().generic_visit(nodo)
        if nodo is self.objetivo and not self.aplicada:
            self.aplicada = True
            return self.mutar(nodo)
        return nodo

    def mutar(self, nodo):
        if self.centinela:
            # `BaseException` y no `Exception`: el código de producto que envuelve su cuerpo
            # en `except Exception` se tragaría el centinela y el resultado diría «no se
            # ejecuta» sobre una línea que sí se ejecuta. La forma de abajo sólo la atrapa un
            # `except BaseException` o un `except:` desnudo, y eso merece saberse.
            return ast.Raise(
                exc=ast.Call(func=ast.Name(id="BaseException", ctx=ast.Load()),
                             args=[ast.Constant(value="centinela-mutar")], keywords=[]),
                cause=None)
        if isinstance(nodo, ast.Compare):          # ROR
            nuevo = OPERADORES_ROR.get(type(nodo.ops[0]))
            if nuevo:
                nodo.ops = [nuevo()] + list(nodo.ops[1:])
            return nodo
        if isinstance(nodo, ast.BoolOp):           # LCR
            nodo.op = ast.Or() if isinstance(nodo.op, ast.And) else ast.And()
            return nodo
        if isinstance(nodo, ast.BinOp):            # AOR
            cambio = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv,
                      ast.FloorDiv: ast.Mult}.get(type(nodo.op))
            if cambio:
                nodo.op = cambio()
            return nodo
        if isinstance(nodo, ast.Constant):         # CRP: la constante cambia de valor
            v = nodo.value
            if isinstance(v, bool):
                return ast.Constant(value=not v)
            if isinstance(v, (int, float)):
                return ast.Constant(value=v + 1)
            return nodo
        if isinstance(nodo, ast.Call):             # ASR: dos argumentos se intercambian
            nodo.args[0], nodo.args[1] = nodo.args[1], nodo.args[0]
            return nodo
        return ast.Pass()                          # SBR: la sentencia se borra


# Las llamadas donde intercambiar los dos primeros argumentos NO cambia el comportamiento.
# Un mutante así es INMATABLE y acusa al test de no verificar algo que no se puede verificar
# —el defecto que este archivo ya pagó tres veces con las anotaciones de tipo, los valores
# por omisión y las cadenas—. La lista es corta a propósito: es más barato agregarle un
# nombre cuando aparezca que apagar el operador por un falso positivo.
SIMETRICAS = {"max", "min", "gcd", "lcm", "isclose", "allclose", "intersection", "union"}


def candidatos(archivo, lineas_cambiadas):
    """Un candidato por línea cambiada, con SBR primero y los demás como alternativa."""
    try:
        arbol = ast.parse(archivo.read_text())
    except SyntaxError:
        return []
    fuente = archivo.read_text().split("\n")
    aridos = set()
    for nodo in ast.walk(arbol):
        if hojas_todas_return(nodo):
            aridos.update(range(nodo.lineno, (nodo.end_lineno or nodo.lineno) + 1))

    # Las ANOTACIONES DE TIPO no son código que un test pueda distinguir. `dict | None` es un
    # `BinOp(BitOr)` en el árbol, así que entraba como «cambiar el operador aritmético» y
    # producía un mutante INMATABLE: ningún test observa el tipo declarado, y el mutante
    # sobrevive por construcción. El efecto, medido el 2026-10-21: toda tarea cuya
    # implementación sea un archivo NUEVO —donde el diff cubre también la línea de la firma—
    # con un tipo unión moderno falla el chequeo de mutación para siempre. Fue lo que dejó a
    # T05a en punto muerto cuatro corridas seguidas, con el veredicto correcto en su forma
    # («el test cubre las líneas y no verifica su comportamiento») y falso en su contenido.
    #
    # Se excluyen por IDENTIDAD de nodo y no por línea: una línea puede llevar una anotación
    # y código de verdad, y excluir la línea entera apagaría el chequeo donde sí sirve.
    anotados = set()
    for nodo in ast.walk(arbol):
        anotaciones = []
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            anotaciones.append(nodo.returns)
            a = nodo.args
            for arg in (list(a.args) + list(a.posonlyargs) + list(a.kwonlyargs)
                        + [a.vararg, a.kwarg]):
                if arg is not None:
                    anotaciones.append(arg.annotation)
        elif isinstance(nodo, ast.AnnAssign):
            anotaciones.append(nodo.annotation)
        for an in anotaciones:
            if an is None:
                continue
            anotados.add(id(an))
            for hijo in ast.walk(an):
                anotados.add(id(hijo))

    # Las variables que NADIE LEE. Borrar `sobrante = []` cuando ese nombre no se lee en
    # ninguna parte del archivo no cambia el comportamiento POR DEFINICIÓN: el mutante es
    # inmatable, igual que el de una anotación de tipo, y ningún test puede matarlo. El
    # método lo informaba como «la suite no nota estos cambios», que culpa al test de algo
    # imposible.
    #
    # Medido el 2026-10-25 en T20 de clasificados: de sus dos mutantes sobrevivientes, uno
    # era `result = []` —una lista que el código reemplaza por `conversations` y nunca lee— y
    # el otro un bug latente de verdad. Mezclar los dos en la misma lista hace que el real
    # pese la mitad.
    #
    # Se mira si el nombre aparece como LECTURA en todo el archivo, no en la función: una
    # global o una closure pueden leerlo desde otro ámbito, y marcar eso sería declarar
    # muerta una variable viva.
    leidos = {n.id for n in ast.walk(arbol)
              if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    muertas = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and len(nodo.targets) == 1 \
                and isinstance(nodo.targets[0], ast.Name) \
                and nodo.targets[0].id not in leidos:
            muertas.add(id(nodo))

    # Las constantes que son una SENTENCIA —docstrings y cadenas sueltas— no son código que
    # un test pueda distinguir. El filtro de abajo ya las saltea como sentencia; acá se saca
    # el nodo `Constant` en sí, que si no entraría como candidato de CRP.
    #
    # Y la aridez SE HEREDA de la sentencia que la contiene, que es la mitad que me faltaba:
    # `es_arido` está definida sobre la sentencia —`logging.info('hola')` es árida, un
    # `raise ValueError('imposible')` es árido— pero el candidato de CRP es la constante de
    # ADENTRO, y para ella `es_arido` da False. Resultado medido al correr la suite: CRP
    # proponía mutar el texto de un log y el mensaje de una excepción, que son mutantes que
    # NINGÚN test puede matar. Es la misma lección que el método ya tiene escrita para las
    # anotaciones de tipo, y la volví a pagar en el nodo de al lado.
    sueltas = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Constant):
            sueltas.add(id(nodo.value))
        if isinstance(nodo, ast.stmt) and es_arido(nodo, fuente):
            for hijo in ast.walk(nodo):
                if isinstance(hijo, ast.Constant):
                    sueltas.add(id(hijo))
        # Y los VALORES POR OMISIÓN de los parámetros, fuera. Mutar `def f(x=42)` a `x=43` es
        # un mutante legítimo en teoría —el comportamiento cambia para quien no pasa el
        # argumento— pero dispara en CADA firma nueva que entra al diff, y un test que no
        # ejercita el valor por omisión queda acusado de «no verifica su comportamiento»
        # cuando lo que pasa es que la tarea no pedía ejercitarlo. El método ya pagó esa
        # lección en esta misma línea con las anotaciones de tipo: los candidatos de la línea
        # de la firma, en un archivo nuevo, acusan al test de algo que no es suyo.
        #
        # Lo encontró un test que ya existía —el de la variable leída desde una closure— al
        # pasar de 1 mutante a 2, con el segundo sobreviviendo. No lo vi leyendo el cambio.
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in list(nodo.args.defaults) + [k for k in nodo.args.kw_defaults if k]:
                for hijo in ast.walk(d):
                    if isinstance(hijo, ast.Constant):
                        sueltas.add(id(hijo))

    por_linea = {}
    for nodo in ast.walk(arbol):
        if id(nodo) in muertas:
            continue
        linea = getattr(nodo, "lineno", None)
        if linea is None or linea not in lineas_cambiadas:
            continue
        # `hojas_todas_return` marca árida toda función cuyo cuerpo son puros `return`, y su
        # justificación —«no se muta con provecho»— es sobre BORRAR la sentencia: borrar
        # `return 1` deja la función devolviendo None, que es un mutante que mata cualquier
        # test que mire el valor Y cualquiera que sólo mire que no sea None. No discrimina.
        #
        # Para el VALOR es al revés y está medido: con `def leer{n}(): return {n}` el paso de
        # mutación no tenía nada que mutar, informaba «⊘ … No es un pase: no se probó ni un
        # mutante», y `escribir-tests.sh` aceptaba igual un test que sólo afirmaba
        # `assertIsNotNone(leer1())`. Ese test entró al tronco y después certificó tres tareas
        # en verde (2026-10-26, con el ensayo determinista). `return 1` → `return 2` mata al
        # test que mira el valor y SOBREVIVE al que no: es el único mutante que los separa.
        #
        # Y es el caso NORMAL, no un borde: las tareas chicas —las que este método apunta—
        # son casi todas `return <literal>`.
        #
        # `ast.Call` entra por la MISMA razón que `ast.Constant`, y el argumento de arriba ya
        # lo cubre sin cambiarlo: la aridez de `hojas_todas_return` es sobre BORRAR, y una
        # delegación —`return toggle(user_id, ad_id)`, la forma de casi toda tarea de este
        # método— es puro `return`, así que quedaba árida y SIN NINGÚN candidato. Intercambiar
        # sus dos argumentos separa al test que verifica con qué llamó del que sólo verifica
        # que llamó, que es la misma separación que CRP hace con el valor.
        if linea in aridos and not isinstance(nodo, (ast.Constant, ast.Call)):
            continue
        if id(nodo) in sueltas:
            continue
        if id(nodo) in anotados:
            continue
        if es_arido(nodo, fuente):
            continue
        # Prioridad por evidencia: SBR, ROR, LCR, AOR.
        if isinstance(nodo, ast.stmt) and not isinstance(
                nodo, (ast.Return, ast.Raise, ast.Import, ast.ImportFrom,
                       ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                       ast.Pass, ast.Global, ast.Nonlocal)):
            if isinstance(nodo, ast.Expr) and isinstance(nodo.value, ast.Constant):
                continue                        # docstring o cadena suelta
            por_linea.setdefault(linea, (0, nodo, "borrar la sentencia"))
        elif isinstance(nodo, ast.Compare):
            if por_linea.get(linea, (9,))[0] > 1:
                por_linea[linea] = (1, nodo, "invertir la comparación")
            por_linea.setdefault(linea, (1, nodo, "invertir la comparación"))
        elif isinstance(nodo, ast.BoolOp):
            por_linea.setdefault(linea, (2, nodo, "cambiar and por or"))
        elif isinstance(nodo, ast.BinOp):
            por_linea.setdefault(linea, (3, nodo, "cambiar el operador aritmético"))
        elif isinstance(nodo, ast.Constant) and isinstance(nodo.value, (bool, int, float)):
            # Prioridad 4, la última: en una línea con comparación, booleano o aritmética se
            # sigue usando el operador de siempre. CRP entra donde hoy no entraba NADA, que
            # es exactamente donde el paso de mutación salía ⊘.
            #
            # Números y booleanos, NO cadenas. El agujero medido era numérico —`return 1`
            # contra un `assertIsNotNone`— y ahí es donde se esconde la ceguera al valor.
            # Mutar cadenas es otra cosa: la primera versión cambiaba una clave de
            # diccionario (`return {'id': id, …}`) y dejaba sobreviviente en un test que
            # medía algo distinto, y las cadenas del código son casi siempre claves, rutas o
            # mensajes —el contrato de las claves ya lo mira `_contrato.py` y los mensajes
            # están cubiertos por las reglas de aridez—. Lo encontró la suite, no la lectura:
            # es la tercera cosa que este operador se llevó puesta por ser más ancho que su
            # defecto (anotaciones, valores por omisión, cadenas).
            por_linea.setdefault(linea, (4, nodo, "cambiar el valor de la constante"))
        elif isinstance(nodo, ast.Call) and len(nodo.args) >= 2:
            # ASR, prioridad 5: la ÚLTIMA, o sea que entra SÓLO donde no entró nada más. Esa
            # colocación es el punto. Una línea `return servicio(user_id, ad_id)` hoy no
            # tiene NINGÚN candidato: SBR excluye `Return`, no hay comparación, ni booleano,
            # ni aritmética, ni constante. Y «el endpoint delega al servicio» es la forma de
            # casi todas las tareas de este método, así que el paso de mutación salía ⊘ justo
            # en las líneas que son el contrato de la tarea.
            #
            # Qué mata: un test que llama y no mira CON QUÉ llamó. `mock.assert_called_once()`
            # sobrevive al intercambio; `assert_called_once_with(user_id, ad_id)` lo mata. Es
            # exactamente la diferencia entre un test que prueba el contrato y uno que prueba
            # que no explotó, que es la clase de test vacuo que el gate existe para rechazar.
            #
            # La idea viene de la lista de mutaciones de superpowers (MIT): «wrong constant or
            # argument». Teníamos la constante y no el argumento.
            #
            # Dos guardas, y las dos son contra el mutante inmatable: la llamada no puede
            # estar en SIMETRICAS, y los dos argumentos tienen que ser DISTINTOS en el árbol
            # —`f(x, x)` intercambiado es `f(x, x)`, y acusar a un test de no notarlo es
            # acusarlo de no notar nada—.
            nombre = getattr(nodo.func, "id", None) or getattr(nodo.func, "attr", "")
            try:
                distintos = ast.dump(nodo.args[0]) != ast.dump(nodo.args[1])
            except Exception:
                distintos = False
            if nombre not in SIMETRICAS and distintos \
                    and not any(isinstance(a, ast.Starred) for a in nodo.args[:2]):
                por_linea.setdefault(linea, (5, nodo, "intercambiar dos argumentos de la llamada"))
    return [(archivo, linea, nodo, que) for linea, (_, nodo, que) in sorted(por_linea.items())]


def invalidar_bytecode(archivo):
    """Borra el `.pyc` del archivo que se acaba de escribir.

    Sin esto, una mutación del MISMO TAMAÑO escrita en el MISMO SEGUNDO es invisible: Python
    valida el bytecode cacheado por mtime y tamaño, los dos coinciden, y el intérprete corre el
    `.pyc` VIEJO. El mutante no llega a ejecutarse nunca y se informa como SOBREVIVIENTE, o
    sea un rojo que dice «el test cubre las líneas y no verifica su comportamiento» sobre un
    test que sí lo verifica.

    Medido el 2026-10-27 en la primera corrida de 21 tareas con modelos de verdad: se detuvo en
    la etapa 1 porque los mutantes de `return 2` y `return 7` «sobrevivían», y el test que el
    agente había escrito era `self.assertEqual(leer2(), 2)` — correcto. Reproducido después en
    cuatro líneas: mutar `return 2` a `return 3` y correr la suite da VERDE con el `.pyc` viejo.
    `2` y `3` ocupan lo mismo, y el reemplazo de constante es justo el operador que más
    mutaciones del mismo tamaño produce.
    
    También al RESTAURAR, y por el mismo motivo al revés: si queda el `.pyc` del mutante, el
    siguiente mutante corre con el bytecode del anterior.
    """
    cache = archivo.resolve().parent / "__pycache__"
    if not cache.is_dir():
        return
    for pyc in cache.glob(archivo.stem + ".*.pyc"):
        try:
            pyc.unlink()
        except OSError:
            pass


# El tope de tiempo por pasada, en segundos. Se calibra con lo que tarda la suite SIN mutar
# (`calibrar_tope`), porque una suite de 0,2 s y una de 15 minutos no pueden compartir número.
TOPE = [None]


# Cuántos segundos puede gastar toda la mutación; vacío es sin tope, que es como corre el runner.
#
# Lo pone el runner en el entorno del AGENTE, nunca en el suyo. El shell de OpenCode corta cada
# comando a los 2 minutos y la mutación de turnos T03 lleva 11 (es espera: servidores que apagan):
# el ejecutor lanzó el gate 14 veces y no vio terminar ninguno (2026-12-27). Así ve los mutantes
# vivos que se alcanzaron a encontrar. Lo que no se probó se dice, y no es un pase.
PRESUPUESTO = float(os.environ.get("PRESUPUESTO_MUTACION", "").strip() or 0)
INICIO = time.monotonic()


class PresupuestoAgotado(Exception):
    """Se terminó el tiempo de la mutación: la pasada en curso no tiene veredicto."""


def restante():
    """Los segundos que quedan de presupuesto, o None si no hay tope."""
    return PRESUPUESTO - (time.monotonic() - INICIO) if PRESUPUESTO else None


class InterrupcionMutacion(SystemExit):
    """Termina la mutación con el código de la señal recibida."""


def interrumpir_mutacion(numero, _marco):
    """Interrumpe la espera de la suite y permite restaurar el archivo."""
    for senal in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(senal, signal.SIG_IGN)
    raise InterrupcionMutacion(128 + numero)


@contextmanager
def codigo_temporal(archivo, codigo):
    """Aplica el código de una pasada y repone los bytes originales al salir."""
    original = archivo.read_bytes()

    def reponer():
        archivo.write_bytes(original)
        invalidar_bytecode(archivo)

    try:
        try:
            archivo.write_text(codigo)
            invalidar_bytecode(archivo)
            yield
        finally:
            reponer()
    except InterrupcionMutacion:
        # La primera señal también puede llegar en medio de la restauración.
        reponer()
        raise


def correr():
    """La suite, con tope de tiempo. Un mutante que CUELGA el programa cuenta como MUERTO.

    Sin tope, un mutante que deja el programa girando cuelga el gate entero y la corrida no
    termina nunca. Medido el 2026-10-25 en ejemplo-pacman: un mutante en `__main__.py` —que
    es el game loop— dejó la suite corriendo 45 MINUTOS contra una suite que tarda 0,24 s, y
    la corrida quedó trabada con un archivo mutado en el árbol. En cualquier proyecto con un
    loop, un servidor o un `input()`, eso está garantizado.
    El timeout cuenta como muerte y no como supervivencia porque el mutante cambió el
    comportamiento de una forma perfectamente observable: el programa dejó de terminar. Es lo
    mismo que hace el gate de TestForge/Meta ACH, que trata fail, error y timeout como muerte.
    Contarlo como «sobrevivió» sería cobrarle al test una diferencia que sí distingue.

    Se mata el ÁRBOL y no el proceso: `SUITE` es un shell que lanza python, así que matar al
    shell deja al nieto girando —es el defecto que este repo ya cerró en su vigilante, «miraba
    el grupo de procesos, no el árbol»—. Con `start_new_session` el hijo es líder de su grupo
    y `killpg` se lleva a todos.
    """
    queda = restante()
    if queda is not None and queda <= 0:
        raise PresupuestoAgotado
    corta_el_presupuesto = queda is not None and (TOPE[0] is None or queda < TOPE[0])
    proc = subprocess.Popen(SUITE, shell=True, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        return proc.wait(timeout=queda if corta_el_presupuesto else TOPE[0]) == 0
    except (subprocess.TimeoutExpired, InterrupcionMutacion) as error:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        proc.wait()
        if isinstance(error, InterrupcionMutacion):
            raise
        if corta_el_presupuesto:
            raise PresupuestoAgotado from None    # el reloj del agente no mata mutantes
        return False          # colgarse ES una diferencia observable: el mutante muere


def fallas_regresion(tope):
    """Las fallas de la suite entera como un set de tests, o None si no hay lista confiable.

    Cada falla se guarda por el TEST, sin su «FAIL:» o «ERROR:» delante: un test que ya fallaba y
    con el mutante pasa de FAIL a ERROR sigue siendo un test que ya fallaba, no uno que lo mató
    (revisión G2 de Codex). None si colgó o si el comando salió con error: una lista vacía de un
    comando que no corrió la suite se leía como «la suite está limpia».
    """
    proc = subprocess.Popen(SUITE_REGRESION, shell=True, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    try:
        salida, _ = proc.communicate(timeout=tope)
    except (subprocess.TimeoutExpired, InterrupcionMutacion) as error:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
        try:
            # Con tope: un nieto que se fue a otra sesión y se quedó con stdout no nos cuelga.
            proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        if isinstance(error, InterrupcionMutacion):
            raise
        return None
    if proc.returncode != 0:
        return None
    return {re.sub(r"^(?:FAIL|ERROR):\s*", "", l.strip()) for l in salida.splitlines() if l.strip()}


SALIDA_BASE = [""]


def calibrar_tope():
    """Mide la suite sin mutar y fija el tope en 10x, con un piso de 60 s.

    El múltiplo es generoso a propósito: un tope ajustado mataría mutantes legítimos por
    lentitud y los informaría como muertos, que es un falso verde — justo lo que este método
    existe para no hacer. El piso cubre las suites muy rápidas, donde 10x son milisegundos.
    """
    t0 = time.monotonic()
    corrida = subprocess.run(SUITE, shell=True, capture_output=True, text=True)
    ok = corrida.returncode == 0
    SALIDA_BASE[0] = (corrida.stdout or "") + (corrida.stderr or "")
    tardo = time.monotonic() - t0
    # Configurable para poder MEDIR el tope sin esperarlo: sin esto, un test del propio
    # método que verifique el timeout tarda un minuto por mutante.
    forzado = os.environ.get("TOPE_MUTANTE", "").strip()
    automatico = max(60.0, tardo * 10)
    if not forzado:
        TOPE[0] = automatico
        return ok, tardo
    # Un tope por debajo de lo que tarda la suite SIN mutar hace que TODOS los mutantes den
    # timeout, y como el timeout cuenta como muerte, el veredicto sale «todos murieron: la
    # suite distingue». O sea: un falso verde producido por una configuración, que es
    # exactamente lo que este método existe para no hacer. Medido el 2026-10-25 con
    # TOPE_MUTANTE=0.01 sobre una suite de 0,14 s: tres mutantes, tres muertes, verde.
    #
    # El piso es 3x la suite base: por debajo de eso el tope no está midiendo al mutante,
    # está midiendo al reloj.
    piso = max(3.0 * tardo, 1.0)
    if float(forzado) < piso:
        print(f"  ✗ TOPE_MUTANTE={forzado}s es menor que el piso de {piso:.2f}s "
              f"(3x los {tardo:.2f}s que tarda la suite sin mutar).")
        print("     Con un tope así TODOS los mutantes dan timeout y el timeout cuenta como")
        print("     muerte: el verde lo produciría el reloj, no el test. No se sigue.")
        TOPE[0] = None
        return "tope", tardo
    TOPE[0] = float(forzado)
    return ok, tardo


def nodo_equivalente(arbol, nodo):
    """Encuentra el mismo nodo tras volver a parsear el archivo."""
    campos = ("lineno", "col_offset", "end_lineno", "end_col_offset")
    posicion = tuple(getattr(nodo, campo, None) for campo in campos)
    return next((otro for otro in ast.walk(arbol)
                 if type(otro) is type(nodo)
                 and tuple(getattr(otro, campo, None) for campo in campos) == posicion), None)


def sentencia_de(arbol, linea, nodo):
    """La sentencia que hay que reemplazar para preguntar por `linea`.

    Si el candidato ya es una sentencia, es él. Si es una expresión —el `Compare` de un
    ROR, por ejemplo— el centinela tiene que ir en la sentencia que la contiene, porque
    `raise` no es una expresión y el archivo no compilaría.
    """
    if isinstance(nodo, ast.stmt):
        return nodo_equivalente(arbol, nodo)
    for padre in ast.walk(arbol):
        for hijo in ast.iter_child_nodes(padre):
            if getattr(hijo, "lineno", None) == linea and isinstance(hijo, ast.stmt):
                return hijo
    return next((x for x in ast.walk(arbol)
                 if isinstance(x, ast.stmt) and getattr(x, "lineno", None) == linea), None)


def nunca_se_ejecuta(archivo, linea, nodo, original):
    """¿El test llega a esta línea, o ni la toca?

    Un mutante que sobrevive admite dos lecturas opuestas, y el método daba SIEMPRE la
    primera: «el test cubre la línea y no verifica su comportamiento» —arreglá las
    aserciones—. La otra es que el test **no ejecuta** esa línea, y entonces las
    aserciones no tienen nada que ver: lo que hay que sacar es el mock que la reemplaza.
    Medido el 2026-10-25 en T26 de clasificados: el test mockeaba
    `users_register.insert_user`, que ES la función de la tarea, así que los tres mutantes
    de `users_register.py` sobrevivían por no correr nunca. El agente recibía «cubre las
    líneas», que lo mandaba al lado contrario, y la tarea quedó trabada dos corridas.

    En vez de medir cobertura —otra dependencia, otro corredor, otro cwd que diverge— se
    pregunta con la maquinaria que ya hay: se reemplaza la sentencia por una excepción que
    nadie atrapa. Si la suite PASA con eso puesto, la línea no se ejecutó. Es exacto y no
    necesita que la suite sepa nada nuevo.

    De paso contesta algo que me falló dos veces: que el mutador efectivamente escribió el
    archivo. Un centinela que no mata la suite sobre una línea que sí corre es imposible.
    """
    try:
        arbol = ast.parse(original)
        objetivo = sentencia_de(arbol, linea, nodo)
        if objetivo is None:
            return None                     # no se pudo preguntar: no se afirma nada
        tocado = ast.fix_missing_locations(Mutador(objetivo, centinela=True).visit(arbol))
        with codigo_temporal(archivo, ast.unparse(tocado)):
            return correr()                 # la suite pasa con la excepción puesta
    except (SyntaxError, ValueError, RecursionError):
        return None


def lineas_cambiadas(archivo):
    d = subprocess.run(["git", "diff", "-U0", BASE, "--", str(archivo)],
                       capture_output=True, text=True).stdout
    nums = set()
    for ini, n in re.findall(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", d, re.M):
        nums.update(range(int(ini), int(ini) + int(n or 1)))
    if not nums and not subprocess.run(["git", "cat-file", "-e", f"{BASE}:{archivo}"],
                                       capture_output=True).returncode == 0:
        # El archivo no existe en BASE: es nuevo, y entonces TODAS sus líneas son cambio. Sin
        # esto el diff sale vacío y un archivo nuevo no se muta — que es justo lo que hace una
        # tarea que escribe su implementación desde cero.
        nums = set(range(1, len(archivo.read_text().split("\n")) + 1))
    return nums


def main():
    del_git = subprocess.run(
        ["git", "diff", "--name-only", "-z", "--relative", BASE],
        capture_output=True, text=True).stdout.split("\0")   # -z: una ruta con espacios es UNA
    archivos = [a for a in dict.fromkeys(del_git + ARCHIVOS)
                if a.endswith(".py") and "test" not in a
                and any(a.startswith(c + "/") for c in CODIGO)]
    if not archivos:
        # 2, no 0: «no había nada que mutar» es un ⊘ y NO un pase. Devolvía 0, y
        # `escribir-tests.sh` lo corre con `>/dev/null 2>&1` e imprime «✓ los mutantes mueren:
        # el test distingue». Con el default `CODIGO=src` y un proyecto cuyo código vive en
        # `backend/app` y `frontend/src`, eso era TODO clasificados: el único chequeo de que
        # el test distingue nunca corrió, y vendía un verde que no se ganó. Dos de los cuatro
        # tests aceptados el 2026-10-19 lo recibieron.
        #
        # El script ya sabía informar esto bien para TypeScript —«⊘ no hay mutador … No es un
        # pase»—. Este caso es el mismo ⊘ y salía ✓.
        print("  ⊘ no hay código Python cambiado que mutar bajo: " + ",".join(CODIGO))
        print("     No es un pase: nadie verificó que el test distinga.")
        return 2
    verde, tardo = calibrar_tope()
    # Los dos motivos se informan por separado: «la suite está en rojo» es del proyecto y
    # «el tope es inválido» es de la configuración, y mandan a lugares distintos. Devolver un
    # solo False hacía que un tope mal puesto se informara como suite roja —falso— y encima
    # con código 0. Es el defecto que este método viene cerrando todo el día y lo cometí dos
    # minutos después de cerrarlo.
    if verde == "tope":
        return 2
    if not verde:
        print("  ✗ la suite ya está en rojo sin mutar: no hay contra qué comparar un mutante")
        print(f"     suite: {SUITE}")
        cola = [l for l in SALIDA_BASE[0].splitlines() if l.strip()][-15:]
        for l in cola:
            print(f"     | {l[:200]}")
        return 4
    print(f"  · la suite sin mutar tarda {tardo:.2f}s; tope por mutante: {TOPE[0]:.0f}s")

    todos = []
    for a in archivos:
        p = pathlib.Path(a)
        if p.exists():
            todos += candidatos(p, lineas_cambiadas(p))
    if not todos:
        # El mismo ⊘ por otra puerta: hay archivos, pero el diff no dio un solo mutante. Si
        # nadie mutó nada, nadie verificó que el test distinga.
        print("  ⊘ el diff no tiene nada que mutar con provecho (todo árido o sin operadores)")
        print("     No es un pase: no se probó ni un mutante.")
        return 2
    if len(todos) > LIMITE:
        print(f"  · {len(todos)} mutantes; se prueban los primeros {LIMITE} (subí LIMITE)")
        todos = todos[:LIMITE]

    sobrevivientes = []
    sin_efecto = 0
    sin_probar = 0
    for n, (archivo, linea, nodo, que) in enumerate(todos):
        original = archivo.read_text()
        try:
            arbol = ast.parse(original)
            objetivo = nodo_equivalente(arbol, nodo)
            if objetivo is None:
                continue
            mutado = ast.fix_missing_locations(Mutador(objetivo).visit(arbol))
            # Un mutante que no cambia NADA no es un mutante, y si se corre igual la suite
            # pasa —porque no hay nada que notar— y se informa como «sobrevivió»: un rojo que
            # le cobra al test una diferencia que no existe.
            #
            # Reproducido el 2026-10-29 en quince líneas, sobre
            # `return {"valor": calcular1() + 1}` con un test que afirma `{"valor": 11}`:
            # el mutador eligió la constante de la línea, le tocó la CADENA `"valor"` —y para
            # las cadenas el reemplazo devuelve el nodo intacto—, así que el archivo quedó con
            # el único cambio de reescribir `"valor"` como `'valor'`. La suite, con razón, no
            # notó nada. El test SÍ distinguía: mutado a mano a `+ 2`, falla.
            #
            # La comparación es por ÁRBOL y no por texto, porque `ast.unparse` normaliza
            # comillas, paréntesis y espacios: comparando texto, todo mutante parecería
            # distinto. Y se compara contra el original REPARSEADO por lo mismo.
            if ast.dump(mutado) == ast.dump(ast.parse(original)):
                sin_efecto += 1
                continue
            with codigo_temporal(archivo, ast.unparse(mutado)):
                if correr():      # la suite pasó CON el código mutado: nadie lo verifica
                    sobrevivientes.append([archivo, linea, que,
                                           original.split("\n")[linea - 1], nodo, original])
        except PresupuestoAgotado:
            sin_probar = len(todos) - n
            break
        except (SyntaxError, ValueError, RecursionError):
            continue

    # Los que sobrevivieron a la clase de la tarea, contra los tests que ya pasaban.
    muertos_por_otros = []
    if sobrevivientes and SUITE_REGRESION and PRESUPUESTO:
        # Contra la suite entera es otra pasada por sobreviviente: no entra en el presupuesto.
        print("  ⊘ no miré si a los vivos los mata un test que ya pasaba: eso lo hace el gate final")
    elif sobrevivientes and SUITE_REGRESION:
        t0 = time.monotonic()
        # La línea base también tiene tope: una suite que espera un servidor colgaba el gate.
        base_fallas = fallas_regresion(max(300.0, (TOPE[0] or 30) * 10))
        tope_reg = max(60.0, (time.monotonic() - t0) * 10)
        quedan = []
        sin_veredicto = 0
        for sv in sobrevivientes:
            if base_fallas is None:
                quedan.append(sv)
                continue
            archivo, linea, nodo, original = sv[0], sv[1], sv[4], sv[5]
            try:
                arbol = ast.parse(original)
                objetivo = nodo_equivalente(arbol, nodo)
                if objetivo is None:
                    quedan.append(sv)
                    continue
                mutado = ast.fix_missing_locations(Mutador(objetivo).visit(arbol))
                with codigo_temporal(archivo, ast.unparse(mutado)):
                    ahora = fallas_regresion(tope_reg)
            except (OSError, SyntaxError, ValueError, RecursionError):
                ahora = None
            # Colgarse, no correr o no poder re-aplicar el mutante NO lo mata: acá no hay un
            # test que nombrar, y sin testigo no hay verde (revisión G2 de Codex).
            if ahora is None:
                sin_veredicto += 1
                quedan.append(sv)
                continue
            nuevas = sorted(ahora - base_fallas)
            if nuevas:
                muertos_por_otros.append((archivo, linea, nuevas[0]))
            else:
                quedan.append(sv)
        if base_fallas is None:
            print("  ⊘ no pude tomar la línea base de la suite entera (colgó o no corrió): los")
            print("     sobrevivientes quedan como los dejó la clase de la tarea")
        if sin_veredicto:
            print(f"  ⊘ {sin_veredicto} sobreviviente(s) sin veredicto de la suite entera (colgó, no")
            print("     corrió o no se pudo re-aplicar el mutante): siguen vivos")
        sobrevivientes = quedan
        if muertos_por_otros:
            print(f"  · {len(muertos_por_otros)} mutante(s) que la clase de la tarea no nota los "
                  "mata un test que ya pasaba:")
            # Todos, sin DETALLE: es lo único que respalda que ese mutante cuenta como muerto.
            for archivo, linea, test in muertos_por_otros:
                print(f"     ✓ {archivo}:{linea}  lo mata {test[:90]}")

    probados = len(todos) - sin_efecto - sin_probar
    if sin_efecto:
        print(f"  ⊘ {sin_efecto} mutación/es no cambiaban nada (el operador no aplica a ese")
        print(f"     nodo) y no se cuentan: un mutante que no muta no dice nada del test.")
    print(f"  {probados} mutante(s) probados sobre el diff, uno por línea")
    if sin_probar:
        print(f"  ⊘ presupuesto de {PRESUPUESTO:.0f}s agotado: quedaron {sin_probar} mutante(s) sin probar.")
        print("     El gate final los prueba todos: que acá no aparezcan no quiere decir que mueran.")
    if probados == 0 and sin_probar:
        return 6
    if probados == 0:
        print("  ⊘ no quedó ningún mutante con efecto: el tercer paso (¿distingue?) no pudo")
        print("     verificarse. No es un pase.")
        return 2
    if sobrevivientes:
        # El centinela corre SÓLO sobre los que sobrevivieron: si todos murieron no hay nada
        # que diagnosticar, y son pocos cuando hay.
        muertas = 0
        for sv in sobrevivientes:
            try:
                sv.append(nunca_se_ejecuta(sv[0], sv[1], sv[4], sv[5]))
            except PresupuestoAgotado:
                sv.append(None)
            if sv[6] is True:
                muertas += 1
                sv[2] = "la línea NO se ejecuta"
        print(f"  ✗ {len(sobrevivientes)} sobrevivieron: la suite no nota estos cambios")
        if muertas:
            print(f"  · de esos, {muertas} sobre líneas que el test NUNCA ejecuta: ahí el")
            print("    problema no son las aserciones. Algo las reemplaza —casi siempre un")
            print("    mock del propio archivo de la tarea— o son código inalcanzable.")
        # Cuántos se listan. El tope existe porque en el gate de UNA tarea son pocos y una
        # lista larga tapa el veredicto; pero imprimía "85 sobrevivieron" y mostraba 10 sin
        # decir que mostraba 10, y la auditoría de un proyecto entero —que produce decenas—
        # dejaba 75 sin forma de verlos. `DETALLE=todos` los pide todos; la auditoría lo usa.
        tope_lista = len(sobrevivientes) if DETALLE == "todos" else min(int(DETALLE), len(sobrevivientes))
        for archivo, linea, que, texto, _nodo, _orig, _ne in sobrevivientes[:tope_lista]:
            # El `→` es un CONTRATO, no decoración: `escribir-tests.sh` extrae los
            # sobrevivientes con `grep '→'` para ponerlos en el mensaje que el agente lee en
            # su reintento. Sin la flecha, esa extracción salía vacía SIEMPRE —en todas las
            # corridas de la historia— y el reintento iba a ciegas. Cuarta vez que el
            # extractor busca una forma que el productor no emite (el ✗ del gate, las fallas
            # de vitest, el TODO, esto): el que imprime y el que raspa viven en archivos
            # distintos y nadie los lee juntos. Si se cambia esta línea, se cambia allá.
            print(f"     → {archivo}:{linea}  [{que}]   {texto.strip()[:60]}")
        if tope_lista < len(sobrevivientes):
            print(f"     · y {len(sobrevivientes) - tope_lista} más sin listar: DETALLE=todos "
                  f"los muestra. Un informe que calla lo que no mostró manda a adivinar.")
        # 3 y no 1 cuando hay líneas que no se ejecutan: `escribir-tests.sh` imprime el
        # veredicto, y el que tenía escrito —«el test cubre las líneas»— es falso en ese
        # caso. Un código aparte es lo único que le permite no afirmarlo.
        #
        # Pero sólo si son TODOS. Con `muertas` a secas alcanzaba UN sobreviviente de línea
        # no ejecutada para tapar a los demás, y entonces el gate informaba «hay líneas que
        # el test NO EJECUTA» y se callaba «cubre esas líneas y no verifica su
        # comportamiento», que seguía siendo cierto para los otros. Las dos mitades del
        # diagnóstico son distintas —una es cobertura, la otra son las aserciones— y el que
        # recibe el veredicto necesita la que le toca. Apareció al agregar el operador de
        # constante: metió un sobreviviente de línea no ejecutada en un escenario que antes
        # sólo tenía del otro tipo, y el test del caso T20 lo cazó.
        #
        # Un código ÚNICO no puede expresar una mezcla, y probé que no: con «todos los
        # sobrevivientes son de línea no ejecutada» rompí los dos tests del caso T26 —donde
        # el sobreviviente «ejecutado» es un `HONDO = []` de nivel de módulo y la historia
        # real sigue siendo el mock— y con «hay alguno sabido ejecutado» rompí el mismo par.
        # La mezcla se resuelve en el TITULAR del gate, que ahora nombra las dos lecturas, no
        # acá. Esta línea queda como estaba.
        return 3 if muertas else 1
    if sin_probar:
        return 6
    print("  ✓ todos los mutantes murieron: la suite distingue el código cambiado")
    return 0


if __name__ == "__main__":
    for senal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(senal, interrumpir_mutacion)
    # Cerrar la terminal también interrumpe; bajo `nohup` viene ignorada y tiene que seguir así.
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:
        signal.signal(signal.SIGHUP, interrumpir_mutacion)
    try:
        sys.exit(main())
    except InterrupcionMutacion as error:
        print("  ✗ mutación interrumpida", file=sys.stderr)
        sys.exit(error.code)
    except Exception:
        # Una excepción sin capturar sale con 1, que es «sobreviven»: el gate acusaría al test
        # de mutantes que nadie probó. Es el defecto del 4 por otra puerta (revisión G2 de Qwen).
        import traceback
        print("  ⊘ mutar.py se cayó: no se probó ningún mutante")
        traceback.print_exc(file=sys.stdout)
        sys.exit(5)
