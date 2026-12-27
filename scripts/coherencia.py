#!/usr/bin/env python3
"""Cruza las tareas entre sí: lo que una declara contra lo que las otras proveen.

El gate mira UNA tarea. El paso 5 mira la arquitectura. Nadie miraba si dos tareas se
contradicen — y los dos defectos más caros del 2026-10-19 fueron exactamente eso: tareas que
pasaban sus propios tests y juntas rompían el sistema.

**Cadáver 1 — T05.** Decía «respetando la autorización del usuario», no declaraba con qué
obtener el usuario, y sus archivos permitidos no incluían `servicios/auth.py`. El agente
inventó `obtener_usuario_id_desde_token`, cableó tres archivos a ella, y se quedó una hora
contra su propio `ImportError`. Nadie cruzaba «lo que el contrato importa» contra «lo que
alguna tarea provee».

**Cadáver 2 — T26.** Decía «hash de la contraseña con `hashlib.scrypt`» mientras
`servicios/auth.py` —de T04, ya integrada— compara con `hashlib.sha256`. Registro habría
guardado scrypt y login comparado sha256: ningún usuario registrado podría entrar, y las DOS
tareas pasarían sus tests, porque ninguna prueba cruza registro con login.

Dos chequeos, y la diferencia entre ellos es a propósito:

  ROJO  — un import del contrato que nadie provee. Es mecánico y no admite interpretación:
          o el símbolo existe en el tronco, o alguna tarea lo declara, o la tarea es
          inejecutable.
  AVISO — dos tareas que nombran el mismo módulo con funciones distintas. Puede ser legítimo
          (`json.dumps` y `json.loads`), así que no reprueba: lo pone adelante para que lo
          juzgue quien planifica.

Uso:
    PROYECTO=ejemplo-clasificados python3 scripts/coherencia.py
    python3 scripts/coherencia.py        # desde la raíz del proyecto

Códigos: 0 sin rojos · 1 hay rojos · 2 no pude leer el plan (⊘, no es un pase)
"""
import ast
import difflib
import os
import pathlib
import json
import re
import sys

# El mismo reconocedor de capas y el mismo lector de la declaración que usan el chequeo de
# arquitectura y `validar-plan.py`. Tres copias de esto podrían discrepar sobre qué capas
# declaró el proyecto, y el desacuerdo no lo vería nadie.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _arquitectura_motor import (capa_de, censo_de_la_tabla, declaracion,
                                 tarea_esta_hecha)

# `sys.stdlib_module_names` existe desde Python 3.10 y este chequeo no puede andar sin ella.
# Sin esta guarda el script moría con `AttributeError: module 'sys' has no attribute
# 'stdlib_module_names'` y quien lo llama lo leía como un defecto del proyecto: medido el
# 2026-10-26, `correr-todo.sh` informaba «el plan se contradice entre tareas» y mandaba a
# reescribir el plan por una incompatibilidad de intérprete. El `python3` que trae macOS es
# 3.9.6, así que le pasa a cualquiera que clone el repo en una Mac de fábrica.
#
# Código 3, el del contrato del método: «no se pudo verificar, y es del método o del entorno,
# no del código juzgado» —el mismo que usa `correr-suite.sh` cuando falta el corredor—. Un
# chequeo que no pudo correr no es un chequeo que pasó (MEDICION.md §4).
if sys.version_info < (3, 10):
    print(f"  · este chequeo necesita Python 3.10+ y estás corriendo "
          f"{'.'.join(map(str, sys.version_info[:3]))} ({sys.executable}):")
    print(f"    NO se verificó. Instalá 3.10+ o apuntá `python3` al que tengas.")
    sys.exit(3)


# `from X import a, b` y `import X` dentro del bloque ## Contrato de cada tarea.
RE_BLOQUE = re.compile(r"^## Contrato\s*$(.*?)(?=^## |\Z)", re.M | re.S)
RE_MOD_FUNC = re.compile(r"\b([a-z_][a-z0-9_]*)\.([a-z_][a-z0-9_]{2,})\b")
# Módulos donde mezclar funciones distintas entre tareas sí es un defecto y no una variante.
# No es una lista de «módulos peligrosos»: es dónde ya nos costó, que es el único criterio
# que este repo acepta para agregar una verificación.
# Los módulos donde dos tareas que no coinciden es un DEFECTO, no una variante.
#
# La primera versión miraba cualquier `x.y` del texto, y sobre el plan ya arreglado emitía
# siete avisos: `f.unlink` donde `f` es una variable, `importlib.util` que es un submódulo.
# Sin resolver imports no se puede distinguir un módulo de una variable, y un chequeo que
# emite siete falsos positivos en un plan limpio se ignora — y uno que se ignora es peor que
# ninguno (MEDICION.md §7: «si crece, se poda»).
#
# Así que la lista es corta y la regla para agregarle algo es la del método: **para entrar,
# una verificación necesita un cadáver con nombre y fecha.**
#
#   hashlib — 2026-10-19, T26: pedía `hashlib.scrypt` mientras `servicios/auth.py` compara
#             `hashlib.sha256`. Registro habría guardado un hash que login no puede verificar;
#             las dos tareas pasaban sus tests y juntas rompían el login.
MODULOS_QUE_TIENEN_QUE_COINCIDIR = {"hashlib", "hmac", "bcrypt", "scrypt", "jwt", "base64"}
RE_RUIDO = re.compile(r"^(self|cls|np|pd|request|response|app|router)$")
# Terceros que el proyecto declara en sus manifiestos: tampoco los provee una tarea.
#
# Hasta el 2026-12-01 esta línea era un `set` escrito a mano, y era **exactamente la unión de
# las dependencias de los dos proyectos de ejemplo** —fastapi, pydantic, starlette, pytest,
# pymysql, vitest, react— mientras el comentario de arriba decía «que el proyecto declara en
# sus manifiestos». No leía ningún manifiesto: `grep -c 'requirements\|package.json'` sobre
# este archivo daba 0. En un proyecto nuevo, sus propias dependencias se leían como símbolos
# que ninguna tarea provee, o sea rojos que el agente no puede arreglar. Lo encontró una
# auditoría externa de overfit el 2026-12-01.
#
# La lista fija se conserva como PISO y no se borra: `pytest` y `vitest` son corredores que a
# veces no están en ningún manifiesto, y un proyecto puede declarar sus dependencias en un
# formato que esta función no lea todavía. Lo que se agrega es lo que el proyecto DICE.
TERCEROS_PISO = frozenset({"fastapi", "pydantic", "starlette", "pytest", "pymysql",
                           "vitest", "react"})


def terceros_declarados(base: pathlib.Path) -> set:
    """Los nombres de dependencia que los manifiestos del proyecto declaran, más el piso.

    Lee lo que hay, no lo que debería haber: `requirements*.txt` y `pyproject.toml` en
    cualquier profundidad razonable, y los `package.json` (dependencies y devDependencies).
    Un manifiesto ilegible se saltea en silencio A PROPÓSITO: este juez no es el que avisa de
    un manifiesto roto —eso es del gate— y fallar acá convertiría un problema de empaquetado
    en un rojo de coherencia, que es acusar al sujeto equivocado.
    """
    nombres = set(TERCEROS_PISO)
    for patron in ("requirements*.txt", "*/requirements*.txt", "*/*/requirements*.txt"):
        for f in base.glob(patron):
            try:
                for linea in f.read_text().splitlines():
                    linea = linea.split("#", 1)[0].strip()
                    if not linea or linea.startswith("-"):
                        continue
                    # `paquete[extra]>=1.2` → `paquete`; y el módulo que se importa suele ser
                    # el nombre con `-` cambiado por `_`.
                    base_n = re.split(r"[<>=!\[;~ ]", linea, 1)[0].strip().lower()
                    if base_n:
                        nombres.add(base_n)
                        nombres.add(base_n.replace("-", "_"))
            except OSError:
                continue
    for patron in ("package.json", "*/package.json", "*/*/package.json"):
        for f in base.glob(patron):
            if "node_modules" in f.parts:
                continue
            try:
                d = json.loads(f.read_text())
            except (OSError, ValueError):
                continue
            for clave in ("dependencies", "devDependencies", "peerDependencies"):
                for nombre in (d.get(clave) or {}):
                    # `@scope/paquete` se importa como `@scope/paquete`, y su raíz útil para
                    # cruzar símbolos es el último segmento.
                    nombres.add(nombre.lower())
                    nombres.add(nombre.split("/")[-1].lower())
    for patron in ("pyproject.toml", "*/pyproject.toml"):
        for f in base.glob(patron):
            try:
                texto = f.read_text()
            except OSError:
                continue
            for m in re.finditer(r'^\s*"?([A-Za-z][A-Za-z0-9_.-]+)"?\s*[<>=~!]', texto, re.M):
                nombres.add(m.group(1).lower())
                nombres.add(m.group(1).lower().replace("-", "_"))
    return nombres
# `main.scss` y `main.tsx` matchean `módulo.función` y no lo son: la regex leía el nombre y
# no la cosa. Lo que separa un módulo de un archivo es la extensión.
EXTENSIONES = {"py", "ts", "tsx", "js", "jsx", "scss", "css", "md", "json", "sql", "html",
               "txt", "yml", "yaml", "lock", "sh", "env", "toml", "cfg", "ini"}


def tareas(base: pathlib.Path):
    """Las tareas que este juez juzga: las que la TABLA del plan declara.

    Antes enumeraba `tareas/*.md` y no leia PLAN.md ni una vez, asi que su censo era el
    DIRECTORIO mientras el de `validar-plan.py` era la tabla. Medido el 2026-11-29 sobre un
    plan en el que un modelo capaz partio una tarea en tres: con la fila del padre fuera de la
    tabla, `validar-plan` lo informa como huerfano y limpia su rojo, y esto seguia juzgandolo
    como tarea viva —tres rojos de orden, uno de ellos contra su propia sucesora—. **El lazo de
    G0 no podia cerrar con ningun modelo**, porque el rojo que el arquitecto acababa de
    arreglar volvia por el otro juez.

    Un enunciado sin fila se INFORMA, no se juzga: `validar-plan.py:20` ya fija la politica
    —«huerfanos los informa y no los borra: borrar es del humano»— y juzgarlo es peor que
    informarlo, porque acusa a una tarea que el plan ya retiro.

    Sin PLAN.md o sin tabla no hay censo que respetar, y entonces se juzgan todos: un juez que
    no puede leer el censo no se calla, lo dice (`huerfanos` sale como aviso)."""
    archivos = sorted((base / "tareas").glob("*.md"))
    censo = {}
    plan = base / "PLAN.md"
    if plan.is_file():
        try:
            censo = censo_de_la_tabla(plan.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            censo = {}
    for f in archivos:
        tid = f.name.split("-")[0]
        if censo and tid not in censo:
            HUERFANOS.append(tid)
            continue
        yield tid, f


# Los enunciados que la tabla del plan no declara. Se informan una vez, al final, y no se
# juzgan. Es una lista de modulo porque `tareas()` es un generador y el aviso se emite en otro
# lado; con una sola tabla del plan por corrida, alcanza.
HUERFANOS = []


# Un import escrito EN PROSA, entre backticks. No es una forma suelta: es la que el método
# PIDE. El prompt del replanificador dice «lo más útil que podés hacer es decir DÓNDE vive
# cada cosa que la tarea nombra: archivo exacto, import exacto», y el diagnóstico del 27B que
# resolvió T05c termina con esa recomendación. El arquitecto obedece y lo escribe así:
#
#     - Llama a `buscar_anuncios(None)` del módulo `backend/app/servicios/search.py`
#       (import exacto: `from backend.app.servicios.search import buscar_anuncios`).
#
# Y el cruce de imports no lo veía: sólo leía líneas adentro de `## Contrato`. O sea que el
# método pedía una forma y después no la leía. Medido el 2026-10-24: 7 imports en prosa en
# clasificados, y T05c —la única tarea sin bloque `## Contrato`— quedaba sin cruzar entera
# mientras el veredicto decía «34 tareas cruzadas».
RE_IMPORT_EN_PROSA = re.compile(r"`(from\s+[A-Za-z_][\w.]*\s+import\s+[^`]+)`")

# El mismo import como ítem de una lista y con su explicación en la línea: «- `from m import x` — qué es».
RE_ENTREGA_EXPLICADA = re.compile(
    r"^\s*[-*]\s+`(from\s+[A-Za-z_][\w.]*\s+import\s+[^`]+)`\s*(?:—|–|-|:)[ \t]*\S", re.M)


def la_carpeta_puede_ser_el_modulo(modulo: str, carpeta: str) -> bool:
    """¿Un archivo declarado en `carpeta` puede ser el módulo `modulo`?

    Compara por SUFIJO de componentes, no por igualdad, porque la raíz del paquete no está
    declarada en ninguna parte: `backend/app/datos/ads.py` se importa como
    `backend.app.datos.ads` o como `app.datos.ads` según dónde arranque el paquete, y las dos
    son legítimas. Lo que NO puede pasar es que `servicios/ads.py` satisfaga un
    `from backend.app.datos import ads`.

    Existe por un falso rojo medido el 2026-11-29 en clasificados: el índice de «quién provee
    qué» usaba el NOMBRE DEL ARCHIVO como clave, así que `datos/ads.py`, `servicios/ads.py` y
    `rutas/ads.py` —T05a, T05b y T05c— proveían las tres el mismo símbolo `ads`. El cruce de
    orden de etapas filtraba por símbolo y nunca miraba el módulo, así que acusaba a T05b de
    no declarar una dependencia de T05c cuando el archivo que importa lo entrega T05a, que
    está hecha y T05b YA declara. Y el arreglo que el rojo pedía habría creado un ciclo: T05c
    ya depende de T05b.

    «Nombrar la cosa no alcanza»: hay que nombrar DÓNDE vive."""
    a = [x for x in modulo.split(".") if x]
    b = [x for x in pathlib.PurePosixPath(carpeta).parts if x not in ("", ".", "/")]
    n = min(len(a), len(b))
    return n > 0 and a[-n:] == b[-n:]


def candidatos_del_modulo(base: pathlib.Path, modulo: str):
    """Rutas posibles de un módulo, incluidas las que terminan en él.

    Los enunciados escriben el import COMO LO VE EL CORREDOR DE TESTS, cuyo rootdir es
    `backend/`: `from app.main import app` para `backend/app/main.py`. Resolver sólo contra la
    raíz del proyecto daba dos rojos FALSOS —T06a y T06c, las dos sobre un archivo que existe—
    en cuanto el cruce empezó a leer los imports escritos en prosa.
    El chequeo viejo tenía la misma debilidad y estaba latente: nunca había visto esos imports.
    """
    rel = pathlib.Path(modulo.replace(".", "/") + ".py")
    salida = [base / rel, base.parent / rel]
    if len(rel.parts) > 1:
        salida.append(pathlib.Path(*rel.parts[1:]))
    sufijo = "/" + str(rel)
    for f in base.rglob(rel.name):
        if es_del_proyecto(f) and str(f).endswith(sufijo):
            salida.append(f)
    return salida


def imports_del_contrato(texto: str):
    """(módulo, símbolo) de cada import del bloque ## Contrato Y de los escritos en prosa."""
    salida = []
    for bloque in list(RE_BLOQUE.findall(texto)) + [
            "\n".join(RE_IMPORT_EN_PROSA.findall(texto))]:
        for linea in bloque.splitlines():
            linea = linea.strip()
            if not linea.startswith(("from ", "import ")):
                continue
            # Se parsea con `ast`, no con regex: un import con alias o con paréntesis se
            # lee igual, y un comentario al final no se cuela como símbolo.
            try:
                arbol = ast.parse(linea)
            except SyntaxError:
                continue
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.ImportFrom) and nodo.module:
                    for a in nodo.names:
                        salida.append((nodo.module, a.name))
                elif isinstance(nodo, ast.Import):
                    for a in nodo.names:
                        salida.append((a.name, None))
    return salida


def submodulo_en_tronco(base: pathlib.Path, modulo: str, simbolo: str) -> bool:
    """Indica si un import desde un paquete nombra un submódulo que ya existe."""
    return any(
        ruta.is_file() for ruta in candidatos_del_modulo(base, f"{modulo}.{simbolo}")
    )


def lo_que_hace(texto: str) -> str:
    """El texto de la tarea SIN el bloque «No entra».

    El chequeo tiene que leer lo que la tarea declara que HACE, no lo que declara que no.
    Y además: en este repo cada arreglo documenta su cadáver, así que una tarea corregida
    CITA el defecto viejo —«acá decía hash con `hashlib.scrypt`»— y un chequeo que lee prosa
    ve la cita como si fuera la declaración. Le pasaría con toda tarea arreglada.
    """
    salida, saltando = [], False
    for linea in texto.splitlines():
        if re.match(r"^\s*No entra\s*:", linea):
            saltando = True
            continue
        if saltando and (linea.startswith("## ") or re.match(r"^\s*Entra\s*:", linea)):
            saltando = False
        if not saltando:
            salida.append(linea)
    return "\n".join(salida)


def simbolos_de(ruta: pathlib.Path):
    """Los nombres de nivel superior que un archivo define."""
    try:
        arbol = ast.parse(ruta.read_text())
    except (OSError, SyntaxError):
        return set()
    out = set()
    for n in arbol.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    out.add(t.id)
    return out



# ── Tablas: lo que el código consulta contra lo que las migraciones crean ─────────────
#
# Mismo chequeo que el de imports, en otra superficie. Cadáver del 2026-10-21:
# `backend/app/datos/users_register.py` hace `INSERT INTO users` y la migración
# `001_initial.sql` crea `usuarios`. Esa tabla NUNCA existió, así que los tests de registro
# no podían pasar — y durante trece corridas el método culpó por eso a tareas que no tocan
# registro. Nadie cruzaba «qué tabla consulta el código» contra «qué tabla crea alguna
# migración».
#
# Se miran SÓLO literales de cadena, con `ast`: un `from backend.app.datos import users` de
# Python tiene la palabra `from` seguida de un nombre, y un regex plano sobre el archivo lo
# leería como SQL. Y la cadena tiene que parecer SQL —llevar SELECT/INSERT/UPDATE/DELETE—
# porque «from» aparece en mil textos que no son consultas.
RE_CREA_TABLA = re.compile(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?([A-Za-z_][A-Za-z0-9_]*)`?",
                           re.I)
# `(?<!ON )`: `actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`
# es una cláusula de COLUMNA, y sin esto el chequeo informaba `current_timestamp` como una
# tabla que falta. Lo encontró el control contra los dos proyectos de ejemplo, que es la
# única razón por la que no quedó un rojo inventado en el chequeo que decide si el plan
# arranca.
RE_USA_TABLA = re.compile(r"(?<!ON )\b(?:FROM|INTO|UPDATE|JOIN)\s+`?([a-z_][a-z0-9_]*)`?", re.I)
# Forma de SENTENCIA, no «aparece la palabra UPDATE». La cadena de arriba lleva `UPDATE` y no
# es una consulta; un ROJO que se apoya en una palabra suelta no es mecánico, es un augurio.
RE_PARECE_SQL = re.compile(
    r"^\s*(SELECT|INSERT|UPDATE|DELETE|REPLACE|WITH)\b"
    r"|\bINSERT\s+INTO\b|\bDELETE\s+FROM\b"
    r"|\bSELECT\b[\s\S]*\bFROM\b|\bUPDATE\b[\s\S]*\bSET\b", re.I)
# Palabras que nunca son una tabla, por si alguna forma nueva se cuela igual.
NUNCA_UNA_TABLA = {"current_timestamp", "now", "set", "select", "values", "table",
                   "duplicate", "key", "null", "default"}
# Tablas del motor, y la que el propio método crea para registrar migraciones.
TABLAS_DEL_SISTEMA = {"information_schema", "mysql", "performance_schema", "sys",
                      "_migraciones", "dual"}


# Directorios que no son el código del proyecto. Se juzga por PARTES del path y no por
# subcadena: el filtro decía `"/.venv" in str(f)`, y con `PROYECTO=.` las rutas salen
# relativas —`.venv/lib/python3.12/...`, sin barra delante— así que no matcheaba y el chequeo
# se comía las dependencias enteras.
#
# Medido el 2026-10-21 contra el mismo proyecto: 2 rojos con `PROYECTO=ejemplo-clasificados`
# o con ruta absoluta, **37** con `PROYECTO=.`, 35 de ellos de `pip/_vendor/distlib`. El
# mismo chequeo y dos veredictos distintos según cómo se nombre el proyecto, y `PROYECTO="."`
# es lo que `ubicar_proyecto` deja cuando se corre desde la raíz del proyecto: el preflight
# habría detenido el plan por tablas de pip. Un chequeo cuyo resultado depende de cómo lo
# invocás no mide el sujeto, mide la invocación.
AJENOS = {".venv", "_env", "__pycache__", "node_modules", ".git", "site-packages"}


def es_del_proyecto(f: pathlib.Path) -> bool:
    return not (AJENOS & set(f.parts))


def tablas_que_crean_las_migraciones(base: pathlib.Path):
    """Las que alguna migración CREA. Las `_down.sql` no cuentan: son la reversa."""
    creadas = {}
    for sql in sorted(base.rglob("*.sql")):
        partes = {x.lower() for x in sql.parts}
        if not ({"migraciones", "migrations"} & partes):
            continue
        if sql.name.endswith("_down.sql"):
            continue
        try:
            txt = sql.read_text()
        except OSError:
            continue
        for t in RE_CREA_TABLA.findall(txt):
            creadas.setdefault(t.lower(), sql.name)
    return creadas


# ── Columnas: un nivel más abajo que las tablas, y el que faltaba ─────────────────────
#
# Cadáver del 2026-10-24. La tabla `anuncios` se crea con `categoria_id`, y
# `backend/app/datos/search_ads.py` —de T28, marcada ✅ hecha— hace:
#
#     SELECT id, usuario_id, titulo, categoria FROM anuncios WHERE 1=1
#     ...  condiciones.append("categoria = %s")
#
# Esa columna no existe: el código NO PUEDE correr. Su gate dio verde porque sus tests
# simulan la base y nadie compara la consulta contra el esquema. El chequeo de tablas no lo
# ve —la tabla `anuncios` sí existe— y lo encontró, de casualidad, el ejecutor de otra tarea
# al que el guardia de alcance frenó por tocar un archivo ajeno: el método tenía el dato
# dentro de un rechazo.
#
# Se juzgan SÓLO superficies explícitas, por la misma razón que el chequeo de tablas mira
# sólo literales que parecen SQL: un rojo en el preflight detiene el plan, y un falso rojo
# cuesta una corrida entera.
#   · la lista de un `SELECT ... FROM <una tabla>`, sin `*`, sin JOIN, sin funciones, sin
#     nombres calificados y sin alias;
#   · las columnas declaradas de un `INSERT INTO <t> (...)`.
# El `WHERE` queda afuera a propósito: sacarlo de ahí pide parsear expresiones, y preferí un
# chequeo que ve menos a uno que inventa. El caso de T28 cae igual por la lista del SELECT.

# Palabras que abren una restricción y no son una columna.
NO_SON_COLUMNAS = {"primary", "foreign", "unique", "key", "index", "constraint", "check",
                   "fulltext", "spatial", "period"}

# «columna `x`» o «columnas `x`, `y`» en un enunciado: una afirmación sobre el esquema. Se
# exige la palabra porque un identificador suelto entre backticks puede ser cualquier cosa.
RE_DICE_COLUMNA = re.compile(r"\bcolumnas?\s+((?:`[A-Za-z_][A-Za-z0-9_]*`[,\s]*(?:y|o)?[,\s]*)+)",
                             re.I)

# Una línea que declara la FORMA de un dict. Es la otra manera de afirmar algo sobre el
# esquema, y hasta el 2026-11-27 no la miraba nadie: el chequeo de arriba exige la palabra
# «columna» y éste decía lo mismo sin usarla. El enunciado de T04 declaraba
#
#     """El usuario como dict con al menos `id`, `email` y `password_hash`, o None."""
#
# y la migración crea `usuarios(id, email, clave_hash, clave_salt, creado_en)`. Costó tres
# corridas: cada intento de escribir sus tests inventaba el nombre y el cruce lo rechazaba,
# y los tres diagnósticos apuntaron al síntoma.
RE_FORMA_DICT = re.compile(r"\bdicts?\b|\bdiccionario", re.I)
RE_CLAVE_DICT = re.compile(r"`([a-z][a-z0-9_]+)`")
# Entre backticks también viene lo que no es una clave: tipos, llamadas, rutas.
NO_ES_CLAVE = re.compile(r"\.|\(|/|^(none|dict|list|str|int|bool|float|true|false|null)$", re.I)


def claves_ajenas_al_esquema(texto, columnas):
    """Claves declaradas en una forma de dict que ninguna migración crea.

    LA OBJECIÓN QUE ESTO RESPETA. El chequeo de «columna `x`» dice, en su propio comentario,
    que un identificador suelto entre backticks «puede ser una variable, un campo de un JSON
    o una columna», y que marcarlo «sería adivinar». Es cierto. Por eso acá sólo se marca
    cuando la MISMA línea nombra DOS O MÁS columnas reales: ahí el dict es demostrablemente
    una fila de una tabla —`id` y `email` lo son— y la clave suelta es un nombre de columna
    equivocado, no una variable. Si ninguna clave es columna, el dict no es una fila y este
    chequeo no opina.

    Medido el 2026-11-27 antes de prenderlo: 0 falsos positivos en los 37 enunciados de
    ejemplo-clasificados, y marca `password_hash` en el T04 que estaba commiteado. Sin esa
    medición esto sería una regla más ancha que el defecto, que es como se consiguen los
    rojos falsos.
    """
    ajenas = set()
    for linea in texto.splitlines():
        if not RE_FORMA_DICT.search(linea):
            continue
        claves = [c for c in RE_CLAVE_DICT.findall(linea) if not NO_ES_CLAVE.search(c)]
        reales = [c for c in claves if c.lower() in columnas]
        sueltas = [c for c in claves if c.lower() not in columnas]
        if len(reales) >= 2 and sueltas:
            ajenas |= set(sueltas)
    return sorted(ajenas)


def _cuerpos_create_table(txt: str):
    """`[(tabla, cuerpo)]`, delimitando con un CONTADOR de paréntesis y no con un regex.

    `VARCHAR(255)` y `FOREIGN KEY (x) REFERENCES y(id)` anidan paréntesis: un regex perezoso
    corta el cuerpo en el primer `)` —el del VARCHAR— y pierde la mitad de las columnas. Y un
    chequeo de columnas que no ve todas las columnas no informa de menos: INVENTA rojos.
    """
    for m in re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
                         r"`?([A-Za-z_][A-Za-z0-9_]*)`?\s*\(", txt, re.I):
        i, nivel = m.end(), 1
        while i < len(txt) and nivel:
            if txt[i] == "(":
                nivel += 1
            elif txt[i] == ")":
                nivel -= 1
            i += 1
        yield m.group(1).lower(), txt[m.end():i - 1]


def _partir_en_el_primer_nivel(cuerpo: str):
    """Las comas de ARRIBA, no las de adentro de `DECIMAL(10,2)`."""
    partes, nivel, actual = [], 0, []
    for ch in cuerpo:
        if ch == "(":
            nivel += 1
        elif ch == ")":
            nivel -= 1
        if ch == "," and nivel == 0:
            partes.append("".join(actual)); actual = []
        else:
            actual.append(ch)
    partes.append("".join(actual))
    return partes


def columnas_que_crean_las_migraciones(base: pathlib.Path):
    """`{tabla: {columna, ...}}`. Las `_down.sql` no cuentan: son la reversa."""
    creadas = {}
    for sql in sorted(base.rglob("*.sql")):
        partes = {x.lower() for x in sql.parts}
        if not ({"migraciones", "migrations"} & partes):
            continue
        if sql.name.endswith("_down.sql"):
            continue
        try:
            txt = sql.read_text()
        except OSError:
            continue
        for tabla, cuerpo in _cuerpos_create_table(txt):
            cols = creadas.setdefault(tabla, set())
            for item in _partir_en_el_primer_nivel(cuerpo):
                item = item.strip()
                if not item:
                    continue
                primera = re.split(r"[\s(]+", item, 1)[0].strip("`").lower()
                if primera in NO_SON_COLUMNAS:
                    continue
                if re.fullmatch(r"[a-z_][a-z0-9_]*", primera):
                    cols.add(primera)
        # `ALTER TABLE t ADD COLUMN c` también crea columna: sin esto, una migración posterior
        # que agrega un campo deja al chequeo acusando al código que lo usa.
        for m in re.finditer(r"ALTER\s+TABLE\s+`?([a-z_][a-z0-9_]*)`?\s+ADD\s+"
                             r"(?:COLUMN\s+)?`?([a-z_][a-z0-9_]*)`?", txt, re.I):
            creadas.setdefault(m.group(1).lower(), set()).add(m.group(2).lower())
    return creadas


RE_SELECT_DE_UNA_TABLA = re.compile(
    r"\bSELECT\s+(.+?)\s+FROM\s+`?([a-z_][a-z0-9_]*)`?(?![a-z0-9_])", re.I | re.S)
RE_INSERT_CON_COLUMNAS = re.compile(
    r"\bINSERT\s+INTO\s+`?([a-z_][a-z0-9_]*)`?\s*\(([^)]*)\)", re.I)


def _columnas_de_una_lista(lista: str):
    """Los nombres de columna de una lista explícita, o `None` si no se puede afirmar.

    Devuelve `None` —y el chequeo se calla— en cuanto aparece algo que no es un nombre pelado:
    `*`, una función, un nombre calificado, un alias. Preferir callarse es la regla: el rojo
    de este chequeo detiene el plan.
    """
    lista = re.sub(r"^\s*(?:DISTINCT|ALL)\s+", "", lista, flags=re.I)
    cols = set()
    for item in _partir_en_el_primer_nivel(lista):
        item = item.strip().strip("`")
        if not item or "*" in item or "(" in item or "." in item:
            return None
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", item, re.I):
            return None
        cols.add(item.lower())
    return cols or None


def columnas_que_consulta_el_codigo(base: pathlib.Path):
    """`{(tabla, columna): [archivo:línea, ...]}` desde literales que parecen SQL."""
    usadas = {}
    for f in sorted(base.rglob("*.py")):
        if not es_del_proyecto(f):
            continue
        try:
            arbol = ast.parse(f.read_text())
        except (OSError, SyntaxError):
            continue
        for nodo in ast.walk(arbol):
            if not (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)):
                continue
            txt = nodo.value
            if not RE_PARECE_SQL.search(txt):
                continue
            donde = (f"{f.relative_to(base) if f.is_relative_to(base) else f}"
                     f":{nodo.lineno}")
            # Con un JOIN una columna puede venir de cualquiera de las tablas: no se puede
            # afirmar de cuál, así que no se afirma nada.
            if not re.search(r"\bJOIN\b", txt, re.I):
                for m in RE_SELECT_DE_UNA_TABLA.finditer(txt):
                    cols = _columnas_de_una_lista(m.group(1))
                    if not cols:
                        continue
                    for c in cols:
                        usadas.setdefault((m.group(2).lower(), c), []).append(donde)
            for m in RE_INSERT_CON_COLUMNAS.finditer(txt):
                cols = _columnas_de_una_lista(m.group(2))
                if not cols:
                    continue
                for c in cols:
                    usadas.setdefault((m.group(1).lower(), c), []).append(donde)
    return usadas


def tablas_que_consulta_el_codigo(base: pathlib.Path):
    """`{tabla: [archivo:línea, ...]}` leyendo sólo cadenas que parecen SQL."""
    usadas = {}
    for f in sorted(base.rglob("*.py")):
        if not es_del_proyecto(f):
            continue
        try:
            arbol = ast.parse(f.read_text())
        except (OSError, SyntaxError):
            continue
        for nodo in ast.walk(arbol):
            if not (isinstance(nodo, ast.Constant) and isinstance(nodo.value, str)):
                continue
            txt = nodo.value
            if not RE_PARECE_SQL.search(txt):
                continue
            # Una cadena que CREA la tabla la provee, no la consume.
            propias = {t.lower() for t in RE_CREA_TABLA.findall(txt)}
            for t in RE_USA_TABLA.findall(txt):
                t = t.lower()
                if t in TABLAS_DEL_SISTEMA or t in propias or t in NUNCA_UNA_TABLA:
                    continue
                donde = f"{f.relative_to(base) if f.is_relative_to(base) else f}:{nodo.lineno}"
                usadas.setdefault(t, []).append(donde)
    return usadas


# ¿Qué dicen los ENUNCIADOS sobre esta tabla? Dos cosas muy distintas:
#   · quien promete CREARLA se hace cargo del problema;
#   · quien promete GUARDAR ahí sin que nadie la cree ES el problema, y es la tarea a corregir.
#
# La distinción no es cosmética: la escribí primero sin ella y el chequeo trató a T26 —la
# tarea cuyo enunciado dice «almacene los datos en la tabla `users`», o sea la que ORIGINA
# la contradicción— como si fuera su dueña, y bajó un rojo legítimo a aviso. Un chequeo que
# confunde la causa con el arreglo ablanda exactamente el caso que vino a atrapar.
#
# Exige la tabla EN FORMA DE TABLA y no la palabra suelta: el archivo `users_register.py`
# contiene «users» y nombrarlo no es comprometerse con la tabla `users`.
def _pat(plantilla: str, tabla: str):
    return re.compile(plantilla % re.escape(tabla), re.I)


# Las tablas que los ENUNCIADOS dan por hechas, sin mirar una línea de código.
#
# Este es el cruce que habría ahorrado todo. El de abajo mira el código, así que sólo puede
# hablar DESPUÉS de que un agente lo escribió: para cuando dijo «la tabla `users` no existe»,
# T26 ya había corrido, commiteado «gate verde» y dejado dos tests en rojo permanente que
# tres defectos posteriores intentaron explicar mirando al lugar equivocado. El enunciado y
# las migraciones existen **el día que se planifica**, y contradecirse entre ellos es
# detectable ahí, con cero agentes gastados.
# Dos formas, y las dos tienen que ser inequívocas. La primera versión aceptaba
# `\bFROM\s+(\w+)` a secas y cobró SEIS falsos positivos de siete contra clasificados:
# `fastapi`, `pydantic`, `contextlib`, `backend`, `app`, `ads` — todos de un `from X import`
# de Python citado en el enunciado. Es LITERALMENTE el falso positivo que este archivo ya
# documenta del lado del código («un `from X import` de Python no es un `FROM` de SQL»),
# repetido del lado del enunciado por escribir la regex de memoria en vez de mirar la que
# estaba doce líneas más arriba.
RE_TABLA_BACKTICKS = re.compile(r"tabla\s+`([a-z_][a-z0-9_]*)`", re.I)
RE_TABLA_EN_SQL = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN)\s+`?([a-z_][a-z0-9_]*)`?", re.I)


def tablas_que_los_enunciados_dan_por_hechas(textos: dict):
    """`{tabla: [TNN, ...]}` — «tabla `x`» con backticks, o un `x` dentro de una línea que
    parece SQL de verdad (el mismo RE_PARECE_SQL que juzga el código)."""
    pedidas = {}
    for tid, texto in sorted(textos.items()):
        encontradas = set(m.group(1).lower() for m in RE_TABLA_BACKTICKS.finditer(texto))
        for linea in texto.splitlines():
            if RE_PARECE_SQL.search(linea):
                encontradas |= {m.group(1).lower() for m in RE_TABLA_EN_SQL.finditer(linea)}
        for t in sorted(encontradas):
            if t in NUNCA_UNA_TABLA or t in TABLAS_DEL_SISTEMA:
                continue
            pedidas.setdefault(t, [])
            if tid not in pedidas[t]:
                pedidas[t].append(tid)
    return pedidas


def tareas_que_crean(textos: dict, tabla: str):
    pats = (_pat(r"create\s+table\s+(?:if\s+not\s+exists\s+)?`?%s`?\b", tabla),
            _pat(r"cre(?:a|ar|e)\s+(?:la\s+)?tabla\s+`?%s`?\b", tabla))
    return sorted(tid for tid, t in textos.items() if any(p.search(t) for p in pats))


# UN solo criterio para «¿el enunciado nombra esta tabla?», y se apoya en la función de
# arriba. Tenía dos, con regexes distintas para la misma pregunta, y uno de los dos ya había
# cobrado los seis falsos positivos: dos definiciones de lo mismo son dos cosas que pueden
# divergir, y en este repo divergieron tres veces (el gate en tres copias, mutar.py corriendo
# dos veces, la huella del instrumento).
def tareas_que_la_dan_por_hecha(textos: dict, tabla: str):
    return list(tablas_que_los_enunciados_dan_por_hechas(textos).get(tabla.lower(), []))


# ¿De qué tarea es este archivo, y esa tarea ya corrió?
#
# Sin esto el preflight se trababa a sí mismo. El código de `users_register.py` contradice el
# esquema, la tarea que lo arregla (T26) declara ese archivo entre los que puede tocar, y el
# preflight hacía `exit 1` ANTES de dejarla correr: el chequeo impedía arreglar el defecto que
# el chequeo señalaba. Y no es un caso raro: en un método tests-first el código siempre está
# peor que el plan, porque el plan se corrige en segundos y el código necesita una corrida.
#
# La distinción que importa no es «hay una tarea» sino SI YA CORRIÓ:
#   · tarea pendiente → aviso. Va a correr y su gate la va a juzgar.
#   · tarea hecha     → ROJO, y el sujeto es el veredicto: figura hecha y su código no puede
#                       funcionar, así que su gate dio un verde falso y hay que reabrirla.
# Eso es lo contrario de ablandar: convierte un bloqueo mudo en la acusación correcta.
# El campo `Estado` NO se lee acá: la semántica vive en `_arquitectura_motor.tarea_esta_hecha`,
# porque `validar-plan.py` la leía cortando en «←» y esto no, y los dos jueces del método
# decían cosas opuestas sobre la misma tarea. Ver el docstring de esa función.
RE_TOCAR = re.compile(r"^\*\*Archivos que podés tocar:\*\*\s*(.+)$", re.M)


def duenio_del_archivo(textos: dict, ruta: str):
    """`(TNN, hecha)` de la tarea que declara este archivo, o `(None, False)`."""
    ruta = ruta.split(":")[0].lstrip("./")
    for tid, texto in sorted(textos.items()):
        m = RE_TOCAR.search(texto)
        if not m:
            continue
        declarados = [a.strip().lstrip("./") for a in m.group(1).split(",")]
        if not any(ruta == d or ruta.endswith("/" + d) or d.endswith("/" + ruta) for d in declarados):
            continue
        return tid, tarea_esta_hecha(texto)
    return None, False


def duenios_del_archivo(textos: dict, ruta: str):
    """`[(TNN, hecha), ...]` de TODAS las tareas que declaran este archivo.

    `duenio_del_archivo` devuelve sólo la primera, y para decidir si un rojo detiene el plan
    hace falta saber si queda alguna PENDIENTE: `datos/messages.py` lo declaran tres tareas
    —una hecha y dos pendientes— y con la primera sola el veredicto sería «reabrir» sobre una
    tarea cuyo arreglo ya está planificado.
    """
    ruta = ruta.split(":")[0].lstrip("./")
    encontrados = []
    for tid, texto in sorted(textos.items()):
        m = RE_TOCAR.search(texto)
        if not m:
            continue
        declarados = [a.strip().lstrip("./") for a in m.group(1).split(",")]
        if not any(ruta == d or ruta.endswith("/" + d) or d.endswith("/" + ruta)
                   for d in declarados):
            continue
        encontrados.append((tid, tarea_esta_hecha(texto)))
    return encontrados


def modulos_que_alcanza(base: pathlib.Path, textos: dict, tid: str) -> set:
    """Los módulos que la tarea usa, directos o a través de lo que importa.

    Es el cierre con el que el motor de arquitectura juzga el código («pasar por una capa
    intermedia cuenta como usarla»), leído de los enunciados. Mirar sólo los imports directos era
    más estricto que ese juez: el 2026-12-27 acusó tres vueltas a un servicio que parte de otro
    servicio, y el arquitecto lo resolvió mudando el cálculo a la capa de datos.

    Se sigue por la tarea que escribe cada módulo; por la que ya escribió ESTE archivo, si se
    depende de ella; y por el código, si el módulo está en el tronco y no lo escribe nadie."""
    alcanzados, vistas, pila = set(), {tid}, [tid]
    m = RE_TOCAR.search(textos[tid])
    depende = re.search(r"^\*\*Depende de:\*\*(.*)$", textos[tid], re.M)
    previas = set(re.findall(r"\bT\d+[a-z]*\b", depende.group(1))) if depende else set()
    for ruta in (re.findall(r"[A-Za-z0-9_./-]+\.py", m.group(1)) if m else []):
        for otra, _ in duenios_del_archivo(textos, ruta):
            if otra in previas and otra not in vistas:
                vistas.add(otra)
                pila.append(otra)
    while pila:
        for modulo, _ in imports_del_contrato(textos[pila.pop()]):
            if modulo in alcanzados:
                continue
            alcanzados.add(modulo)
            duenios = duenios_del_archivo(textos, modulo.replace(".", "/") + ".py")
            for otra, _ in duenios:
                if otra not in vistas:
                    vistas.add(otra)
                    pila.append(otra)
            if not duenios:
                for ruta in candidatos_del_modulo(base, modulo):
                    if ruta.is_file():
                        alcanzados |= imports_del_archivo(ruta)
                        break
    return alcanzados


def imports_del_archivo(ruta: pathlib.Path) -> set:
    """Los módulos que importa un archivo del tronco; vacío si no se puede leer."""
    try:
        arbol = ast.parse(ruta.read_text())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return set()
    salida = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom):
            salida |= {f"{nodo.module or ''}.{a.name}".strip(".") for a in nodo.names}
        elif isinstance(nodo, ast.Import):
            salida |= {a.name for a in nodo.names}
    return salida


def main():
    base = pathlib.Path(os.environ.get("PROYECTO", "."))
    # Los terceros se leen de los manifiestos DEL PROYECTO, una vez. Ver
    # `terceros_declarados`: la lista fija de antes era la unión de las dependencias de los
    # dos ejemplos, así que en un proyecto nuevo sus propias dependencias salían como
    # símbolos huérfanos — rojos que el agente no puede arreglar.
    TERCEROS = terceros_declarados(base)
    # `--tablas` imprime lo que las migraciones CREAN, una por línea, y sale.
    #
    # Es para el prompt de replanificar-coherencia.sh, y la razón es medida: sin ese dato el
    # arquitecto se iba a buscarlo solo. Con el prompt que decía «elegís vos entre (a) y (b)»
    # y sin la lista, la corrida de T26 leyó el enunciado, la migración, `auth.py`,
    # `datos/users.py` y el test antes de que la memoria la cortara; la de T28, dos archivos.
    # La única corrida que llegó a escribir —4:09— tenía el nombre de la tabla existente en el
    # prompt. El dato no decide nada: cuál de las dos salidas tomar sigue siendo del que
    # planifica. Lo que ahorra es la búsqueda, que es lo que no entra en el techo.
    if "--tablas" in sys.argv:
        if not (base / "tareas").is_dir():
            base = pathlib.Path(".")
        for t, sql in sorted(tablas_que_crean_las_migraciones(base).items()):
            print(f"{t} (la crea {sql})")
        return 0
    # Y las COLUMNAS, por la misma razón: desde hoy hay rojos de columna, y el router les
    # pasaba al arquitecto la lista de TABLAS —el menú del problema equivocado— mientras le
    # pedía arreglar un nombre de columna. Buscar el esquema es justo lo que no entra en el
    # techo de la sesión.
    if "--columnas" in sys.argv:
        if not (base / "tareas").is_dir():
            base = pathlib.Path(".")
        for tabla, cols in sorted(columnas_que_crean_las_migraciones(base).items()):
            print(f"{tabla}: {', '.join(sorted(cols))}")
        return 0
    if not (base / "tareas").is_dir():
        base = pathlib.Path(".")
    if not (base / "tareas").is_dir():
        print("⊘ no encuentro tareas/ — no pude cruzar nada", file=sys.stderr)
        return 2

    textos = {tid: f.read_text() for tid, f in tareas(base)}
    if not textos:
        print("⊘ no hay tareas que cruzar", file=sys.stderr)
        return 2

    # Qué símbolo provee cada tarea, según los imports de LOS DEMÁS contratos no: según lo que
    # su propio contrato define. Un contrato declara `def f(...)`, y eso es lo que promete.
    provee = {}
    carpeta_del_submodulo = {}
    for tid, texto in textos.items():
        for bloque in RE_BLOQUE.findall(texto):
            # El `def` vale al principio de la línea, en un ítem de lista o entre comillas
            # invertidas: «- `def guardar(aviso)` — …» es tan declaración como el bloque
            # sangrado de la plantilla. Sólo se aceptaba el primero, y el 2026-12-22
            # (clasificados) el planificador gastó 5 vueltas contra «no lo declara el contrato
            # de ninguna tarea» con los tres `def` escritos en lista. Con el paréntesis, para que
            # la prosa no se cuele.
            for m in re.finditer(r"(?:^|[\s`])(?:async\s+)?def\s+([a-z_][a-z0-9_]*)\s*\(",
                                 bloque, re.M):
                provee.setdefault(m.group(1), []).append(tid)
            # Y la clase, con sus dos puntos o su paréntesis para que la prosa no se cuele. Medido el
            # 2026-12-27: «- `class Miembro:` — …» en la tarea que la escribe, y siete vueltas de «no
            # lo declara el contrato de ninguna tarea».
            for m in re.finditer(r"(?:^|[\s`])class\s+([A-Za-z_]\w*)\s*[(:]", bloque, re.M):
                provee.setdefault(m.group(1), []).append(tid)
            for m in re.finditer(r"^\s*([a-z_][a-z0-9_]*)\s*#.*APIRouter", bloque, re.M):
                provee.setdefault(m.group(1), []).append(tid)

    # Y los MÓDULOS que cada tarea va a CREAR: una tarea que declara
    # `backend/app/datos/ads.py` provee el nombre `ads` para `from backend.app.datos import
    # ads`, que es un submódulo y Python lo resuelve sin que el `__init__.py` lo nombre.
    #
    # Sin esto el chequeo daba un falso rojo justo sobre la forma que el método EXIGE para que
    # el `@patch` del test aplique. Es la TERCERA vez que el mismo caso muerde un chequeo
    # distinto de este repo: ya había pasado con `_imports.py` —donde lo atrapó el control
    # negativo contra los dos proyectos— y con el paso 4 del gate. Un submódulo declarado como
    # archivo es una declaración; que no tenga `def` no la vuelve inexistente.
    for tid, texto in textos.items():
        m = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", texto, re.M)
        if not m:
            continue
        for ruta in re.findall(r"[A-Za-z0-9_./-]+\.py", m.group(1)):
            stem = pathlib.Path(ruta).stem
            provee.setdefault(stem, []).append(tid)
            # Y DÓNDE lo provee, que es lo que faltaba: sin la carpeta, tres archivos con el
            # mismo nombre en tres capas distintas son indistinguibles para el cruce.
            carpeta_del_submodulo.setdefault((stem, tid), set()).add(
                str(pathlib.PurePosixPath(ruta).parent))

    # Los módulos que cada tarea escribe, con puntos: `src/servicios/avisos.py` es
    # `src.servicios.avisos`, y un `__init__.py` es su paquete.
    modulos_de = {}
    for tid, texto in textos.items():
        m = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", texto, re.M)
        for ruta in re.findall(r"[A-Za-z0-9_./-]+\.py", m.group(1)) if m else []:
            punteado = str(pathlib.PurePosixPath(ruta).with_suffix("")).strip("./").replace("/", ".")
            if punteado.endswith(".__init__"):
                punteado = punteado[: -len(".__init__")]
            modulos_de.setdefault(tid, set()).add(punteado)

    # Un import de un módulo que la MISMA tarea escribe, CON la explicación de qué es, es una
    # entrega: «- `from src.rutas.avisos import app` — la aplicación». Una `app` WSGI o una constante
    # no tienen `def` que escribir. Medido el 2026-12-27: con esa línea escrita, «no lo declara el
    # contrato de ninguna tarea» frenó al planificador siete vueltas y lo llevó a partir una tarea
    # que estaba bien. Sin la explicación sigue rojo: quien lo consume no sabría qué recibe.
    for tid, texto in textos.items():
        for linea in RE_ENTREGA_EXPLICADA.findall(texto):
            for modulo, simbolo in imports_del_contrato(f"`{linea}`"):
                if simbolo and modulo in modulos_de.get(tid, ()):
                    provee.setdefault(simbolo, []).append(tid)

    rojos, avisos = [], []

    # Cuántas tareas NO se pudieron cruzar. El veredicto decía «✓ 19 tareas cruzadas: ningún
    # import huérfano» habiendo leído 11: en pacman 8 de 19 no tienen bloque `## Contrato` ni
    # imports en prosa, así que para ellas el chequeo no leyó nada y el ✓ hablaba de un trabajo
    # que no hizo. Es aviso y no error —una tarea puede no importar nada legítimamente— pero
    # el número tiene que estar: un chequeo que no puede medir no dice verde, dice cuánto midió.
    sin_cruzar = sorted(tid for tid, texto in textos.items()
                        if not imports_del_contrato(texto))
    # Va aparte y no en `avisos`: esa lista lleva un remate fijo sobre nombrar el algoritmo
    # en vez del archivo, que no tiene nada que ver con esto. Un aviso con una explicación
    # ajena pegada es un aviso que el que lo lee va a aprender a ignorar.
    # Los huérfanos: enunciados que la tabla del plan no declara. Se informan SIEMPRE, incluso
    # en verde, porque un archivo que nadie declara es o una tarea que el plan perdió o basura
    # que infla todo denominador. `validar-plan.py` también los informa —y es el que los cruza
    # en las dos direcciones—; acá se dicen para que el que lee ESTE veredicto sepa sobre qué
    # NO opinó.
    aviso_huerfanos = ""
    if HUERFANOS:
        aviso_huerfanos = (f"{len(HUERFANOS)} enunciado(s) que la tabla del plan NO declara, "
                           f"así que no los juzgué: {' '.join(sorted(set(HUERFANOS)))}. "
                           f"O les falta la fila, o son tareas que el plan retiró y el archivo "
                           f"quedó: borrarlos es del humano (ver validar-plan.py)")

    aviso_cobertura = ""
    if sin_cruzar:
        aviso_cobertura = (f"{len(sin_cruzar)} de {len(textos)} tarea(s) no declaran ningún "
                           f"import —ni en `## Contrato` ni en prosa— así que el cruce no tuvo "
                           f"nada que leer en ellas: {' '.join(sin_cruzar[:6])}"
                           f"{' ...' if len(sin_cruzar) > 6 else ''}")

    # ── ROJO: una tarea cuyo contrato contradice una dependencia que la arquitectura EXIGE.
    #
    # El proyecto declara en `scripts/_arquitectura.py` qué dependencias son obligatorias:
    # `("rutas", "servicios")` quiere decir «los endpoints no hablan con datos directamente».
    # El chequeo de arquitectura verifica eso sobre el TRONCO, o sea DESPUÉS, cuando el código
    # ya está escrito y la tarea ya se gastó. Acá se verifica sobre el ENUNCIADO, antes.
    #
    # Lo que lo hace falsable y no una corazonada: la tarea declara su capa (sus archivos) y
    # declara sus imports (su contrato). Si su capa exige usar otra capa y sus imports no
    # llegan a NINGÚN módulo de esa capa, ni a través de otro, las dos declaraciones de la misma tarea se
    # contradicen. No hay que adivinar qué quiso decir.
    #
    # Sólo habla de tareas que SÍ declaran imports. La versión sin esa restricción marcó 12
    # tareas en pacman —un proyecto que cerró 19 de 19— porque ahí la mayoría no declara
    # ningún import, y «no declara el que hace falta» quedaba indistinguible de «no declara
    # nada». Eso último ya lo informa `aviso_cobertura` como ⊘, que es otra afirmación.
    # Medido el 2026-11-27 con la restricción: clasificados 2 de 37 (T16 y T22), pacman 0 de 19.
    #
    # T16 es el caso que lo motivó: implementa `rutas/favoritos.py`, declara exactamente
    # `from fastapi import APIRouter`, y nunca dice de dónde saca la lógica de favoritos.
    # Pasaba como «cruzada» —declara un import, así que no entra en la cobertura— y el agente
    # gastó 21 intentos y 4940 s sin llegar nunca a verde. T22 es su gemela en mensajes.
    capas_p, requeridas_p, problema_capas = declaracion(base)
    if problema_capas:
        avisos_capas = (f"{problema_capas}: NO verifiqué si alguna tarea contradice una "
                        f"dependencia requerida por la arquitectura")
    else:
        avisos_capas = ""
    if capas_p and requeridas_p:
        nivel_p = set(capas_p)
        exige_de = {}
        for arriba, abajo in requeridas_p:
            exige_de.setdefault(arriba, set()).add(abajo)
        for tid, texto in sorted(textos.items()):
            imps = imports_del_contrato(texto)
            if not imps:
                continue      # ⊘, y ya lo cuenta `aviso_cobertura`
            m = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", texto, re.M)
            if not m:
                continue
            mis = {capa_de(str(pathlib.PurePath(r).with_suffix("")), nivel_p)
                   for r in re.findall(r"[A-Za-z0-9_./-]+\.py", m.group(1))}
            mis.discard(None)
            exige = sorted({d for c in mis for d in exige_de.get(c, set())} - mis)
            if not exige:
                continue
            partes = {p for mo in modulos_que_alcanza(base, textos, tid) for p in mo.split(".")}
            falta = [d for d in exige if d not in partes]
            if falta:
                rojos.append((tid, (
                    f"está en la capa «{'/'.join(sorted(mis))}» y la arquitectura de este "
                    f"proyecto EXIGE que use «{'/'.join(falta)}» (REQUERIDAS de "
                    f"scripts/_arquitectura.py), pero su contrato declara sólo "
                    f"{', '.join('`' + mo + '`' for mo, _ in sorted(set(imps)))}. Las dos "
                    f"declaraciones de esta misma tarea se contradicen: el agente no tiene de "
                    f"dónde sacar la lógica, así que la va a inventar en la capa equivocada y "
                    f"el paso 5 del gate se lo va a rechazar. Declará en el contrato el import "
                    f"exacto de lo que consume: vale el de un módulo que ya llega a esa capa")))

    # ── ROJO: un import del contrato que nadie provee ────────────────────────────────
    for tid, texto in sorted(textos.items()):
        for modulo, simbolo in imports_del_contrato(texto):
            raiz = modulo.split(".")[0]
            # La biblioteca estándar y los paquetes de terceros no los provee ninguna tarea:
            # la lista blanca a mano tenía tres nombres y `contextlib` salía como huérfano.
            if simbolo is None or raiz in sys.stdlib_module_names or raiz in TERCEROS:
                continue
            # ¿Está en el tronco?
            candidatos = candidatos_del_modulo(base, modulo)
            en_tronco = any(c.is_file() and simbolo in simbolos_de(c) for c in candidatos)
            if en_tronco or simbolo in provee or submodulo_en_tronco(base, modulo, simbolo):
                continue
            rojo = (f"importa `{simbolo}` de `{modulo}` y no existe en el tronco "
                    f"ni lo declara el contrato de ninguna tarea")
            quien = sorted(t for t, ms in modulos_de.items() if modulo in ms)
            if quien:
                rojo += (f". Ese archivo lo escribe {', '.join(quien)}: declaralo en su `## Contrato`, con "
                         f"la firma si es una función (`def {simbolo}(…)`), y si no lo es, con "
                         f"«- `from {modulo} import {simbolo}` — qué es»")
            rojos.append((tid, rojo))

    # ── ROJO: el que PROVEE un import corre después del que lo CONSUME ──────────────
    #
    # El chequeo de arriba pregunta si ALGUIEN provee el símbolo. Esto pregunta si lo provee
    # EN SU MOMENTO, que no es lo mismo y es lo que decide si la corrida sirve.
    #
    # Cadáver del 2026-10-24, y es mío. Decidí que `GET /ads` de T05c liste con
    # `buscar_anuncios`, que es de T28, y no declaré esa dependencia en el enunciado. El
    # chequeo de imports daba VERDE —T28 lo provee— y el deductor de etapas puso las dos en la
    # MISMA etapa, o sea en paralelo, contra un módulo que no estaba en el tronco. El agente de
    # T05c habría chocado con un ImportError, y el veredicto habría nombrado a T05c.
    #
    # Es la familia que `_etapas.py` ya atiende para choques de ARCHIVO —«paralelizaba tareas
    # que sí chocan»— sin el equivalente para imports. El deductor ordena por `Depende de`: si
    # la dependencia no está declarada, no hay nada que ordenar.
    #
    # Se exige la dependencia TRANSITIVA, no la directa: si T05c depende de T05b y T05b de
    # T28, el deductor ya pone T28 antes y exigir la arista directa sería un falso rojo. Y
    # sólo se juzga si el módulo NO está en el tronco: si está, el consumidor puede correr
    # —otra cosa es que el proveedor lo reescriba, y eso lo juzga su gate—.
    def _cierre(tid, vistos=None):
        """Las tareas de las que `tid` depende, directa o indirectamente."""
        vistos = vistos if vistos is not None else set()
        for d in deps_declaradas.get(tid, set()):
            if d in vistos:
                continue
            vistos.add(d)
            _cierre(d, vistos)
        return vistos

    deps_declaradas = {}
    for tid, texto in textos.items():
        m = re.search(r"^\*\*Depende de:\*\*\s*(.+)$", texto, re.M)
        deps_declaradas[tid] = (set(re.findall(r"T\d+[a-z]*", m.group(1))) - {tid}) if m else set()

    pendiente = {}
    for tid, texto in textos.items():
        pendiente[tid] = not tarea_esta_hecha(texto)

    for tid, texto in sorted(textos.items()):
        antes = _cierre(tid)
        for modulo, simbolo in imports_del_contrato(texto):
            raiz = modulo.split(".")[0]
            if simbolo is None or raiz in sys.stdlib_module_names or raiz in TERCEROS:
                continue
            # En `from paquete import modulo` el archivo puede ser el del submódulo.
            if (any(c.is_file() for c in candidatos_del_modulo(base, modulo))
                    or submodulo_en_tronco(base, modulo, simbolo)):
                continue
            def provee_en_ese_modulo(p):
                carpetas = carpeta_del_submodulo.get((simbolo, p))
                if carpetas is None:
                    # Un `def` de su contrato: lo provee en SUS archivos, no en cualquier módulo.
                    # Sin esto, dos `listar_avisos` —uno en servicios, otro en rutas— eran el
                    # mismo, y una tarea que importa el suyo «dependía» de la otra (2026-12-22,
                    # clasificados). Sin archivos declarados no hay contra qué cruzar: vale.
                    mios = modulos_de.get(p)
                    if not mios:
                        return True
                    return any(m == modulo or m.endswith("." + modulo) or modulo.endswith("." + m)
                               for m in mios)
                return any(la_carpeta_puede_ser_el_modulo(modulo, c) for c in carpetas)

            # Lo que esta misma tarea entrega en su archivo no lo espera de nadie. Medido el
            # 2026-12-27: T04 volvía sobre el archivo de T02 y dependía de ella; el rojo le pedía a
            # T02 depender de T04, o sea un ciclo.
            if tid in provee.get(simbolo, []) and provee_en_ese_modulo(tid):
                continue
            proveedores = [p for p in provee.get(simbolo, [])
                           if p != tid and pendiente.get(p, False)
                           and provee_en_ese_modulo(p)]
            sin_ordenar = [p for p in proveedores if p not in antes]
            if not proveedores or not sin_ordenar:
                continue
            rojos.append(("orden",
                          f"{tid} importa `{simbolo}` de `{modulo}`, que entrega "
                          f"{', '.join(sorted(set(sin_ordenar)))} —y no la declara en «Depende "
                          f"de»—. El módulo no está en el tronco y el deductor de etapas ordena "
                          f"por ese campo: sin la dependencia declarada las puede poner en la "
                          f"MISMA etapa, en paralelo, y el agente va a chocar con un "
                          f"ImportError que el veredicto le va a cobrar a {tid}."))

    # ── ROJO: una tabla que el código consulta y ninguna migración crea ─────────────
    #
    # Sólo se juzga si el proyecto TIENE migraciones: sin ellas no hay con qué comparar, y un
    # chequeo que no puede medir no opina. Es la misma regla que el método aplica a los
    # corredores de tests: un ⊘ no es un pase, pero tampoco un rojo.
    cubiertos = []
    creadas = tablas_que_crean_las_migraciones(base)
    creadas_cols = columnas_que_crean_las_migraciones(base)
    dichas = set()
    if creadas:
        for tabla, quienes in sorted(tablas_que_los_enunciados_dan_por_hechas(textos).items()):
            if tabla in creadas or tareas_que_crean(textos, tabla):
                continue
            parecidas = difflib.get_close_matches(tabla, sorted(creadas), n=1, cutoff=0.5)
            pista = f" ¿Será `{parecidas[0]}`, que crea {creadas[parecidas[0]]}?" if parecidas else ""
            dichas.add(tabla)
            rojos.append(("esquema",
                          f"{', '.join(quienes)} da por hecha la tabla `{tabla}` y ninguna "
                          f"migración ni tarea la crea.{pista} Está en el ENUNCIADO: quien lo "
                          f"ejecute va a escribir esa consulta porque se la pidieron, y va a "
                          f"pasar su propio gate. Se corrige antes de gastar un agente."))
    if creadas:
        for tabla, lugares in sorted(tablas_que_consulta_el_codigo(base).items()):
            if tabla in creadas or tabla in dichas:
                continue
            # La pista con `difflib` y no con prefijos a ojo: `users` vs `usuarios` no
            # comparte los primeros cinco caracteres y era justo el caso que había que
            # nombrar. Quien planifica necesita el candidato, no sólo el problema.
            parecidas = difflib.get_close_matches(tabla, sorted(creadas), n=1, cutoff=0.5)
            pista = f" ¿Será `{parecidas[0]}`, que crea {creadas[parecidas[0]]}?" if parecidas else ""
            donde = f"{lugares[0]}{' y ' + str(len(lugares) - 1) + ' más' if len(lugares) > 1 else ''}"
            cargo = tareas_que_crean(textos, tabla)
            piden = [t for t in tareas_que_la_dan_por_hecha(textos, tabla) if t not in cargo]
            if piden:
                # El sujeto correcto. El mensaje anterior decía «el código consulta» y mandaba
                # a mirar el código: con esto se ve que el agente hizo lo que le pidieron y que
                # lo que hay que corregir es el ENUNCIADO. Es el defecto más caro de estos días
                # —culpar al sujeto equivocado— en el chequeo más nuevo.
                rojos.append(("esquema",
                              f"{', '.join(piden)} promete guardar en la tabla `{tabla}` y "
                              f"ninguna tarea la crea: la migración crea "
                              f"{', '.join('`%s`' % c for c in sorted(creadas))}."
                              f"{pista} El código la consulta porque el enunciado se la pidió "
                              f"({donde}): se corrige el enunciado, no el agente."))
            elif cargo:
                # No es un pase: la contradicción sigue viva hasta que esa tarea corra, y
                # cualquier tarea anterior que toque ese camino va a chocar con la tabla que
                # no existe. Lo que cambia es que el plan tiene dueño para el problema, así
                # que detenerlo acá sería impedir su propio arreglo. El juez sigue siendo el
                # gate de esa tarea.
                cubiertos.append(f"la tabla `{tabla}` no la crea ninguna migración ({donde}), "
                                 f"y {', '.join(cargo)} se hace cargo: el plan puede arrancar, "
                                 f"pero hasta que esa tarea pase, todo lo que consulte `{tabla}` falla.")
            else:
                tid_d, hecha = duenio_del_archivo(textos, lugares[0])
                if tid_d and not hecha:
                    cubiertos.append(
                        f"el código consulta la tabla `{tabla}` y ninguna migración la crea "
                        f"({donde}).{pista} {tid_d} declara ese archivo y está PENDIENTE: va a "
                        f"correr y su gate la va a juzgar. El plan puede arrancar.")
                elif tid_d and hecha:
                    rojos.append(("esquema",
                                  f"{tid_d} figura HECHA y su código consulta la tabla "
                                  f"`{tabla}`, que ninguna migración crea — {donde}."
                                  f"{pista} Su gate dio un veredicto falso: ese código no "
                                  f"puede funcionar. Hay que REABRIR {tid_d}, no parchear a "
                                  f"mano."))
                else:
                    rojos.append(("esquema",
                                  f"el código consulta la tabla `{tabla}` y ninguna migración la "
                                  f"crea — {donde}."
                                  f"{pista} Ninguna tarea declara ese archivo: lo decide quien "
                                  f"planifica, o la migración la crea, o el código usa la que existe."))

    # ── ROJO: un ENUNCIADO nombra una columna que ninguna migración crea ───────────
    #
    # El chequeo de tablas tiene DOS lados: lo que dicen los enunciados y lo que hace el
    # código. El de columnas tenía sólo el del código, y la asimetría se cobró hoy.
    #
    # Secuencia completa del 2026-10-24. El chequeo de columnas encontró que
    # `datos/search_ads.py` consultaba `anuncios.categoria`, que no existe. Reabrí T28, lo que
    # SACÓ ese código del tronco — y con el código fuera, el chequeo se quedó sin nada que
    # leer: preflight en verde. Lancé la corrida, el ejecutor reescribió el test siguiendo el
    # enunciado, que dice «filtro por columna `categoria`», y MySQL lo rechazó:
    #
    #     pymysql.err.OperationalError: (1054, "Unknown column 'categoria' in 'field list'")
    #
    # O sea: el defecto sobrevivió a su propio arreglo porque vivía en el texto, y el único
    # que lo detectó fue la base de datos, después de dos intentos de agente. El enunciado
    # pide la columna que no existe y el ejecutor obedece: es el mismo razonamiento que el
    # chequeo de tablas ya tiene escrito para su lado de enunciado.
    #
    # Se exige la palabra «columna» antes del identificador, y por eso es estrecho a
    # propósito: un `identificador` suelto entre backticks puede ser una variable, un campo de
    # un JSON o una columna de una tabla de la interfaz. «columna `x`» es una afirmación sobre
    # el esquema, y ahí no hay que inferir nada. T26 nombra `password_hash` —que tampoco
    # existe— pero lo nombra como lo que `login` compara, no como columna: no se marca, porque
    # marcarlo sería adivinar.
    if creadas_cols:
        todas_las_columnas = {c for cols in creadas_cols.values() for c in cols}
        for tid, texto in sorted(textos.items()):
            for m in RE_DICE_COLUMNA.finditer(texto):
                for col in re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", m.group(1)):
                    if col.lower() in todas_las_columnas:
                        continue
                    rojos.append(("esquema",
                                  f"{tid} nombra la columna `{col}` y ninguna migración la "
                                  f"crea en ninguna tabla. Está en el ENUNCIADO: quien lo "
                                  f"ejecute va a escribir esa consulta porque se la pidieron, "
                                  f"y la base la va a rechazar con «Unknown column». Se "
                                  f"corrige el enunciado antes de gastar un agente."))
            for col in claves_ajenas_al_esquema(texto, todas_las_columnas):
                rojos.append(("esquema",
                              f"{tid} declara `{col}` como clave de un dict cuyas otras "
                              f"claves SÍ son columnas, así que ese dict es una fila y "
                              f"`{col}` es un nombre de columna que ninguna migración crea. "
                              f"Quien escriba sus tests va a inventar el mapeo y el cruce "
                              f"contra el enunciado lo va a rechazar: pasó tres veces con "
                              f"T04. Se corrige el enunciado contra la migración."))

    # ── ROJO: una COLUMNA que el código consulta y ninguna migración crea ──────────
    #
    # Un nivel más abajo que el chequeo de tablas, y es el que faltaba. Medido el 2026-10-24
    # contra ejemplo-clasificados: SEIS columnas inventadas en tres archivos, y los tres de
    # tareas con gate VERDE.
    #
    #   anuncios.categoria          la tabla tiene `categoria_id`      (T28, hecha)
    #   usuarios.password_hash      la tabla tiene `clave_hash`        (T26, hecha)
    #   mensajes.remitente_id       la tabla tiene `de_usuario_id`     (T20, hecha hoy)
    #   mensajes.destinatario_id    la tabla tiene `a_usuario_id`
    #   mensajes.contenido          la tabla tiene `cuerpo`
    #   mensajes.fecha_envio        la tabla tiene `creado_en`
    #
    # Ninguno de esos códigos puede correr, y los tres pasaron su gate porque sus tests
    # simulan la base: nadie comparaba la consulta contra el esquema. El de T20 se cerró HOY.
    #
    # Lo encontró el ejecutor de OTRA tarea, al que el guardia de alcance frenó por tocar un
    # archivo ajeno —estaba corrigiendo `categoria` por `categoria_id`—. O sea que el método
    # tenía el dato adentro de un rechazo y no lo leía: el rechazo era correcto, y la
    # información que traía se tiraba.
    if creadas_cols:
        # UN VEREDICTO POR ARCHIVO, no uno por (tabla, columna).
        #
        # Agrupaba por columna y atribuía al PRIMER archivo de la lista, con los demás
        # comprimidos en «y N más». Eso esconde al sujeto, y el 2026-10-25 escondió uno que
        # importaba: la implementación de T28 y su TEST nombraban la misma columna inexistente,
        # `app/...` ordenaba antes que `tests/...`, el dueño del primero estaba PENDIENTE, y
        # todo el rojo se degradó a «⚠ el plan puede arrancar». El test quedó dentro de «y 1
        # más» — y el chequeo que lo habría rechazado antes de entrar al tronco busca `✗`.
        # Medido en un proyecto de juguete:
        #   con implementación + test → ⚠ (app/datos/cosas.py:2 y 1 más), T40 pendiente
        #   sólo el test             → ✗ tests/test_cosas.py:2, nadie lo declara
        # O sea que el mismo defecto cambiaba de gravedad según QUÉ MÁS lo acompañara.
        #
        # Por archivo, cada uno trae su propio dueño y su propia gravedad. Son más renglones;
        # la compresión era mía y costaba el sujeto, que es lo único que este método cuida.
        por_archivo = {}
        for (tabla, col), lugares in columnas_que_consulta_el_codigo(base).items():
            for donde_uno in lugares:
                por_archivo.setdefault((donde_uno.split(":")[0], tabla, col), []).append(donde_uno)
        for (archivo, tabla, col), lugares in sorted(por_archivo.items()):
            if tabla not in creadas_cols or col in creadas_cols[tabla]:
                continue
            # Sin adivinanza por parecido, A DIFERENCIA del chequeo de tablas. Medido: para
            # `destinatario_id` sugería `de_usuario_id` y para `remitente_id` sugería
            # `a_usuario_id` —las dos INVERTIDAS— y para `contenido` sugería `creado_en`. Una
            # pista equivocada dentro de un veredicto es peor que ninguna: es la familia del
            # sujeto equivocado, y acá el nombre correcto no se puede deducir de la ortografía
            # porque el esquema está en castellano y el código en otra convención.
            #
            # Lo que sí sirve es el DATO: las columnas que la tabla tiene. Son pocas y están
            # a mano.
            pista = f" La tabla tiene: {', '.join('`%s`' % c for c in sorted(creadas_cols[tabla]))}."
            donde = f"{lugares[0]}{' y ' + str(len(lugares) - 1) + ' más' if len(lugares) > 1 else ''}"
            # TODOS los que declaran el archivo, no el primero. Con `messages.py` son tres
            # —T20 hecha, T21 y T22 pendientes— y la diferencia decide el veredicto: si alguna
            # está PENDIENTE va a correr y su gate la va a juzgar, así que el plan puede
            # arrancar. Tomar sólo el primero convertiría eso en un rojo que detiene el plan
            # para pedir que se reabra una tarea cuyo arreglo ya está planificado.
            duenios = duenios_del_archivo(textos, lugares[0])
            pendientes = [tid for tid, hecha in duenios if not hecha]
            cerradas = [tid for tid, hecha in duenios if hecha]
            if pendientes:
                cubiertos.append(
                    f"el código consulta `{tabla}.{col}` y la migración no crea esa columna "
                    f"({donde}).{pista} {', '.join(pendientes)} declara ese archivo y está "
                    f"PENDIENTE: va a correr y su gate la va a juzgar. El plan puede arrancar.")
            elif cerradas:
                rojos.append(("esquema",
                              f"{', '.join(cerradas)} figura HECHA y su código consulta "
                              f"`{tabla}.{col}`, que ninguna migración crea — {donde}."
                              f"{pista} Su gate dio un veredicto falso: esa consulta no puede "
                              f"correr. Hay que REABRIR {', '.join(cerradas)}, no parchear a "
                              f"mano desde otra tarea."))
            else:
                rojos.append(("esquema",
                              f"el código consulta `{tabla}.{col}` y ninguna migración crea esa "
                              f"columna — {donde}.{pista} Ninguna tarea declara ese archivo: lo "
                              f"decide quien planifica."))

    # ── AVISO: un enunciado nombra `mod.func` y el CÓDIGO usa `mod.otra` ─────────────
    #
    # El par importa, y el primero que elegí estaba mal: comparaba texto de tarea contra
    # texto de tarea, y el cadáver era texto contra CÓDIGO. T26 decía «hash con
    # `hashlib.scrypt`» y el `hashlib.sha256` vivía en `servicios/auth.py`, no en el
    # enunciado de T04 — así que con dos enunciados no había par y el chequeo callaba.
    # Probarlo contra el cadáver es lo que lo mostró.
    codigo = {}
    for f in sorted(base.rglob("*.py")):
        s = str(f)
        if "tests" in f.parts or not es_del_proyecto(f):
            continue
        try:
            txt = f.read_text()
        except OSError:
            continue
        for mod, func in RE_MOD_FUNC.findall(txt):
            if mod not in MODULOS_QUE_TIENEN_QUE_COINCIDIR:
                continue
            codigo.setdefault(mod, {}).setdefault(func, set()).add(
                str(f.relative_to(base)) if f.is_relative_to(base) else s)

    for tid, texto in sorted(textos.items()):
        for mod, func in sorted(set(RE_MOD_FUNC.findall(lo_que_hace(texto)))):
            if mod not in MODULOS_QUE_TIENEN_QUE_COINCIDIR or mod not in codigo:
                continue
            otras = {f: ar for f, ar in codigo[mod].items() if f != func}
            if not otras or func in codigo[mod]:
                continue      # el código ya usa la que la tarea nombra: coinciden
            detalle = " · ".join(f"`{mod}.{f}` en {sorted(ar)[0]}" for f, ar in sorted(otras.items()))
            avisos.append((mod, f"{tid} nombra `{mod}.{func}` y el código usa {detalle}"))

    for tid, msg in rojos:
        print(f"  ✗ {tid}: {msg}")
    for detalle in cubiertos:
        print(f"  ⚠ esquema: {detalle}")
    for mod, detalle in avisos:
        print(f"  ⚠ {detalle}")
        print(f"     Puede ser legítimo. Si tienen que coincidir, el enunciado no debe nombrar"
              f" el algoritmo sino EL ARCHIVO donde vive el que ya se usa.")
    if aviso_huerfanos:
        print(f"  ⚠ huérfanos: {aviso_huerfanos}")
    if aviso_cobertura:
        print(f"  ⚠ cobertura: {aviso_cobertura}")
    if avisos_capas:
        print(f"  ⚠ {avisos_capas}")
    avisos_total = (len(avisos) + len(cubiertos) + (1 if aviso_cobertura else 0)
                    + (1 if aviso_huerfanos else 0)
                    + (1 if avisos_capas else 0))
    if not rojos and not avisos_total:
        print(f"  ✓ {len(textos)} tareas cruzadas: ningún import huérfano, ningún módulo en disputa")
    elif not rojos:
        print(f"  ✓ {len(textos)} tareas cruzadas: ningún import huérfano "
              f"({avisos_total} aviso/s para revisar)")
    return 1 if rojos else 0


if __name__ == "__main__":
    sys.exit(main())
