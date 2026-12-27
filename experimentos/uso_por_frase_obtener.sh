#!/bin/bash
# obtener.sh <n>: consigue la muestra ciega n; sólo devuelve al autor errores de compilación.
cd "$(dirname "$0")"; n=$1; M=nvidia/nemotron-3.5-super-vl-120b-a12b
[ "$n" = 3 ] || perl -e 'alarm 1800; exec @ARGV' python3 -I nvs65.py $M pedido-sin-pista.txt ciega$n.txt
for v in 1 2 3; do
  python3 -I - "$n" "$v" <<'PY' && { echo "ciega$n: compila (vueltas usadas: $((v-1)))"; exit 0; }
import ast, json, re, sys
n, v = sys.argv[1:]
t = open(f'ciega{n}.txt').read(); m = re.search(r'```(?:python)?\n(.*?)\n```', t, re.S); c = m[1] if m else t
fin = json.load(open(f'ciega{n}.txt.meta'))['fin']
try:
    a = ast.parse(c); err = None if any(isinstance(x, ast.Assign) and getattr(x.targets[0], 'id', '') == 'PRUEBAS' for x in a.body) else 'falta la lista PRUEBAS al final'
except SyntaxError as e:
    err = f'SyntaxError: {e.msg}, línea {e.lineno}: {c.splitlines()[e.lineno-1].strip()}'
if err is None: sys.exit(0)
if fin == 'length': err += '. La respuesta quedó cortada: completala'
open(f'arreglo{n}.txt', 'w').write(open('pedido-sin-pista.txt').read() + '\n\n## TU ENTREGA ANTERIOR NO CARGA\n' + err + '\n\nDevolvé el módulo completo y corregido, con las mismas pruebas.\n\n' + c)
sys.exit(1)
PY
  cp ciega$n.txt ciega$n.antes$v.txt; cp ciega$n.txt.meta ciega$n.antes$v.meta
  perl -e 'alarm 1800; exec @ARGV' python3 -I nvs65.py $M arreglo$n.txt ciega$n.txt
done
echo "ciega$n: tres vueltas; se decide con lo que quedó"
