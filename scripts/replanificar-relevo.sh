#!/usr/bin/env bash
# Replanifica en DOS pasos, con un modelo distinto en cada uno.
#
#   DIAGNOSTICA=<id> ESCRIBE=<id> bash scripts/replanificar-relevo.sh T04
#
# Por qué partirlo: los perfiles medidos son complementarios, no mejores o peores.
#   Qwen3.8-27B     razonamiento 6/6 · replanificando NO llamó a write
#   openhands-32b   razonamiento 3/6 · 3 herramientas en 1088 líneas
#   Qwen3-Coder-30B razonamiento 2/6 · gate verde, 8 herramientas
#
# Unos diagnostican y otros ejecutan. Con un solo agente, el diagnóstico correcto del
# arquitecto de T04 —«falló la fase que escribe los tests, los módulos que el test necesita
# no existen todavía»— se perdió porque el mismo modelo tenía que además escribir.
#
# Lo que se relevan es TEXTO, no estado oculto: el diagnóstico. Es lo que tiene valor y lo
# único que sobrevive al relevo.
set -uo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$AQUI/_comun.sh"
ubicar_proyecto
# La config del entorno NO pisa lo que ya venga seteado. Estaba al revés, y un script que
# sobrescribe la variable que le pasó quien lo llama no se puede apuntar a otra plataforma
# —ni medir: el primer test de este canal le pegó a la plataforma REAL con un id de juguete y
# recibió un 404—. Es parte de por qué este camino no tenía tests: era intestable por
# construcción, y lo intestable es lo que se rompe sin que nadie se entere.
cargar_entorno_colabhive
[ $# -ge 1 ] || { echo "uso: DIAGNOSTICA=<id> ESCRIBE=<id> $0 TNN" >&2; exit 1; }
: "${DIAGNOSTICA:?falta DIAGNOSTICA=<id de modelo>}"
: "${ESCRIBE:?falta ESCRIBE=<id de modelo>}"

# El arquitecto lee sus reglas de forma de FORMA.md, DENTRO del proyecto. Se verifica acá,
# en el flujo principal y antes de gastar una corrida: lanzarlo sin ellas es lo que midió el
# 2026-11-29 cuatro fallas mecánicas en un modelo capaz que hizo bien la parte difícil.
#
# Y va ACÁ y no al lado del `opencode run` por un defecto que cometí al cablearla: en dos de
# estos scripts el primer `opencode run` vive dentro de un `( subshell )`, donde el `exit 1`
# sale del subshell y el script sigue como si nada. Un guardia con el rechazo silenciado es
# exactamente lo que este repo tiene medido nueve veces y lo que no hay que agregar.
asegurar_forma "$BASE" || exit 1

for id in "$@"; do
  archivo="$(ls "$BASE/tareas/${id}"-*.md 2>/dev/null | head -1)"
  [ -n "$archivo" ] || { echo "✗ $id: no existe tareas/${id}-*.md" >&2; continue; }
  FALLIDOS="$(carpeta_fallidos_para_leer "$id")"
  ULTIMO="$(ls -t "$FALLIDOS"/*.log 2>/dev/null | head -1)"
  TEST_TAREA="$(sed -n 's/.*Archivo: `\([^`]*\)`.*/\1/p' "$archivo" 2>/dev/null | head -1)"
  if [ -n "$TEST_TAREA" ] && [ ! -f "$BASE/$TEST_TAREA" ]; then
    FASE="Falló la fase que ESCRIBE los tests: '$TEST_TAREA' todavía no existe. El enunciado dice que ya está en el repo porque está escrito para la fase siguiente; ignorá esa frase."
  else
    FASE="El test '$TEST_TAREA' existe y falló la IMPLEMENTACIÓN contra él."
  fi
  # EL ERROR CONCRETO PRIMERO, la categoría sólo si no hay nada mejor. Es el arreglo de
  # `1b44184`, que vivía sólo en `replanificar.sh`: acá el extractor era `✗|por qué falla` y
  # nada más, o sea exactamente la categoría que ese commit sacó del otro lado. El 2026-10-23
  # el único `✗` del transcript de T28 era «✗ la suite está en rojo» con el
  # `ModuleNotFoundError: No module named 'backend.app.servicios.search_ads'` dos líneas más
  # abajo, y el agente recibió la categoría: 16 minutos para no cambiar nada.
  #
  # Octava vez que el arreglo vive en un hermano y no en el otro, y la segunda vez en este
  # mismo par de scripts en el mismo día. El patrón es el que el gate ya usa para su «por qué
  # falla», idéntico al del hermano a propósito: si divergen, uno de los dos vuelve a mentir.
  CONCRETO="$(sed 's/\x1b\[[0-9;]*m//g' "${ULTIMO:-/dev/null}" 2>/dev/null \
    | grep -E '^E +|(Import|Module|Attribute|Type|Name|Assertion|Value)Error|^ *>? *assert ' \
    | sed 's/^ *//' | sort -u | head -6)"
  GENERICO="$(sed 's/\x1b\[[0-9;]*m//g' "${ULTIMO:-/dev/null}" 2>/dev/null \
    | grep -E '✗|por qué falla' | head -6 | sort -u)"
  LO_QUE_FALLO="$(printf '%s\n%s\n' "$CONCRETO" "$GENERICO" | grep . | tr '\n' ' ' | cut -c1-600)"
  MOTIVO="$FASE  Lo que falló: $LO_QUE_FALLO"
  # La guarda mira LO QUE FALLÓ, no la oración armada. Miraba `$MOTIVO`, que arranca con
  # `$FASE` y por lo tanto NUNCA está vacío: no podía dispararse jamás. El script replanificaba
  # con «Lo que falló:» y nada detrás, o sea adivinando, que es exactamente lo que su propio
  # mensaje dice que no hay que hacer. Y el arquitecto que recibe un motivo vacío no se queda
  # quieto: inventa una causa, que es cómo T05c acumuló tres replanificaciones.
  #
  # Cuarta guarda que encuentro incapaz de dispararse —las otras tres estaban detrás de una
  # tubería que ya había consumido el estado— y la cuarta vez que el defecto es el mismo: el
  # chequeo mira una variable derivada en vez del dato.
  if [ -z "$LO_QUE_FALLO" ]; then
    echo "✗ $id: no hay transcripts de fallo en $FALLIDOS ni en ../tests-$id."
    echo "   Replanificar sin el motivo es adivinar: el arquitecto va a inventar una causa."
    echo "   Corré la tarea primero."
    continue
  fi

  # ── 1. DIAGNOSTICAR. No toca ningún archivo del plan: sólo escribe su análisis.
  DIAG="$BASE/.diagnostico-$id.md"; rm -f "$DIAG"
  # EL MISMO TOPE que `replanificar.sh`, y acá no es un adorno: si sólo lo tuviera el
  # hermano, la escalada se saltea corriendo este script, que es el defecto «el arreglo vive
  # en un hermano y no en el otro» que este archivo ya tiene contado ocho veces.
  RONDAS="$(replanificaciones_de "$id")"
  if [ "${RONDAS:-0}" -ge "$TOPE_REPLAN" ]; then
    echo "⃠ $id: $RONDAS reescrituras del enunciado y sigue sin pasar. Las rondas:"
    motivos_de_replanificacion "$id"
    echo "   El defecto ya no es del enunciado: es del PLAN, y lo decide una persona."
    echo "   Otra ronda igual: TOPE_REPLAN=$((RONDAS + 1)) DIAGNOSTICA=$DIAGNOSTICA ESCRIBE=$ESCRIBE bash \$AGENTES/scripts/replanificar-relevo.sh $id"
    continue
  fi

  echo "▶ $id · paso 1: diagnostica $DIAGNOSTICA"
  export LOG_VIGILADO="$BASE/.relevo-$id-diag.log"
  # Este paso tiene la prohibición más explícita del método —«NO escribas ningún archivo: tu
  # respuesta ES el entregable»— y era el menos vigilado: su único chequeo posterior mira si
  # el transcript quedó vacío. Ver `revisar_escrituras_de_mas` en _comun.sh.
  # El brief ANTES de la foto, porque lo escribe el arnés y no el agente: si la foto fuera
  # primero, `revisar_escrituras_de_mas` se lo cobraría al que diagnostica, que es el
  # veredicto-con-el-sujeto-equivocado que este mismo script ya documenta dos veces.
  BRIEF="$BASE/.brief-$id.md"
  if ! python3 "$AQUI/brief_tarea.py" "$archivo" --destino "$BRIEF" >/dev/null 2>&1; then
    echo "  ⊘ no pude armar el brief de $id: el paso 1 va con PLAN.md entero. No es un pase."
    BRIEF=""
  fi
  if [ -n "$BRIEF" ]; then
    QUE_LEER="Leé el brief $BRIEF: trae la tarea completa, el contrato de cada tarea de la que ésta depende, los invariantes del plan, y —verificado contra el disco— qué archivos existen hoy, qué define cada uno y el nombre EXACTO de cada archivo de tarea. NO leas PLAN.md ni los archivos de tarea de tus dependencias: lo que te sirve de ahí ya está en el brief, y lo que no está en el brief es porque no está. NO ADIVINES NINGÚN PATH: si no figura en el brief, no existe. Medido el 2026-11-23: el arquitecto de T16 adivinó dos veces un nombre de archivo, falló las dos, y a 5,9 tok/s cada adivinanza es un viaje que se le descuenta del reloj."
  else
    QUE_LEER="Leé la tarea y PLAN.md."
  fi
  FOTO="$BASE/.relevo-$id-antes.log"; foto_proyecto "$FOTO"
  ( cd "$BASE" || exit 1
    export XDG_DATA_HOME="$BASE/.opencode-data"; mkdir -p "$XDG_DATA_HOME"
    # EL PEDIDO, AL DISCO: es la ENTRADA del par de entrenamiento. `conservar_pedido_suelto`
    # lo deja junto al transcript del intento, con su prefijo y su timestamp, y guarda además
    # el hash de FORMA.md —la premisa que el pedido referencia y no trae adentro—.
    conservar_pedido_suelto "Mirá SOLO el brief de la tarea y, si hace falta, los archivos que la tarea nombra. NO explores .venv, node_modules, .git ni ningún directorio de dependencias: no tienen nada que ver con el enunciado y hay decenas de miles de archivos ahí. La tarea tareas/$(basename \"$archivo\") falló, y el motivo es cómo está escrita, no el agente que la intentó. $MOTIVO. $QUE_LEER NO modifiques ningún archivo del plan ni de las tareas. NO escribas ningún archivo: tu respuesta ES el entregable. Decí: (1) qué le falta o le sobra al enunciado para que el defecto no pueda repetirse, (2) para cada cosa que la tarea nombra, DÓNDE vive: archivo exacto e import exacto, (3) si falta algo que ninguna tarea del plan entrega, decilo. Sé concreto y breve: tu respuesta COMPLETA tiene que caber en 50 líneas. Medido el 2026-11-27 en esta misma tarea: una respuesta de 30447 bytes son unos 7319 tokens y el tope de salida de este modelo son 4600, así que se cortó antes de llegar al veredicto y el diagnóstico entero se descartó. Un diagnóstico correcto que no llega a salir vale lo mismo que ninguno. EMPEZÁ tu respuesta con una primera línea 'VEREDICTO PROVISORIO: HUECO' o 'VEREDICTO PROVISORIO: REESCRIBIR' con lo que te parezca ANTES de analizar: es por si tu respuesta se corta, no manda nada, y podés contradecirla abajo. Y TERMINÁ tu respuesta con una última línea que sea exactamente una de estas dos: 'VEREDICTO: HUECO — <qué falta y qué tarea debía entregarlo>' si falta algo que ninguna tarea del plan entrega, o 'VEREDICTO: REESCRIBIR' si el enunciado se puede arreglar solo. Esa línea la lee un programa: sin ella tu diagnóstico se descarta. En cuanto PUEDAS escribir esa línea, escribila y terminá: no vuelvas a verificar lo que ya decidiste. Medido el 2026-11-23: el arquitecto de T16 llegó al diagnóstico CORRECTO al 76% de su log —dijo que T15 debía entregar una función de listado y sólo entregó toggle_favorite_service, y era cierto— y gastó el 24% restante re-verificándolo contra archivos cuyo nombre adivinaba mal, hasta que el pedido se cortó. Un diagnóstico correcto que no llega a salir vale lo mismo que ninguno." "relevo-$(basename "$BASE")" || true
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --model "colabhive/$DIAGNOSTICA" \
      "Mirá SOLO el brief de la tarea y, si hace falta, los archivos que la tarea nombra. NO explores .venv, node_modules, .git ni ningún directorio de dependencias: no tienen nada que ver con el enunciado y hay decenas de miles de archivos ahí. La tarea tareas/$(basename \"$archivo\") falló, y el motivo es cómo está escrita, no el agente que la intentó. $MOTIVO. $QUE_LEER NO modifiques ningún archivo del plan ni de las tareas. NO escribas ningún archivo: tu respuesta ES el entregable. Decí: (1) qué le falta o le sobra al enunciado para que el defecto no pueda repetirse, (2) para cada cosa que la tarea nombra, DÓNDE vive: archivo exacto e import exacto, (3) si falta algo que ninguna tarea del plan entrega, decilo. Sé concreto y breve: tu respuesta COMPLETA tiene que caber en 50 líneas. Medido el 2026-11-27 en esta misma tarea: una respuesta de 30447 bytes son unos 7319 tokens y el tope de salida de este modelo son 4600, así que se cortó antes de llegar al veredicto y el diagnóstico entero se descartó. Un diagnóstico correcto que no llega a salir vale lo mismo que ninguno. EMPEZÁ tu respuesta con una primera línea 'VEREDICTO PROVISORIO: HUECO' o 'VEREDICTO PROVISORIO: REESCRIBIR' con lo que te parezca ANTES de analizar: es por si tu respuesta se corta, no manda nada, y podés contradecirla abajo. Y TERMINÁ tu respuesta con una última línea que sea exactamente una de estas dos: 'VEREDICTO: HUECO — <qué falta y qué tarea debía entregarlo>' si falta algo que ninguna tarea del plan entrega, o 'VEREDICTO: REESCRIBIR' si el enunciado se puede arreglar solo. Esa línea la lee un programa: sin ella tu diagnóstico se descarta. En cuanto PUEDAS escribir esa línea, escribila y terminá: no vuelvas a verificar lo que ya decidiste. Medido el 2026-11-23: el arquitecto de T16 llegó al diagnóstico CORRECTO al 76% de su log —dijo que T15 debía entregar una función de listado y sólo entregó toggle_favorite_service, y era cierto— y gastó el 24% restante re-verificándolo contra archivos cuyo nombre adivinaba mal, hasta que el pedido se cortó. Un diagnóstico correcto que no llega a salir vale lo mismo que ninguno." 2>&1
  ) > "$LOG_VIGILADO" 2>&1
  E="$(error_del_agente "$LOG_VIGILADO" 2>/dev/null)"
  [ -n "$E" ] && { echo "  ✗ el diagnóstico no se pudo hacer: $E"; continue; }
  revisar_escrituras_de_mas "$FOTO" "$id" "$DIAGNOSTICA (paso 1, diagnostica)" || true
  # El diagnóstico se LEVANTA del transcript, no se le pide que lo escriba. Medido tres
  # veces con dos modelos: el que razona mejor no llama a `write` —el 27B produjo 19 KB de
  # análisis correcto y cero archivos—. Pedirle que escriba es pedirle lo que no hace.
  # Su respuesta ya es el entregable; el arnés la levanta y se la pasa al que sí escribe.
  # Eso es relevar el stream: lo que viaja es texto, y el texto ya estaba.
  sed 's/\x1b\[[0-9;]*m//g' "$LOG_VIGILADO" | grep -vE '^(→|✱|\$) ' | grep -v '^\s*$' > "$DIAG"
  [ -s "$DIAG" ] || { echo "  ✗ $DIAGNOSTICA no dijo nada. Log: $LOG_VIGILADO"; continue; }
  echo "  ✓ diagnóstico de $(wc -c < "$DIAG" | tr -d ' ') bytes"
  # El patrón acepta marcas de markdown INTERCALADAS, y también la lista numerada. El
  # 2026-10-24 el diagnóstico de T05c dijo «- **HUECO**: No existe función para listar todos
  # los anuncios» y el regex viejo —`[*#>-]*` UNA sola vez antes de los espacios— no
  # matcheaba «- **HUECO»: guión, espacio, asteriscos. El hueco del plan se perdió, el relevo
  # siguió al paso 2 y gastó otro agente de 16 minutos en una tarea que requería una decisión
  # de producto. Mismo defecto de extractor frágil que el `grep '→'` de mutar.py y el motivo
  # que era una categoría.
  #
  # Las dos apariciones llevan el MISMO patrón. En `replanificar.sh` arreglé el `grep -q` que
  # detecta y dejé el `grep -A3` que imprime con el viejo: el aviso se disparaba y no mostraba
  # el hueco. Un arreglo a medias dentro del mismo `if`, que es la forma que este repo repite.
  # UN CAMPO DECLARADO, no un grep de la prosa. El 2026-11-22, diagnosticando T16, el
  # diagnóstico dijo «So the list functionality is a **HUECO (hole)** — no task in the plan
  # delivers a service function…» y «the list functionality is a HUECO»: acertó, y el regex
  # ancla la palabra AL PRINCIPIO DE LÍNEA, así que no la vio ninguna de las dos veces. Era
  # el tercer arreglo de este mismo extractor —el primero agregó los guiones y asteriscos de
  # markdown— y aflojarlo una vez más no sirve: el modelo también REPITE su instrucción
  # («write HUECO and what's missing»), así que un grep suelto se dispara con el enunciado
  # del pedido y manda a una persona a decidir un hueco que nadie afirmó.
  #
  # La salida no es un regex mejor: es pedir un campo y leerlo. La última línea del
  # diagnóstico declara el veredicto, y esto lo lee ahí. Y además tapa el otro agujero sin
  # saber de él: un diagnóstico CORTADO no llega a escribir su última línea, así que la
  # ausencia del campo es «incompleto» y no «seguí al paso 2» —que es exactamente lo que
  # pasó: 8759 bytes cortados a mitad de frase informados como «✓», relevados al que escribe,
  # y el enunciado salió con `## Tests` duplicado—.
  #
  # Y esto lee LA ÚLTIMA LÍNEA, no el último match del archivo. El párrafo de arriba ya
  # decía que el modelo repite su instrucción; el código que escribí debajo hacía
  # `grep … | tail -1` sobre todo el archivo, o sea exactamente lo que el párrafo
  # desaconseja. La prosa decía una cosa y el código otra, dentro del mismo bloque.
  #
  # Medido sobre la corrida real de T16 del 2026-11-23: el diagnóstico salió de 24.962
  # bytes, se cortó a mitad de una frase —«re-raises with "Error al cargar el router '»—
  # y NO declaró ningún veredicto. Sus únicas dos apariciones de la palabra eran las
  # líneas 111 y 112: el prompt citado de vuelta, primero HUECO y después REESCRIBIR. El
  # `tail -1` leyó la segunda y el paso 2 arrancó como si el arquitecto hubiera
  # dictaminado que la tarea era arreglable sola. Un veredicto falso emitido por el
  # instrumento, no por el modelo, y lo puse yo el día anterior.
  #
  # El corte además NO trae marcador: `error_del_agente` no encontró nada porque no hubo
  # error de plataforma —ni SSE, ni api_error—. Un diagnóstico truncado en silencio es
  # indistinguible de uno completo salvo por una cosa: no termina con su veredicto. Por eso
  # el campo se lee donde se pidió y en ningún otro lado.
  #
  # La clase de caracteres NO incluye `-` ni comillas, a propósito: el prompt cita la línea
  # como «- 'VEREDICTO: …'», y admitir el guión volvería a hacer matchear la cita.
  #
  # `sed -nE` y no `sed -n`: el `\|` de alternancia es una extensión de GNU y el sed de BSD
  # —el de esta Mac— no lo tiene. Mi primera versión usaba `\(A\|B\)` y no matcheaba NUNCA,
  # así que TODO diagnóstico habría salido «incompleto» y el relevo no habría llegado al
  # paso 2 jamás. Una guarda que se dispara siempre es tan inútil como una que no se
  # dispara: lo vi probando los cuatro casos a mano antes de commitear.
  # ── 1b. EL VEREDICTO, EN SU PROPIA LLAMADA.
  #
  # El campo que el programa lee se pide en la ÚLTIMA línea, y el razonamiento comparte el
  # mismo presupuesto de salida que la respuesta: lo último es lo primero que se pierde.
  # Medido el 2026-11-27 sobre el mismo T04, dos veces con el mismo modelo y tope 4600:
  #
  #   sin presupuesto declarado en el pedido   30447 bytes ≈ 7319 tokens   cortado
  #   con «tu respuesta cabe en 50 líneas»     19354 bytes ≈ 4652 tokens   cortado por 52
  #
  # Declarar el presupuesto acortó la respuesta un 36% y no la acotó: un modelo chico no
  # puede contar su propia salida. Lo que sí funciona —medido hoy tres veces con el
  # arquitecto— es partir: una llamada larga que analiza y otra CORTA que concluye. Ésta
  # recibe el análisis ya hecho, así que el veredicto sale DE él y no antes —que es lo que
  # el provisorio no puede garantizar y la razón por la que no autoriza nada— y su respuesta
  # es de una línea, que ningún tope puede truncar.
  if [ -z "$(veredicto_declarado "$DIAG")" ] && [ -s "$DIAG" ]; then
    echo "  · el diagnóstico no trae su veredicto: lo pido aparte, con el análisis ya hecho"
    # Foto NUEVA antes de esta llamada: la prohibición de escribir vale TAMBIÉN acá. Mi
    # primera versión la puso después del guardia del paso 1, así que esta segunda llamada
    # podía escribir en el tronco sin que nadie la revisara — y el agente del paso 1 es
    # justamente el que tiene la prohibición más explícita del método. Lo cazó
    # `test_el_que_diagnostica_tampoco_puede_escribir`, que verifica que el archivo quede
    # como estaba: un guardia que cubre la primera llamada y no la segunda no cubre nada.
    foto_proyecto "$FOTO"
    ( cd "$BASE" || exit 1
      export XDG_DATA_HOME="$BASE/.opencode-data"; mkdir -p "$XDG_DATA_HOME"
      AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --model "colabhive/$DIAGNOSTICA" \
        "Éste es TU PROPIO análisis de por qué falló la tarea $id, de una corrida anterior. Se cortó antes de que escribieras tu veredicto.

$(tail -c 12000 "$DIAG")

No lo analices de nuevo ni agregues nada. Tu respuesta COMPLETA es UNA sola línea, exactamente una de estas dos:
VEREDICTO: HUECO — <qué falta y qué tarea debía entregarlo>
VEREDICTO: REESCRIBIR
Nada antes, nada después. Esa línea la lee un programa." 2>&1
    ) >> "$DIAG" 2>&1
    revisar_escrituras_de_mas "$FOTO" "$id" "$DIAGNOSTICA (paso 1b, veredicto)" || true
  fi

  VER_DIAG="$(veredicto_declarado "$DIAG")"
  case "$VER_DIAG" in
    *HUECO*)
      echo "  ⃠ dice que falta algo que ninguna tarea entrega — lo decide una persona:"
      grep -a -A2 -E 'VEREDICTO: *HUECO' "$DIAG" | head -4 | sed 's/^/     /'
      anotar_replanificacion "$id" "$LO_QUE_FALLO" hueco
      continue
      ;;
    *REESCRIBIR*) : ;;
    *)
      # Sin el campo no se adivina. Y si la prosa NOMBRA un hueco, se cierra del lado seguro
      # —una persona— y no gastando otro agente de 16 minutos en algo que puede ser una
      # decisión de producto. La asimetría es a propósito: equivocarse hacia «que lo mire
      # alguien» cuesta una consulta; hacia «reescribí» costó, medido, un agente entero.
      if grep -aqE '(^|[^A-Za-z])HUECO([^A-Za-z]|$)' "$DIAG" 2>/dev/null; then
        echo "  ⃠ el diagnóstico no declaró el campo VEREDICTO, pero su prosa nombra un HUECO:"
        grep -a -m2 -B1 -A1 -E '(^|[^A-Za-z])HUECO([^A-Za-z]|$)' "$DIAG" | head -6 | sed 's/^/     /'
        echo "     No se sigue al paso 2: un hueco del plan lo decide una persona."
      else
        echo "  ✗ el diagnóstico no termina con la línea 'VEREDICTO: …': está incompleto"
        echo "     (cortado a mitad, o el modelo no siguió el formato). NO es un pase:"
        echo "     relevar un diagnóstico cortado produce un enunciado roto. Log: $LOG_VIGILADO"
        # POR QUÉ se cortó, y no sólo que se cortó. Sin esto el mensaje manda a mirar un log
        # de 25 KB para descubrir algo que el arnés ya sabe: el tope lo pusimos nosotros.
        contexto_del_corte "$DIAG" "$DIAGNOSTICA"
        # Lo que había decidido antes de cortarse. No autoriza el paso 2 —se emitió ANTES de
        # razonar— pero es lo único que sobrevive a un corte, y hoy se perdía entero.
        PROV="$(veredicto_provisorio "$DIAG")"
        [ -n "$PROV" ] && echo "     Antes de cortarse se inclinaba por: $PROV (no manda: lo escribió sin analizar)"
        tail -2 "$DIAG" | sed 's/^/     … /'
      fi
      continue
      ;;
  esac

  # ── 2. ESCRIBIR, con el diagnóstico ya hecho. El que escribe no tiene que diagnosticar.
  CRIT_ANTES="$(grep -c '^- \[ \]' "$archivo" || true)"
  TEST_ANTES="$(grep -oE '`[a-zA-Z0-9_/.]*tests?/[a-zA-Z0-9_.]+`.*clase `[A-Za-z0-9_]+`' "$archivo" | head -1)"
  cp "$archivo" "$archivo.previo"
  # El que escribe NO reescribe el archivo entero: produce SÓLO las secciones que puede
  # cambiar, y el arnés reensambla conservando lo intocable textual. Cuatro intentos, cuatro
  # pérdidas distintas —los criterios, el archivo de test, el encabezado— porque pedirle
  # «reescribí todo sin perder nada» es pedirle que recuerde no borrar. Es el mismo
  # principio que el paso 0 del gate: lo intocable no lo decide quien escribe.
  CAMBIABLE="$BASE/.replan-$id-cuerpo.md"; rm -f "$CAMBIABLE"
  echo "▶ $id · paso 2: reescribe $ESCRIBE"
  export LOG_VIGILADO="$BASE/.relevo-$id-esc.log"
  # Foto NUEVA: entre los dos pasos el arnés escribió el diagnóstico y el `.previo`, y
  # cobrárselos al segundo agente sería el mismo veredicto con el sujeto equivocado que el
  # chequeo de alcance cometía con el worktree sucio.
  foto_proyecto "$FOTO"
  ( cd "$BASE" || exit 1
    export XDG_DATA_HOME="$BASE/.opencode-data"; mkdir -p "$XDG_DATA_HOME"
    AVANCE_EN=. con_limite "${LIMITE_AGENTE:-$SIN_AVANCE_S}" opencode run --model "colabhive/$ESCRIBE" \
      "Mirá SOLO tareas/$(basename "$archivo") y .diagnostico-$id.md. NO explores .venv, node_modules ni .git. Otro agente ya diagnosticó por qué esta tarea falló; su diagnóstico está en .diagnostico-$id.md. Tu trabajo es UNO SOLO: escribí con la herramienta write el archivo '.replan-$id-cuerpo.md' con las secciones del MEDIO de la tarea ya corregidas —desde '## Objetivo' hasta justo antes de '## Tests'— aplicando ese diagnóstico. No vuelvas a diagnosticar. NO escribas el encabezado, ni la sección Tests, ni los criterios de terminado: ésos los conserva el sistema y no te corresponden. Lo que la tarea NO puede tocar va en el campo «Prohibido tocar», no en prosa, y NO expliques cómo hacer lo que prohibís: medido, el ejecutor hace lo que la receta dice aunque dos líneas antes diga que no le corresponde. Nombrar un archivo ajeno está bien para decir DÓNDE VIVE algo que la tarea importa, y mal si viene con instrucciones de cómo modificarlo. Lo más útil que podés hacer es decir DÓNDE vive cada cosa que la tarea nombra: archivo exacto e import exacto." 2>&1
  ) > "$LOG_VIGILADO" 2>&1
  E="$(error_del_agente "$LOG_VIGILADO" 2>/dev/null)"
  if [ -n "$E" ]; then echo "  ✗ la reescritura no se pudo hacer: $E"; mv "$archivo.previo" "$archivo"; continue; fi
  # Antes de juzgar el cuerpo: qué más escribió. El 2026-10-24 la corrida terminó con
  # `exit=0` diciendo sólo «✗ no escribió el cuerpo nuevo» mientras dejaba 89 líneas de
  # implementación en el tronco. Lo único que se le permite escribir es el cuerpo.
  revisar_escrituras_de_mas "$FOTO" "$id" "$ESCRIBE (paso 2, reescribe)" \
    "\.replan-$id-cuerpo\.md\$" || true
  if [ ! -s "$CAMBIABLE" ]; then echo "  ✗ $ESCRIBE no escribió el cuerpo nuevo"; mv "$archivo.previo" "$archivo"; continue; fi

  # Reensamblado: encabezado original + cuerpo nuevo + Tests y criterios originales.
  python3 - "$archivo.previo" "$CAMBIABLE" "$archivo" <<'PYR'
import sys, pathlib
orig = pathlib.Path(sys.argv[1]).read_text()
cuerpo = pathlib.Path(sys.argv[2]).read_text().strip() + "\n"
i = orig.index("## Objetivo")
j = orig.index("## Tests")
pathlib.Path(sys.argv[3]).write_text(orig[:i] + cuerpo + "\n" + orig[j:])
PYR

  mal=""
  cmp -s "$archivo" "$archivo.previo" && mal="no reescribió nada"
  # UNA TAREA, UN DOCUMENTO. El enunciado tiene que seguir siendo UN enunciado.
  #
  # El 2026-10-23 el relevo "replanificó" T28 agregando una versión nueva COMPLETA al final
  # en vez de reemplazar la vieja: el archivo pasó de 59 a 96 líneas con dos `# T28`, dos
  # `**Estado:**` y dos `## Tests`. Y los cuatro jueces lo aprobaron —validar-plan.py dijo
  # que el plan validaba, los criterios habían AUMENTADO y la declaración de test duplicada
  # coincidía con la original—, porque todos miran propiedades del contenido y ninguno
  # pregunta si el documento sigue siendo uno.
  #
  # Es el mismo agujero que un bullet comido unas horas antes, en escala mayor: 37 líneas
  # duplicadas en vez de un guion de menos. Lo que faltaba no era otro chequeo de contenido
  # sino uno de INTEGRIDAD.
  for enc in '^# T[0-9]' '^\*\*Estado:' '^## Tests'; do
    n="$(grep -c "$enc" "$archivo" || true)"
    # Sin «» alrededor de la variable: el patrón lleva `[`, `*` y `#`, y pegado a un
    # multibyte el mensaje sale cortado («duplicado: 2 veces «?»). Es el mismo defecto de
    # portabilidad que TestPortabilidadBash32 vigila y que ya cometí hoy con «$tid».
    [ "${n:-0}" -le 1 ] || mal="${mal:+$mal; }el enunciado quedó duplicado: $n veces el patron $enc"
  done
  CRIT_DESPUES="$(grep -c '^- \[ \]' "$archivo" || true)"
  [ "${CRIT_DESPUES:-0}" -lt "${CRIT_ANTES:-0}" ] && mal="${mal:+$mal; }achicó los criterios: $CRIT_ANTES → $CRIT_DESPUES"
  TEST_DESPUES="$(grep -oE '`[a-zA-Z0-9_/.]*tests?/[a-zA-Z0-9_.]+`.*clase `[A-Za-z0-9_]+`' "$archivo" | head -1)"
  [ -n "$TEST_ANTES" ] && [ "$TEST_ANTES" != "$TEST_DESPUES" ] && mal="${mal:+$mal; }cambió el archivo o la clase de test"
  (cd "$BASE" && PLAN=PLAN.md python3 "$AQUI/validar-plan.py" >/dev/null 2>&1) || mal="${mal:+$mal; }el plan dejó de validar"

  if [ -n "$mal" ]; then
    echo "  ✗ se descarta: $mal"
    anotar_replanificacion "$id" "$LO_QUE_FALLO" "descartada-relevo"
    mv "$archivo.previo" "$archivo"
  else
    anotar_replanificacion "$id" "$LO_QUE_FALLO" "reescrita-relevo"
    echo "  ✓ $id replanificada por relevo ($DIAGNOSTICA → $ESCRIBE) y el plan valida"
    diff -u "$archivo.previo" "$archivo" | grep -E '^[+][^+]' | head -10 | sed 's/^/     /'
    rm -f "$archivo.previo"
  fi
done
