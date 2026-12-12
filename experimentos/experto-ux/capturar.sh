#!/bin/bash
# capturar.sh <proyecto> <salida> [--fotos]: levanta el clasificados, publica los tres avisos de
# E4 y baja el HTML del catálogo, la ficha, el formulario con error y la ficha del 2. Con --fotos
# saca además las tres capturas de E4 (1280 px, angosta —Chrome sin cabeza no baja de 500— y ficha).
# Copia el proyecto: no escribe nada en él.
set -u
P="$1"; O="$2"; FOTOS="${3:-}"; W=$(mktemp -d); mkdir -p "$O"; O="$(cd "$O" && pwd)"  # absoluta: después se hace cd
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
  foto 1-catalogo-1280.png 1280,1600 $U/; foto 2-catalogo-390.png 390,1600 $U/; foto 3-ficha.png 1280,1200 $U/avisos/1
fi
kill $pid 2>/dev/null; wait $pid 2>/dev/null; rm -rf "$W"
ls "$O"
