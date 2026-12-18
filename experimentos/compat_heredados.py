"""Fase 1 de experimentos/plan-reconsideracion-20261218.md: ¿el plan declara los tests heredados
que una tarea contradice?

    python3 -I experimentos/compat_heredados.py <plan> <tarea> <sonda> [<sonda> ...]

<plan> es un checkout del plan; <tarea> su id (T06a); cada <sonda> es una carpeta `src/` con una
implementación que cumple el contrato de la tarea (por ejemplo, la de un ejecutor que el juez
premió). Por cada sonda copia el plan, pone esa `src/` encima y corre la suite heredada con
unittest. Los archivos de test que fallan tienen que estar todos declarados en un renglón del
contrato de la tarea que diga «reemplaza» y nombre los archivos entre comillas invertidas.

Sale 0 si todo archivo que falla está declarado, 1 si alguno no, 2 si no pudo medir.
No llama a ningún modelo.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def declarados(plan, tarea):
    """Los archivos `tests/...` nombrados en renglones del contrato que dicen «reemplaza»."""
    archivo = next(iter((plan / 'tareas').glob(f'{tarea}-*.md')), None)
    if archivo is None:
        return None
    nombres = set()
    for linea in archivo.read_text(encoding='utf-8').splitlines():
        if 'reemplaza' in linea:
            nombres.update(re.findall(r'`(tests/[^`]+\.py)`', linea))
    return nombres


def que_falla(plan, sonda):
    """Los archivos de test con FAIL o ERROR al correr la suite del plan con la `src/` de la sonda."""
    with tempfile.TemporaryDirectory() as tmp:
        cp = Path(tmp) / 'p'
        shutil.copytree(plan, cp, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        for f in Path(sonda).glob('*.py'):
            shutil.copy(f, cp / 'src' / f.name)
        r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-t', '.'],
                           cwd=cp, capture_output=True, text=True, timeout=600,
                           env={'PYTHONDONTWRITEBYTECODE': '1', 'PATH': '/usr/bin:/bin'})
        modulos = re.findall(r'^(?:FAIL|ERROR): \S+ \((tests\.[A-Za-z0-9_]+)\.', r.stderr, re.M)
        corrio = re.search(r'^Ran (\d+) test', r.stderr, re.M)
        if not corrio or corrio.group(1) == '0':
            return None
        return {m.replace('.', '/') + '.py' for m in modulos}


def main():
    plan, tarea, sondas = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3:]
    decl = declarados(plan, tarea)
    if decl is None or not sondas:
        print(f'⊘ no encontré la tarea {tarea} en {plan} o no hay sondas')
        return 2
    print(f'· {tarea} declara como reemplazados: {sorted(decl) or "ninguno"}')
    faltan = set()
    for s in sondas:
        falla = que_falla(plan, s)
        if falla is None:
            print(f'⊘ {s}: la suite no corrió ningún test')
            return 2
        print(f'· sonda {s}: fallan {sorted(falla) or "ninguno"}')
        faltan |= falla - decl
    if faltan:
        print(f'✗ fallan y el plan no los declara: {sorted(faltan)}')
        return 1
    print(f'✓ todo test heredado que falla con las {len(sondas)} sondas está declarado')
    return 0


if __name__ == '__main__':
    sys.exit(main())
