"""A quién se le cobra un intento que no terminó.

UN solo lugar que decide de quién es un corte, porque la respuesta se publica como número y
un número mal atribuido es peor que no tenerlo.

MEDIDO el 2026-11-29 sobre las 156 filas reales de `.metricas/intentos.csv`. El informe
publicaba:

    Intentos perdidos por errores de plataforma: 25 (16%) — no cuentan contra el modelo

y de esas 25, **dos** eran inequívocamente la plataforma. El resto:

    5  Cannot find native binding (npm)      → el entorno del proyecto, nuestro
    4  el agente no respondió: límite total  → NUESTRO PROPIO VIGILANTE
    2  This model's maximum context length   → el instrumento mandó más que la ventana
    2  Tool call not allowed while gen. summary → la herramienta
    1  No module named 'pymysql'             → el entorno del proyecto
    1  Failed to resolve import              → el test
    1  permiso denegado por el arnés (NO es la plataforma)  → lo dice con esas palabras
    5  «500» a secas                        → AMBIGUO, ver abajo
    2  vacío                                 → sin clasificar

El sesgo iba en una sola dirección: **mejoraba lo nuestro y empeoraba lo de ellos**, que es lo
que `_comun.sh:416` nombra como «la peor clase de contaminación». Cuatro de las 25 eran
nuestro techo de 1200 s presentado como una falla de la plataforma.

POR QUÉ `500` A SECAS ES AMBIGUO Y NO SE CUENTA COMO PLATAFORMA. `error_del_agente` extrae
códigos HTTP de la salida del agente con un átomo `50[0234] `, y la salida del agente incluye
lo que imprimen los tests del proyecto. En este repo hay un test que afirma, literal,
`'Error en la búsqueda: 500 Internal Server Error'`
(`ejemplo-clasificados/frontend/tests/test_search_frontend.test.ts:81`): su rojo legítimo se
registra como error de plataforma, sale de la tasa de verde Y entra en las pérdidas. Un motivo
que es sólo un código no distingue «el gateway devolvió 500» de «un test imprimió 500», así
que va a su propia categoría y el informe la nombra. Resolverlo de verdad pide mirar el log,
no el motivo.
"""

import re

# Cada patrón con el motivo real que lo justifica. El orden importa: el primero que casa gana,
# y las frases que se declaran a sí mismas van primero.
REGLAS = (
    # La línea con la que OpenCode avisa que una herramienta del agente falló —`✗ Read <ruta>
    # failed`—, de la que el agente se recupera y sigue. No es la causa de nada: 33 de 70
    # fallos de `escribir-tests` quedaron registrados así hasta T18
    # (`experimentos/reparto-por-causa-2026-12-03.md`). No es del modelo ni nuestra: es un
    # motivo que no dice la causa, y se nombra como tal.
    ("linea_de_herramienta", r"✗\s*(?:\x1b\[[0-9;]*m)*\s*(?:Read|Edit|Write|Glob|Grep|List|Bash)\s.*failed"),
    # Lo que dice de quién es con sus propias palabras.
    ("nuestro_instrumento", r"permiso denegado por el arn[eé]s"),
    ("del_modelo",          r"<tool_call>|llamada a herramienta como TEXTO"),
    # Nuestro propio reloj. Cuatro de los 25 «errores de plataforma» eran esto.
    # «cortado por tiempo» es el texto de respaldo de `motivo_del_corte` cuando el guardián no
    # dejó su archivo: el mismo reloj, sin la cifra. Medido el 2026-12-26: 3 ERROR en
    # clasificados-v2 y mi-proyecto quedaban `sin_clasificar` por esto.
    ("nuestro_techo",       r"l[ií]mite total \d+s|inactividad \d+s|no respondi[oó]: l[ií]mite"
                            r"|no respondi[oó]: cortado por tiempo"),
    # Nosotros mandamos más contexto que la ventana del modelo. El patrón corta en «leng»
    # A PROPÓSITO: el motivo se guarda truncado —`cut -c1-120`— y dos de las filas reales
    # terminan en «maximum context lengt», con la palabra partida. Un patrón que exige la
    # palabra entera deja esas dos en `sin_clasificar`, que es el defecto que esto arregla.
    ("nuestro_instrumento", r"maximum context leng|context_length_exceeded"),
    # El entorno del proyecto: dependencias que el método instala antes de lanzar al agente.
    ("entorno_del_proyecto", r"No module named|Cannot find native binding|npm has a bug"
                             r"|ENOENT|command not found|Failed to resolve import"),
    # La herramienta, no el modelo ni la plataforma.
    ("herramienta",         r"Tool call not allowed"),
    # La plataforma, sin ambigüedad: el gateway o el servidor de inferencia se nombran.
    ("plataforma",          r"Failed to start inference server|memory_delivery_unavailable"
                            r"|no_warm_replica|inference timed out|upstream stream ended"
                            r"|upstream|la plataforma no responde"),
    # Un código HTTP a secas. Ver el docstring: no se puede atribuir desde el motivo.
    ("codigo_http_ambiguo", r"^\s*(?:agente:\s*)?50[0234]\b|\bHTTP 50[0234]\b"),
)

# Lo que NO se le cobra al modelo cuando se mide su tasa de acierto. `codigo_http_ambiguo`
# entra acá a propósito: ante la duda no se le cobra al modelo, pero tampoco se le acredita a
# la plataforma en el número que la juzga.
NO_ES_DEL_MODELO = ("plataforma", "nuestro_techo", "nuestro_instrumento",
                    "entorno_del_proyecto", "herramienta", "codigo_http_ambiguo")


def de_quien_es(motivo):
    """La categoría de un motivo de corte. `sin_clasificar` si no casa ninguna regla.

    `sin_clasificar` existe y es visible a propósito: un motivo vacío o desconocido plegado a
    «plataforma» es exactamente el defecto que esto arregla. Dos de las 25 filas medidas
    tenían el motivo vacío."""
    m = (motivo or "").strip()
    if not m:
        return "sin_clasificar"
    for categoria, patron in REGLAS:
        if re.search(patron, m, re.I):
            return categoria
    return "sin_clasificar"


def reparto(motivos):
    """Cuántos de cada categoría, para que el informe publique el desglose y no un total."""
    cuenta = {}
    for m in motivos:
        c = de_quien_es(m)
        cuenta[c] = cuenta.get(c, 0) + 1
    return cuenta
