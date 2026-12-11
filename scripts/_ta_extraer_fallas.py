r"""Resume la salida de `unittest` para el reintento del ejecutor (brazo TA).

Por cada test rojo: su excepción y la última línea del proyecto que la lanzó. Además, las
excepciones del lado del servidor HTTP, que el cliente sólo ve como «conexión cortada».
Medido en la ola 2 de la fase 2: el extractor anterior buscaba líneas `\w*Error` y devolvía
vacío para `http.client.RemoteDisconnected`; Qwen repitió el mismo rojo tres veces sin ver
el `TypeError` del servidor que lo causaba.
"""
import re, sys
t = sys.stdin.read()
def excepcion(lineas):
    """Última línea de excepción de un traceback, con el último archivo del proyecto que lo lanzó."""
    # La excepción es la primera línea sin sangría después del último «File …» del traceback;
    # las que siguen son su detalle (p. ej. el diff de un assertEqual) y van, recortadas.
    archivos = [i for i, l in enumerate(lineas) if l.startswith("  File ")]
    desde = archivos[-1] + 1 if archivos else 0
    resto = [l for l in lineas[desde:] if l.strip()]
    i = next((k for k, l in enumerate(resto) if not l[0].isspace()), None)
    exc = [" | ".join(l.strip() for l in resto[i:i + 4])] if i is not None else []
    donde = [l.strip() for l in lineas if l.strip().startswith('File "') and "/lib/python" not in l]
    m = re.match(r'File ".*?/((?:src|tests)/[^"]+)", line (\d+), in (\S+)', donde[-1]) if donde else None
    lugar = f"{m.group(1)}:{m.group(2)} en {m.group(3)}" if m else ""
    return ((exc[-1].strip() if exc else "") + (f"  [{lugar}]" if lugar else ""))[:300]
# Con un argumento (el módulo de los tests de la tarea, p. ej. tests.test_vistas_catalogo) separa
# las fallas de la tarea de las REGRESIONES. Medido en la ola 4: Qwen rompió cuatro tests de
# T03 en T06a y los descartó tres veces como «de una versión anterior, no son de esta tarea».
# Segundo argumento opcional: la salida de la suite ANTES de la tarea. Un test que ya fallaba
# ahí no es regresión: va en su propio grupo.
tarea = sys.argv[1] if len(sys.argv) > 1 else None
ya_fallaban = set()
if len(sys.argv) > 2:
    ya_fallaban = set(re.findall(r"^(?:FAIL|ERROR): \S+ \(([\w.]+)\)", open(sys.argv[2], encoding="utf-8", errors="replace").read(), re.M))

import ast, functools
@functools.lru_cache(maxsize=None)
def _arbol(ruta):
    try:
        return ast.parse(open(ruta, encoding="utf-8").read())
    except Exception:
        return None

def contexto(nombre, lugar):
    """La línea del assert que falló y el docstring del test, que cita el ítem del contrato."""
    m = re.match(r"(tests/[^:]+):(\d+)", lugar or "")
    if not m: return ""
    ruta, n = m.group(1), int(m.group(2))
    partes = []
    try:
        partes.append("assert: " + open(ruta, encoding="utf-8").read().splitlines()[n - 1].strip())
    except Exception:
        pass
    arbol = _arbol(ruta)
    if arbol:
        for f in ast.walk(arbol):
            if isinstance(f, ast.FunctionDef) and f.name == nombre and ast.get_docstring(f):
                partes.append("verifica: " + " ".join(ast.get_docstring(f).split())[:250]); break
    return ("\n    " + "\n    ".join(partes)) if partes else ""

impresas = set()  # los subTest repiten el mismo bloque: una línea por falla distinta
propias, regresiones, previas = [], [], []
for b in re.split(r"\n=+\n", t):
    m = re.match(r"(FAIL|ERROR): (\S+)(?: \(([\w.]+)\))?", b.strip())
    if m:
        linea = f"- {m.group(1)} {m.group(2)}: {excepcion((b.split(chr(10)+'-'*70) + [''])[1].splitlines())}"
        if linea in impresas: continue
        impresas.add(linea)
        if tarea:  # con argumentos (desde la ola 5): qué assert y qué ítem del contrato
            linea += contexto(m.group(2), (re.search(r"\[(tests/[^\]]+)\]", linea) or [None, ""])[1])
        ajena = tarea and m.group(3) and not m.group(3).startswith(tarea + ".")
        if not ajena: propias.append(linea)
        elif m.group(3) in ya_fallaban: previas.append(linea)
        else: regresiones.append(linea)
if tarea is None:
    print("\n".join(propias))
else:
    if propias:
        print("De los tests de la tarea:"); print("\n".join(propias))
    if regresiones:
        print("REGRESIONES — tests de tareas anteriores que pasaban antes de tu cambio y ahora fallan."
              " Son parte del criterio aunque no sean de esta tarea: tu código tiene que dejarlos"
              " verdes sin tocarlos. Si te parece que contradicen el enunciado, escribí IMPOSIBLE.")
        print("\n".join(regresiones))
    if previas:
        # En TA el tronco siempre está verde: un test anterior que falla en la línea base es uno
        # que el arquitecto ajustó a ESTA tarea. Medido en el piloto del 2026-12-08: con la
        # etiqueta «ya fallaban» Qwen ignoró dos veces el `<li>` que pedía el test corregido.
        print("Tests de tareas anteriores AJUSTADOS A ESTA TAREA (fallaban antes de tu cambio porque"
              " ya piden lo nuevo): son parte del criterio de esta tarea, tu código tiene que"
              " dejarlos verdes sin tocarlos.")
        print("\n".join(previas))
vistos = []
for m in re.finditer(r"Exception occurred during processing of request.*?\n(.*?)\n-{40}", t, re.S):
    e = excepcion(m.group(1).splitlines())
    if e not in vistos: vistos.append(e)
for e in vistos[:5]:
    print(f"- excepción en el servidor (el cliente vio la conexión cortada): {e}")
