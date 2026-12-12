#!/bin/bash
# revisar_entregable.sh <proyecto>: usa el sitio de clasificados como usuario y mide lo que el
# juez reservado no mira (HTML bien formado, estilos, formato de precio, formulario tras un error).
# Medido el 2026-12-09 sobre los 6 proyectos de la tanda 3.
# 2026-12-12: y la capa 1 del experto de UX (`scripts/revisar-ux.py`) sobre las mismas páginas.
# 2026-12-10: espera a que el servidor responda (con `sleep 1` fijo informaba «precio: []» y
# «ficha sin descripción» sobre páginas vacías) e informa ⊘ si no hay material; agrega el
# escapado del título y la descripción en catálogo y ficha (tanda 5, ola 3 TAU: el título iba
# crudo al catálogo y el juez no lo mira).
# 2026-12-11: y `foto_url`, que va en un atributo: la validación de los expertos (U06 del plan de
# unificación) encontró un XSS por ese campo en tanda 5 ola 2 TAS y ola 1 TAU, dos productos que
# este script daba por escapados porque sólo probaba título y descripción.
UX="$(cd "$(dirname "$0")/.." && pwd)/scripts/revisar-ux.py"
P="$1"; W=$(mktemp -d); cp -R "$P" "$W/p"; cd "$W/p"; export PYTHONDONTWRITEBYTECODE=1
python3 -m src.web --puerto 8766 --base "$W/a.sqlite3" >/dev/null 2>&1 & pid=$!
U=http://127.0.0.1:8766
for _ in $(seq 1 50); do curl -s -o /dev/null -m 2 $U/ && break; perl -e 'select(undef,undef,undef,0.2)'; done
curl -s -o /dev/null -m 2 $U/ || { echo "  ⊘ el servidor no respondió en 10 s: sin revisar"; kill $pid 2>/dev/null; rm -rf "$W"; exit 2; }
curl -s -o /dev/null --data-urlencode 'titulo=Bicicleta' --data-urlencode 'descripcion=Poco uso' -d precio_centavos=1500000 -d categoria=movilidad $U/avisos
curl -s --data-urlencode 'titulo=Notebook' --data-urlencode 'descripcion=i5 8GB' -d precio_centavos=abc -d categoria=tecnologia $U/avisos > "$W/err.html"
curl -s -o /dev/null --data-urlencode 'titulo=<i id=xss>t</i>' --data-urlencode 'descripcion=<b id=xss>d</b>' --data-urlencode 'foto_url=https://x.invalid/a.png"><u id=xss>f</u>' -d precio_centavos=100 $U/avisos
curl -s $U/ > "$W/ini.html"; COD_FICHA=$(curl -s -o "$W/ficha.html" -w "%{http_code}" $U/avisos/1); curl -s $U/avisos/2 > "$W/ficha2.html"
kill $pid 2>/dev/null; wait $pid 2>/dev/null
python3 - "$W" <<'PY'
import sys, re
from html.parser import HTMLParser
w=sys.argv[1]; ini=open(w+"/ini.html").read(); err=open(w+"/err.html").read(); fi=open(w+"/ficha.html").read()
fi2=open(w+"/ficha2.html").read()
if "Bicicleta" not in ini:
    print("  ⊘ el catálogo no muestra el aviso publicado: sin revisar"); sys.exit(2)
ini_sin_xss = re.sub(r'<(i|b|u) id=xss>', '', ini)
class P(HTMLParser):
    def __init__(s): super().__init__(); s.pila=[]; s.mal=[]
    def handle_starttag(s,t,a):
        if t=="a" and "a" in s.pila: s.mal.append("a anidado")
        if t in("form","input","textarea","div") and "a" in s.pila: s.mal.append(f"<{t}> dentro de <a>")
        if t not in("meta","input","img","br","link","hr"): s.pila.append(t)
    def handle_endtag(s,t):
        if t in s.pila:
            while s.pila and s.pila.pop()!=t: pass
p=P(); p.feed(ini_sin_xss)
pub=re.search(r'<a\s[^>]*href="#publicar"[^>]*>([^<]*)</a>', ini)
print(f"  HTML: {'bien' if not p.mal else 'MAL ('+', '.join(sorted(set(p.mal)))+')'}"
      f" | enlace Publicar con texto: {bool(pub and 'Publicar' in pub.group(1))}"
      f" | CSS: {'<style' in ini or 'stylesheet' in ini}"
      f" | precio: {re.findall(r'[$]?\s?15[.,]?000(?:[.,]00)?', ini)[:1]}"
      f" | error conserva lo tipeado: {'Notebook' in err and 'i5 8GB' in err}"
      f" | ficha con descripción: {'Poco uso' in fi}"
      f" | escapa catálogo: {not re.search(r'<(i|b|u) id=xss>', ini)} | escapa ficha: {not re.search(r'<(i|b|u) id=xss>', fi2)}")
PY
# Capa 1 del experto de UX (experimentos/experto-ux/RESULTADOS.md): se informa aparte y no bloquea.
# Sin ficha2: es la sonda de XSS, y un producto que la rechaza devuelve el 404 de http.server.
# La ficha entra sólo si respondió 200: el 404 de http.server no es la ficha del producto (revisión G2).
PAGS=("$W"/ini.html "$W"/err.html); [ "$COD_FICHA" = 200 ] && PAGS+=("$W"/ficha.html)
echo "  UX (lista cerrada):"; [ "$COD_FICHA" = 200 ] || echo "  ⊘ la ficha respondió $COD_FICHA: no se revisa"
python3 "$UX" "${PAGS[@]}" | sed "s|$W/||"
rm -rf "$W"
