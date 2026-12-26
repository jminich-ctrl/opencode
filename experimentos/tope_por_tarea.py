"""Pre-registro `preregistro-tope-por-tarea.md`: simula topes sobre los `intentos.csv`.

    python3 -I tope_por_tarea.py <carpeta raíz> [<carpeta raíz> ...]
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

TOPES = (1, 2, 4)


def filas(registro):
    """Las filas de intentos de agente de un registro: (fecha, tarea, etapa, veredicto, segundos)."""
    with registro.open(errors='replace') as f:
        for r in csv.reader(f):
            if len(r) >= 7 and r[0].startswith('20') and r[4].isdigit() and r[5] != 'humano':
                yield r[0], r[2], r[-1], r[3], int(r[4])


def costos(registros):
    """{(registro, tarea): (segundos hasta cerrar o en total, cerró, segundos en total)} y los excluidos."""
    vistas, salida, afuera = set(), {}, 0
    for reg in sorted(registros):
        propias = defaultdict(list)
        for f in filas(reg):
            clave = (f[0], f[1], f[2], f[4])
            if clave not in vistas:
                vistas.add(clave)
                propias[f[1]].append(f)
        if not any(f[2] == 'escribir-tests' for fs in propias.values() for f in fs):
            afuera += len(propias)
            continue
        for tarea, fs in propias.items():
            fs.sort()
            gasto, cerro = 0, None
            for _, _, etapa, veredicto, seg in fs:
                gasto += seg
                if cerro is None and etapa == 'implementacion' and veredicto == 'VERDE':
                    cerro = gasto
            salida[reg, tarea] = (cerro, gasto)
    return salida, afuera


def elegir(cerradas):
    """El menor tope que conserva al menos el 90 % de `cerradas` (segundos), según la regla."""
    if len(cerradas) < 20:
        return 'inconcluso'
    return next((f'{h} h' for h in TOPES if sum(c <= h * 3600 for c in cerradas) >= .9 * len(cerradas)), 'sin tope')


def main(raices):
    """Imprime la simulación total y por proyecto."""
    registros = {p.resolve() for r in raices for d in range(6) for p in Path(r).glob('*/' * d + '.metricas/intentos.csv')}
    tareas, afuera = costos(registros)
    cerradas = [c for c, _ in tareas.values() if c is not None]
    total = sum(g for _, g in tareas.values())
    print(f'{len(registros)} registros; {len(tareas)} tareas con pipeline, {len(cerradas)} cerradas; '
          f'{afuera} tareas afuera; {total / 3600:.1f} h')
    for h in TOPES:
        s = h * 3600
        print(f'tope {h} h: conserva {sum(c <= s for c in cerradas)}/{len(cerradas)}, '
              f'ahorra {sum(max(0, g - s) for _, g in tareas.values()) / 3600:.1f} h')
    print('REGLA:', elegir(cerradas))
    for (reg, tarea), (c, g) in sorted(tareas.items(), key=lambda x: -x[1][1])[:12]:
        print(f'  {g / 3600:5.1f} h {"cerró a las %.1f h" % (c / 3600) if c is not None else "no cerró"}  {tarea}  {reg.parent.parent}')


if __name__ == '__main__':
    main(sys.argv[1:])
