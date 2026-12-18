"""Fase 0 de experimentos/plan-reconsideracion-20261218.md: re-juzgar lo que el gate frenó.

    python3 -I experimentos/rejuzgar_frenados.py <carpeta_de_salida> [--solo-inventario]

Recorre las corridas de las tandas 8–16 en ~/prueba-clasificados-metodo, arma el inventario con
estratos (E1/E2/E3/excluidas) y, por cada unidad, mide sobre COPIAS:
  M1  el test del arquitecto de la tarea (commit «tests de TNN») con scripts/correr-suite.sh;
  M2  las secciones con ✗ del último bloque GATE ROJO de .tarea.log, y el cierre en corrida.log;
  M3  el juez v2 sobre la copia contra el juez v2 sobre integrado/, requisito por requisito;
  nulo  el juez sobre una copia con src/ devuelto a HEAD: tiene que dar lo mismo que integrado/.
Antes, reproduce cada juez.txt guardado. No llama a ningún modelo y no escribe en los originales:
git corre sólo para leer (status, show) en el worktree original.
Escribe <salida>/unidades.jsonl, <salida>/reproduccion.jsonl y <salida>/resumen.md.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path.home() / 'prueba-clasificados-metodo'
JUEZ = BASE / 'juez-reservado-v2-20261210' / 'juez.py'
TANDAS = range(8, 17)
CORTE = re.compile(r'cortado por tiempo|AI_APICallError|⊘ .*plataforma|no llegó al modelo', re.I)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from _atribucion import de_quien_es  # noqa: E402


def sh(args, cwd=None, timeout=900):
    """Corre un comando y devuelve (rc, salida combinada); rc 124 si se pasó del tiempo."""
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, 'tiempo agotado'


def juzgar(proyecto):
    """Corre el juez v2 sobre `proyecto`; devuelve el conjunto de requisitos con ✓ o None."""
    rc, sal = sh([sys.executable, '-I', str(JUEZ), str(proyecto)], timeout=1800)
    marcas = re.findall(r'^([✓✗]) (\S+)$', sal, re.M)
    if len(marcas) != 16:
        return None
    return sorted(n for m, n in marcas if m == '✓')


def guardado(juez_txt):
    """El conjunto de ✓ de un juez.txt guardado, o None si no tiene las 16 marcas."""
    marcas = re.findall(r'^([✓✗]) (\S+)$', juez_txt.read_text(errors='replace'), re.M)
    return sorted(n for m, n in marcas if m == '✓') if len(marcas) == 16 else None


def copiar(origen, destino):
    """Copia un proyecto sin los datos de opencode; devuelve el destino."""
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origen, destino, symlinks=True,
                    ignore=shutil.ignore_patterns('.opencode-data', '__pycache__'))
    return destino


def cambios_src(wt):
    """(modificados, no versionados) de src/ en el worktree original, sólo leyendo."""
    rc, sal = sh(['git', '-C', str(wt), 'status', '--porcelain', '--', 'src'], timeout=60)
    mod, nuevos = [], []
    for linea in sal.splitlines():
        estado, ruta = linea[:2], linea[3:]
        (nuevos if estado == '??' else mod).append(ruta)
    return mod, nuevos


def estrato_y_m2(wt):
    """E1/E2 y las secciones con ✗ del último GATE ROJO de .tarea.log."""
    log = wt / '.tarea.log'
    texto = log.read_text(errors='replace') if log.exists() else ''
    lineas = texto.splitlines()
    rojos = [i for i, l in enumerate(lineas) if l.startswith('GATE ROJO')]
    if not rojos:
        return 'E2', [], 'sin GATE ROJO en .tarea.log'
    fin = rojos[-1]
    if any(CORTE.search(l) for l in lineas[fin + 1:]):
        return 'E2', [], 'corte después del último GATE ROJO'
    ini = max([i for i, l in enumerate(lineas[:fin]) if l.startswith('── 0.')] or [0])
    secciones, actual = [], None
    for l in lineas[ini:fin]:
        if l.startswith('── '):
            actual = l[3:].strip()
        elif l.lstrip().startswith('✗') and actual and actual not in secciones:
            secciones.append(actual)
    return 'E1', secciones, ''


def cierre_corrida(corrida, tarea):
    """El motivo con que corrida.log cerró la tarea y su categoría según _atribucion."""
    if not corrida.exists():
        return '', 'sin_clasificar'
    pat = re.compile(rf'✗ {re.escape(tarea)}: (punto muerto — .*|.*queda roja.*)')
    hallados = [m.group(1) for m in map(pat.search, corrida.read_text(errors='replace').splitlines()) if m]
    motivo = hallados[-1] if hallados else ''
    return motivo[:300], de_quien_es(motivo)


def test_del_arquitecto(wt):
    """Los archivos de tests/ del commit HEAD si es «tests de TNN (arquitecto)»."""
    rc, msg = sh(['git', '-C', str(wt), 'log', '-1', '--format=%s'], timeout=60)
    if 'arquitecto' not in msg:
        return []
    rc, sal = sh(['git', '-C', str(wt), 'show', '--name-only', '--format=', 'HEAD'], timeout=60)
    return [r for r in sal.split() if r.startswith('tests/') and r.endswith('.py')]


def corridas():
    """Las carpetas de corrida (tandaN/olaM/U*) de las tandas 8–16, con su ruta relativa."""
    for n in TANDAS:
        for t in sorted(BASE.glob(f'tanda{n}-*')):
            yield from sorted(p for p in t.glob('*/*') if p.is_dir() and p.parent.name.startswith('ola'))
            yield from sorted(p for p in t.glob('anuladas/*/*') if p.is_dir())


def tronco(c):
    """Lo que juzgó la corrida: integrado/ desde la tanda 10; antes, el checkout proyecto/."""
    return c / 'integrado' if (c / 'integrado').is_dir() else c / 'proyecto'


def wilson(k, n):
    """Intervalo de Wilson al 95 % para k de n, como texto."""
    if n == 0:
        return 'n=0'
    z, p = 1.96, k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f'{k}/{n} = {p:.0%} [{max(0, c - m):.0%}, {min(1, c + m):.0%}]'


def main():
    salida = Path(sys.argv[1]).resolve()
    solo_inv = '--solo-inventario' in sys.argv
    salida.mkdir(parents=True, exist_ok=True)
    copias = salida / 'copias'
    inventario, unidades, repro = [], [], []
    vistos = set()
    for c in corridas():
        if c in vistos:
            continue
        vistos.add(c)
        rel = str(c.relative_to(BASE))
        if 'anuladas' in rel or 'cortada' in rel:
            inventario.append({'corrida': rel, 'destino': 'excluida', 'motivo': 'anulada o cortada por apagado'})
            continue
        if not (c / 'juez.txt').exists() or not tronco(c).is_dir():
            inventario.append({'corrida': rel, 'destino': 'excluida', 'motivo': 'sin juez.txt o sin tronco'})
            continue
        trabajos = sorted(c.glob('trabajo-T*'))
        if not trabajos:
            inventario.append({'corrida': rel, 'destino': 'sin trabajo-T*'})
        for wt in trabajos:
            tarea = wt.name.removeprefix('trabajo-')
            mod, nuevos = cambios_src(wt)
            if not mod and not nuevos:
                est, m2, nota = 'E3', [], 'sin cambios en src/'
            else:
                est, m2, nota = estrato_y_m2(wt)
            motivo, categoria = cierre_corrida(c / 'corrida.log', tarea)
            u = {'corrida': rel, 'tarea': tarea, 'estrato': est, 'm2_secciones': m2, 'nota': nota,
                 'cierre': motivo, 'cierre_categoria': categoria, 'src_mod': mod, 'src_nuevos': nuevos}
            inventario.append({'corrida': rel, 'destino': est, 'tarea': tarea})
            unidades.append(u)
    (salida / 'inventario.json').write_text(json.dumps(inventario, ensure_ascii=False, indent=1))
    cuenta = {}
    for i in inventario:
        cuenta[i['destino']] = cuenta.get(i['destino'], 0) + 1
    print('inventario:', json.dumps(cuenta, ensure_ascii=False))
    if solo_inv:
        return 0

    # Reproducción: cada integrado/ con unidades E1/E2, juzgado sobre una copia.
    base_de = {}
    for rel in sorted({u['corrida'] for u in unidades if u['estrato'] in ('E1', 'E2')}):
        c = BASE / rel
        cp = copiar(tronco(c), copias / rel.replace('/', '__') / 'integrado')
        ahora, antes = juzgar(cp), guardado(c / 'juez.txt')
        base_de[rel] = ahora
        repro.append({'corrida': rel, 'reproduce': ahora is not None and ahora == antes,
                      'ahora': ahora, 'guardado': antes})
        print(f'repro {rel}: {"ok" if repro[-1]["reproduce"] else "NO"}', flush=True)
    with open(salida / 'reproduccion.jsonl', 'w') as f:
        for r in repro:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    malos = [r for r in repro if not r['reproduce']]
    if len(malos) > 2:
        print(f'✗ PARADA: {len(malos)} integrados no reproducen su juez.txt (regla del plan: más de dos)')
        return 2

    nulos_malos = 0
    for u in unidades:
        if u['estrato'] not in ('E1', 'E2'):
            continue
        rel, c = u['corrida'], BASE / u['corrida']
        wt = c / f'trabajo-{u["tarea"]}'
        if not next((r for r in repro if r['corrida'] == rel))['reproduce']:
            u['excluida'] = 'su integrado no reproduce'
            continue
        dst = copias / rel.replace('/', '__')
        cp = copiar(wt, dst / f'trabajo-{u["tarea"]}')
        tests = test_del_arquitecto(wt)
        u['m1_tests'] = tests
        if tests:
            rcs = [sh(['bash', 'scripts/correr-suite.sh', t], cwd=cp, timeout=1200)[0] for t in tests]
            u['m1_rc'] = rcs
            u['m1'] = 'verde' if all(r == 0 for r in rcs) else 'rojo'
        else:
            u['m1'] = 'sin test del arquitecto en HEAD'
        ahora = juzgar(cp)
        base = set(base_de[rel])
        if ahora is None:
            u['m3'] = 'el juez no dio 16 marcas'
        else:
            gana, pierde = sorted(set(ahora) - base), sorted(base - set(ahora))
            u['m3_gana'], u['m3_pierde'] = gana, pierde
            u['m3'] = ('mixta' if gana and pierde else 'solo gana' if gana else
                       'solo pierde' if pierde else 'sin cambio')
        nulo = copiar(wt, dst / f'nulo-{u["tarea"]}')
        for ruta in u['src_mod']:
            contenido = subprocess.run(['git', '-C', str(wt), 'show', f'HEAD:{ruta}'],
                                       capture_output=True).stdout
            (nulo / ruta).write_bytes(contenido)
        for ruta in u['src_nuevos']:
            p = nulo / ruta
            shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
        j_nulo = juzgar(nulo)
        u['nulo_ok'] = j_nulo is not None and set(j_nulo) == base
        if not u['nulo_ok']:
            nulos_malos += 1
            u['nulo_juez'] = j_nulo
        print(f'{rel} {u["tarea"]} {u["estrato"]}: M1={u["m1"]} M3={u.get("m3")} nulo={"ok" if u["nulo_ok"] else "NO"}', flush=True)
    with open(salida / 'unidades.jsonl', 'w') as f:
        for u in unidades:
            f.write(json.dumps(u, ensure_ascii=False) + '\n')
    if nulos_malos > 2:
        print(f'✗ PARADA: {nulos_malos} brazos nulos no dan el puntaje del integrado (regla del plan: más de dos)')
        return 2

    e1 = [u for u in unidades if u['estrato'] == 'E1' and 'excluida' not in u and u.get('nulo_ok')]
    n = len(e1)
    p1 = sum(u.get('m1') == 'verde' for u in e1)
    p2 = sum(u.get('m3') == 'solo gana' for u in e1)
    p3 = sum(u.get('m3') in ('solo pierde', 'mixta') for u in e1)
    c1, c2, c3 = n and p1 / n >= 1 / 3, n and p2 / n >= 1 / 4, p3 < p2
    fila = ('sí/sí/sí' if c1 and c2 and c3 else 'sí/sí/no' if c1 and c2 else
            'sí/no/—' if c1 else 'no/—/—')
    secciones = {}
    for u in e1:
        for s in u['m2_secciones']:
            secciones[s] = secciones.get(s, 0) + 1
    resumen = [
        '# Fase 0 — resumen generado por experimentos/rejuzgar_frenados.py', '',
        f'Inventario: {json.dumps(cuenta, ensure_ascii=False)}',
        f'Reproducción: {len(repro) - len(malos)}/{len(repro)} integrados reproducen su juez.txt',
        f'Brazos nulos que no dan el integrado: {nulos_malos}', '',
        f'E1 válidas (reproduce y nulo ok): {n}',
        f'1. M1 verde: {wilson(p1, n)} — predicción ≥ 1/3: {"se cumple" if c1 else "no se cumple"}',
        f'2. solo gana: {wilson(p2, n)} — predicción ≥ 1/4: {"se cumple" if c2 else "no se cumple"}',
        f'3. con regresión (solo pierde + mixta): {p3} contra solo gana {p2}: {"se cumple" if c3 else "no se cumple"}',
        f'Fila de la tabla: {fila}', '',
        'E2 (código parcial), M3: ' + json.dumps({k: sum(u.get('m3') == k for u in unidades if u['estrato'] == 'E2') for k in ('solo gana', 'solo pierde', 'mixta', 'sin cambio')}, ensure_ascii=False),
        'Secciones del gate con ✗ en E1: ' + json.dumps(secciones, ensure_ascii=False),
    ]
    (salida / 'resumen.md').write_text('\n'.join(resumen) + '\n')
    print('\n'.join(resumen))
    return 0


if __name__ == '__main__':
    sys.exit(main())
