#!/bin/bash
# critico.sh <dir-de-captura> <salida.md>: capa 2 del experto de UX (preregistro-experto-ux.md).
# `claude -p` (Sonnet 5.5) con las tres capturas y el HTML de las páginas, rúbrica fija. Corre EN
# el directorio de captura y se le pide no leer afuera; se revisa en la salida.
set -u
D="$(cd "$1" && pwd)"; S="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"  # absoluta: corre en $D
# Sin las tres capturas y la medición de las dos páginas, no hay qué revisar: ⊘ (revisión G2).
if [ "$(grep -c '^DESBORDE ' "$D/desborde-390.txt" 2>/dev/null)" != 2 ] \
   || [ ! -s "$D/1-catalogo-1280.png" ] || [ ! -s "$D/2-catalogo-390.png" ] || [ ! -s "$D/3-ficha.png" ]; then
  echo "⊘ captura incompleta en $D: sin revisar" > "$S"; echo "rc=2" >> "$S"; exit 2
fi
read -r -d '' PEDIDO <<'TXT'
Sos un experto en UX/UI revisando un sitio de clasificados (publicar y buscar avisos de venta).
En este directorio están tres capturas de pantalla (1-catalogo-1280.png: catálogo en escritorio;
2-catalogo-390.png: el catálogo en un teléfono de 390 px de ancho (la franja de la izquierda;
lo que queda a la derecha de los 390 px es fondo de la captura, no del sitio); 3-ficha.png: la
ficha de un aviso) y el HTML de catalogo.html, ficha.html, ficha2.html y error.html (el
formulario después de mandar un precio inválido). Trabajá sólo con los archivos de este
directorio. Mirá las capturas con Read.

Revisá con esta rúbrica: las 10 heurísticas de Nielsen (visibilidad del estado; correspondencia
con el mundo real; control y libertad; consistencia y estándares; prevención de errores;
reconocer antes que recordar; flexibilidad y eficiencia; diseño estético y minimalista; ayudar a
reconocer, diagnosticar y recuperarse de errores; ayuda y documentación), más jerarquía visual,
legibilidad y accesibilidad.

Respondé SOLO con una tabla markdown de hallazgos, de mayor a menor severidad, con columnas:
| severidad (Crítico/Mayor/Menor) | hallazgo (una línea, como lo diría un usuario) | evidencia (qué archivo y qué se ve) |
Informá sólo problemas que veas en el material, no recomendaciones genéricas. Si no hay
problemas de una severidad, no inventes.
TXT
cd "$D" && perl -e 'alarm 900; exec @ARGV' claude -p --model claude-sonnet-5-5 --allowedTools "Read,Glob,Grep" -- "$PEDIDO" > "$S" 2>&1
rc=$?; echo "rc=$rc" >> "$S"; exit $rc
