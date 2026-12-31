#!/usr/bin/env bash
# G0: de un encargo a PLAN.md y las tareas, con el arquitecto corrigiéndose solo.
#
#   bash $AGENTES/scripts/planificar.sh                  # lee OBJETIVO.md del proyecto
#   bash $AGENTES/scripts/planificar.sh mi-encargo.md    # otro archivo de encargo
#   INTENTOS=5 bash $AGENTES/scripts/planificar.sh        # cuántas vueltas de corrección
#   INSTRUCCION="..." bash $AGENTES/scripts/planificar.sh # un pedido acotado, sin rehacer
#
# El bucle: el arquitecto escribe → se valida la forma y la cobertura del encargo → lo que
# esté mal se le devuelve como UN pedido concreto → repite. Se detiene cuando está limpio,
# cuando se agotan los intentos, o cuando falla dos veces por lo mismo (punto muerto).
#
# Por qué el bucle y no una persona en el medio: la primera vez hicimos siete
# intervenciones a mano en este gate, y cuatro eran trabajo de máquina —deduplicar filas,
# borrar etapas mal declaradas, cruzar requisitos contra el plan. Un método con mínima
# interacción humana no puede pedir eso.
#
# Lo que sigue siendo humano, y no se automatiza: cerrar las decisiones con trade-off, y
# firmar. El plan que sale de acá NO está aprobado (HUMANO.md §1).
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto   # RAIZ, PROYECTO, BASE: ver _comun.sh
cargar_entorno_colabhive

AGENTE="${AGENTE:-arquitecto}"
# MODELO: medir el papel de arquitecto con otro modelo SIN tocar la config.
#
# `replanificar.sh` lo tiene desde siempre y esto no: el mismo arreglo en un hermano y no en el
# otro. Sin el override, medir otro modelo en este papel obliga a editar `opencode.json`, lo
# que mueve `huella_contextos` y vuelve incomparables todas las filas anteriores de
# `.metricas` — o sea que el instrumento cobraba un precio por medirse.
#
# Hace falta ahora por una medición concreta: el 2026-11-30, con la contradicción del prompt
# de sistema ya resuelta y el extractor arreglado, el 27B leyó sus tres archivos, deliberó y
# lo cortó el reloj sin llegar a los marcadores. Cuatro intervenciones sobre sus entradas y
# cero cambio en especie, que es lo que `experimentos/plan-robustez.md:255` ya llamaba «un
# perfil de modelo, no una configuración». El candidato obvio tiene 42,8 tok/s contra 6,7 y un
# techo de salida de 8625 contra 4600, y hasta hoy no había forma de probarlo.
# EL PUENTE DE API, medido el 2026-11-30 (`openai/gpt-6-luna`):
#   · $0,10 por millón de entrada y $0,50 de salida, ctx 1.050.000, salida 128.000, tool_call.
#     Domina a gpt-5.6-luna ($0,20/$1,20) y a gpt-5-mini ($0,25/$2,00) en las tres columnas.
#     A ~10 K tokens de salida por vuelta son medio centavo por vuelta: planificar es UNA
#     llamada por proyecto, así que el costo no es el criterio. La EJECUCIÓN —19 tareas por
#     varias vueltas— se queda local, que es el punto del método.
#   · El id tiene que estar en el catálogo de opencode Y alcanzarlo la clave, y son dos
#     listas distintas: `/v1/models` NO lista gpt-6-luna y la clave lo llama igual, así que
#     ese endpoint sub-reporta y no sirve para decidir. Lo que decide es una llamada real.
#   · Declarar `provider.openai` en opencode.json NO sirve: el id choca con el proveedor que
#     opencode ya trae y gana el suyo. Medido: con un modelo declarado así la corrida muere
#     con «UnknownError» sin llegar a cargar el papel, y con un id del catálogo imprime
#     «> arquitecto · <modelo>» y falla recién en la clave. Una declaración sin efecto en la
#     config es peor que ninguna, porque se lee como si estuviera configurado.
#   · La clave va en ~/.config/openai/env y la carga `cargar_entorno_colabhive`.
COMO_MODELO=""
[ -n "${MODELO:-}" ] && COMO_MODELO="--model $(modelo_con_proveedor "$MODELO")"
ENCARGO="${1:-OBJETIVO.md}"
# Si el que llama lo fijó, manda él. Si no, lo decide la cantidad de defectos del plan: ver
# el ajuste después del primer `revisar`.
INTENTOS_EXPLICITO="${INTENTOS:+1}"
INTENTOS="${INTENTOS:-3}"
INSTRUCCION="${INSTRUCCION:-}"

[ -f "$BASE/$ENCARGO" ] || { echo "✗ No encuentro $BASE/$ENCARGO" >&2
  echo "  El encargo lo escribe una persona, en sus palabras (HUMANO.md §1)." >&2; exit 1; }

command -v opencode >/dev/null 2>&1 || { echo "✗ No hay opencode." >&2
  echo "  El método no depende de una IA: escribí el plan a mano con plantillas/PLAN.md" >&2
  echo "  y seguí con 'bash scripts/correr-plan.sh'." >&2; exit 1; }

# Un agente que no está registrado responde como el agente por defecto y no avisa.
#
# UNA SOLA LECTURA DE LA LISTA, y de ahí salen el juicio Y el mensaje.
#
# Antes había dos: el `if` grepeaba una invocación de `opencode agent list` y el mensaje
# corría OTRA para enumerar los primarios. Medido el 2026-11-28: la corrida murió con
#
#   ✗ OpenCode no reconoce 'arquitecto' como agente primario.
#     Primarios: build compaction plan summary title arquitecto arquitecto_en
#
# o sea un veredicto que se desmiente a sí mismo dos líneas más abajo. `opencode agent list`
# es intermitente —ese día lo vi devolver un volcado de JSON de permisos en vez de la lista, y
# 13 de 13 invocaciones siguientes salieron bien—, así que las dos lecturas contestaron
# distinto. Con una captura eso no puede pasar: lo que se juzga es lo que se informa.
#
# Y TRES INTENTOS, pero sólo mientras la lista sea ILEGIBLE. Si se lee y el agente no está,
# reintentar no cambia nada: es config, no intermitencia. Es la misma distinción que la sonda
# de plataforma hace entre «no contestó» y «contestó que no».
# DOS FUENTES, Y LA DIFERENCIA ENTRE ELLAS ES EL DIAGNÓSTICO.
#
# Medido el 2026-11-28: `opencode agent list` devolvió DOS veces una lista con sólo los
# agentes propios de OpenCode y ninguno de los configurados, intermitentemente, con el
# `opencode.json` intacto —13 invocaciones seguidas después salieron bien—. Con esa única
# fuente el veredicto era «OpenCode no reconoce 'arquitecto' como agente primario. Suele
# faltarle "mode": "primary"», que manda a arreglar un archivo que está bien.
#
# Cruzado contra lo que la config declara, el veredicto correcto es otro: la herramienta no
# cargó tu config. Y eso, al revés que un error de config, se reintenta — mi reintento
# anterior preguntaba «¿la lista es legible?», y una lista con sólo los agentes propios ES
# legible, así que no disparaba justo en el caso que vino a cubrir.
agente_primario_en_config "$AGENTE"; EN_CONFIG=$?
PRIMARIOS=""
for _i in 1 2 3; do
  PRIMARIOS="$(primarios_opencode | tr '\n' ' ')"
  printf '%s\n' $PRIMARIOS | grep -qxF "$AGENTE" && break
  # Sólo se reintenta cuando la config SÍ lo declara: si la config no lo declara, la lista
  # está diciendo la verdad y tres lecturas dirían lo mismo.
  [ "$EN_CONFIG" = "0" ] || break
done

if ! printf '%s\n' $PRIMARIOS | grep -qxF "$AGENTE"; then
  case "$EN_CONFIG" in
    0) echo "✗ tu config declara '$AGENTE' con \"mode\": \"primary\" y \`opencode agent list\` no lo trae, en 3 intentos." >&2
       echo "  El problema NO es tu opencode.json: es que la herramienta no cargó la config." >&2
       echo "  Lo que sí devolvió: ${PRIMARIOS:-nada}" >&2
       echo "  Medido: pasa de a ratos y se arregla reintentando el comando entero." >&2 ;;
    1) echo "✗ OpenCode no reconoce '$AGENTE' como agente primario, y tu config tampoco lo declara así." >&2
       echo "  Suele faltarle \"mode\": \"primary\" en opencode.json (OPENCODE.md §3)." >&2
       echo "  Primarios: ${PRIMARIOS:-nada}" >&2 ;;
    *) echo "✗ \`opencode agent list\` no trae '$AGENTE' y NO pude leer la config para cruzarlo." >&2
       echo "  Así que no sé si falta en tu opencode.json o si la herramienta no lo cargó, y" >&2
       echo "  ésas se arreglan distinto. Primarios: ${PRIMARIOS:-nada}" >&2 ;;
  esac
  exit 1
fi

# La sonda pregunta por el modelo que VA a correr: con `MODELO=` es ése, no el de la config.
# Antes consultaba siempre el de la config, así que un arquitecto por API quedaba frenado por
# una caída de ColabHive que no lo tocaba (T21).
if [ -n "${MODELO:-}" ]; then MODELO_SONDA_G0="$(modelo_con_proveedor "$MODELO")"
else MODELO_SONDA_G0="$(modelo_del_agente "$AGENTE" completo)"; fi
if ! MODELO_SONDA="$MODELO_SONDA_G0" plataforma_responde; then
  echo "✗ no se planifica: el modelo de $AGENTE no responde." >&2
  echo "  No es el encargo ni el plan. Esperá que la réplica vuelva y reintentá." >&2
  exit 1
fi

# EL PLAN NO ESCRIBE CÓDIGO. Medido en la medición 2 de genericidad (ola 3, 2026-12-13): el
# arquitecto escribió `src/*.py` y `tests/*.py` mientras planificaba, el plan terminó en rojo,
# y el juez —que mira el directorio del proyecto— le dio 21/21 a un producto que el método nunca
# integró. Lo que el arquitecto deja fuera de lo suyo (PLAN.md, tareas/, OBJECIONES-G0.md y los
# registros del método) se aparta a `.fuera-del-plan/`, sin borrar nada: lo que ya estaba antes
# de planificar no se toca, porque la foto se saca acá.
# Las rutas, no las líneas de estado: un archivo que ya estaba y cambia de estado (`??` → `A`)
# sigue siendo de antes. Con `-z`, sin comillas ni escapes en las rutas raras (revisión G2).
rutas_en_estado() {
  local e
  git -C "$BASE" status --porcelain -z --untracked-files=all 2>/dev/null | while IFS= read -r -d '' e; do
    case "$e" in
      R*|C*) printf '%s\n' "${e:3}"; IFS= read -r -d '' e ;;
      *) printf '%s\n' "${e:3}" ;;
    esac
  done
}
ANTES_DEL_PLAN="$(rutas_en_estado)"
APARTADOS_N=0
es_del_plan() {
  case "$1" in
    PLAN.md|PLAN.md.*|tareas/*|OBJECIONES-G0.md|OBJECIONES-G0.md.*|.plan*|.metricas/*|.fuera-del-plan/*) return 0 ;;
  esac
  return 1
}
apartar_fuera_del_plan() {
  local ruta destino apartados=""
  APARTADOS_N=$((APARTADOS_N + 1))
  destino="$BASE/.fuera-del-plan/$(date -u +%Y%m%dT%H%M%SZ)-$$-$APARTADOS_N"
  while IFS= read -r ruta; do
    [ -n "$ruta" ] || continue
    printf '%s\n' "$ANTES_DEL_PLAN" | grep -qxF -- "$ruta" && continue
    es_del_plan "$ruta" && continue
    mkdir -p "$destino/$(dirname "$ruta")"
    if git -C "$BASE" cat-file -e "HEAD:./$ruta" 2>/dev/null; then
      cp -p "$BASE/$ruta" "$destino/$ruta" 2>/dev/null
      git -C "$BASE" checkout -q HEAD -- "$ruta"
    elif [ -e "$BASE/$ruta" ]; then
      git -C "$BASE" rm -q --cached -- "$ruta" 2>/dev/null
      mv "$BASE/$ruta" "$destino/$ruta"
    fi
    apartados="$apartados $ruta"
  done <<EOF_FUERA
$(rutas_en_estado)
EOF_FUERA
  if [ -n "$apartados" ]; then
    local excluir
    excluir="$(git -C "$BASE" rev-parse --path-format=absolute --git-path info/exclude 2>/dev/null)"
    if [ -n "$excluir" ]; then
      mkdir -p "$(dirname "$excluir")"
      grep -qxF '.fuera-del-plan/' "$excluir" 2>/dev/null || echo '.fuera-del-plan/' >> "$excluir"
    fi
    echo "  ⚠ escribiste fuera del plan:$apartados — el plan no escribe código ni tests: lo aparté en ${destino#"$BASE"/}"
  fi
}

# Dos enunciados con el mismo ID: el validador pide uno por tarea, y el arquitecto no tiene
# herramienta para borrar (FORMA.md, regla 15), así que ese rojo no tiene salida para él.
# Medido el 2026-12-13 en la genericidad m3 (ola 3): `T02-cuentas.md` y
# `T02-saldos-liquidar.md`, lo mismo con T03 y T01, seis vueltas cada uno y G0 rojo. Se
# conserva el que nombra PLAN.md (si nombra uno solo), si no el que ya estaba commiteado, si
# no el primero que se escribió; los otros, sólo si son nuevos de esta sesión, se apartan.
apartar_enunciados_repetidos() {
  local tid f conserva n destino="" apartados=""
  for tid in $(ls "$BASE/tareas" 2>/dev/null | sed -nE 's/^(T[0-9]+[a-z]*)-.*\.md$/\1/p' | sort | uniq -d); do
    conserva=""; n=0
    for f in "$BASE/tareas/$tid"-*.md; do
      grep -qF "${f##*/}" "$BASE/PLAN.md" 2>/dev/null && { n=$((n + 1)); conserva="$f"; }
    done
    [ "$n" = 1 ] || conserva=""
    if [ -z "$conserva" ]; then
      n=0
      for f in "$BASE/tareas/$tid"-*.md; do
        git -C "$BASE" cat-file -e "HEAD:./tareas/${f##*/}" 2>/dev/null && { n=$((n + 1)); conserva="$f"; }
      done
      [ "$n" = 1 ] || conserva=""
    fi
    [ -n "$conserva" ] || conserva="$(ls -tr "$BASE/tareas/$tid"-*.md | head -1)"
    for f in "$BASE/tareas/$tid"-*.md; do
      [ "$f" = "$conserva" ] && continue
      git -C "$BASE" cat-file -e "HEAD:./tareas/${f##*/}" 2>/dev/null && continue
      if [ -z "$destino" ]; then
        APARTADOS_N=$((APARTADOS_N + 1))
        destino="$BASE/.fuera-del-plan/$(date -u +%Y%m%dT%H%M%SZ)-$$-$APARTADOS_N/tareas"
        mkdir -p "$destino"
      fi
      git -C "$BASE" rm -q --cached -- "tareas/${f##*/}" 2>/dev/null
      mv "$f" "$destino/"
      apartados="$apartados ${f##*/} (quedó ${conserva##*/})"
    done
  done
  if [ -n "$apartados" ]; then
    local excluir
    excluir="$(git -C "$BASE" rev-parse --path-format=absolute --git-path info/exclude 2>/dev/null)"
    if [ -n "$excluir" ]; then
      mkdir -p "$(dirname "$excluir")"
      grep -qxF '.fuera-del-plan/' "$excluir" 2>/dev/null || echo '.fuera-del-plan/' >> "$excluir"
    fi
    AVISO_REPETIDOS="había más de un enunciado con el mismo ID; aparté en ${destino#"$BASE"/}:$apartados. Si era otra tarea, escribila con un ID propio (por ejemplo T02b) y su fila en las dos tablas."
    echo "  ⚠ $AVISO_REPETIDOS"
  fi
}

# Revisa el plan y deja en PROBLEMAS lo que el arquitecto tiene que arreglar.
# Los arreglos mecánicos se aplican primero: no gastan una vuelta del modelo.
revisar() {
  PROBLEMAS=""
  apartar_fuera_del_plan
  AVISO_REPETIDOS=""
  apartar_enunciados_repetidos
  [ -s "$BASE/PLAN.md" ] || { PROBLEMAS="No escribiste PLAN.md."; return; }
  local n_tareas
  n_tareas="$(ls "$BASE"/tareas/T*.md 2>/dev/null | wc -l | xargs)"
  [ "${n_tareas:-0}" -gt 0 ] || { PROBLEMAS="No escribiste ningún archivo de tarea en tareas/."; return; }

  local forma cobertura etapas cruce
  forma="$(cd "$BASE" && PLAN=PLAN.md python3 "$AQUI/validar-plan.py" --arreglar 2>&1)"
  cobertura="$(cd "$BASE" && ENCARGO="$ENCARGO" PLAN=PLAN.md python3 "$AQUI/cobertura.py" 2>&1)"
  etapas="$(SOLO_ETAPAS=1 bash "$AQUI/correr-plan.sh" 2>&1 >/dev/null)"
  # EL CRUCE ENTRE TAREAS, que es el que faltaba y explica una rueda entera.
  #
  # `correr-todo.sh` corre `coherencia.py` en G0 y FRENA si da rojo. El arquitecto —el único
  # que puede arreglar el plan— veía la forma, la cobertura y las etapas, y nunca veía esto.
  # O sea: el planificador declaraba el plan terminado, el lanzador se negaba a arrancar, y
  # nadie le decía al planificador por qué. Dos componentes del método con criterios
  # distintos sobre el mismo plan y sin un canal entre ellos.
  #
  # Es el mismo defecto que ya nombramos dos veces con otras caras: «el arreglo vive en un
  # hermano y no en el otro». Acá el que juzga y el que corrige leían listas distintas.
  cruce=""
  [ -f "$AQUI/coherencia.py" ] && cruce="$(PROYECTO="$BASE" python3 "$AQUI/coherencia.py" 2>&1)"
  # Las objeciones de otra familia (objetar-plan.sh): una sin responder es un defecto que le toca
  # al arquitecto, como los demás. Responder no es obedecer: descartar con motivo vale.
  # El código de salida manda, no el ✗: un archivo ilegible sale 1 aunque Python no llegue a
  # imprimir el suyo. Y en la vuelta de las objeciones el archivo TIENE que estar: borrarlo no
  # es responderlas (revisión G2 de Codex).
  local objeciones="" rc_obj=0
  if [ -f "$BASE/OBJECIONES-G0.md" ]; then
    objeciones="$(python3 "$AQUI/objeciones.py" respuestas "$BASE/OBJECIONES-G0.md" 2>&1)"; rc_obj=$?
    if [ "$rc_obj" -ne 0 ] && ! printf '%s' "$objeciones" | grep -q '✗'; then
      objeciones="$objeciones
✗ objeciones.py no pudo validar OBJECIONES-G0.md (código $rc_obj)"
    fi
  elif [ "${OBJETANDO:-0}" = 1 ] || [ -f "$BASE/.metricas/objeciones-g0" ]; then
    objeciones="✗ OBJECIONES-G0.md desapareció: las objeciones se responden en el archivo, no se borran"
  fi

  echo "$forma" | sed 's/^/  /'
  echo "$cobertura" | sed 's/^/  /'
  [ -n "$etapas" ] && echo "$etapas" | sed 's/^/  /'
  [ -n "$cruce" ] && echo "$cruce" | sed 's/^/  /'
  [ -n "$objeciones" ] && echo "$objeciones" | sed 's/^/  /'

  # Sólo los ✗ son problemas: los avisos los resuelve quien revisa, no el arquitecto. Y el
  # «no se pudo verificar» de `coherencia.py` (código 3) no imprime ✗ a propósito: no es un
  # defecto del plan y no se le pide al arquitecto que lo arregle.
  PROBLEMAS="$( { echo "$forma"; echo "$cobertura"; echo "$etapas"; echo "$cruce"; echo "$objeciones"; } \
                | grep '✗' | sed 's/^ *✗ *//' || true)"
  # Si quedan rojos, el arquitecto vuelve: que sepa qué enunciado se apartó y por qué. Si el
  # plan ya valida, no es un rojo: queda el aviso en el log.
  if [ -n "$PROBLEMAS" ] && [ -n "$AVISO_REPETIDOS" ]; then
    PROBLEMAS="$PROBLEMAS
$AVISO_REPETIDOS"
  fi
}

# ── HABLÓ Y NO ESCRIBIÓ
#
# UN solo lector del criterio, y por eso es función: el rojo final de G0 también lo consulta.
#
# POR QUÉ NO MIRA EL TEXTO. Mi primera versión contaba «líneas de deliberación» con
# `grep -cE "^(Hmm|Wait|Let me|Actually|OK|So )"` y las escrituras con `grep '→ Write'`. Las
# dos cosas estaban mal por el mismo motivo: **atan el método a un idioma y a un formato**.
# Los marcadores son ingleses, así que un modelo que razone en español deja el detector
# callado — y callado se lee igual que «no rumió», que es un guardia incapaz de disparar—; y
# `→ Write` es la forma del transcripto de OpenCode, así que el día que cambie el detector
# pasa a disparar siempre o nunca sin que nadie lo note.
#
# La pregunta no necesita leer el texto: **¿cambiaron los archivos?** Eso es verdad de
# terreno —la huella que el propio script ya calcula para el veredicto final—, no depende del
# idioma del modelo, ni de qué herramienta usó, ni de cómo se imprime. `$1` es la huella de
# antes de la vuelta y `$2` el byte donde empieza su tramo de log; `SALIDA_N` queda con
# cuántos bytes habló, para informarlo.
hablo_sin_escribir() {
  local huella_antes="${1:-}" desde="${2:-0}" ahora
  # `SALIDA_N` se define ANTES de cualquier salida temprana: quien llama la informa en su
  # mensaje, y con `set -u` una variable sin definir mata al que la lee. Lo encontró el
  # brazo nulo de su propio test —el caso en que el agente SÍ escribió—, que es para lo que
  # está el brazo nulo.
  SALIDA_N=0
  if [ -f "$log" ]; then
    SALIDA_N="$(tail -c "+$((desde + 1))" "$log" 2>/dev/null | wc -c | xargs)"
  fi
  ahora="$(huella_del_plan)"
  [ "$ahora" = "$huella_antes" ] || return 1          # escribió: no hay nada que partir
  # Que haya hablado. Si no produjo NADA, el problema no es el pedido: es que no contestó, y
  # ese camino ya lo cubre `error_del_agente`. Partir un pedido que nunca llegó al modelo
  # gasta otra corrida contra el mismo silencio.
  [ "${SALIDA_N:-0}" -gt 500 ]
}

# EL PRESUPUESTO DE VUELTAS, RECALCULADO DESPUÉS DE CADA UNA (T24).
#
# El cálculo de arriba del bucle corre UNA vez, antes de que exista el plan, y en el caso
# normal —encargo nuevo, sin tareas— ve un solo defecto. Medido el 2026-12-03, piloto 5:
# Luna escribió el plan en la vuelta 1 con 3 defectos; la vuelta 2 arregló uno e introdujo
# otro, la 3 arregló ése, y G0 salió ROJO con dos defectos que nunca tuvieron su vuelta. Es
# exactamente «culpar al arquitecto de un techo que le pusimos nosotros».
#
# Devuelve max(actual, min(vuelta + defectos, tope)): nunca achica, y el tope impide un
# bucle sin fin. El punto muerto —el mismo rojo dos veces— sigue cortando antes.
presupuesto_de_vueltas() {
  local vuelta="$1" actual="$2" defectos="$3" tope="$4" quiere
  quiere=$((vuelta + defectos))
  [ "$quiere" -le "$tope" ] || quiere="$tope"
  [ "$quiere" -ge "$actual" ] || quiere="$actual"
  echo "$quiere"
}

# UN ROJO QUE NO CEDE NO TAPA A LOS DEMÁS.
#
# Se pide un defecto por vuelta, siempre el primero de la lista. Si ése no cedía, la lista se repetía
# y era punto muerto con los otros sin pedir. Medido el 2026-12-27: el plan de un sitio web terminó
# rojo en la vuelta 4 de 8, con «falta la clave persistencia» —una palabra en una fila— impreso
# cuatro veces y pedido ninguna. `TRABADOS` junta los que se pidieron y dejaron todo igual; acá pasa
# al frente el primero que no está ahí. Devuelve 1 si no queda ninguno: ése es el punto muerto.
adelantar_sin_pedir() {
  local uno
  uno="$(printf '%s\n' "$PROBLEMAS" | grep . | grep -Fxv -- "$TRABADOS" | head -1)"
  [ -n "$uno" ] || return 1
  PROBLEMAS="$uno
$(printf '%s\n' "$PROBLEMAS" | grep . | grep -Fxv -- "$uno")"
}

# QUÉ TECHO CORTÓ a una llamada que habló y no escribió: `reloj` o `salida`.
#
# Medido el 2026-12-03, en el piloto autónomo: las dos llamadas del arquitecto se cortaron a
# mitad de frase a los ~720 s y ~840 s, con un techo de 1200 s. Lo que se agotó fue
# `limit.output` (4600 tokens), y el mensaje decía «no entra en el reloj». Es el sujeto
# equivocado: subir el reloj no habría cambiado nada. Una llamada que termina lejos del reloj
# no la cortó el reloj; con eso alcanza para decidirlo, sin leer el texto.
techo_que_corto() {
  local segs="${1:-0}" limite="${2:-1200}"
  if [ "$((segs * 10))" -ge "$((limite * 9))" ]; then echo reloj; else echo salida; fi
}

# La huella del plan y las tareas: un dato declarado, un solo lector. El veredicto final de
# G0 la usaba inline en dos lugares con el mismo `cksum`.
huella_del_plan() {
  # OBJECIONES-G0.md cuenta: responder una objeción sin cambiar el plan (descartarla) es trabajo.
  (cat "$BASE/PLAN.md" 2>/dev/null; ls "$BASE"/tareas/ 2>/dev/null; \
   cat "$BASE"/tareas/*.md 2>/dev/null; cat "$BASE/OBJECIONES-G0.md" 2>/dev/null) | cksum
}

# ── EL PROTOCOLO DE DOS FASES: decidir en texto, transcribir después.
#
# Medido el 2026-11-26, cinco corridas del arquitecto (Qwen3.8-27B, 6.7 tok/s de mediana)
# sobre el mismo pedido —agregarle al plan las tareas que faltaban—:
#
#   decidir Y escribir, en español              1342s   CERO archivos   58 líneas de delib.
#   decidir Y escribir, en inglés + «write first» 1290s   CERO archivos
#   decidir Y escribir, prompt de sistema inglés   854s   CERO archivos   38 líneas
#   SÓLO decidir, respuesta en 3 líneas            ✓ contestó, una vuelta
#   SÓLO escribir, con la decisión servida         ✓ escribió los dos enunciados
#
# No falla en decidir ni en escribir: falla cuando las dos cosas van en la misma llamada. Y
# el prompt no lo corrige —«WRITE FIRST» como primera línea deliberó 1290s igual—, así que
# lo tiene que cortar el arnés. Repetir el mismo pedido en la vuelta siguiente es gastar
# otros 1200s contra el mismo muro.
#
# El texto hacia el modelo va en inglés: es el idioma en el que este modelo razona de todas
# formas —medido en experimentos/plan-robustez.md— y cuesta 9,2% menos tokens para el mismo
# contenido, lo que importa cuando el reloj del gateway es la restricción que ata. Los
# mensajes para la persona siguen en español: son otra audiencia.
# CUÁNTO HABLÓ, EN LA UNIDAD QUE NO MIENTE.
#
# El arnés decía «habló 0 KB y no cambió ningún archivo». Se contradice solo: el umbral del
# detector son 500 bytes y la división entera a KB los redondea a cero, así que la misma
# línea afirmaba «habló» y «0 KB». El que lee el log concluye que el modelo no dijo nada, que
# es exactamente la atribución equivocada que este guardia existe para evitar. Medido el
# 2026-11-28, en la primera vuelta donde `dos_fases` llegó a disparar.
cuanto_hablo() {
  local n="${SALIDA_N:-0}"
  if [ "$n" -lt 1024 ]; then printf '%s bytes' "$n"; else printf '%s KB' "$((n / 1024))"; fi
}

dos_fases() {
  local pedido_original="$1" bruto decision
  echo "  · habló $(cuanto_hablo) y no cambió ningún archivo: parto el pedido en dos"
  export LOG_VIGILADO="$log"

  # FASE 1 — decidir. Sin archivos, y la respuesta delimitada: capturar la salida cruda de
  # `opencode run` trae trazas de herramientas y color, y pasarle ESO como «tu decisión» es
  # pasarle ruido. Los marcadores son lo que hace recortable la respuesta.
  # EL PRESUPUESTO SE DECLARA. `replanificar-relevo.sh` ya lo hacía —«tu respuesta COMPLETA
  # tiene que caber en 50 líneas», y con eso el diagnóstico bajó de 30447 a 19354 bytes— y
  # esta fase no lo declaraba. El arreglo vivía en un hermano y no en el otro.
  #
  # Importa especialmente acá: medido el 2026-11-28, esta fase leyó sus tres archivos, empezó
  # a deliberar y murió sin llegar a los marcadores. Una fase cuya única salida son unas
  # líneas entre dos marcas no puede permitirse deliberar sin techo declarado.
  bruto="$( cd "$BASE" && AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} \
    "DECISION ONLY. Do not write or edit any single file: this run has no file output and anything you write will be discarded. State what you decided, nothing else.

$pedido_original

YOUR BUDGET: your COMPLETE answer must fit in 30 lines. You generate about 6 tokens per second, so a long deliberation does not reach the end of this run. Decide, then answer. Do not weigh alternatives in writing.

IMPORTANT — this overrides your system prompt for THIS run only. Your system prompt says your
final reply must be «the list of files you wrote. Nothing else.» This run writes NO files, so
that rule cannot apply: obeying it would force an empty reply, and the two instructions would
exclude each other. For THIS run your final reply IS the block between the markers below.

Answer with the decision between these two markers, and put nothing outside them:
---DECISION---
(one line per thing you would write: the file, and what goes in it)
---END---" 2>&1 )"
  printf '%s\n' "$bruto" >> "$log"
  # EL ÚLTIMO BLOQUE, NO EL PRIMERO. `opencode run` devuelve el prompt dentro de su salida,
  # así que los marcadores aparecen DOS veces: en el pedido y en la respuesta. Con `sed` de
  # rango se tomaba el primero —el del propio pedido— y lo que viajaba a la fase 2 como «la
  # decisión» era el placeholder de la instrucción:
  #
  #     ---DECISION---
  #     (one line per thing you would write: the file, and what goes in it)
  #     ---END---
  #
  # Medido el 2026-11-30: el arnés informó «decidió 4 línea(s); ahora sólo las escribe» y la
  # fase 2 recibió esa frase como qué escribir. El protocolo de dos fases NUNCA había
  # funcionado: cada vez que dijo que extrajo una decisión, extrajo su propia plantilla. Y el
  # mensaje afirmaba que el modelo había decidido, que es un veredicto con el sujeto
  # equivocado sobre lo único que esa fase existe para producir.
  decision="$(printf '%s\n' "$bruto" | sed 's/\x1b\[[0-9;]*m//g' \
              | awk '/^---DECISION---/{b=""; d=1; next} /^---END---/{if(d){u=b; d=0}; next} d{b=b $0 "\n"} END{printf "%s", u}')"
  # Y si lo que capturó ES el placeholder, no hay decisión: el modelo repitió la instrucción.
  # Decirlo con su sujeto —repitió, no decidió— es la diferencia entre un diagnóstico y una
  # adivinanza para el que lea el log mañana.
  case "$decision" in
    *"one line per thing"*)
      echo "  ⊘ la fase de decisión devolvió el EJEMPLO del pedido, no una decisión: repitió"
      echo "     la instrucción en vez de contestarla. No hay qué transcribir."
      return 1 ;;
  esac
  if [ -z "${decision//[[:space:]]/}" ]; then
    echo "  ⊘ la fase de decisión no devolvió nada entre los marcadores: no hay qué transcribir"
    return 1
  fi
  echo "  · decidió $(printf '%s\n' "$decision" | grep -c . ) línea(s); ahora sólo las escribe"

  # FASE 2 — transcribir. Su propia decisión servida de vuelta: no es inferirle el plan, es
  # devolverle el que ya escribió en su transcripto.
  ( cd "$BASE" || exit 1
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} \
      "TRANSCRIPTION JOB. No analysis, no design, no alternatives: the decision below is already yours, made in the previous run. Your first move is the write tool. Write the files exactly as decided and stop.

YOUR DECISION:
$decision

Your only output is files on disk. Your final reply is the list of files you wrote." 2>&1
    [ "$?" = "142" ] && echo "Error: el agente no respondió: $(motivo_del_corte "$log")"
  ) >> "$log" 2>&1
}

[ -f "$BASE/PLAN.md" ] && cp "$BASE/PLAN.md" "$BASE/PLAN.md.previo"
# QUÉ SE LE PIDE AL ARQUITECTO EN CADA VUELTA.
#
# Es función y no un `if` en el medio del bucle para que un test pueda preguntarle qué elige
# sin levantar un modelo —el mismo reparto que `hablo_sin_escribir`— y para que el texto de
# corrección exista UNA vez: lo usan dos ramas y escrito dos veces iba a derivar.
#
# Lee `INSTRUCCION`, `PROBLEMAS`, `$BASE/PLAN.md` y `$ENCARGO`. `$1` es el número de vuelta.
pedido_de_la_vuelta() {
  local vuelta="$1"
  # UN PROBLEMA POR VUELTA, Y ES ARITMÉTICA, NO ESTILO.
  #
  # Hasta el 2026-11-28 acá iba `$PROBLEMAS` entero. Medido ese día sobre clasificados, con
  # cinco rojos en el plan: tres tareas que cruzan capas hay que partirlas en tres cada una,
  # así que arreglar los cinco es ESCRIBIR 9 enunciados nuevos más dos contratos más la
  # tabla. Los enunciados de ese proyecto promedian 2472 caracteres, o sea ~690 tokens: nueve
  # son ~6200 tokens de SALIDA. Y el techo a 6,1 tok/s en 1200 s es 7320 tokens.
  #
  # O sea que la escritura sola se come el 85% del presupuesto y no queda nada para decidir.
  # No es un problema de prompt: es imposible, y por eso el protocolo de dos fases tampoco lo
  # salvó — esa corrida murió 1200 s en la fase de DECISIÓN sin llegar a emitir los
  # marcadores, y el total fueron 1764 s con cero archivos. Cuatro corridas, cero progreso.
  #
  # La lista en sí no era el problema: 2253 caracteres, 626 tokens. Pedirle cinco cosas sí.
  #
  # Y no se le dice cuántas quedan. El propio método tiene medido por qué: un dato
  # irrelevante en el enunciado le baja el acierto a un modelo chico de 54,7% a 20,7%
  # (Udgam Labs, citado en plantillas/TAREA.md). «Hay otros cuatro» no lo ayuda a arreglar
  # este, y compite por la atención con lo que sí.
  local uno
  uno="$(printf '%s\n' "$PROBLEMAS" | grep . | head -1)"

  # SIN EL PUNTERO A LA DOCUMENTACIÓN DEL MÉTODO.
  #
  # Los rojos del validador terminan en «(ver DESCOMPOSICION.md §5c)». Para una persona
  # leyendo la terminal eso es lo mejor del mensaje; para el arquitecto es una orden de abrir
  # un archivo de 21889 caracteres.
  #
  # Medido el 2026-11-28, leyendo el transcripto en vez de seguir arreglando el arnés a
  # ciegas: la vuelta gastó sus 1200 s en SIETE lecturas y murió sin escribir. Una de ellas
  # era `/Users/jose/metodo-agentes/DESCOMPOSICION.md`, el 41% de los 52875 caracteres que
  # leyó. Y el costo no es sólo esa lectura: cada paso siguiente vuelve a prefillear todo lo
  # acumulado, y entre paso y paso el modelo delibera —el log muestra los `</think>`—. A 6,7
  # tok/s, 1200 s son ~8000 tokens de generación, o sea ~1150 por paso: el presupuesto se va
  # en decidir qué leer.
  #
  # El puntero se queda para quien lee la terminal y se saca del pedido. El mismo mensaje
  # sirve a los dos lectores sin escribirlo dos veces.
  uno="$(printf '%s\n' "$uno" | sed 's/ *(ver [A-Za-z_.]*\.md[^)]*)//g')"

  # Y SE LE DICE QUÉ ABRIR, PARA QUE NO LO DELIBERE.
  #
  # Del transcripto: antes de leer la tarea hizo `Glob "tareas/*.md" · 37 matches` y después
  # abrió T04, T04b y T05a buscando el patrón. Tres de las siete lecturas fueron para
  # ENCONTRAR el archivo, y el rojo ya dice de qué tarea habla. Si el arnés sabe la ruta y no
  # la pasa, le está cobrando al modelo una búsqueda que nosotros teníamos hecha.
  # TODAS las tareas que el rojo nombra, no la primera. Medido el 2026-11-29: el rojo
  # «tareas sin test declarado en la tabla de tests: T04 T04a T04c» nombra tres, y pasarle una
  # sola ruta hace que arregle un tercio, el juez reejecute, el rojo persista y la vuelta
  # entera se descarte. Es el mismo principio que el comentario de arriba: si el arnés sabe las
  # rutas y no las pasa, le está cobrando al modelo una búsqueda que nosotros teníamos hecha.
  local tid archivo tids
  tids="$(printf '%s\n' "$uno" | grep -oE '\bT[0-9]+[a-z]*\b' | sort -u | tr '\n' ' ')"
  archivo=""
  for tid in ${tids:-}; do
    local uno_arch
    uno_arch="$(ls "$BASE"/tareas/"${tid}"-*.md 2>/dev/null | head -1 || true)"
    [ -n "$uno_arch" ] && archivo="${archivo:+$archivo, }tareas/$(basename "$uno_arch")"
  done

  # LO QUE EL ARREGLO ARRASTRA ESTÁ AUTORIZADO, Y HAY QUE DECIRLO.
  #
  # «No toques las tareas que ya están bien» creaba un dilema real, y el transcripto del
  # 2026-11-28 lo muestra deliberándolo: para partir T04 en una por capa, el nombre natural
  # del pedazo del medio es T04b y T04b YA EXISTE en el plan —«verificar sesión»— y además
  # DEPENDE de T04. Textual del modelo: «If I split T04, T04b's dependency needs to change to
  # point at the new servicio task. Hmm, but that's a necessary change.»
  #
  # Tenía razón, y una tarea que depende de la que estás partiendo ya NO está bien. Esa
  # llamada gastó 15 KB razonando correctamente —resolvió la colisión, derivó los nombres de
  # los tests— y murió sin escribir un archivo. Lo que pagó esos tokens fue preguntarse si
  # tenía permiso.
  local corregir="Leé $ENCARGO y el PLAN.md que ya existe. Arreglá EXACTAMENTE esto y nada más:
$uno
No rehagas el resto del plan: las tareas que no tienen que ver con esto no se tocan.
Pero lo que ESTE arreglo arrastra sí es parte del arreglo, y no hace falta que lo preguntes: si otras tareas dependían de la que cambiás, actualizá su «Depende de», y si la tabla de tests nombra la tarea que partiste, actualizá también esas filas.
Si partís una tarea TNN, las piezas se llaman TNNa, TNNb, TNNc… en el orden de las capas, de la más baja a la más alta. Si una letra ya está tomada por otra tarea, salteala y seguí con la siguiente libre: la tarea que ya la usaba NO se renombra. No hay nada que elegir acá, es mecánico."
  [ -n "$archivo" ] && corregir="$corregir
Los enunciados que este arreglo toca están acá: ${archivo}. Abrí ésos y no busques entre los demás."
  corregir="$corregir
Las reglas de FORMA del plan y de los enunciados están en FORMA.md, en la raíz del proyecto: leelo. Son mecánicas y los chequeos las hacen cumplir, así que no hay nada que decidir ahí. No abras NINGUNA otra documentación del método: leerla te consume el presupuesto de la corrida y después no te alcanza para escribir."

  if [ "$vuelta" -eq 1 ] && [ -n "$INSTRUCCION" ]; then
    if [ "${OBJETANDO:-0}" = 1 ]; then
      # Responder una objeción aceptada ES tocar las tareas que nombra: la coletilla de abajo
      # la contradecía (revisión G2 de Codex).
      printf '%s' "Leé $ENCARGO y el PLAN.md que ya existe. $INSTRUCCION"
    else
      printf '%s' "Leé $ENCARGO y el PLAN.md que ya existe. $INSTRUCCION No rehagas el resto del plan ni toques las tareas que ya están."
    fi
  elif [ "$vuelta" -eq 1 ] && [ -s "$BASE/PLAN.md" ] && [ -n "$PROBLEMAS" ]; then
    # UN PLAN QUE YA EXISTE Y TIENE DEFECTOS SE CORRIGE, NO SE REHACE.
    #
    # Hasta el 2026-11-28 la vuelta 1 sin INSTRUCCION pedía siempre «escribí PLAN.md y un
    # archivo por tarea», y eso sobre un plan de 37 tareas con 19 cerradas es pedirle al
    # arquitecto que tire el trabajo hecho. Peor: `revisar` ya había corrido antes del bucle
    # y YA TENÍA la lista de defectos en la mano — el bucle la ignoraba justo en la única
    # vuelta donde servía y recién la mostraba en la vuelta 2, después de gastar una llamada
    # entera (1342s medidos en este agente) rehaciendo lo que no había que rehacer.
    #
    # Es el defecto que este repo persigue desde el principio: un dato declarado que nadie
    # cruzaba contra otro. Estaba calculado, y el que decidía no lo miraba.
    printf '%s' "$corregir"
  elif [ "$vuelta" -eq 1 ]; then
    printf '%s' "Leé $ENCARGO. Es el encargo. Escribí PLAN.md y un archivo por tarea en tareas/, siguiendo el método del repo ($AQUI/../METODO.md, $AQUI/../DESCOMPOSICION.md, plantillas en $AQUI/../plantillas/). Escribilos aunque te falte información: las decisiones que queden abiertas van en una sección 'Decisiones abiertas' DENTRO de PLAN.md."
  else
    printf '%s' "$corregir"
  fi
}

# Huella del estado antes de empezar. En modo INSTRUCCION hace falta: el plan ya validaba,
# así que los validadores dan verde igual si el arquitecto no hizo nada. Nos pasó: una
# corrida de 761s que razonó la tarea entera, no escribió un archivo, y G0 dijo VERDE.
ANTES="$(huella_del_plan)"
log="$BASE/.plan.log"
inicio=$(date +%s)
huella=""
TRABADOS=""
vuelta=0
# Cortes PASAJEROS y seguidos de la plataforma: no gastan una vuelta (ver abajo).
cortes_plan=0
limpias=0
# `revisar` la llena, pero puede no haber corrido todavía (modo INSTRUCCION) y abajo se la
# lee para decidir el pedido de la vuelta 1. Sin esto, `set -u` mata el script.
PROBLEMAS=""

# Nunca mandar a refinar algo que ya pasa: medido, HumanEval cae de 96,3% a 66,5% cuando se
# refina código que ya era correcto. Si el plan existe y ya valida, no se toca.
YA_VALIDA=0
if [ -z "$INSTRUCCION" ] && [ -s "$BASE/PLAN.md" ]; then
  revisar
  if [ -z "$PROBLEMAS" ]; then
    echo "· el plan que ya existe valida: no se toca — refinar lo que pasa lo empeora"
    YA_VALIDA=1
  fi
fi

# EL PRESUPUESTO DE VUELTAS ESCALA CON LOS DEFECTOS.
#
# Desde que cada vuelta arregla UN problema, un default fijo de 3 vueltas sobre un plan con 5
# defectos no puede terminar nunca: arreglaría tres y saldría en rojo por los otros dos,
# culpando al arquitecto de un techo que le pusimos nosotros. Es el mismo reparto que el tope
# de reintentos de los tests, que ata a quien avanza.
if [ -z "$INTENTOS_EXPLICITO" ] && [ -n "$PROBLEMAS" ]; then
  n_defectos="$(printf '%s\n' "$PROBLEMAS" | grep -c . || true)"
  if [ "${n_defectos:-0}" -ge "$INTENTOS" ]; then
    INTENTOS=$((n_defectos + 1))
    echo "· $n_defectos defecto(s) en el plan y una vuelta arregla uno: presupuesto $INTENTOS vueltas"
  fi
fi

# El arquitecto lee sus reglas de forma de FORMA.md, DENTRO del proyecto. Se verifica acá,
# en el flujo principal y antes de gastar una corrida: lanzarlo sin ellas es lo que midió el
# 2026-11-29 cuatro fallas mecánicas en un modelo capaz que hizo bien la parte difícil.
#
# Y va ACÁ y no al lado del `opencode run` por un defecto que cometí al cablearla: en dos de
# estos scripts el primer `opencode run` vive dentro de un `( subshell )`, donde el `exit 1`
# sale del subshell y el script sigue como si nada. Un guardia con el rechazo silenciado es
# exactamente lo que este repo tiene medido nueve veces y lo que no hay que agregar.
asegurar_forma "$BASE" || exit 1
# El sustrato de diseño, sólo en el brazo que lo prende (METODO_DISENO=1; sembrar_diseno).
PEDIDO_DISENO="$(ENCARGO="$ENCARGO" sembrar_diseno "$BASE" "$AQUI/..")" || exit 1

while [ "$YA_VALIDA" -eq 0 ] && [ "$vuelta" -lt "$INTENTOS" ]; do
  vuelta=$((vuelta+1))
  PEDIDO_UNO="$(printf '%s\n' "$PROBLEMAS" | grep . | head -1)"
  sin_escribir=0
  pedido="$(pedido_de_la_vuelta "$vuelta")"
  # CÓMO SE ESCRIBEN LOS TESTS ACÁ lo dice el corredor del proyecto, no el lenguaje que uno
  # supone. Medido el 2026-12-21: con el corredor de unittest y un encargo en JavaScript el plan
  # pidió `tests/test_modelo.js` con «clase TestModelo», un test que ese corredor no ejecuta, y
  # la primera tarea murió en punto muerto. Con el corredor declarado (declarar-corredor.sh) se
  # le pasa su forma; validar-plan.py la hace cumplir.
  FORMA_TESTS="$(cd "$BASE" && bash scripts/correr-suite.sh --forma 2>/dev/null)" || FORMA_TESTS=""
  [ -n "$PEDIDO_DISENO" ] && pedido="$pedido
$PEDIDO_DISENO"
  if [ -n "$FORMA_TESTS" ]; then
    pedido="$pedido
Los tests de este proyecto se escriben así (lo declara scripts/correr-suite.sh --forma): cada archivo de test sigue el patrón «tests=», y lo que la tarea llama «clase» es el nombre del grupo que encuentra «agrupador=». Las líneas «nota=» dicen cómo cargan los tests el código del producto.
$FORMA_TESTS"
  fi
  # La ENTRADA del par, al disco antes de gastar la corrida. El arquitecto es el papel que
  # más importa para destilar —es el que falla— y el único cuyo pedido no se guardaba.
  # `basename` del nombre REAL: con `PROYECTO=.` la ruta termina en `/.` y el pedido
  # quedaba en `fallidos-plan-.`, medido el 2026-12-03.
  conservar_pedido_suelto "$pedido" "plan-$(basename "$(cd "$BASE" && pwd -P)")" || true

  echo "── vuelta $vuelta/$INTENTOS · $AGENTE"
  # Byte donde empieza ESTA vuelta: el log se acumula entre vueltas y entre corridas, así
  # que sin la marca el diagnóstico de abajo leería deliberación de ayer.
  # El `2>/dev/null` va afuera de la redirección: en la primera vuelta el log no existe,
  # y el error de `< "$log"` lo emite bash antes de que el `2>` de `wc` exista.
  DESDE_BYTE="$( { wc -c < "$log" | xargs; } 2>/dev/null)"; DESDE_BYTE="${DESDE_BYTE:-0}"
  HUELLA_VUELTA="$(huella_del_plan)"
  # TECHO PROPIO. Hasta el 2026-11-26 esta era la ÚNICA invocación de agente del método sin
  # `con_limite`: `correr-tarea.sh` y `escribir-tests.sh` ya lo usaban. El arreglo vivía en
  # dos hermanos y no en el tercero, que es el patrón que este repo persigue.
  #
  # Qué pasaba sin techo: el arquitecto deliberaba hasta que el gateway cortaba el stream a
  # los 1200s y la corrida terminaba sin un archivo. Medido ese día, tres veces: 117s, 1342s
  # y 1290s —los dos largos son el muro del gateway más el preflight—. Y el veredicto que
  # salía era «el arquitecto no cambió ni el plan ni las tareas», que acusa al sujeto
  # equivocado: había decidido el plan entero.
  export LOG_VIGILADO="$log"
  t_llamada=$(date +%s)
  ( cd "$BASE" || exit 1
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --agent "$AGENTE" ${COMO_MODELO:+$COMO_MODELO} \
      "$pedido Tu única salida son archivos. UNA HERRAMIENTA POR COSA, y no hay nada que elegir: el archivo que NO existe se crea con write, y el archivo que YA existe se cambia con edit, que reemplaza el trozo que le indiques. PLAN.md ya existe: tocalo con edit, nunca con write. Reescribirlo entero cuesta 13 KB de salida y el presupuesto de esta corrida no da para eso. Lo que no quedó en un archivo no existe. Antes de terminar verificá con read que cada archivo que dijiste escribir esté ahí. Tu respuesta final es la lista de archivos que escribiste." 2>&1
    # 142 = SIGALRM. Se deja escrito con la forma que `error_del_agente` reconoce, para que
    # el bucle corte con el motivo real en vez de dar otra vuelta contra el mismo muro.
    [ "$?" = "142" ] && echo "Error: el agente no respondió: $(motivo_del_corte "$log")"
  ) >> "$log" 2>&1
  SEGS_LLAMADA=$(( $(date +%s) - t_llamada ))

  # EL TRAMO DE ESTA VUELTA, no el log entero. `.plan.log` se acumula entre vueltas y entre
  # corridas —208 KB el 2026-11-28, con errores de días anteriores adentro— y
  # `error_del_agente` devuelve el PRIMER error que encuentra. O sea que sin recortar, la
  # vuelta 1 podía cortar acusando un error de anteayer. El detector de rumiado ya recortaba
  # por `DESDE_BYTE` desde el 2026-11-26 y este hermano no: el mismo arreglo en uno y no en
  # el otro, que es el patrón que este repo persigue.
  tail -c "+$((DESDE_BYTE + 1))" "$log" > "$BASE/.plan-vuelta.log" 2>/dev/null || true
  err="$(error_del_agente "$BASE/.plan-vuelta.log")"

  # DELIBERÓ Y NO ESCRIBIÓ: se pregunta ANTES de decidir qué hacer con el error, y el orden
  # es el arreglo.
  #
  # Hasta el 2026-11-28 el corte por techo rompía la vuelta tres líneas más arriba, así que
  # `dos_fases` —construido exactamente para «deliberó 1200s y no escribió un archivo»— era
  # INALCANZABLE en el único caso que lo motiva: el techo es la forma normal en que ese caso
  # termina. Medido ese día sobre clasificados: el arquitecto recibió los cinco rojos, habló
  # 1204s, no escribió nada, y el guardia que tenía que partirle el pedido no corrió. Un
  # guardia incapaz de disparar se lee igual que un guardia que no encontró nada.
  #
  # El discriminante no es el error: es si habló y no escribió. Un corte con 20 bytes de
  # salida es la plataforma —`hablo_sin_escribir` exige 500— y ése sí termina la vuelta.
  # Salvo que lo haya cortado la plataforma: las lecturas de antes del 429 también son «hablar», y
  # partir el pedido lo mandaba contra la misma pared y se lo cobraba al arquitecto (2026-12-27).
  if hablo_sin_escribir "$HUELLA_VUELTA" "$DESDE_BYTE" && ! corte_pasajero "$err"; then
    desde_partido="$(wc -c < "$log" | xargs)"
    dos_fases "$pedido"
    err_antes="$err"
    tail -c "+$((desde_partido + 1))" "$log" > "$BASE/.plan-vuelta.log" 2>/dev/null || true
    err="$(error_del_agente "$BASE/.plan-vuelta.log")"
    corte_pasajero "$err" || err=""
    # Y si partido TAMPOCO escribió, volver a pedir ESTO es otro muro igual: no hay forma de
    # pedirlo que no hayamos probado ya en esta misma vuelta. Otro defecto sí se puede pedir.
    if [ -z "$err" ] && [ "$(huella_del_plan)" = "$HUELLA_VUELTA" ]; then
      echo "  ✗ partido en dos y tampoco escribió${err_antes:+ · último error: $err_antes}"
      sin_escribir=1
    fi
  fi
  if [ -n "$err" ] && corte_pasajero "$err" && [ "$cortes_plan" -lt "${PLAN_CORTES_MAX:-2}" ]; then
    # UN 502 NO ES UN PLAN EN ROJO. Hasta el 2026-12-14 cualquier error terminaba el G0, y
    # `escribir-tests.sh` ya trataba el mismo corte como «no cuenta contra la tarea» y
    # reintentaba: el arreglo vivía en un hermano y no en el otro. Medido en la genericidad m5,
    # ola 2: el plan venía arreglando rojos y en la vuelta 3 NVIDIA devolvió `Bad Gateway`; la
    # ola entera se perdió por eso. Sólo los cortes pasajeros (5xx, 429, conexión caída): el
    # techo de tiempo NO —«el agente no respondió» ya gastó 1200 s y otra vuelta es otro muro—.
    cortes_plan=$((cortes_plan+1))
    echo "  ↻ la plataforma cortó la vuelta ($err): no cuenta; reintento en $((${PLAN_PLATAFORMA_ESPERA:-60} * cortes_plan))s ($cortes_plan de ${PLAN_CORTES_MAX:-2})"
    esperar_corte "$cortes_plan"
    vuelta=$((vuelta-1))
    continue
  elif [ -n "$err" ]; then
    echo "  ✗ el agente cortó por un error: $err"
    # El corte puede dejar filas nuevas sin enunciado. El veredicto se emite
    # sobre lo que quedó en disco, con los mismos jueces de una vuelta normal.
    revisar
    break
  fi
  cortes_plan=0   # el tope es de cortes SEGUIDOS: una vuelta que anduvo los olvida

  revisar
  if [ -z "$PROBLEMAS" ]; then
    # Dos pasadas limpias, no una. Pero la segunda es una REVALIDACIÓN, no otra vuelta del
    # arquitecto: volver a refinar algo que ya pasa lo empeora (medido: 96,3% → 66,5%).
    # Lo que se confirma es que el veredicto del validador es estable, no el plan.
    revisar >/dev/null
    if [ -z "$PROBLEMAS" ]; then break; fi
    echo "  · la primera pasada dio limpio y la segunda no: el validador no es estable"
  fi

  repetido=0
  [ "$PROBLEMAS" = "$huella" ] && repetido=1
  huella="$PROBLEMAS"   # antes de reordenar: la próxima vuelta la compara con el orden de los jueces
  if [ "$repetido" -eq 1 ] || [ "$sin_escribir" -eq 1 ]; then
    TRABADOS="$TRABADOS${TRABADOS:+
}$PEDIDO_UNO"
    # Sin un rojo pedido (la vuelta que escribe el plan entero) no hay «otro» que pedir.
    if [ -z "$PEDIDO_UNO" ] || ! adelantar_sin_pedir; then
      [ "$sin_escribir" -eq 1 ] \
        || echo "  ✗ punto muerto: falló dos veces por lo mismo. Decide un humano (HUMANO.md §4)."
      break
    fi
    echo "  ↻ ése no cedió: pido el siguiente"
  else
    adelantar_sin_pedir || true
  fi
  if [ -z "$INTENTOS_EXPLICITO" ]; then
    n_ahora="$(printf '%s\n' "$PROBLEMAS" | grep -c . || true)"
    nuevo_tope="$(presupuesto_de_vueltas "$vuelta" "$INTENTOS" "${n_ahora:-0}" "${TOPE_VUELTAS:-8}")"
    if [ "$nuevo_tope" -gt "$INTENTOS" ]; then
      echo "  · quedan $n_ahora defecto(s) y una vuelta arregla uno: presupuesto $INTENTOS → $nuevo_tope vueltas"
      INTENTOS="$nuevo_tope"
    fi
  fi
done

duracion=$(( $(date +%s) - inicio ))

# Sin cambios no hay trabajo hecho, y los validadores no lo ven porque miran la forma del
# plan y no si se hizo lo que se pidió.
DESPUES="$(huella_del_plan)"
if [ "$ANTES" = "$DESPUES" ] && [ "$YA_VALIDA" -eq 0 ]; then
  echo
  echo "✗ G0 ROJO en ${duracion}s: el arquitecto no cambió ni el plan ni las tareas."
  # NO SE AFIRMA LO QUE NO SE MIRÓ. Esta línea decía fija «los validadores dan verde porque
  # el plan ya estaba bien», y el 2026-11-28 la imprimió sobre una corrida donde los
  # validadores habían dado CINCO rojos. Un veredicto que afirma algo falso sobre su propio
  # chequeo manda a buscar el problema donde no está: el que lo lee concluye que el plan está
  # bien y el agente no quiso trabajar.
  if [ -n "$PROBLEMAS" ]; then
    echo "  Y los validadores SIGUEN en rojo: $(printf '%s\n' "$PROBLEMAS" | grep -c .) problema(s) sin resolver."
  else
    echo "  Los validadores dan verde porque el plan ya estaba bien, pero no se hizo lo pedido."
  fi
  # QUÉ hizo, en vez de sólo qué no hizo. «No cambió nada» es verdad y acusa al sujeto
  # equivocado: medido el 2026-11-26, dos corridas decidieron el plan completo —qué tareas,
  # sus dependencias, sus archivos, hasta cómo mockear los servicios en los tests— y
  # murieron sin transcribirlo. Un rojo que no distingue «no trabajó» de «deliberó y no
  # escribió» manda a cambiar el modelo cuando lo que hay que cambiar es el pedido.
  if hablo_sin_escribir "${HUELLA_VUELTA:-}" "${DESDE_BYTE:-0}"; then
    {
      echo "  Pero SÍ trabajó: produjo $(cuanto_hablo) de salida sin cambiar un archivo."
      if [ "$(techo_que_corto "${SEGS_LLAMADA:-0}" "${LIMITE_AGENTE:-$SIN_AVANCE_S}")" = salida ]; then
        tope="$(tope_de_salida_de_modelo "$(modelo_del_agente "$AGENTE")")"
        echo "  No lo cortó el reloj: la llamada duró ${SEGS_LLAMADA:-0}s de ${LIMITE_AGENTE:-$SIN_AVANCE_S}s. Se agotó su TOPE DE"
        echo "  SALIDA (limit.output${tope:+ = $tope tokens}): deliberó en la respuesta hasta el tope, y"
        echo "  subir el reloj no cambia nada. Con el pensamiento apagado, razona en texto y lo"
        echo "  cobra contra el mismo tope. Es la config del modelo o el tamaño del pedido."
      else
        echo "  Eso no es un modelo que no puede, es un pedido que no entra en el reloj: a"
        echo "  ${TOK_S_PISO:-6.1} tok/s, ${LIMITE_AGENTE:-$SIN_AVANCE_S}s no alcanzan para decidir Y escribir en la misma"
        echo "  llamada."
      fi
      echo "  Partilo: una corrida que decida y conteste en pocas líneas, y otra que"
      echo "  reciba esa decisión y sólo la escriba. Medido: partido, escribió los dos"
      echo "  enunciados; junto, murió deliberando dos veces."
      echo "  El arnés ya lo intenta solo: si pasó igual, mirá $log — puede que la fase de"
      echo "  decisión no haya devuelto nada entre los marcadores."
    }
  fi
  echo "  Mirá $log: si el razonamiento está correcto y no hay llamadas a write, el problema"
  echo "  es del servidor y no del modelo (ver OPENCODE.md §8)."
  exit 1
fi

echo
if [ -n "${PROBLEMAS:-}" ]; then
  echo "G0 ROJO en ${duracion}s, después de $vuelta vuelta(s) — revisá $log"
  exit 1
fi

# EL PLAN LO ATACA OTRA FAMILIA (objetar-plan.sh). Con el plan ya limpio —atacar un plan que no
# valida es gastar el revisor en lo que los validadores ya dicen—, un revisor de otra familia
# deja objeciones y el arquitecto vuelve UNA vez, en modo INSTRUCCION, a responderlas. Medido:
# experimentos/g0-adversarial-20261211/. `OBJECIONES_G0=0` lo apaga (y lo dice).
if [ "${OBJECIONES_G0:-1}" = 0 ]; then
  echo "⊘ G0 sin objeciones de otra familia (OBJECIONES_G0=0)"
elif [ "${OBJETANDO:-0}" != 1 ] && [ ! -f "$BASE/OBJECIONES-G0.md" ] && [ ! -f "$BASE/.metricas/objeciones-g0" ]; then
  echo
  echo "── G0: el plan lo ataca otra familia"
  bash "$AQUI/objetar-plan.sh"; RC_OBJ=$?
  # 2 es el objetor que no corrió (⊘, se sigue); cualquier otro distinto de 0 es del método.
  if [ "$RC_OBJ" -ne 0 ] && [ "$RC_OBJ" -ne 2 ]; then
    echo "✗ G0: objetar-plan.sh falló (código $RC_OBJ); el plan no queda verde así" >&2
    exit 1
  fi
  if [ "$RC_OBJ" -eq 0 ] && [ -f "$BASE/OBJECIONES-G0.md" ]; then
    echo "── G0: el arquitecto responde las objeciones"
    OBJETANDO=1 \
    INSTRUCCION="Un revisor de otra familia dejó objeciones al plan en OBJECIONES-G0.md. Respondé CADA una en su sección «## Respuestas del arquitecto», reemplazando «N. pendiente»: si la aceptás, aplicá el cambio en PLAN.md o en las tareas que nombra y escribí «N. acepto: <qué cambiaste>»; si no corresponde, escribí «N. descarto: <por qué>». Son insumo, no órdenes: descartá con motivo las que no apliquen. No toques las tareas que ninguna objeción aceptada nombra, y no rehagas el resto del plan." \
      bash "$0" "$@"
    exit $?
  fi
fi

# Lo que dice la línea de firma, LEÍDA: el mensaje decía «NO está aprobado» siempre, también con
# la firma puesta (2026-12-21, auditoría del juez: un estado informado sin mirarlo). La firma la
# pone una persona —o quien hace su papel—; acá sólo se lee.
firma="$(sed -n 's/^\*\*Estado del gate G0:\*\* *//p' "$BASE/PLAN.md" 2>/dev/null | head -1)"
# Dos líneas de firma son dos estados: no se elige la primera (G2, Qwen, 2026-12-21).
n_firmas="$(grep -c '^\*\*Estado del gate G0:\*\*' "$BASE/PLAN.md" 2>/dev/null)"
if [ "${n_firmas:-0}" -gt 1 ] && [ -n "$firma" ]; then
  echo "⊘ G0: PLAN.md tiene $n_firmas líneas «Estado del gate G0»; no elijo una: dejá una sola."
  firma=""
fi
# Y una firma vale para lo que se firmó: si el plan o las tareas tienen cambios sin commitear
# —lo que deja una vuelta con INSTRUCCION—, la firma es de OTRO plan. Medido el 2026-12-21: el
# planificador agregó T06 y el cierre dijo «✓ G0 … aprobado» con la firma del plan anterior.
# Si git no contesta, no se sabe: falla cerrado, con su motivo (G2: un 2>/dev/null que aprobaba).
# Límite, dicho: lo que alguien commitea a mano DESPUÉS de firmar no se ve acá. No se compara
# contra el commit de la firma porque el método mismo commitea en PLAN.md y tareas/ («TNN:
# hecha»), y esa comparación daría la firma por vencida después de cada corrida.
# Sólo se mira si la línea APRUEBA: un «borrador» no es una firma, y decir «la firma es de un
# plan anterior» sobre él era otro mensaje falso (2026-12-22, clasificados).
case "$firma" in ""|*borrador*) aprueba=0 ;; *) aprueba=1 ;; esac
if [ "$aprueba" = 1 ]; then
  if ! cambios_sin_firmar="$(git -C "$BASE" status --porcelain --untracked-files=all -- PLAN.md tareas 2>&1)"; then
    echo "⊘ G0: no pude ver si el plan cambió desde la firma (git: $(printf '%s' "$cambios_sin_firmar" | head -1 | cut -c1-100))."
    firma=""
  elif [ -n "$cambios_sin_firmar" ]; then
    echo "⊘ G0: la línea de firma es de un plan anterior; este cambió y no se firmó:"
    printf '%s\n' "$cambios_sin_firmar" | head -10 | sed 's/^/     /'
    n_cambios="$(printf '%s\n' "$cambios_sin_firmar" | wc -l | tr -d ' ')"
    [ "$n_cambios" -gt 10 ] && echo "     … y $((n_cambios - 10)) más"
    echo "  Si la firma ya es de ESTE plan, commiteala junto con él: lo que no está commiteado no se da por firmado."
    firma=""
  fi
fi
case "$firma" in
  ""|*borrador*)
    echo "G0: el plan está escrito y valida, en ${duracion}s y $vuelta vuelta(s). NO está aprobado." ;;
  *)
    echo "✓ G0: el plan está escrito y valida, en ${duracion}s y $vuelta vuelta(s), y la línea de firma dice: $(printf '%s' "$firma" | cut -c1-120)"
    echo "  (la firma es de quien la puso: el método no la verifica, sólo la lee)"
    exit 0 ;;
esac
echo
echo "Lo que queda es lo único que no se automatiza (HUMANO.md §1):"
echo "  · ¿Las decisiones abiertas del plan están cerradas? Cerralas vos: no hay respuesta correcta."
echo "  · ¿Las tareas están dimensionadas? (cuántas funciones tiene que escribir, no archivos)"
echo "  · ¿Inventó APIs que no existen?"
echo "  · Firmá la línea «Estado del gate G0»."
echo
echo "La forma del plan, la cobertura del encargo y el corte en etapas ya se verificaron."
echo "Después:  bash $AQUI/correr-plan.sh"
