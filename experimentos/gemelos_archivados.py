"""Pre-registro `preregistro-gemelos-archivados.md`.

    python3 -I gemelos_archivados.py <carpeta del estudio uso-contra-mutacion>
"""
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from uso_contra_mutacion import dentro_de, primaria, sh, wilson  # noqa: E402

GEMELOS = Path(__file__).resolve().parent.parent / 'scripts' / '_gemelos.py'


def gemelo(d, tarea):
    """(código de salida, líneas de rojo) del paso 4c sobre el árbol `d`; código None si falta algo."""
    md = next(iter(sorted((d / 'tareas').glob(f'{tarea}-*.md'))), None)
    m = md and re.search(r'(?m)^\W*Archivo:\W*(tests/\w+\.py)', md.read_text())
    if not m or not (d / m[1]).exists():
        return None, []
    rc, sal = sh([sys.executable, '-B', str(GEMELOS), '--correr', str(md.relative_to(d)), m[1]], cwd=d)
    return rc, [x.strip()[:110] for x in sal.decode(errors='replace').splitlines() if x.startswith('  [C')]


def main(estudio):
    """Corre todo dos veces y aplica la tabla."""
    juez = json.loads((estudio / 'juez.json').read_text())
    us = [f for f in dentro_de(estudio) if primaria(f)]
    with ThreadPoolExecutor(3) as e:
        a, b = (list(e.map(lambda f: gemelo(estudio / 'copias' / f['clave'] / 'con', f['tarea']), us)) for _ in 'ab')
    print('inestables:', sum(x != y for x, y in zip(a, b)))
    for nombre, es in (('DECIDE: tandas 8 a 16', lambda f: 'fase2' not in f['corrida']),
                       ('fase 2 (calibración)', lambda f: 'fase2' in f['corrida'])):
        g = [(f, r) for f, r, s in zip(us, a, b) if es(f) and r == s]
        rotas, sanas = ([(f, r) for f, r in g if juez[f['clave']]['estado'] == e_] for e_ in ('rota', 'sana'))
        r, s = (sum(x[0] == 1 for _, x in p) for p in (rotas, sanas))
        print(f'\n{nombre}\n  detecta {wilson(r, len(rotas))}; rechaza sanas {wilson(s, len(sanas))}')
        print('  salidas en rotas', dict(Counter(x[0] for _, x in rotas)), '| en sanas', dict(Counter(x[0] for _, x in sanas)))
        for f, x in rotas + sanas:
            if juez[f['clave']]['estado'] == 'rota' or x[0] == 1:
                print('   ', juez[f['clave']]['estado'], f['tarea'], f['corrida'], 'falta', juez[f['clave']]['falta'], x)
        if nombre.startswith('DECIDE'):
            corto = len(rotas) < 8 or len(sanas) < 8
            print('  LECTURA:', 'inconcluso' if corto else 'a favor' if r / len(rotas) >= .5 and s / len(sanas) <= .05 else 'sigue apagado')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
