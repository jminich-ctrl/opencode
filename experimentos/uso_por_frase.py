"""Pre-registro `preregistro-uso-por-frase.md`: el pedido al modelo autor de las pruebas de uso.

    python3 -I uso_por_frase.py pedir|pedir-con-pista <plan congelado> <salida.txt>
    python3 -I uso_por_frase.py medir <carpeta del estudio anterior> <muestra.txt> <pasada>
    python3 -I uso_por_frase.py analizar <carpeta del estudio anterior> <carpeta de muestras>

`medir` corre las pruebas de una muestra sobre las copias del estudio anterior. No llama a ningún modelo.
"""
import ast
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from uso_contra_mutacion import dentro_de, primaria, sh, usar, wilson  # noqa: E402

VALIDAS = ('T05', 'T06a', 'T06b', 'T07a', 'T07b', 'T08a', 'T08b')
PUBLICA_NEGATIVO = 'tanda8-20261211/ola2/US'      # T06b: sana para el juez, publica un precio de -1

PEDIDO = """Sos quien escribe las pruebas de uso de un producto, desde el encargo y antes de que exista.
Recorré el encargo ENTERO__PISTA__ y escribí una prueba por cada frase que una persona podría comprobar usando el producto terminado.

Reglas:
1. Exigí sólo lo que el encargo dice. Si no fija un texto, una etiqueta HTML, un orden o un código, no
   lo exijas: comprobá lo que la persona consigue. Un texto literal va sólo si el encargo lo cita.
2. Si la frase vale en más de un estado del producto, comprobala en cada uno.
3. Una prueba no depende de otra: cada una arranca con datos vacíos y crea los suyos.
4. Que falle con un AssertionError que diga qué esperaba y qué obtuvo.
5. Sólo biblioteca estándar.

Entregá SÓLO un módulo de Python, sin explicación, con esta forma:

from avisos import servidor, pedir   # ya existen, abajo está su código

def prueba_x(base):          # base: ruta de un archivo de datos que todavía no existe
    with servidor(base) as conexion:
        estado, destino, html = pedir(conexion, "GET", "/")
        assert estado == 200, estado

PRUEBAS = [("nombre_corto", "frase citada del encargo", "TNN", prueba_x), ...]

TNN es la PRIMERA tarea del plan después de la cual, con todas las anteriores integradas, la prueba puede
pasar.
"""


def pedido(plan, pista=False):
    """El texto completo del pedido; con `pista` nombra las secciones del encargo (brazo informativo)."""
    uso = (plan / 'pruebas-de-uso' / 'avisos.py').read_text()
    ayudantes = uso[:uso.index('def publicar(')]
    tareas = ''.join(f'\n### {f.name}\n{f.read_text()}' for f in sorted((plan / 'tareas').glob('T0[5-8]*.md')))
    reglas = PEDIDO.replace('__PISTA__', ', incluidas las decisiones cerradas y el contrato,' if pista else '')
    return (f'{reglas}\n## ENCARGO\n{(plan / "OBJETIVO.md").read_text()}\n## TAREAS (T01 a T04 ya están hechas: '
            f'publicar y listar)\n{tareas}\n## avisos.py\n{ayudantes}')


CORRE = """import importlib, json, signal, sys, tempfile, pathlib
sys.path.insert(0, 'pruebas-de-uso')
def corta(*_): raise TimeoutError('más de 20 s')
signal.signal(signal.SIGALRM, corta)
sal = {}
for nombre, _, _, prueba in importlib.import_module(sys.argv[1]).PRUEBAS:
    with tempfile.TemporaryDirectory() as t:
        signal.alarm(20)
        try: prueba(pathlib.Path(t) / 'avisos.sqlite3'); sal[nombre] = ''
        except BaseException as e: sal[nombre] = (type(e).__name__ + ': ' + str(e))[:160]
        finally: signal.alarm(0)
print('RESULTADO ' + json.dumps(sal))
"""


def modulo(muestra):
    """El módulo de Python que trae la respuesta del modelo, o None si no compila o no trae PRUEBAS."""
    texto = muestra.read_text()
    m = re.search(r'```(?:python)?\n(.*?)\n```', texto, re.S)
    codigo = m[1] if m else texto
    try:
        arbol = ast.parse(codigo)
    except SyntaxError:
        return None
    return codigo if any(isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PRUEBAS'
                         for n in arbol.body) else None


def tareas(codigo):
    """{nombre: tarea declarada} de las PRUEBAS del módulo."""
    lista = next(n.value for n in ast.parse(codigo).body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PRUEBAS')
    return {e.elts[0].value: e.elts[2].value for e in lista.elts}


def correr(d, codigo, nombre):
    """{prueba: '' si pasa o el error} de la muestra `nombre` sobre el árbol `d`; None si no corrió."""
    usar(d, 'publicar')                            # deja las pruebas congeladas y avisos.py
    (d / 'pruebas-de-uso' / f'encargo_{nombre}.py').write_text(codigo)
    _, sal = sh([sys.executable, '-c', CORRE, f'encargo_{nombre}'], cwd=d, timeout=900)
    m = re.search(r'(?m)^RESULTADO (.*)$', sal.decode(errors='replace'))
    return json.loads(m[1]) if m else None


def medir(estudio, muestra, pasada):
    """Corre la muestra sobre la página fija, el producto completo y los árboles de la primaria."""
    codigo = modulo(muestra)
    if codigo is None:
        print(muestra.stem, 'NO CARGA')
        return
    us = [f for f in dentro_de(estudio) if primaria(f)]
    arboles = {'fija': estudio / 'copias' / 'fija', 'completo': estudio / 'copias' / 'completo'}
    for f in us:
        arboles[f['src']] = estudio / 'copias' / f['clave'] / 'con'
        arboles.setdefault(f['src_base'], estudio / 'copias' / f['clave'] / 'base')
    with ThreadPoolExecutor(3) as e:
        r = dict(zip(arboles, e.map(lambda d: correr(d, codigo, muestra.stem), arboles.values())))
    (muestra.parent / f'{muestra.stem}-pasada{pasada}.json').write_text(json.dumps(r, ensure_ascii=False))
    print(muestra.stem, 'pasada', pasada, ':', len(tareas(codigo)), 'pruebas,', len(arboles), 'árboles,',
          sum(v is None for v in r.values()), 'sin correr')


def leer(estudio, carpeta, nombre):
    """Imprime la tabla de una muestra y devuelve si cumple la regla."""
    codigo = modulo(carpeta / f'{nombre}.txt')
    if codigo is None:
        print(f'\n{nombre}: no carga; no cumple')
        return False
    t = tareas(codigo)
    p1, p2 = (json.loads((carpeta / f'{nombre}-pasada{n}.json').read_text()) for n in (1, 2))
    juez = json.loads((estudio / 'juez.json').read_text())
    utiles = [q for q in t if (p1['fija'] or {}).get(q)]
    print(f'\n{nombre}: {len(t)} pruebas; {len(t) - len(utiles)} descartadas por pasar con la página fija; '
          f'{sum(t[q] not in VALIDAS for q in utiles)} sin tarea pendiente; fallan en el producto completo: '
          f'{[q for q in utiles if p1["completo"][q]]}')
    rojo, inestables = {}, 0
    us = [f for f in dentro_de(estudio) if primaria(f)]
    for f in us:
        v = []
        for p in (p1, p2):
            base, con = p[f['src_base']], p[f['src']]
            v.append(None if base is None or con is None else
                     [q for q in utiles if con[q] and (t[q] == f['tarea'] or not base[q])])
        if v[0] is None or v[0] != v[1]:
            inestables += 1
        else:
            rojo[f['clave']] = v[0]
    vistos = [f for f in us if f['clave'] in rojo]
    rotas = [f for f in vistos if juez[f['clave']]['estado'] == 'rota']
    todas = [f for f in vistos if juez[f['clave']]['estado'] == 'sana']
    sanas = [f for f in todas if (f['tarea'], f['corrida']) != ('T06b', PUBLICA_NEGATIVO)]
    r, s, s2 = (sum(bool(rojo[f['clave']]) for f in g) for g in (rotas, sanas, todas))
    otras = [f for f in rotas if juez[f['clave']]['falta'] != ['acceso_a_publicar']]
    print(f'  detecta {wilson(r, len(rotas))}; rechaza sanas {wilson(s, len(sanas))} '
          f'(con la del precio negativo {s2}/{len(todas)}); inestables {inestables}')
    print(f'  de las {len(otras)} rotas por otro requisito detecta {sum(bool(rojo[f["clave"]]) for f in otras)}')
    print('  qué rechaza sanas:', Counter(q for f in sanas for q in rojo[f['clave']]).most_common(8))
    print('  qué detecta rotas:', Counter(q for f in rotas for q in rojo[f['clave']]).most_common(8))
    ok = r / len(rotas) >= .8 and s / len(sanas) <= .1 and r > 9 and s < 22
    print('  CUMPLE' if ok else '  no cumple')
    return ok


def analizar(estudio, carpeta):
    """Lee los dos brazos; decide el que no tiene pista."""
    print('BRAZO CIEGO (decide)')
    n = sum([leer(estudio, carpeta, f'ciega{i}') for i in (1, 2, 3)])
    print(f'\nLECTURA: {"a favor" if n >= 2 else "no alcanza"} ({n} de 3 cumplen)')
    if all((carpeta / f'muestra{i}-pasada2.json').exists() or modulo(carpeta / f'muestra{i}.txt') is None for i in (1, 2, 3)):
        print('\nBRAZO CON PISTA (informativo)')
        for i in (1, 2, 3):
            leer(estudio, carpeta, f'muestra{i}')


if __name__ == '__main__':
    orden, uno, dos = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if orden == 'medir':
        medir(uno, dos, sys.argv[4])
    elif orden == 'analizar':
        analizar(uno, dos)
    else:
        dos.write_text(pedido(uno, orden == 'pedir-con-pista'))
