#!/bin/bash
# capturar.sh <proyecto> <salida> [--fotos]: levanta el clasificados, publica los tres avisos de
# E4 y baja el HTML del catálogo, la ficha, el formulario con error y la ficha del 2. Con --fotos
# saca además las tres capturas de E4 (1280 px, angosta y ficha) y mide el desborde a 390 px
# (desborde-390.txt), con un iframe de 390 px: Chrome sin cabeza no baja de 500 de viewport.
# Copia el proyecto: no escribe nada en él.
set -u
P="$1"; O="$2"; FOTOS="${3:-}"; W=$(mktemp -d); mkdir -p "$O"; O="$(cd "$O" && pwd)"  # absoluta: después se hace cd
# Nada de una corrida anterior: una captura vieja se evaluaría como si fuera de ésta (revisión G2).
rm -f "$O"/{catalogo,ficha,ficha2,error}.html "$O"/[123]-*.png "$O/desborde-390.txt"
cp -R "$P/src" "$W/"; cd "$W"; export PYTHONDONTWRITEBYTECODE=1
PUERTO=$((8800 + RANDOM % 900)); U=http://127.0.0.1:$PUERTO
python3 -m src.web --puerto $PUERTO --base "$W/a.sqlite3" >/dev/null 2>&1 & pid=$!
for _ in $(seq 1 50); do curl -s -o /dev/null -m 2 $U/ && break; perl -e 'select(undef,undef,undef,0.2)'; done
if ! curl -s -o /dev/null -m 2 $U/; then echo "⊘ el servidor no respondió"; kill $pid 2>/dev/null; rm -rf "$W"; exit 2; fi
publicar() { curl -s -o /dev/null --data-urlencode "titulo=$1" --data-urlencode "descripcion=$2" -d "precio_centavos=$3" -d "categoria=$4" $U/avisos; }
publicar 'Bicicleta rodado 26' 'Poco uso, frenos nuevos' 1500000 movilidad
publicar 'Notebook i5' 'i5 8GB, batería al 80%' 45000000 tecnologia
publicar 'Mesa de roble' 'Seis sillas incluidas' 9000000 hogar
curl -s $U/ > "$O/catalogo.html"; curl -s $U/avisos/1 > "$O/ficha.html"; curl -s $U/avisos/2 > "$O/ficha2.html"
curl -s --data-urlencode 'titulo=Silla' --data-urlencode 'descripcion=x' -d precio_centavos=abc -d categoria=hogar $U/avisos > "$O/error.html"
if [ "$FOTOS" = --fotos ]; then
  C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  foto() { "$C" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$W/chrome" --window-size=$2 --screenshot="$O/$1" "$3" >/dev/null 2>&1; }
  foto 1-catalogo-1280.png 1280,1600 $U/; foto 3-ficha.png 1280,1200 $U/avisos/1
  # Angosto de verdad: Chrome sin cabeza no baja de 500 px de viewport (medido: W=500 con
  # --window-size=390 en los tres modos headless). Una copia de la página, con <base> al
  # servidor, va en un iframe de 390 px servido del MISMO origen que el marco, así el marco
  # puede leer el scrollWidth del iframe: desborde = scrollWidth > 390.
  A="$W/angosto"; mkdir -p "$A"; PA=$((PUERTO + 1000))
  for pag in catalogo ficha; do
    # El <base> va después del <head> CON sus atributos; sin <head>, al principio (revisión G2).
    if grep -qiE '<head[[:space:]>]' "$O/$pag.html"; then
      sed -E "s|(<[hH][eE][aA][dD]([[:space:]][^>]*)?>)|\1<base href=\"$U/\">|" "$O/$pag.html" > "$A/$pag.html"
    else
      { printf '<base href="%s/">' "$U"; cat "$O/$pag.html"; } > "$A/$pag.html"
    fi
    cat > "$A/marco-$pag.html" <<HTML
<!DOCTYPE html><html><body style="margin:0"><iframe id="f" src="$pag.html" style="width:390px;height:1500px;border:0"></iframe>
<pre id="r" style="display:none"></pre><script>document.getElementById('f').onload=function(){var d=this.contentDocument.documentElement;
document.getElementById('r').textContent='DESBORDE $pag ancho=390 scrollWidth='+d.scrollWidth;};</script></body></html>
HTML
  done
  ( cd "$A" && exec python3 -m http.server $PA --bind 127.0.0.1 >/dev/null 2>&1 ) & pa=$!
  for _ in $(seq 1 50); do curl -s -o /dev/null -m 2 http://127.0.0.1:$PA/ && break; perl -e 'select(undef,undef,undef,0.2)'; done
  for pag in catalogo ficha; do
    "$C" --headless=new --disable-gpu --user-data-dir="$W/chrome" --virtual-time-budget=5000 --dump-dom \
      http://127.0.0.1:$PA/marco-$pag.html 2>/dev/null | grep -oE 'DESBORDE [a-z]+ ancho=390 scrollWidth=[0-9]+'
  done > "$O/desborde-390.txt"
  foto 2-catalogo-390.png 500,1600 http://127.0.0.1:$PA/marco-catalogo.html
  kill $pa 2>/dev/null; wait $pa 2>/dev/null
fi
kill $pid 2>/dev/null; wait $pid 2>/dev/null; rm -rf "$W"
# Con --fotos, una medición incompleta no es «sin desborde»: es ⊘ (código 2).
if [ "$FOTOS" = --fotos ]; then
  if [ "$(grep -c '^DESBORDE ' "$O/desborde-390.txt" 2>/dev/null)" != 2 ] || [ ! -s "$O/2-catalogo-390.png" ] \
     || [ ! -s "$O/1-catalogo-1280.png" ] || [ ! -s "$O/3-ficha.png" ]; then
    echo "⊘ la captura o la medición a 390 px quedó incompleta: sin revisar"; ls "$O"; exit 2
  fi
fi
ls "$O"
