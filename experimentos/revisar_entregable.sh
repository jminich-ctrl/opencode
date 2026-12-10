#!/bin/bash
# revisar_entregable.sh <proyecto>: usa el sitio de clasificados como usuario y mide lo que el
# juez reservado no mira (HTML bien formado, estilos, formato de precio, formulario tras un error).
# Medido el 2026-12-09 sobre los 6 proyectos de la tanda 3.
P="$1"; W=$(mktemp -d); cp -R "$P" "$W/p"; cd "$W/p"; export PYTHONDONTWRITEBYTECODE=1
python3 -m src.web --puerto 8766 --base "$W/a.sqlite3" >/dev/null 2>&1 & pid=$!; sleep 1
U=http://127.0.0.1:8766
curl -s -o /dev/null --data-urlencode 'titulo=Bicicleta' --data-urlencode 'descripcion=Poco uso' -d precio_centavos=1500000 -d categoria=movilidad $U/avisos
curl -s --data-urlencode 'titulo=Notebook' --data-urlencode 'descripcion=i5 8GB' -d precio_centavos=abc -d categoria=tecnologia $U/avisos > "$W/err.html"
curl -s $U/ > "$W/ini.html"; curl -s $U/avisos/1 > "$W/ficha.html"
kill $pid 2>/dev/null; wait $pid 2>/dev/null
python3 - "$W" <<'PY'
import sys, re
from html.parser import HTMLParser
w=sys.argv[1]; ini=open(w+"/ini.html").read(); err=open(w+"/err.html").read(); fi=open(w+"/ficha.html").read()
class P(HTMLParser):
    def __init__(s): super().__init__(); s.pila=[]; s.mal=[]
    def handle_starttag(s,t,a):
        if t=="a" and "a" in s.pila: s.mal.append("a anidado")
        if t in("form","input","textarea","div") and "a" in s.pila: s.mal.append(f"<{t}> dentro de <a>")
        if t not in("meta","input","img","br","link","hr"): s.pila.append(t)
    def handle_endtag(s,t):
        if t in s.pila:
            while s.pila and s.pila.pop()!=t: pass
p=P(); p.feed(ini)
pub=re.search(r'<a href="#publicar"[^>]*>([^<]*)</a>', ini)
print(f"  HTML: {'bien' if not p.mal else 'MAL ('+', '.join(sorted(set(p.mal)))+')'}"
      f" | enlace Publicar con texto: {bool(pub and 'Publicar' in pub.group(1))}"
      f" | CSS: {'<style' in ini or 'stylesheet' in ini}"
      f" | precio: {re.findall(r'[$]?\s?15[.,]?000(?:[.,]00)?', ini)[:1]}"
      f" | error conserva lo tipeado: {'Notebook' in err and 'i5 8GB' in err}"
      f" | ficha con descripción: {'Poco uso' in fi}")
PY
rm -rf "$W"
