"""Reparto por causa de los intentos no verdes de la fase que escribe los tests.

Para cada fila de .metricas/intentos.csv (etapa escribir-tests, veredicto != VERDE):
1. la categoría de su motivo según scripts/_atribucion.py;
2. el transcript del intento en ~/fallidos-<tarea>/intento-<ts>.log, el primero con
   timestamp entre 30 s antes y 3 h después de la fila;
3. en ese transcript, por qué estaba roja la suite en el último gate que corrió.
"""
import csv, re, os, glob, collections, datetime as dt, sys
sys.path.insert(0, 'scripts')
from _atribucion import de_quien_es
home = os.path.expanduser('~')
ansi = re.compile(r'\x1b\[[0-9;]*m')

def ts(p):
    m = re.search(r'(\d{8}T\d{6}Z)', p)
    return dt.datetime.strptime(m.group(1), '%Y%m%dT%H%M%SZ') if m else None

def causa_del_log(p):
    L = [ansi.sub('', x) for x in open(p, errors='replace')]
    texto = ''.join(L)
    fin = [i for i, x in enumerate(L) if re.match(r'GATE (ROJO|VERDE)', x)]
    if fin:
        j = fin[-1]
        k = max([i for i, x in enumerate(L[:j]) if x.startswith('── 1.')] or [0])
        tramo = ''.join(L[max(0, k - 80):j])
    else:
        tramo = texto
    if re.search(r"No module named '?(fastapi|pymysql|sqlalchemy|pydantic)", tramo):
        return 'entorno: dependencia del proyecto ausente (bug de PATH, nuestro)'
    if re.search(r'Cannot find native binding|npm has a bug', tramo):
        return 'entorno: binario nativo de npm (nuestro)'
    if re.search(r'error during collection|collected 0 items|ImportError', tramo):
        return 'el test no colecta: import o sintaxis (del modelo)'
    if re.search(r'FAILED|AssertionError|AssertionError|expected .* to', tramo):
        return 'tests en rojo por aserción (del modelo)'
    if not fin:
        return 'sin gate en el transcript'
    return 'gate rojo sin detalle legible'

r = list(csv.DictReader(open('.metricas/intentos.csv')))
f = [x for x in r if x['etapa'] == 'escribir-tests' and x['veredicto'] != 'VERDE']
print(f'{len(f)} intentos no verdes de escribir-tests en .metricas/intentos.csv')
por_motivo = collections.Counter(); por_log = collections.Counter(); cruce = collections.Counter()
for x in f:
    mot = ansi.sub('', x['motivo'] or '')
    if re.search(r'(Read|Edit) .* failed', mot):
        clase_motivo = 'Read/Edit failed (línea de herramienta de OpenCode)'
    else:
        clase_motivo = de_quien_es(mot) + ': ' + re.sub(r'\d+', 'N', mot.strip())[:50]
    por_motivo[clase_motivo] += 1
    fe = dt.datetime.strptime(x['fecha'], '%Y-%m-%dT%H:%M:%SZ')
    cands = [(ts(p), p) for p in glob.glob(f"{home}/fallidos-{x['tarea']}/intento-*.log") if ts(p)]
    cands = [c for c in cands if dt.timedelta(seconds=-30) <= c[0] - fe <= dt.timedelta(hours=3)]
    causa = causa_del_log(min(cands)[1]) if cands else 'sin transcript conservado'
    por_log[causa] += 1
    cruce[(clase_motivo.split(':')[0][:40], causa)] += 1
print('\n## Por el motivo registrado'); [print(f'{v:3} {k}') for k, v in por_motivo.most_common()]
print('\n## Por el transcript'); [print(f'{v:3} {k}') for k, v in por_log.most_common()]
print('\n## Cruce motivo → transcript'); [print(f'{v:3} {a}  →  {b}') for (a, b), v in cruce.most_common()]
