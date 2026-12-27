"""Rojos falsos de los gemelos fuera del catálogo: cada tarea de cada proyecto dado, sobre una copia.

    python3 -I gemelos_otros_proyectos.py <proyecto>...

Informa el código de `_gemelos.py --correr` por tarea; un 1 hay que leerlo a mano.
"""
import re
import shutil
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from uso_contra_mutacion import sh  # noqa: E402

GEMELOS = Path(__file__).resolve().parent.parent / 'scripts' / '_gemelos.py'


def una(origen):
    """[(tarea, código, primera línea y rojos)] de un proyecto, corrido sobre una copia."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / 'p'
        shutil.copytree(origen, d, ignore=shutil.ignore_patterns('.git', 'node_modules', '.venv', '__pycache__'))
        plan = (d / 'PLAN.md').read_text()
        res = []
        for md in sorted((d / 'tareas').glob('T*.md')):
            texto = md.read_text()
            tid = md.name.split('-')[0]
            m = (re.search(r'`([^`]*\.py)`, *clase `\w+`', texto)
                 or re.search(rf'(?m)^\| *{tid} *\| *`?([^|` ]*test[^|` ]*\.py)`? *\|', plan))
            if not m or not (d / m[1]).exists():
                res.append((tid, 'sin test', ''))
                continue
            rc, sal = sh([sys.executable, '-B', str(GEMELOS), '--correr', str(md.relative_to(d)), m[1]], cwd=d)
            res.append((tid, rc, sal.decode(errors='replace').strip()[:600]))
        return res


if __name__ == '__main__':
    ps = [Path(x) for x in sys.argv[1:]]
    total = Counter()
    with ThreadPoolExecutor(4) as e:
        for p, r in zip(ps, e.map(una, ps)):
            print(p, dict(Counter(str(c) for _, c, _ in r)))
            total.update(str(c) for _, c, _ in r)
            for tid, c, sal in r:
                if c in (0, 1, 2, 4):
                    print('   ', tid, c, sal[:400])
    print('TOTAL', dict(total))
