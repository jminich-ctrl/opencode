"""Pre-registro `preregistro-uso-contra-mutacion.md`: uso contra mutación sobre parches archivados.

    python3 -I uso_contra_mutacion.py <salida> inventario|juez|controles|uso|analisis

Trabaja sobre copias en <salida>/copias; en los originales sólo lee (git log, archive, rev-parse).
No llama a ningún modelo. Cada fase escribe su JSON y la siguiente lo lee.
"""
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BASE = Path.home() / 'prueba-clasificados-metodo'
JUEZ = BASE / 'juez-reservado-v2-20261210' / 'juez.py'
MAPA = BASE / 'fase1-plan-20261218' / 'mapa-final.json'
USO = BASE / 'fase1-plan-20261218' / 'plan' / 'pruebas-de-uso'
COMPLETO = BASE / 'fase2-ab-20261218' / 'ola1' / 'U2' / 'integrado'
SHA = {JUEZ: 'c374228dce641c33', MAPA: 'aa8eff145dd27f29'}
PRUEBAS = ('publicar', 'listar', 'persistencia', 'catalogo', 'buscar', 'ficha')
PROPIA = {'T07a': 'catalogo', 'T07b': 'buscar', 'T08b': 'ficha'}
PRIMARIAS = ('T06a', 'T06b', 'T07b', 'T08b')
ORDEN = ('T04', 'T05', 'T06a', 'T06b', 'T07a', 'T07b', 'T08a', 'T08b')
A_LA_VEZ = 2


def sh(args, cwd=None, timeout=180, entrada=None):
    """Corre un comando y devuelve (rc, salida combinada); 124 si se pasó del tiempo."""
    try:
        r = subprocess.run(args, cwd=cwd, input=entrada, capture_output=True, timeout=timeout,
                           env={'PATH': '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin',
                                'HOME': str(Path.home()), 'PYTHONDONTWRITEBYTECODE': '1',
                                'LANG': 'en_US.UTF-8'})
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, b'tiempo agotado'


def carpetas():
    """Las carpetas `fallidos-TNN` de las tandas 8 a 16, la de gemelos y la fase 2."""
    for tanda in sorted(BASE.glob('tanda*-2026*')) + [BASE / 'fase2-ab-20261218']:
        n = re.match(r'tanda(\d+)-', tanda.name)
        if n and int(n[1]) < 8:
            continue
        yield from sorted(c for c in tanda.rglob('fallidos-T*') if c.is_dir())


def ultimo_gate(texto):
    """(secciones con marca, veredicto 4b) del último gate completo del log, o (None, None)."""
    bloque = None
    for m in re.finditer(r'(?ms)^── 0\. Integridad.*?^GATE (?:ROJO|VERDE)', texto):
        bloque = m[0]
    if bloque is None:
        return None, None
    rojas, cuatro_b = [], None
    for seccion in re.split(r'(?m)^── ', bloque)[1:]:
        nombre = seccion.splitlines()[0]
        marcas = set(re.findall(r'(?m)^  (✗|✓|⚑)', seccion))
        if nombre.startswith('4b.'):
            cuatro_b = 'roja' if marcas & {'✗', '⚑'} else 'verde' if '✓' in marcas else None
        elif '✗' in marcas:
            rojas.append(nombre.split('.')[0])
    return rojas, cuatro_b


def base_del_parche(repo, archivos, momento):
    """El commit más nuevo, no posterior al parche, con las huellas iniciales que declara."""
    rc, sal = sh(['git', '-C', str(repo), 'log', '--all', '--format=%H %ct', '--date-order'])
    if rc:
        return None
    for linea in sal.decode().splitlines():
        commit, fecha = linea.split()
        if int(fecha) > momento:
            continue
        for ruta, antes, _ in archivos:
            rc, huella = sh(['git', '-C', str(repo), 'rev-parse', '-q', '--verify', f'{commit}:{ruta}'])
            existe = rc == 0
            if (set(antes) == {'0'}) == existe or (existe and not huella.decode().startswith(antes)):
                break
        else:
            return commit
    return None


def extraer(repo, commit, destino):
    """Deja en `destino` el árbol de `commit`."""
    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    rc, tar = sh(['git', '-C', str(repo), 'archive', commit])
    if rc == 0:
        rc, _ = sh(['tar', 'x', '-C', str(destino)], entrada=tar)
    return rc == 0


def huella_src(d):
    """Huella del contenido de `src/`."""
    h = hashlib.sha256()
    for f in sorted((d / 'src').rglob('*.py')):
        h.update(str(f.relative_to(d)).encode() + b'\0' + f.read_bytes() + b'\0')
    return h.hexdigest()[:16]


def una_unidad(salida, parche):
    """Reconstruye un parche del ejecutor; devuelve su ficha, con `fuera` si se excluye."""
    texto = parche.read_text(errors='replace')
    trozos = re.split(r'(?m)^(?=diff --git )', texto)[1:]
    rutas = [re.match(r'diff --git a/(\S+)', t)[1] for t in trozos]
    if not any(r.startswith('src/') for r in rutas) or any(r.startswith('tests/') for r in rutas):
        return None
    corrida = parche.parent.parent
    u = {'parche': str(parche.relative_to(BASE)), 'corrida': str(corrida.relative_to(BASE)),
         'tarea': parche.parent.name.split('-')[1]}
    logs = list(parche.parent.glob(f'*-{parche.stem[7:]}.log'))
    if not logs:
        return {**u, 'fuera': 'sin log'}
    u['rojas'], u['mutacion'] = ultimo_gate(logs[0].read_text(errors='replace'))
    if u['mutacion'] is None:
        return {**u, 'fuera': 'mutación no evaluada'}
    src = [(r, t) for r, t in zip(rutas, trozos) if r.startswith('src/')]
    archivos = []
    for ruta, t in src:
        m = re.search(r'(?m)^index ([0-9a-f]+)\.\.([0-9a-f]+)', t)
        if not m:
            return {**u, 'fuera': 'parche sin huella'}
        archivos.append((ruta, m[1], m[2]))
    momento = datetime.strptime(parche.stem[7:], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    repo = corrida / 'proyecto'
    commit = base_del_parche(repo, archivos, int(momento.timestamp()))
    if commit is None:
        return {**u, 'fuera': 'sin commit base'}
    clave = hashlib.sha256(u['parche'].encode()).hexdigest()[:12]
    con, sin = salida / 'copias' / clave / 'con', salida / 'copias' / clave / 'base'
    if not (extraer(repo, commit, con) and extraer(repo, commit, sin)):
        return {**u, 'fuera': 'no se pudo extraer la base'}
    rc, sal = sh(['git', 'apply', '--include=src/*', '-'], cwd=con, entrada=parche.read_bytes())
    if rc:
        return {**u, 'fuera': 'no aplica: ' + sal.decode(errors='replace')[:80]}
    for ruta, _, despues in archivos:
        f = con / ruta
        if set(despues) == {'0'}:
            igual = not f.exists()
        else:
            igual = f.exists() and sh(['git', 'hash-object', '--no-filters', ruta], cwd=con)[1].decode().startswith(despues)
        if not igual:
            return {**u, 'fuera': 'la huella final no coincide'}
    return {**u, 'clave': clave, 'commit': commit, 'src': huella_src(con), 'src_base': huella_src(sin)}


def inventario(salida):
    """Reconstruye las unidades, saca duplicados y escribe `inventario.json`."""
    parches = [p for c in carpetas() for p in sorted(c.glob('parche-*.diff'))]
    with ThreadPoolExecutor(A_LA_VEZ) as e:
        fichas = [f for f in e.map(lambda p: una_unidad(salida, p), parches) if f]
    grupos = {}
    for f in fichas:
        if 'fuera' not in f:
            grupos.setdefault((f['tarea'], f['src']), []).append(f)
    for g in grupos.values():
        if len({f['mutacion'] for f in g}) > 1:
            for f in g:
                f['fuera'] = 'mismo árbol, mutación distinta'
        for f in g[1:]:
            f.setdefault('fuera', 'duplicada')
    (salida / 'inventario.json').write_text(json.dumps(fichas, ensure_ascii=False, indent=1))
    print(len(parches), 'parches;', len(fichas), 'del ejecutor')
    print('afuera:', dict(Counter(f['fuera'].split(':')[0] for f in fichas if 'fuera' in f)))
    dentro = [f for f in fichas if 'fuera' not in f]
    print('adentro por tarea:', dict(Counter(f['tarea'] for f in dentro)))
    print('primaria por tarea:', dict(Counter(f['tarea'] for f in dentro if primaria(f))))


def primaria(f):
    """¿La unidad es de la población primaria?"""
    return f['tarea'] in PRIMARIAS and not f['rojas']


def dentro_de(salida):
    """Las unidades que siguen adentro según el inventario."""
    return [f for f in json.loads((salida / 'inventario.json').read_text()) if 'fuera' not in f]


def juzgar(d):
    """Requisitos que pasa `d` según el juez, o None si no emitió los 16 veredictos."""
    _, sal = sh([sys.executable, '-I', str(JUEZ), str(d)], timeout=240)
    marcas = re.findall(r'(?m)^([✓✗]) (\w+)$', sal.decode(errors='replace'))
    return sorted(n for m, n in marcas if m == '✓') if len(marcas) == 16 else None


def juez(salida):
    """Corre el juez dos veces sobre cada unidad y su base; escribe `juez.json` sin mutación."""
    for f, h in SHA.items():
        if not hashlib.sha256(f.read_bytes()).hexdigest().startswith(h):
            sys.exit(f'el instrumento cambió: {f}')
    mapa = json.loads(MAPA.read_text())
    us = dentro_de(salida)
    copias = {f[k]: salida / 'copias' / f['clave'] / c for f in us
              for k, c in (('src', 'con'), ('src_base', 'base'))}
    with ThreadPoolExecutor(A_LA_VEZ) as e:
        pasa = dict(zip(copias, e.map(lambda d: (juzgar(d), juzgar(d)), copias.values())))
    r = {}
    for f in us:
        (a, a2), (b, b2) = pasa[f['src']], pasa[f['src_base']]
        if a is None or b is None or a != a2 or b != b2:
            r[f['clave']] = {'estado': 'juez inestable'}
            continue
        exige = set(b) | {q for q, t in mapa.items() if t == f['tarea']}
        antes = {q for q, t in mapa.items()
                 if t is None or ORDEN.index(t) < ORDEN.index(f['tarea'])}
        falta = sorted(exige - set(a))
        r[f['clave']] = {'estado': 'rota' if falta else 'sana', 'falta': falta,
                         'base_limpia': antes <= set(b)}
    (salida / 'juez.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
    prim = [f for f in us if primaria(f)]
    print('árboles juzgados:', len(copias))
    print('primaria:', dict(Counter(r[f['clave']]['estado'] for f in prim)))


def usar(d, prueba):
    """¿`d` pasa la prueba de uso? Copia las pruebas congeladas encima de las del árbol."""
    destino = d / 'pruebas-de-uso'
    if not (destino / '.congeladas').exists():
        shutil.rmtree(destino, ignore_errors=True)
        shutil.copytree(USO, destino, ignore=shutil.ignore_patterns('__pycache__'))
        (destino / '.congeladas').touch()
    return sh(['bash', f'pruebas-de-uso/{prueba}.sh'], cwd=d, timeout=90)[0] == 0


FIJA = '''from http.server import BaseHTTPRequestHandler, HTTPServer
class M(BaseHTTPRequestHandler):
    def do_GET(self):
        c = "<html><body><h1>Avisos</h1><article>Mesa de madera</article></body></html>".encode()
        self.send_response(200); self.send_header("Content-Length", str(len(c))); self.end_headers(); self.wfile.write(c)
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0))); self.do_GET()
    def log_message(self, *a): pass
def crear_servidor(puerto, base): return HTTPServer(("127.0.0.1", puerto), M)
'''


def controles(salida):
    """Los tres controles; sale 1 si alguno falla."""
    fija = salida / 'copias' / 'fija'
    shutil.rmtree(fija, ignore_errors=True)
    (fija / 'src').mkdir(parents=True)
    (fija / 'src' / '__init__.py').touch()
    (fija / 'src' / 'web.py').write_text(FIJA)
    arranca = sh([sys.executable, '-c', 'from src.web import crear_servidor; crear_servidor(0, "x")'], cwd=fija)[0] == 0
    pasan = [p for p in PRUEBAS if usar(fija, p)]
    print('1. página fija: arranca', arranca, '; pasa', pasan)
    entero = salida / 'copias' / 'completo'
    shutil.rmtree(entero, ignore_errors=True)
    shutil.copytree(COMPLETO, entero, ignore=shutil.ignore_patterns('.git', '__pycache__'))
    fallan = [p for p in PRUEBAS if not usar(entero, p)]
    print('3. producto completo: falla', fallan)
    ok = arranca and not pasan and not fallan
    for tarea in ('T07b', 'T08b'):
        bases = {f['src_base']: f['clave'] for f in dentro_de(salida) if f['tarea'] == tarea}
        n = sum(usar(salida / 'copias' / c / 'base', PROPIA[tarea]) for c in bases.values())
        print(f'2. bases de {tarea} que ya pasan {PROPIA[tarea]}: {n} de {len(bases)}')
        ok = ok and bases and n == 0
    (salida / 'controles.json').write_text(json.dumps({'ok': bool(ok)}))
    print('controles:', 'pasan' if ok else 'FALLAN')
    return 0 if ok else 1


def exigir_controles(salida):
    """Corta si los controles no pasaron."""
    if not json.loads((salida / 'controles.json').read_text())['ok']:
        sys.exit('los controles no pasaron')


def uso(salida):
    """Corre las pruebas de uso sobre base y unidad; escribe `uso.json`."""
    exigir_controles(salida)

    def una(f):
        d = salida / 'copias' / f['clave']
        exige = [p for p in PRUEBAS if p == PROPIA.get(f['tarea']) or usar(d / 'base', p)]
        return f['clave'], {'exige': exige, 'falla': [p for p in exige if not usar(d / 'con', p)]}
    with ThreadPoolExecutor(A_LA_VEZ) as e:
        r = dict(e.map(una, dentro_de(salida)))
    pasada = 'uso2.json' if (salida / 'uso.json').exists() else 'uso.json'
    (salida / pasada).write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(pasada, 'unidades:', len(r))


def wilson(k, n, z=1.96):
    """Texto `k/n = p [ic]` con intervalo de Wilson al 95 %."""
    if not n:
        return '0/0'
    p, c = k / n, 1 + z * z / n
    m, r = (p + z * z / (2 * n)) / c, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / c
    return f'{k}/{n} = {p:.0%} [{m - r:.0%}, {m + r:.0%}]'


def decidir(rotas, sanas, uso_r, uso_s, mut_r, mut_s):
    """La regla del pre-registro: cuántas rotas y sanas hay, y cuántas pone en rojo cada juez."""
    if rotas < 8 or sanas < 8:
        return 'inconcluso'
    if uso_r / rotas >= .8 and uso_s / sanas <= .1 and uso_r > mut_r and uso_s < mut_s:
        return 'a favor'
    return 'no alcanza'


def analisis(salida):
    """Cruza verdad, mutación y uso; imprime la tabla y la lectura de la regla."""
    exigir_controles(salida)
    j, w, w2 = (json.loads((salida / f'{n}.json').read_text()) for n in ('juez', 'uso', 'uso2'))
    us = [{**f, **j[f['clave']], **w[f['clave']]} for f in dentro_de(salida)]
    distintas = [f for f in us if w[f['clave']] != w2[f['clave']]]
    print('uso inestable, afuera:', [(f['tarea'], f['corrida']) for f in distintas])
    us = [f for f in us if f not in distintas]
    grupos = {'PRIMARIA': [f for f in us if primaria(f)],
              '(a) primaria con base limpia': [f for f in us if primaria(f) and f.get('base_limpia')],
              '(c) otras tareas, resto en verde': [f for f in us if not f['rojas'] and not primaria(f)]}
    for nombre, g in grupos.items():
        rotas, sanas = ([f for f in g if f['estado'] == e] for e in ('rota', 'sana'))
        print(f'\n{nombre}: {len(rotas)} rotas de {len({f["corrida"] for f in rotas})} corridas, '
              f'{len(sanas)} sanas de {len({f["corrida"] for f in sanas})}, '
              f'{len(g) - len(rotas) - len(sanas)} con juez inestable')
        n = []
        for juez_, rojo in (('uso', lambda f: bool(f['falla'])), ('mutación', lambda f: f['mutacion'] == 'roja')):
            r, s = sum(map(rojo, rotas)), sum(map(rojo, sanas))
            n += [r, s]
            print(f'  {juez_:9} detecta rotas {wilson(r, len(rotas))}; rechaza sanas {wilson(s, len(sanas))}')
        if nombre == 'PRIMARIA':
            print('  LECTURA:', decidir(len(rotas), len(sanas), *n))
            for f in rotas:
                print('   rota', f['tarea'], f['corrida'], 'falta', f['falta'], '| mutación', f['mutacion'],
                      '| uso falla', f['falla'])


if __name__ == '__main__':
    destino = Path(sys.argv[1]).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    fases = {'inventario': inventario, 'juez': juez, 'controles': controles, 'uso': uso, 'analisis': analisis}
    sys.exit(fases[sys.argv[2]](destino) or 0)
