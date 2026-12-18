"""Fase 0, sensibilidad del juez por tarea (experimentos/plan-reconsideracion-20261218.md).

    python3 -I experimentos/sensibilidad_juez.py <carpeta_de_la_fase_0>

En corridas donde T05, T06a y T06b se integraron, copia integrado/ y devuelve el archivo de UNA
tarea al contenido que tenía antes de «Integrar TNN» (primer padre del merge, leído con git show
del repo proyecto/, sin escribir en él). Juzga la copia y lista qué requisitos se cayeron.
Después cruza: los requisitos que las unidades E1 de esa tarea ganaron en M3 tienen que estar
entre los que se caen al sacarla (si no, el juez premió otra cosa que la tarea).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rejuzgar_frenados import BASE, copiar, juzgar, sh  # noqa: E402

CORRIDAS = ['tanda16-20261217/ola1/U1', 'tanda15-20261215/ola2/U2', 'tanda12-20261214/ola2/U1']
TAREAS = {'T05': 'src/datos.py', 'T06a': 'src/vistas.py', 'T06b': 'src/web.py'}


def antes_de_integrar(repo, tarea):
    """El primer padre del commit «Integrar <tarea>» en main, o None."""
    rc, sal = sh(['git', '-C', str(repo), 'log', '--first-parent', 'main', '--format=%H %s'], timeout=60)
    for linea in sal.splitlines():
        h, _, s = linea.partition(' ')
        if s.strip() == f'Integrar {tarea}':
            return h + '^1'
    return None


def main():
    salida = Path(sys.argv[1]).resolve()
    filas = []
    for rel in CORRIDAS:
        c = BASE / rel
        base = juzgar(copiar(c / 'integrado', salida / 'sens' / rel.replace('/', '__') / 'integrado'))
        for tarea, archivo in TAREAS.items():
            ref = antes_de_integrar(c / 'proyecto', tarea)
            if ref is None or base is None:
                filas.append({'corrida': rel, 'tarea': tarea, 'error': 'sin merge o sin juez base'})
                continue
            cp = copiar(c / 'integrado', salida / 'sens' / rel.replace('/', '__') / f'sin-{tarea}')
            rc, _ = sh(['git', '-C', str(c / 'proyecto'), 'cat-file', '-e', f'{ref}:{archivo}'], timeout=60)
            if rc == 0:
                import subprocess
                (cp / archivo).write_bytes(subprocess.run(
                    ['git', '-C', str(c / 'proyecto'), 'show', f'{ref}:{archivo}'], capture_output=True).stdout)
            else:
                (cp / archivo).unlink(missing_ok=True)
            ahora = juzgar(cp)
            cae = sorted(set(base) - set(ahora or [])) if ahora is not None else None
            filas.append({'corrida': rel, 'tarea': tarea, 'base': base, 'sin_tarea': ahora, 'cae': cae})
            print(f'{rel} sin {tarea}: cae {cae}', flush=True)
    (salida / 'sensibilidad.json').write_text(json.dumps(filas, ensure_ascii=False, indent=1))

    ganados = {}
    for l in open(salida / 'unidades.jsonl'):
        u = json.loads(l)
        if u['estrato'] == 'E1' and u.get('nulo_ok') and u.get('m3_gana'):
            ganados.setdefault(u['tarea'], set()).update(u['m3_gana'])
    print('\n# Cruce: lo que E1 ganó contra lo que cae al sacar la tarea')
    for tarea in TAREAS:
        caen = set().union(*[set(f['cae'] or []) for f in filas if f['tarea'] == tarea and f.get('cae') is not None] or [set()])
        g = ganados.get(tarea, set())
        print(f'{tarea}: cae al sacarla {sorted(caen)}; E1 ganó {sorted(g)}; '
              f'ganado fuera de lo que cae: {sorted(g - caen) or "nada"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
