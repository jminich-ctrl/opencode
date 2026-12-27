#!/usr/bin/env python3
"""Verifica lo que de un plan se puede verificar con un comando.

G0 lo firma una persona, pero **la mitad de lo que hay que mirar es mecánico** y una
persona leyendo rápido lo pasa por alto. Todo lo de acá salió de un defecto real del plan
de clasificados: filas duplicadas, archivos de tarea huérfanos, plantillas sin completar,
tareas sin alcance declarado.

Lo que NO verifica, y por eso G0 sigue siendo humano:
  · si el plan cubre todo el encargo (una funcionalidad que falta no está en ningún lado),
  · si las tareas están bien dimensionadas de verdad,
  · si inventó APIs que no existen.

  PLAN=PLAN.md python3 scripts/validar-plan.py
  PLAN=PLAN.md python3 scripts/validar-plan.py --arreglar   # y corrige lo mecánico

Con --arreglar hace lo que no requiere criterio: saca las filas repetidas de la tabla y
borra las líneas de etapa que no están en el formato exacto (mezclarlas es peor que no
tenerlas: las que no matchean desaparecen y sus tareas no se ejecutan). Los archivos
huérfanos los informa y no los borra: borrar es del humano.

Nace de haber hecho esas dos cosas a mano. Un método con mínima interacción humana no
puede pedirle a una persona que deduplique filas de una tabla.
"""
import fnmatch
import os
import pathlib
import re
import subprocess
import sys

# Ver `_grafo.py`: el mismo buscador de ciclos que usa `_etapas.py`, sin una segunda copia.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _grafo import un_ciclo
# Y el MISMO reconocedor de capas que usa el chequeo de arquitectura. Si acá hubiera una
# segunda copia, el plan y el gate podrían discrepar sobre en qué capa vive un archivo.
from _arquitectura_motor import capa_de, declaracion, tarea_esta_hecha

RAIZ = pathlib.Path(os.environ.get("PLAN", "PLAN.md")).resolve().parent
PLAN = pathlib.Path(os.environ.get("PLAN", "PLAN.md"))
if not PLAN.exists():
    print(f"✗ no existe {PLAN}")
    sys.exit(1)

ARREGLAR = "--arreglar" in sys.argv
texto = PLAN.read_text()
errores, avisos = [], []

if ARREGLAR:
    original = texto
    vistas, salida, quitadas = set(), [], 0
    for linea in texto.split("\n"):
        # `[^|\s][^|]*` y no `\S+`: el `\S+` exigía que el Estado fuera UN SOLO TOKEN, así
        # que era CIEGO a toda fila ya cerrada —`✅ hecha` tiene un espacio adentro—. Medido el
        # 2026-11-30: en `ejemplo-pacman/PLAN.md` veía **0 de 19** filas y en
        # `ejemplo-clasificados/PLAN.md` 21 de 39, o sea que `--arreglar` no podía deduplicar
        # ninguna fila cerrada y el rojo de «filas repetidas» no tenía arreglo automático
        # justo para las filas que más se duplican al reabrir. El conteo de columnas de abajo
        # es lo que distingue la tabla de tareas (5) de la de tests (3), no la forma del
        # Estado.
        m = re.match(r"^\|\s*(T\d+[a-z]*)\s*\|.*\|\s*[^|\s][^|]*\|\s*$", linea)
        if m and len(linea.strip("|").split("|")) >= 4:
            if m.group(1) in vistas:
                quitadas += 1
                continue
            vistas.add(m.group(1))
        salida.append(linea)
    texto = "\n".join(salida)

    # Etapas que no están en el formato exacto: se borran todas, porque mezclar canónicas
    # con prosa hace desaparecer en silencio las que no matchean. Deducidas salen mejor.
    lineas_etapa = [l for l in texto.split("\n") if re.match(r"^ *\*{0,2}etapa +[0-9]", l, re.I)]
    canonicas = [l for l in lineas_etapa
                 if re.match(r"^ *\*{0,2}ETAPA +[0-9]+\*{0,2}:\*{0,2} *[T0-9 ]+ *$", l)]
    borradas = 0
    if lineas_etapa and len(canonicas) < len(lineas_etapa):
        texto = "\n".join(l for l in texto.split("\n") if l not in lineas_etapa)
        borradas = len(lineas_etapa)

    if texto != original:
        PLAN.write_text(texto)
        if quitadas:
            print(f"  · arreglado: {quitadas} fila(s) repetida(s) quitada(s) de la tabla")
        if borradas:
            print(f"  · arreglado: {borradas} línea(s) de etapa en formato incorrecto "
                  f"borradas; se deducen de la tabla")

# ── La tabla de tareas: la primera tabla cuyas filas tienen 5 columnas.
filas = []
for linea in re.findall(r"^\|\s*(T\d+[a-z]*)\s*\|(.*)$", texto, re.M):
    celdas = [c.strip() for c in linea[1].strip("|").split("|")]
    if len(celdas) >= 4:
        filas.append((linea[0], celdas))

# Filas con otros ids junto a las TNN: el método no las lee, y se perderían en silencio.
# Sólo en la MISMA tabla que las filas TNN: una tabla de gates («| G3 | … |») es otra cosa.
ajenas = set()
for bloque in re.findall(r"(?:^\|.*\n?)+", texto, re.M):
    ids = re.findall(r"^\|\s*([A-Z]+\d+[a-z]?)\s*(?:\|[^|\n]*){4,}", bloque, re.M)
    if any(re.fullmatch(r"T\d+[a-z]*", i) for i in ids):
        ajenas |= {i for i in ids if not re.fullmatch(r"T\d+[a-z]*", i)}
ajenas = sorted(ajenas)
if filas and ajenas:
    print(f"✗ filas de la tabla de tareas con ids que el método no lee ({', '.join(ajenas[:5])}): "
          "los ids son `TNN` con un sufijo de letra opcional (T01, T02a)")
    sys.exit(1)

if not filas:
    # La tabla puede estar y usar otros ids: el método lee `TNN` (T01, T02a) en todos sus
    # scripts. Decir «no hay tabla» manda a buscar una tabla que existe (pasó con el plan de
    # unificación, ids `UNN`, el 2026-12-11).
    otros = re.findall(r"^\|\s*([A-Z]+\d+[a-z]?)\s*(?:\|[^|\n]*){4,}", texto, re.M)
    if otros:
        print(f"✗ la tabla de tareas usa ids que el método no lee ({', '.join(sorted(set(otros))[:5])}): "
              "los ids son `TNN` con un sufijo de letra opcional (T01, T02a)")
    else:
        print("✗ el plan no tiene tabla de tareas con columnas | # | Tarea | Depende de | Archivos | Estado |")
    sys.exit(1)

tareas, duplicadas = {}, []
for tid, celdas in filas:
    if tid in tareas:
        duplicadas.append(tid)
        continue
    deps_crudas = set(re.findall(r"T\d+[a-z]*", celdas[1]))
    tareas[tid] = {"titulo": celdas[0], "deps": deps_crudas - {tid},
                   "archivos": celdas[2], "hecha": "✅" in celdas[-1],
                   # Que la tabla la declare dependiente de sí misma se ANOTA y no se tira:
                   # descartarla en silencio es lo que hacía mentir al rojo de más abajo.
                   "auto": tid in deps_crudas}
if duplicadas:
    errores.append(f"filas repetidas en la tabla: {' '.join(sorted(set(duplicadas)))}")

# ── Dependencias que apuntan a tareas que no existen
for tid, t in tareas.items():
    faltan = t["deps"] - set(tareas)
    if faltan:
        errores.append(f"{tid} depende de tareas que no están en la tabla: {' '.join(sorted(faltan))}")

# ── Y dependencias circulares, que pasaban ENTERAS: un plan cíclico salía «✓ sin errores de
# forma», lo firmaba una persona, y después `correr-plan.sh` decía «todas las tareas están
# marcadas como hechas: no hay nada que lanzar» con código 0 sobre un plan donde no se podía
# lanzar NINGUNA. Medido el 2026-10-26 con T01→T03→T02→T01.
# Una tarea que se espera a sí misma es el ciclo de largo 1, y los dos parseos la trataban
# distinto: el de la tabla la descartaba (`- {tid}`) y el del archivo de tarea no. Resultado,
# el rojo de abajo informaba «declara «Depende de: T01» y la tabla dice «—»» sobre una tabla
# que decía T01: el rojo frenaba el plan —bien— con una explicación FALSA. Medido el
# 2026-10-26 probando formas de plan que nunca se habían medido.
auto = sorted(t for t, v in tareas.items() if v.get("auto"))
if auto:
    errores.append(f"la tabla declara que {' '.join(auto)} depende de sí misma: una tarea que "
                   f"se espera a sí misma no puede arrancar nunca")

ciclo = un_ciclo({k: v["deps"] for k, v in tareas.items()})
if ciclo:
    errores.append(f"dependencias circulares: {' → '.join(ciclo)}. Ninguna de esas tareas "
                   f"puede arrancar nunca, así que el plan no es ejecutable")

# ── Plan y archivos de tarea tienen que coincidir en los dos sentidos
dir_tareas = RAIZ / "tareas"
en_disco = {}
if dir_tareas.is_dir():
    for f in sorted(dir_tareas.glob("T*.md")):
        m = re.match(r"(T\d+[a-z]*)", f.name)
        if m:
            en_disco.setdefault(m.group(1), []).append(f)

sin_archivo = sorted(set(tareas) - set(en_disco))
if sin_archivo:
    errores.append(f"en la tabla pero sin archivo en tareas/: {' '.join(sin_archivo)}")
huerfanos = sorted(set(en_disco) - set(tareas))
# EL PADRE DE UNA TAREA PARTIDA NO ES UN ROJO. `FORMA.md` regla 15 le dice al arquitecto
# que el enunciado no se borra —no tiene herramienta para borrar— y que «dejarlo no bloquea
# nada»; este chequeo lo daba igual como error. Medido el 2026-12-03 en el piloto 2: tres de
# cuatro arquitectos partieron una tarea en `a`/`b`, el padre quedó en disco, y G0 no podía
# ponerse verde con ninguna acción permitida: big-pickle terminó en punto muerto con ése
# como único rojo. Si la tabla tiene sus hijas, la fila del padre salió a propósito.
#
# Sin hijas sigue siendo rojo: un enunciado nuevo sin fila es una tarea que nadie va a correr.
def _partida(tid):
    # Y una pieza se puede volver a partir (`T01c` → `T01ca`, `T01cb`): son de los dos.
    return any(re.fullmatch(re.escape(tid) + r"[a-z]+", t) for t in tareas)
retirados = [t for t in huerfanos if _partida(t)]
sin_fila = [t for t in huerfanos if t not in retirados]
if sin_fila:
    errores.append(f"archivos en tareas/ que la tabla no menciona: {' '.join(sin_fila)}"
                   " (o sobran, o falta la fila)")
if retirados:
    avisos.append(f"enunciados de tareas partidas que quedaron en disco: {' '.join(retirados)}"
                  " (su fila salió y la tabla tiene sus partes; borrarlos es del humano)")
for tid, fs in en_disco.items():
    if len(fs) > 1:
        errores.append(f"{tid} tiene más de un archivo: {', '.join(f.name for f in fs)}")

# El nombre pelado es la abreviatura de la ruta: la tabla del pacman dice `laberinto.py`
# donde la tarea dice `src/pacman/laberinto.py`, y es el mismo archivo. Lo que esta
# comparación sigue atrapando es el nombre con OTRA extensión —la tabla decía `Login.jsx`
# y la tarea `Login.vue`, en un proyecto React— y el archivo que está en una lista y no en
# la otra.
def cubierto(ruta, otros):
    base = ruta.rsplit("/", 1)[-1]
    return any(ruta == o or o.rsplit("/", 1)[-1] == base for o in otros)


def rutas(txt):
    """Las rutas de una lista declarada, en la tabla o en el enunciado. UN lector: hasta el
    2026-11-26 esto estaba escrito dos veces —una acá adentro del bucle de tareas y otra
    inline— y el chequeo nuevo habría sido la tercera copia del mismo criterio."""
    return {a.strip().strip("`") for a in re.split(r"[,\s]+", txt)
            if a.strip().strip("`") and ("." in a or a.strip().endswith("/"))}


# ── Cada archivo de tarea: las cabeceras que el gate y el runner leen de verdad
vacios = []
CABECERAS = ["**Estado:**", "**Depende de:**", "**Archivos que podés tocar:**"]
# El campo que el gate LEE no debería quedar en blanco: un vacío no dice lo mismo que
# «Ninguno». Pero es AVISO y no error, y el número es la razón.
#
# Medido en clasificados: 25 de 34 tareas tienen «**Prohibido tocar:**» vacío, 9 con valor, y
# 4 de esas 9 dicen literalmente «Ninguno». En pacman todas tienen valor. O sea que en este
# proyecto el vacío se viene usando como sinónimo de «Ninguno»: no es un campo mutilado, es
# una convención inconsistente.
#
# Mi primera versión lo puso como ERROR y dejó 25 enunciados en rojo, deteniendo el plan para
# pedir que alguien escriba «Ninguno» 25 veces. Eso es sobre-corrección —el mismo defecto que
# cometí hoy reponiendo prefijos de markdown— y en el chequeo que decide si el plan arranca
# cuesta una corrida entera.
VACIOS_AVISAN = ["**Prohibido tocar:**"]
HUECO = re.compile(r"^[ \t0-9.)*#>_-]*HUECO\b(.*)$", re.M)
for tid in sorted(set(tareas) & set(en_disco)):
    f = en_disco[tid][0]
    cuerpo = f.read_text()
    for c in CABECERAS:
        if c not in cuerpo:
            errores.append(f"{f.name} no tiene la línea {c}")
    for c in VACIOS_AVISAN:
        m_v = re.search(r"^" + re.escape(c) + r" *(.*)$", cuerpo, re.M)
        if m_v and not m_v.group(1).strip():
            vacios.append(f.name)
    # ── Un enunciado que declara un HUECO no es un enunciado.
    #
    # `HUECO` es la palabra que el método reserva para «esto lo necesita la tarea y ninguna
    # tarea del plan lo entrega». Los dos replanificadores la buscan en el TRANSCRIPT del
    # arquitecto para frenar y llamar a una persona. Nadie la buscaba en el enunciado que SALE.
    #
    # El 2026-10-24, T05c de clasificados tenía en su línea 55:
    #   - **HUECO**: No existe función para listar todos los anuncios en la capa de servicios
    # Lo escribió la replanificación de `51f5c3f`. El arquitecto obedeció la instrucción (3)
    # del prompt —«si la tarea necesita algo que ninguna tarea del plan entrega, decilo con la
    # palabra HUECO»— y la escribió donde se le pidió escribir: en el cuerpo de la tarea. El
    # arnés mira el log, el log no la tenía, los cuatro jueces del relevo la aprobaron, y yo
    # la commiteé con el mensaje «el enunciado no decía que las rutas exigen autenticación».
    #
    # Después el ejecutor chocó con el hueco: entregó un `GET /ads` que devuelve «501 No
    # implementado» y escribió en dos archivos que no eran suyos buscando la función que no
    # existe. Yo diagnostiqué tres veces —el enunciado, el alcance, el modelo— mientras la
    # respuesta estaba escrita en el archivo que estaba leyendo.
    #
    # Es un chequeo de una línea sobre un artefacto que ya existía, y es el defecto que este
    # método persigue en todas sus formas: el dato estaba, nadie lo miraba.
    for m_h in HUECO.finditer(cuerpo):
        falta = m_h.group(1).strip(" *:\u2014-\t") or "no dice qué"
        errores.append(
            f"{f.name} declara un HUECO en su propio enunciado: «{falta[:140]}». Una tarea no "
            f"puede pedir algo que ninguna tarea del plan entrega: eso lo decide quien "
            f"planifica, agregando lo que falta a la tarea que corresponda o sacándolo del "
            f"alcance. Mientras esté escrito, el agente va a chocar con el hueco.")
    # La cabecera del archivo contra la fila de la tabla. Son dos declaraciones de lo mismo
    # y nada las cruzaba: si el plan dice que T13 depende de T31 y su archivo dice T30, el
    # runner usa la tabla para ordenar las etapas y el agente lee el archivo. Lo creamos
    # nosotros editando a mano, que es cómo pasa siempre.
    # El estado, en los dos lados. El deductor de etapas lee la columna de la tabla y
    # `estado.sh` lee esta línea: si sólo una dice «hecha», una tarea ya integrada se
    # vuelve a lanzar (pasó con T01 de clasificados) o una pendiente no se lanza nunca.
    if re.search(r"^\*\*Estado:\*\*", cuerpo, re.M):
        # La semántica —incluido el corte en «←»— vive en `_arquitectura_motor`, que es el
        # único lector del campo en python. Estaba escrita acá y en `coherencia.py`, y la de
        # allá no cortaba en la flecha.
        hecha_archivo = tarea_esta_hecha(cuerpo)
        if hecha_archivo != tareas[tid]["hecha"]:
            quien = "el archivo" if hecha_archivo else "la tabla"
            errores.append(f"{f.name}: {quien} la da por hecha y el otro no. El deductor de "
                           f"etapas lee la tabla y estado.sh lee el archivo: así una tarea "
                           f"integrada se vuelve a lanzar, o una pendiente no se lanza nunca")

    m_dep = re.search(r"^\*\*Depende de:\*\* *(.*)$", cuerpo, re.M)
    if m_dep:
        del_archivo = set(re.findall(r"T\d+[a-z]*", m_dep.group(1)))
        if tid in del_archivo:
            errores.append(f"{f.name} declara que {tid} depende de sí misma")
            # Y se saca ANTES de comparar, para que el rojo de abajo compare lo mismo contra
            # lo mismo en vez de inventar una divergencia entre la tabla y el archivo.
            del_archivo.discard(tid)
        if del_archivo != tareas[tid]["deps"]:
            errores.append(
                f"{f.name} declara «Depende de: {' '.join(sorted(del_archivo)) or '—'}» y la "
                f"tabla dice «{' '.join(sorted(tareas[tid]['deps'])) or '—'}»")

    # El alcance del archivo contra la columna «Archivos» de la tabla. Son dos
    # declaraciones de lo mismo que leen dos lectores: el deductor de etapas usa la tabla
    # para encontrar choques de archivo y paralelizar, y el gate usa el archivo de tarea
    # para juzgar el alcance. Divergían en todo el frontend de clasificados —la tabla decía
    # `Login.jsx` y la tarea `Login.vue`, en un proyecto React— así que el deductor
    # paralelizaba tareas que sí chocan y el gate juzgaba otro alcance que el planificado.
    m_alc = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", cuerpo, re.M)
    # CAMPO VACÍO: lo informa el chequeo de abajo, con su causa. Comparado contra la tabla da
    # «la tabla declara y la tarea no: src/almacen.py» aunque la tarea lo declara en viñetas,
    # y como el arquitecto recibe UN problema por vuelta, recibía ése. Medido el 2026-12-13
    # en la genericidad m4, ola 2: tres tareas con la lista debajo, el arquitecto «arregló» T01
    # agregando otro archivo a la lista, y el G0 quedó en punto muerto a la tercera vuelta.
    if m_alc and m_alc.group(1).strip():
        del_archivo = rutas(m_alc.group(1))
        de_la_tabla = rutas(tareas[tid]["archivos"])

        if de_la_tabla:
            falta = sorted(r for r in de_la_tabla if not cubierto(r, del_archivo))
            sobra = sorted(r for r in del_archivo if not cubierto(r, de_la_tabla))
        else:
            falta = sobra = []
        if falta or sobra:
            detalle = []
            if falta:
                detalle.append("la tabla declara y la tarea no: " + ", ".join(falta))
            if sobra:
                detalle.append("la tarea declara y la tabla no: " + ", ".join(sobra))
            errores.append(f"{f.name} y la tabla no declaran los mismos archivos — "
                           + "; ".join(detalle))

    m = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", cuerpo, re.M)
    if m and not m.group(1).strip():
        # Sin alcance el gate da rojo, así que la tarea es inejecutable desde el principio.
        # Si abajo hay una lista, no está vacío: está en un formato que el gate no lee. Decirle
        # «vacío» al arquitecto no le dice qué cambiar; en la genericidad (2026-12-13) lo dejó
        # igual dos vueltas y el G0 quedó en punto muerto.
        resto = cuerpo[m.end():].lstrip("\n")
        if re.match(r"[ \t]*[-*+][ \t]+\S", resto):
            errores.append(f"{f.name} pone «Archivos que podés tocar» en una lista debajo, y el gate "
                           f"lee sólo la misma línea: escribilo así, separado por comas: "
                           f"`**Archivos que podés tocar:** src/a.py, src/b.py`")
        else:
            errores.append(f"{f.name} declara «Archivos que podés tocar» vacío: el gate la rechaza")
    if not re.search(r"^## Objetivo", cuerpo, re.M):
        avisos.append(f"{f.name} no tiene sección «## Objetivo»")
    n_archivos = len([a for a in re.split(r"[,\s]+", tareas[tid]["archivos"]) if "." in a])
    if n_archivos > 3:
        avisos.append(f"{tid} toca {n_archivos} archivos: candidata a partirse "
                      f"(ver DESCOMPOSICION.md §4)")

# ── Ninguna tarea puede declarar archivos de DOS capas a la vez.
#
# No es una regla de estilo: es la única forma en que el alcance de una tarea puede
# satisfacer a la vez al test y a la mutación. El test de una tarea tiene que doblar sus
# dependencias en el sitio donde SE USAN (regla 13 de AGENTS.md), y el alcance de mutación
# es exactamente el alcance declarado de la tarea — `plantillas/gate.sh` arma `PY_MUT` a
# partir de `IMPL`, o sea de «**Archivos que podés tocar:**». Entonces:
#
#   · si la DEFINICIÓN de lo que el test dobla queda FUERA del alcance, el doble está en el
#     borde y todo cierra: el test aísla y la mutación no pierde líneas.
#   · si queda ADENTRO, doblar apaga líneas que la mutación va a mutar, y esos mutantes
#     sobreviven con «la línea NO se ejecuta». No hay ningún lugar legal para el doble.
#
# Una tarea que declara archivos de dos capas tiene la costura ADENTRO, así que cae siempre
# en el segundo caso. Medido con el `mutar.py` real sobre el mismo test, el mismo parche y
# la misma implementación: con alcance `{servicios/s1.py}`, 0 sobrevivientes; agregando
# `datos/` al alcance, 3 sobrevivientes, todos por «la línea NO se ejecuta».
#
# Y el plan de clasificados ya tiene las dos formas, lo que ahorra el argumento: T05, T14 y
# T20 son el mismo trabajo que T04 —una ruta, un servicio y un dato— pero PARTIDAS por capa
# (`T05a`/`T05b`/`T05c`), y las nueve cerraron. T04, T26 y T28 declaran las tres capas
# juntas y las tres siguen pendientes después de 21 intentos y 4940 s en una de ellas.
# Medido el 2026-11-27: cruzan capas 3 de 37 en clasificados y 0 de 19 en pacman.
#
# Advertencia honesta sobre esa medición: «cruza capas» y «la tarea es más grande» son
# colineales en esta muestra, así que el número NO distingue las dos explicaciones. Lo que
# sostiene la regla es la deducción de arriba, que no depende de la muestra.
#
# Las capas las declara el proyecto en `scripts/_arquitectura.py`, que es config. Acá no hay
# ninguna lista de capas: un proyecto sin capas declaradas no tiene capas que cruzar.
_capas, _requeridas, _problema = declaracion(RAIZ)
if _problema:
    avisos.append(f"{_problema}: NO verifiqué si alguna tarea cruza capas ni si alguna "
                  f"contradice una dependencia requerida, que no es lo mismo que haber "
                  f"verificado que ninguna lo hace")
elif _capas:
    _nivel = set(_capas)

    def _capas_de(tid):
        """Las capas que declara una tarea, por archivo. `{}` si no declara alcance."""
        f = en_disco[tid][0]
        m = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", f.read_text(), re.M)
        if not m:
            return {}
        salida = {}
        for a in rutas(m.group(1)):
            c = capa_de(str(pathlib.PurePath(a).with_suffix("")), _nivel)
            if c:
                salida.setdefault(c, []).append(a)
        return salida

    # EL PRECEDENTE SE NOMBRA, NO SE INSINÚA.
    #
    # El rojo decía «partila en una tarea por capa, como el plan ya hace en otras». Medido el
    # 2026-11-28 leyendo el transcripto: el arquitecto fue a buscar cuáles, dedujo el patrón
    # T05a/T05b/T05c leyendo la tabla, y de ahí derivó también la convención de nombres de los
    # tests. Todo eso lo pagó con tokens de un presupuesto que después no le alcanzó para
    # escribir. El dato lo tenemos: son las tareas cuyo id comparte prefijo y que cubren una
    # capa cada una.
    _grupos = {}
    for tid in set(tareas) & set(en_disco):
        _cs = _capas_de(tid)
        if len(_cs) == 1:
            # La raíz es el id SIN su sufijo de letra, y se saca sin regex a propósito: un
            # patrón `T\d+` es justo la trampa que parte las subtareas, y el canario
            # `test_el_sufijo_de_letra_es_parte_del_id` lo prohíbe en todo el método. Acá la
            # letra se quita porque agrupo T05a/T05b/T05c bajo T05; eso es lo contrario de
            # ignorarla, y escrito así se lee.
            _grupos.setdefault(tid.rstrip("abcdefghijklmnopqrstuvwxyz"), {})[tid] = next(iter(_cs))
    _precedente = ""
    for _raiz, _miembros in sorted(_grupos.items()):
        if len(_miembros) >= 2 and len(set(_miembros.values())) >= 2:
            _ids = sorted(_miembros, key=lambda x: (len(x), x))
            if len(_ids) > len(_precedente.split("/")) or not _precedente:
                _precedente = "/".join(_ids)

    for tid in sorted(set(tareas) & set(en_disco), key=lambda x: (len(x), x)):
        por_capa = _capas_de(tid)
        if len(por_capa) >= 2:
            detalle = "; ".join(f"{c}: {' '.join(v)}"
                                for c, v in sorted(por_capa.items(),
                                                   key=lambda kv: _capas.index(kv[0])))
            errores.append(
                f"{tid} declara archivos de {len(por_capa)} capas a la vez ({detalle}). "
                f"La costura queda DENTRO de su alcance, así que no hay ningún lugar donde "
                f"poner un doble que no apague líneas que el gate va a mutar: el test "
                f"aísla y los mutantes sobreviven por «la línea NO se ejecuta». Partila en "
                f"una tarea por capa"
                + (f", como ya se hace en {_precedente}" if _precedente else "")
                + f" (ver DESCOMPOSICION.md §5c)")

# ── Lo que el plan SEPARA, algo lo tiene que JUNTAR.
#
# Una tarea puede cerrar bien —su test pasa, su alcance es el declarado, el gate le da verde—
# y entregar un archivo que nada del producto usa. Son todas verdes y el producto no existe.
#
# Medido el 2026-11-26 levantando `ejemplo-clasificados` desde cero: base nueva, migración
# aplicada, 6 tablas, el backend arranca. Y el `/openapi.json` publica UNA ruta, `/salud`.
# El frontend no se puede ni construir —«Could not resolve entry module "index.html"»— y
# `App.jsx` entero es `<h1>Clasificados App</h1>`. `Login.jsx`, `Register.jsx`, `AdsList.jsx`,
# `AdDetail.jsx` y `SearchBar.jsx` existen, con su lógica y sus servicios, y
# `grep -rn "pages/\|components/" src/` no devuelve NADA: nadie los monta. 19 de 34 tareas
# marcadas «✅ hecha», 46 tests de backend y 27 de frontend en verde, `smoke.sh` en 0.
#
# Las rutas que faltan son tareas pendientes y eso es honesto. Lo que no estaba en ninguna
# parte es la tarea que JUNTA: el backend tiene su T06b «montaje de routers» y por eso
# cualquier `rutas/*.py` queda montado; el frontend no tiene el equivalente, así que T07, T08,
# T12, T27 y T29 cerraron cada una bien y el sitio sigue mostrando un `<h1>`. Es un agujero de
# descomposición, no de los agentes.
#
# La señal, medida sobre los dos planes reales y sin una línea de React ni de FastAPI: una
# tarea de la que NADIE depende y cuyos archivos NINGUNA otra tarea vuelve a nombrar.
#   · ejemplo-pacman:        0 de 19  (el juego que efectivamente corre)
#   · ejemplo-clasificados:  7 de 34  (T13 T19 T24 T25 T26 T27 T29)
# Cero falsas alarmas en el proyecto sano es lo que hace que valga la pena mirarlo.
#
# Va como AVISO y no como ✗, y la razón es que la señal no distingue dos casos: el archivo
# que nadie junta porque falta la tarea, y el archivo que SÍ se junta por un montaje dinámico
# que el plan no puede ver. En clasificados, T26 escribe `backend/app/rutas/register.py` y
# `main.py` lo monta solo con importlib: marcarla en rojo obligaría al arquitecto a inventar
# una dependencia falsa para apagar el chequeo. Para eso está la declaración —el mismo
# precedente que el `SIN_ARRANQUE=""` de `smoke.sh`: lo que es legítimo se puede DECIR en vez
# de dejar el chequeo en rojo para siempre o borrarlo:
#
#   **Montajes automáticos:** backend/app/rutas/*.py — los monta backend/app/main.py (T06b)
#
# Y una tarea que no depende de nada y de la que nada depende está exenta: es una tarea sola,
# no una parte de algo que haya que juntar.
MONTAJES = [p.strip().strip("`")
            for linea in re.findall(r"^\*\*Montajes automáticos:\*\* *(.*)$", texto, re.M)
            for p in re.split(r"[,;]| — | - ", linea)
            if ("/" in p or "*" in p) and "." in p]


def montado(ruta):
    return any(fnmatch.fnmatch(ruta, pat) or fnmatch.fnmatch(ruta, "*/" + pat.lstrip("*/"))
               for pat in MONTAJES)


_por_archivo = {}
for _tid, _t in tareas.items():
    for _a in rutas(_t["archivos"]):
        _por_archivo.setdefault(_a, set()).add(_tid)
_consumidas = set().union(*(v["deps"] for v in tareas.values())) if tareas else set()
sueltas = []
for tid in sorted(tareas, key=lambda x: (len(x), x)):
    _arch = rutas(tareas[tid]["archivos"])
    if not _arch or tid in _consumidas or not tareas[tid]["deps"]:
        continue
    if all(len(_por_archivo[a]) == 1 and not montado(a) for a in _arch):
        sueltas.append(tid)
if sueltas:
    avisos.append(
        f"{len(sueltas)} tarea(s) entregan algo que en el plan no usa nadie: "
        f"{' '.join(sueltas)}. Ninguna otra tarea depende de ellas ni vuelve a nombrar sus "
        f"archivos, así que pueden cerrar todas en verde y el producto no se arma. O falta la "
        f"tarea que las junta —el montaje, el punto de entrada, la pantalla que las usa— o el "
        f"plan tiene que DECIR quién las monta con «**Montajes automáticos:** <patrón> — lo "
        f"monta <archivo>». Medido: pacman 0 de 19, clasificados 7 de 34 "
        f"(ver DESCOMPOSICION.md §5b)")

# ── Ninguna tarea puede declarar un archivo que el gate considera intocable.
# Es un cruce entre dos componentes que nadie hacía, y produce tareas INSATISFACIBLES: el
# plan permite lo que el gate prohíbe, así que ningún agente puede cerrarlas. Nos pasó con
# dos tareas de 28, y una era peor que un problema de alcance — le pedía al agente escribir
# `scripts/_arquitectura.py`, es decir el verificador que lo juzga. Eso viola el corolario
# de P2: el comando tiene que ser inmodificable por quien es juzgado.
gate = RAIZ / "scripts" / "gate.sh"
if gate.exists():
    m = re.search(r"^INTOCABLES='([^']+)'", gate.read_text(), re.M)
    if m:
        patron = re.compile(m.group(1))
        for tid in sorted(set(tareas) & set(en_disco)):
            f = en_disco[tid][0]
            mm = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", f.read_text(), re.M)
            if not mm:
                continue
            for a in re.split(r"[,\s]+", mm.group(1)):
                a = a.strip("`")
                if a and patron.match(a):
                    # Tanda 10, ola 2: una objeción pidió «una etapa que actualice los tests
                    # heredados», el arquitecto la armó, y este rojo sin camino lo tuvo ocho
                    # vueltas armándola y desarmándola. Para un test, el camino existe.
                    camino = ""
                    # Lo intocable que no es `scripts/` es un test: el patrón del gate tiene
                    # esas dos partes. Se usa el mismo y no una lista propia (G2 de Ultra).
                    if not a.startswith("scripts/"):
                        camino = (". Si es un test que ya existe y el contrato nuevo de otra tarea "
                                  "lo contradice, no es una tarea: lo corrige el arquitecto de esa "
                                  "tarea cuando escribe sus tests, anotándolo en «## Decisiones del "
                                  "arquitecto». Decilo en el enunciado de esa tarea y borrá ésta de "
                                  "la tabla")
                    errores.append(f"{f.name} declara «{a}», que el gate considera intocable: "
                                   f"la tarea es insatisfacible{camino}")

# ── La tabla de tests contra la tabla de tareas y contra los archivos de tarea.
# Tres declaraciones de lo mismo que leen tres lectores distintos: `escribir-tests.sh` usa
# la tabla del plan para saber qué archivo pedir, el agente lee la ruta del archivo de
# tarea, y el gate juzga el archivo que quedó en el disco. En clasificados las tres
# divergían: la tabla decía `backend/tests/test_auth_backend.py` y 23 de 27 archivos de
# tarea decían otra cosa (`tests/...`, `tests/backend/...`). El agente busca el test donde
# le dicen, no lo encuentra, y la tarea se cae por una razón que no es la suya.
FILA_TEST = re.compile(r"^\|\s*(T\d+[a-z]*)\s*\|\s*`?([^|`]+?)`?\s*\|\s*`?([A-Za-z_][\w]*)`?\s*\|\s*$", re.M)
tests_plan = {}
for tid, ruta, clase in FILA_TEST.findall(texto):
    # La tabla de tareas tiene 5 columnas y no matchea este patrón de 3; igual chequeamos
    # que no estemos leyendo una fila de ahí.
    if tid in tests_plan:
        errores.append(f"la tabla de tests declara {tid} dos veces")
        continue
    tests_plan[tid] = (ruta.strip(), clase.strip())

# Un plan CON tareas y SIN una sola fila de tests no lo auditaba nadie, y encima pasaba
# limpio: el `if tests_plan` de abajo condiciona todo el chequeo a que haya al menos una
# fila, así que declarar a medias salía caro y no declarar NADA salía gratis. Es la misma
# forma del brazo nulo conjunto —bastaba que un archivo fuera necesario para absolver a los
# otros— y de la excepción de `conservar_intento` que se leyó como excepción de la base: una
# condición que protege al caso completo y deja libre al vacío.
#
# Medido el 2026-10-25: `ejemplo-pacman` tiene 19 tareas cerradas, ninguna declara su test,
# 17 de 19 están fuera del alcance de todos los instrumentos que cruzan test contra
# implementación, y su plan validaba sin un aviso.
#
# Es AVISO y no error a propósito: convertirlo en rojo dejaría a pacman sin validar de un
# día para el otro, y un chequeo que muerde al material existente se apaga en una semana. Lo
# que no puede faltar es el CONTEO y la consecuencia: un aviso sin número es ruido.
# ERROR Y NO AVISO, pero sólo si queda trabajo por delante. Era aviso para no invalidar un
# plan terminado, y eso dejaba una asimetría absurda: declarar a medias es ROJO y no declarar
# NADA pasaba en verde, así que el camino más barato para que un plan validara era borrar la
# tabla. Con la tabla ausente, `escribir-tests.sh` no sabe qué archivo pedir y SALTEA la tarea;
# medido el 2026-11-29 en pacman: 16 de 19 tareas podían cerrar en verde sin su test propio.
# La condición de «pendientes» es lo que lo vuelve gratis hoy: un plan con todo hecho no tiene
# tests que escribir, y marcarlo sería un rojo que nadie puede limpiar.
_pendientes_sin_tabla = sorted(t for t in tareas if not tareas[t].get("hecha"))
if _pendientes_sin_tabla and not tests_plan:
    errores.append(
        f"ninguna de las {len(tareas)} tarea(s) declara su test en una «## Tests» con filas "
        f"| T01 | ruta | Clase |: escribir-tests.sh no sabe qué archivo pedir, y los chequeos "
        f"que cruzan test contra implementación —brazo nulo por archivo, aserciones que no "
        f"pueden fallar, contrato que el test obliga— no pueden auditar NINGUNA. "
        f"Quedan {len(_pendientes_sin_tabla)} pendiente(s): "
        f"{' '.join(_pendientes_sin_tabla[:6])}. La plantilla la trae: plantillas/PLAN.md")

# ── Los tests del plan contra la forma que declara el corredor del proyecto.
# Medido el 2026-12-21: con el corredor de unittest y un encargo en JavaScript, el plan pidió
# `tests/test_modelo.js` «clase TestModelo» y validó: nadie cruzaba la ruta del test contra lo
# que el corredor ejecuta. La primera tarea murió en punto muerto sin poder escribirse. La forma
# la declara el corredor (`--forma`), no se supone por la extensión. Un corredor que no la
# declara (proyectos de antes) no se cruza: no hay contra qué.
def _forma_del_corredor():
    cs = RAIZ / "scripts" / "correr-suite.sh"
    if not cs.exists():
        return None
    try:
        r = subprocess.run(["bash", str(cs), "--forma"], capture_output=True, text=True,
                           timeout=60, cwd=RAIZ)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode == 3:
        return "sin-declarar"
    # Un corredor VIEJO no conoce --forma y se saltea. Uno que la declara y no la puede contestar
    # no es viejo: está roto, y saltearlo era validar el plan sin mirar ninguna ruta (auditoría
    # del juez, 2026-12-21). Se distingue por el texto del corredor, no por el código de salida.
    declara = "--forma" in cs.read_text(errors="replace")
    campos = dict(l.split("=", 1) for l in r.stdout.splitlines() if "=" in l) if r.returncode == 0 else {}
    if campos.get("tests"):
        return campos
    if declara:
        return ("rota", f"sale {r.returncode}" + (f": {r.stderr.strip()[-160:]}" if r.stderr.strip() else "")
                + ("" if r.returncode else ", sin línea «tests=»"))
    return None

FORMA_TESTS = _forma_del_corredor() if tests_plan else None
if FORMA_TESTS == "sin-declarar":
    errores.append("el corredor de tests no está declarado (scripts/correr-suite.sh --forma sale 3): "
                   "sin corredor, ningún test del plan se puede correr. Lo declara "
                   "scripts/declarar-corredor.sh, antes de planificar")
elif isinstance(FORMA_TESTS, tuple):
    errores.append(f"scripts/correr-suite.sh --forma falló ({FORMA_TESTS[1]}): sin la forma del "
                   f"corredor no se puede saber si los tests del plan son los que corre. Lo arregla "
                   f"scripts/declarar-corredor.sh, que lo verifica")
elif FORMA_TESTS:
    # Sólo el PRIMERO: es el único que declarar-corredor.sh verifica con muestras. Un test del
    # plan en un patrón sin muestra quedaba aceptado sin que nadie probara que corre (G2 de Qwen).
    _patrones = FORMA_TESTS["tests"].split()[:1]
    _malos = sorted(f"{tid} `{ruta}`" for tid, (ruta, _c) in tests_plan.items()
                    if not any(fnmatch.fnmatch(ruta, pat) for pat in _patrones))
    if _malos:
        errores.append(f"{len(_malos)} test(s) del plan no siguen el patrón «{FORMA_TESTS['tests']}» "
                       f"que ejecuta el corredor del proyecto: {', '.join(_malos[:5])}. Un test que el "
                       f"corredor no ejecuta no juzga nada: renombralos con ese patrón, en la tabla de "
                       f"tests y en el enunciado de cada tarea")

if tests_plan:
    sin_test = sorted(set(tareas) - set(tests_plan))
    if sin_test:
        errores.append(f"tareas sin test declarado en la tabla de tests: {' '.join(sin_test)}"
                       " (escribir-tests.sh no sabe qué archivo pedir y las saltea)")
    sobran = sorted(set(tests_plan) - set(tareas))
    if sobran:
        errores.append(f"la tabla de tests nombra tareas que no están en la tabla de tareas:"
                       f" {' '.join(sobran)}")

    # Dos tareas con el mismo archivo de test se pisan: la segunda sobrescribe el test de
    # la primera, y el gate de la primera pasa a juzgar otra cosa.
    por_ruta = {}
    for tid, (ruta, _) in tests_plan.items():
        por_ruta.setdefault(ruta, []).append(tid)
    for ruta, ids in sorted(por_ruta.items()):
        if len(ids) > 1:
            # Genericidad m3, ola 1: T02a, T02b y T02c (una tarea partida) con el mismo test, y
            # este rojo repetido seis vueltas sin decir qué hacer. El camino: un archivo y una
            # clase por parte, en la tabla de tests y en el enunciado de cada una.
            # Una propuesta por parte salvo la primera, que conserva el suyo, y que no choque
            # con otro test ya declarado (G2 de Ultra).
            r = pathlib.PurePosixPath(ruta)
            ocupadas, propuestas = set(por_ruta), []
            for tid in sorted(ids)[1:]:
                # Antes del PRIMER punto o adelante de todo: `recetas.test.js` con el sello en el
                # medio (`recetas.test_t02.js`) ya no es un test para el corredor, y la vuelta
                # siguiente era un rojo por haber obedecido éste (2026-12-27, encargo en Node).
                base, punto, resto = r.name.partition(".")
                patron = FORMA_TESTS["tests"].split()[:1] if isinstance(FORMA_TESTS, dict) else []
                def libre(k):
                    sello = tid.lower() + (f"_{k}" if k > 1 else "")
                    opciones = [r.with_name(f"{base}_{sello}{punto}{resto}"), r.with_name(f"{sello}_{r.name}")]
                    return next((c for c in opciones if not patron or fnmatch.fnmatch(str(c), patron[0])),
                                opciones[0])
                k = 1
                while str(cand := libre(k)) in ocupadas:
                    k += 1
                ocupadas.add(str(cand))
                propuestas.append(f"«{cand}» para {tid}")
            errores.append(f"{' y '.join(sorted(ids))} declaran el mismo archivo de test "
                           f"«{ruta}»: el segundo pisa al primero. Dale a cada una su propio "
                           f"archivo y su clase —por ejemplo {', '.join(propuestas)}—, en la "
                           f"tabla de tests y en la sección «## Tests» de su enunciado")

    # Y la ruta que el archivo de tarea le muestra al agente.
    LINEA_TEST = re.compile(r"^(.*Archivo: )`([^`]+)`(, clase )`?([A-Za-z_]\w*)`?(\..*)$", re.M)
    for tid in sorted(set(tareas) & set(en_disco) & set(tests_plan)):
        arch = en_disco[tid][0]
        cuerpo = arch.read_text()
        m = LINEA_TEST.search(cuerpo)
        ruta_plan, clase_plan = tests_plan[tid]
        if not m:
            avisos.append(f"{arch.name} no nombra su archivo de test: el agente no sabe "
                          f"dónde está (el plan dice {ruta_plan})")
            continue
        if (m.group(2), m.group(4)) == (ruta_plan, clase_plan):
            continue
        if ARREGLAR:
            nueva = f"{m.group(1)}`{ruta_plan}`{m.group(3)}`{clase_plan}`{m.group(5)}"
            arch.write_text(cuerpo[:m.start()] + nueva + cuerpo[m.end():])
            print(f"  · arreglado: {arch.name} apuntaba a «{m.group(2)}», ahora a «{ruta_plan}»")
        else:
            errores.append(f"{arch.name} dice que su test es «{m.group(2)}::{m.group(4)}» y "
                           f"el plan dice «{ruta_plan}::{clase_plan}»")

# ── Las rutas que el cuerpo de la tarea nombra, contra su propio alcance.
# T03 declaraba `001_initial.sql` y su contrato le pedía además escribir
# `001_inicial_down.sql`: dos archivos, uno permitido, y encima escrito de dos maneras
# (`initial` / `inicial`), así que no había respuesta que cerrara. El agente hizo lo
# correcto —escribir la reversa que le pedían— y el chequeo de alcance lo reprobó por eso.
# Misma clase que «la tarea declara un intocable»: el plan pide lo que el gate prohíbe.
# Qué cuenta como ruta en el texto. `127.0.0.1` no lo es (la extensión empieza con
# dígito) y `Juego.fruta` tampoco (es un atributo). La lista de extensiones es cerrada a
# propósito: acá fallar abierto —no marcar— es el lado seguro, porque marcar de más
# convierte el chequeo en ruido y el ruido se ignora.
RUTA_EN_TEXTO = re.compile(r"`([A-Za-z0-9_][A-Za-z0-9_./-]*\.[A-Za-z][A-Za-z0-9]{0,4})`")
EXT_DE_ARCHIVO = {"py", "ts", "tsx", "js", "jsx", "sql", "md", "json", "scss", "css",
                  "html", "txt", "yml", "yaml", "sh", "toml", "cfg", "ini", "lock", "env"}
DEL_METODO = ("scripts/", "PLAN.md", "OBJETIVO.md", "AGENTS.md", "METODO.md", "HUMANO.md",
              "BITACORA.md", "DESCOMPOSICION.md", "OPENCODE.md", "PRUEBAS.md")


# Dónde puede estar un archivo que el enunciado CITA. El plan no siempre vive en la raíz del
# repo: el de `experimentos/plan-ajuste-20261210/` nombraba `experimentos/ta_brazo.sh` (ruta
# desde la raíz del repo) y `escribir-tests.sh` (nombre pelado de `scripts/escribir-tests.sh`)
# para decir «hacelo como hace éste», y mirando sólo junto al PLAN.md los dos daban «le pide
# escribir … nadie lo va a escribir». Un rojo falso: los archivos existían (U04, 2026-12-11).
def _el_repo():
    """Devuelve (raíz del repo, nombres pelados de los archivos trackeados), o (None, set())."""
    try:
        tope = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                              text=True, cwd=str(RAIZ), timeout=30).stdout.strip()
        if not tope:
            return None, set()
        nombres = subprocess.run(["git", "ls-files"], capture_output=True, text=True,
                                 cwd=tope, timeout=30).stdout.split()
    except Exception:
        return None, set()
    return pathlib.Path(tope), {n.rsplit("/", 1)[-1] for n in nombres}


_REPO = []


# Un verbo de creación junto a la ruta es un pedido de escribirla, no una cita: «Creá `gate.sh`
# en la raíz» con un homónimo trackeado en otro lado daba verde falso (revisión G2 de Codex).
CREA_JUNTO = r"(?:cre[aá]|escrib[ií]|agreg[aá]|gener[aá]|arm[aá])\w*\b[^\n`]{0,40}`?%s`?"


# Un archivo de DATOS que el código escribe al correr no es un archivo que el agente tenga que
# commitear: «si el ejecutor dice IMPOSIBLE, escribe `imposible: <motivo>` en `veredicto.txt`»
# describe una salida. Daba «nadie lo va a escribir» (plan de ajuste, T06). Acotado a lo mínimo,
# después de la revisión G2 de Codex («la tarea escribe `config/catalogo.json` y lo versiona»
# pasaba): sólo extensiones de datos, y sólo si en la MISMA oración de cada mención hay un verbo
# en tercera persona, una marca explícita de ejecución («si …», «cuando …», «al correr», «en cada
# corrida») y nada de entregarlo («versiona», «commitea», «entrega»), ni el imperativo con tilde
# con el que el plan le habla al agente («escribí», «creá», «generá»).
DATOS_DE_CORRIDA = {"txt", "log", "json", "jsonl", "csv"}
TERCERA = re.compile(r"\b(?:escribe|guarda|deja|genera|agrega|anota|vuelca)n?\b", re.I)
EJECUCION = re.compile(r"\b(?:si|cuando|mientras)\b|\bal (?:correr|ejecutar|terminar|fallar)\b|"
                       r"\ben cada (?:corrida|ejecución|vuelta)\b|\ben tiempo de ejecución\b", re.I)
ENTREGA = re.compile(r"\b(?:versiona|commitea|entrega|incluye en el repo)", re.I)
IMPERATIVO = re.compile(r"\b(?:escribí|creá|generá|agregá|armá|guardá|dejá)\b", re.I)


OMISION = re.compile(r"\b(?:default|por omisión|por defecto|predeterminad[oa])\b", re.I)


def es_valor_por_omision(r, pedido):
    """True si `r` es un archivo de datos que el pedido sólo nombra como valor por omisión de
    algo (una opción, una ruta configurable): el programa lo lee o lo crea al correr, y no hay
    tarea que lo tenga que escribir.

    Genericidad, 2026-12-13: el CLI de gastos decía «`--datos RUTA` (default: `gastos.json` en
    cwd)» y el validador lo leyó como un archivo que nadie escribe. El arquitecto gastó la vuelta
    entera en ese rojo falso y el plan quedó en punto muerto en las tres olas."""
    if r.rsplit(".", 1)[-1].lower() not in DATOS_DE_CORRIDA:
        return False
    oraciones = _oraciones_con(r, pedido)
    return bool(oraciones) and all(OMISION.search(o) and not IMPERATIVO.search(o)
                                   and not ENTREGA.search(o) for o in oraciones)


def _oraciones_con(r, pedido):
    """Las oraciones del pedido que nombran `r` entre backticks."""
    oraciones = []
    # El fin de oración es un punto seguido de espacio, un párrafo nuevo o un ítem de lista: el
    # punto de `cosa.py` no corta, y un salto de línea dentro de la oración tampoco («Cuando
    # falla,⏎ escribe `x.log`» es una sola; revisión G2). Límite declarado: una entrega con
    # condición («si termina, escribe `x.json` como catálogo inicial») pasa por exención.
    cortes = [0] + [m.end() for m in re.finditer(r"[.!?](?=\s|$)|\n\s*\n|\n(?=[ \t]*(?:[-*+][ \t]|[|#>]|\d+[.)][ \t]))",
                                                 pedido)] + [len(pedido)]
    for m in re.finditer(r"`%s`" % re.escape(r), pedido):
        ini = max(c for c in cortes if c <= m.start())
        fin = min(c for c in cortes if c >= m.end())
        oraciones.append(pedido[ini:fin])
    return oraciones


def se_escribe_al_correr(r, pedido):
    """True si `r` es un archivo de datos que el pedido describe como salida del código al correr."""
    if r.rsplit(".", 1)[-1].lower() not in DATOS_DE_CORRIDA:
        return False
    oraciones = _oraciones_con(r, pedido)
    return bool(oraciones) and all(TERCERA.search(o) and EJECUCION.search(o) and not
                                   ENTREGA.search(o) and not IMPERATIVO.search(o) for o in oraciones)


def ya_existe(r, pedido=""):
    """Devuelve True si `r` existe junto al plan, desde la raíz del repo o, si es un nombre
    pelado que el pedido no manda crear, como nombre de algún archivo trackeado del repo."""
    if (RAIZ / r).exists():
        return True
    if not _REPO:
        _REPO.append(_el_repo())
    tope, nombres = _REPO[0]
    if tope is None:
        return False
    if (tope / r).exists():
        return True
    if "/" in r or r not in nombres:
        return False
    return not re.search(CREA_JUNTO % re.escape(r), pedido, re.I)


for tid in sorted(set(tareas) & set(en_disco)):
    arch = en_disco[tid][0]
    cuerpo = arch.read_text()
    mm = re.search(r"^\*\*Archivos que podés tocar:\*\* *(.*)$", cuerpo, re.M)
    if not mm:
        continue
    alcance = [a.strip().strip("`") for a in re.split(r"[,\s]+", mm.group(1)) if a.strip()]
    if not alcance:
        continue
    del_plan = tests_plan.get(tid, ("", ""))[0]

    def en_alcance(r, alcance=alcance, del_plan=del_plan):
        if r == del_plan or r.startswith(DEL_METODO):
            return True
        # El nombre pelado es la abreviatura natural de una ruta del alcance: si algo
        # permitido termina en `/<nombre>`, el cuerpo lo está nombrando corto. Lo que esto
        # SÍ sigue atrapando es el nombre pelado con otra extensión —T07 pedía `Login.vue`
        # en un proyecto React cuyo alcance declara `Login.jsx`—, que es el caso real.
        if "/" not in r and any(a.endswith("/" + r) for a in alcance):
            return True
        return any(r == a or (a.endswith("/") and r.startswith(a)) for a in alcance)

    # Sólo las secciones que le PIDEN escribir algo. El objetivo y las notas pueden
    # nombrar archivos ajenos para dar contexto.
    pedido = "\n".join(re.findall(
        r"^## (?:Contrato|Criterio de terminado|Alcance)\s*\n(.*?)(?=^## |\Z)",
        cuerpo, re.M | re.S))
    def parece_archivo(r):
        return "/" in r or r.rsplit(".", 1)[-1].lower() in EXT_DE_ARCHIVO

    for r in sorted({r for r in RUTA_EN_TEXTO.findall(pedido)
                     if parece_archivo(r) and not en_alcance(r)}):
        # Si el archivo es de OTRA tarea, nombrarlo es una referencia legítima: así se
        # describe una interfaz. Lo que no puede pasar es que el cuerpo pida un archivo que
        # **ninguna tarea tiene asignado**: ése no lo va a escribir nadie, y si lo escribe
        # quien lo lee, el chequeo de alcance lo reprueba. Era el caso de T03.
        asignados = {a.strip().strip("`") for otro in tareas.values()
                     for a in re.split(r"[,\s]+", otro["archivos"]) if a.strip().strip("`")}
        # Y los tests que la TABLA DE TESTS del plan reparte: ésos también los escribe
        # alguien, aunque la columna «Archivos» de la tabla de tareas no los repita. Sin
        # esto, el único respaldo era que el archivo ya existiera, y eso hace que el
        # veredicto dependa del estado del disco en vez del plan.
        asignados |= {a for a, _c in tests_plan.values() if a}
        if cubierto(r, asignados):
            continue
        # Y un archivo que YA EXISTE no es un archivo que alguien tenga que escribir. El
        # chequeo usa la sección como aproximación a «te pido que lo escribas», que es
        # razonable pero no distingue «escribí esto» de «leé esto». La existencia ayuda: T26
        # tiene que nombrar `backend/tests/test_auth_backend.py` para decir «el patch se hace
        # así», y ese test está en el repo desde T04. El alcance lo sigue cuidando el paso 2
        # del gate, que reprueba tocar lo que no es tuyo.
        #
        # Pero la existencia sola hacía que el veredicto dependiera del DISCO y no del plan,
        # y eso bloqueaba la operación que el propio método ordena. Medido el 2026-10-25:
        # `reabrir.sh T04` saca el código de T04 —incluido ese test— y entonces la
        # referencia de LECTURA de T26 se convertía en un error de forma, el juez de
        # `reabrir.sh` revertía, y T04 no se podía reabrir. `coherencia.py` termina sus rojos
        # más graves con «hay que REABRIR TNN», así que el método ordenaba algo que él mismo
        # rechazaba, y por el orden de las operaciones y no por el plan. Lo de arriba —la
        # tabla de tests— lo resuelve sin mirar el disco.
        if ya_existe(r, pedido):
            continue
        if se_escribe_al_correr(r, pedido) or es_valor_por_omision(r, pedido):
            continue
        errores.append(f"{arch.name} le pide escribir «{r}», y no está en su alcance ni en "
                       f"el de ninguna otra tarea: nadie lo va a escribir")

# ── Plantillas sin completar, en el plan y en las tareas
def placeholders(cuerpo):
    # Fuera los bloques de código y el código en línea: `Promise<void>` y `<any>` son
    # genéricos de TypeScript, no plantillas sin completar.
    limpio = re.sub(r"```.*?```", "", cuerpo, flags=re.S)
    limpio = re.sub(r"`[^`\n]*`", "", limpio)
    return set(re.findall(r"<[a-záéíóúñ][^<>\n]{2,40}>", limpio))

# Un `<title>` que la tarea pide de verdad no se distingue de un marcador por su forma: el rojo
# dice la salida. Medido el 2026-12-27: cuatro etiquetas de un contrato web, dos vueltas seguidas.
COMO_SE_ESCRIBE = ("completalas; lo que sea texto literal —una etiqueta HTML— va entre comillas "
                   "invertidas: `<title>`")

# La línea de firma de G0 tiene <quién> y <fecha> a propósito: los completa la persona
# que aprueba, no el planificador. Su ausencia ya la cubre el aviso de «borrador».
texto_sin_firma = re.sub(r"^\*\*Estado del gate G0:\*\*.*$", "", texto, flags=re.M)
p = placeholders(texto_sin_firma)
if p:
    errores.append(f"{PLAN.name} tiene plantillas sin completar: {', '.join(sorted(p))}. "
                   f"{COMO_SE_ESCRIBE}")
for tid in sorted(set(tareas) & set(en_disco)):
    f = en_disco[tid][0]
    p = placeholders(f.read_text())
    if p:
        errores.append(f"{f.name} tiene plantillas sin completar: {', '.join(sorted(p))}. "
                       f"{COMO_SE_ESCRIBE}")

# ── Trabajo de código delegado en una persona
# Medido en la tanda 9 (ola 1, UU) y en el banco de arquitectos: el arquitecto aceptó la
# objeción «T06a rompe tests/test_vistas.py» y la «respondió» con «la persona mantenedora debe
# actualizar `tests/test_vistas.py` antes de T06a». En modo autónomo nadie la hace: T06a quedó
# roja en 20 de 20 corridas del banco, con diez arquitectos distintos. Acotado a lo que el método
# sí puede hacer, tests y código (`tests/`, `src/`, …): las pruebas de uso y la config del método
# son de la persona de verdad (EMPEZAR §3c), y delegarlas no es un defecto.
DELEGA = re.compile(r"\b(?:la|una|el)\s+(?:persona|humano|mantenedora?|responsable)\b[^.\n]{0,80}?"
                    r"\b(?:debe|tiene que|deberá|actualiza|corrige)\b", re.I)
RUTA_DE_CODIGO = re.compile(r"`((?:tests?|src|app|lib|backend|frontend)/[^`\s]+)`")
for linea in texto.splitlines():
    if DELEGA.search(linea):
        rutas_cod = RUTA_DE_CODIGO.findall(linea)
        if rutas_cod:
            errores.append(
                f"{PLAN.name} le deja a una persona cambiar {', '.join(sorted(set(rutas_cod)))}, y "
                f"en el método nadie lo hace antes de la tarea. Si es un test que el contrato "
                f"nuevo contradice, lo corrige el arquitecto de esa tarea cuando escribe sus "
                f"tests, anotándolo en «## Decisiones del arquitecto» (escribir-tests.sh lo "
                f"permite con los tests que declara la tabla de tests): decilo así en el "
                f"enunciado de la tarea. Si es código, es una tarea del plan")

# ── Una tarea PENDIENTE cuyo código ya está commiteado no puede cerrar
# El método es tests-first y su validador exige que el test FALLE al revertir la
# implementación del agente. Si la implementación ya está en HEAD, el agente no toca nada,
# no hay nada que revertir, y el paso no se puede evaluar. Pasó con backend/app/main.py:
# una corrida vieja lo integró con gate verde, la tarea se reabrió y se partió en tres, y
# el archivo quedó. El agente de turno leyó el archivo, vio la tarea hecha, y declaró haber
# escrito un test que nunca escribió.
#
# Es barato detectarlo acá: es la tabla del plan contra `git ls-files`. Lo caro es que lo
# descubra un agente a los veinte minutos y lo informe mal.
ARCHIVOS_DEL_ESQUELETO = {".gitignore", "PLAN.md", "FORMA.md", "AGENTS.md"}
try:
    _trackeados = set(subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, cwd=str(RAIZ),
        timeout=30).stdout.split())
except Exception:
    _trackeados = None
if _trackeados is None:
    avisos.append("⊘ no pude listar los archivos de git: no se pudo comprobar si alguna "
                  "tarea pendiente ya tiene su código commiteado")
else:
    # Un archivo que una tarea YA TERMINADA declara está explicado: la que viene lo
    # modifica, que es el caso normal. Sin esta exención el chequeo acusaba a las tres
    # tareas que tocan AdsList.jsx después de que T08 lo creara — un falso rojo que habría
    # frenado el plan entero, justo la clase de defecto que este chequeo vino a evitar.
    _de_tareas_hechas = set()
    # Y los archivos del proyecto que arma el MÉTODO (`armar_si_falta` en scripts/metodo): no
    # son código de ninguna tarea, y una que agrega una línea a `.gitignore` es el caso normal.
    # El 2026-12-22 (clasificados) el objetor pidió ignorar el archivo de datos, T01 sumó
    # `.gitignore`, este chequeo dijo «su código ya está commiteado» y el planificador, haciendo
    # caso al «o la tarea se marca hecha», la marcó hecha sin código: punto muerto. La lista la
    # cruza con el esqueleto real `test_validar_esqueleto.py`.
    _de_tareas_hechas.update(ARCHIVOS_DEL_ESQUELETO)
    for _t, _d in tareas.items():
        if _d.get("hecha"):
            _de_tareas_hechas.update(a.strip() for a in str(_d.get("archivos", "")).split(","))
    for tid, datos in sorted(tareas.items()):
        if datos.get("hecha"):
            continue
        ya = [a.strip() for a in str(datos.get("archivos", "")).split(",")
              if a.strip() and a.strip() in _trackeados
              and a.strip() not in _de_tareas_hechas]
        # `pruebas-de-uso/` es la aceptación de la persona (EMPEZAR.md §3c): ninguna tarea la
        # escribe ni la arregla. Tanda 14, ola 1: el arquitecto declaró una que contradecía el
        # encargo para corregirla, y el rojo de abajo le hablaba de tests-first; tres vueltas.
        ya = list(dict.fromkeys(ya))
        for a in [a for a in ya if a.startswith("pruebas-de-uso/")]:
            ya.remove(a)
            errores.append(
                f"{tid} declara {a}, y {a} es la aceptación de la persona: no la cambia una "
                f"tarea. Si contradice el encargo, sacalo de «Archivos que podés tocar» de la "
                f"tarea y de la tabla del plan, y anotalo para la persona en el checklist de G3 "
                f"(lo corrige ella)")
        if ya:
            errores.append(
                f"{tid} está pendiente pero su código ya está commiteado: "
                f"{', '.join(ya)}. Tests-first no puede cerrar así —no hay implementación "
                f"que revertir—. O se borra el archivo y se reconstruye, o la tarea se "
                f"marca hecha, pero SÓLO si ese archivo ya ES su trabajo terminado: si la "
                f"tarea todavía tiene que escribirlo, marcarla hecha hace que no corra nunca")

# ── El gate humano G3 tiene que estar ESCRITO en el plan, con preguntas cerradas.
#
# Es el único gate que mide lo que ningún comando puede medir, y el método ya lo dice en tres
# documentos: «tiene que estar escrita en el plan, con preguntas concretas y un responsable, o
# NO SE HACE» (METODO.md), «lo que no está en el plan, no lo construye nadie»
# (DESCOMPOSICION.md). Y la evidencia de qué pasa cuando falta está medida: el Pacman cerró 8
# tareas con 54 tests en verde y al jugarlo aparecieron cinco problemas en el primer minuto
# —teclas que se pierden, un solo fantasma, personajes que se atraviesan—, ninguno roto según
# los tests porque ninguno estaba en el plan.
#
# Hasta el 2026-10-27 NADIE verificaba esto. La plantilla traía la sección, `correr-plan.sh` y
# `correr-todo.sh` decían «las preguntas están en PLAN.md» —apuntando a preguntas que podían
# no existir— y `pre-deploy.sh` decía «corre después de G3» sin comprobar nada. Medido en ese
# momento: `ejemplo-pacman/PLAN.md`, el plan del proyecto que PROBÓ el hueco, no tiene la
# sección; `ejemplo-clasificados/PLAN.md` sí, con sus cinco preguntas y su responsable.
#
# Va como AVISO y no como ✗, y la ubicación la decide el precedente del propio método: la
# firma de G0 tampoco la exige el validador —acá es un aviso, «el plan sigue marcado como
# borrador»— la exige LA PUERTA, `correr-todo.sh`, antes de gastar una corrida. G3 es lo
# mismo: algo que pone una persona, no el arquitecto. El intento de exigirlo acá rompió 18
# fixtures de la suite —planes sintéticos escritos para medir otra cosa— y eso es la señal de
# que el chequeo estaba en el lugar equivocado, no de que los fixtures estén mal.
m_g3 = re.search(r"^#+ *G3\b[^\n]*prueba de uso[^\n]*$(.*?)(?=^#+ |\Z)", texto, re.M | re.S)
if not m_g3 or not re.findall(r"^\s*[-*] \[[ xX]\]", m_g3.group(1), re.M):
    avisos.append(f"{PLAN.name} no declara el gate humano G3 con preguntas cerradas. Es el "
                  f"único que mide lo que ningún comando mide, y sin él el proyecto termina "
                  f"verde y malo: el Pacman cerró con 54 tests en verde y cinco problemas en "
                  f"el primer minuto de juego. La plantilla lo trae (plantillas/PLAN.md), y "
                  f"`correr-todo.sh` no arranca sin él")

# ── El estado del gate G0 tiene que estar firmado por alguien, no por el agente
if re.search(r"\*\*Estado del gate G0:\*\*.*borrador", texto):
    avisos.append("el plan sigue marcado como «borrador»: G0 lo firma una persona")

# ── El segmento: el código del área que toca cada tarea (FORMA.md, regla 16)
# Tomado de la bitácora de un servidor de producción, donde cada tema es un proyecto con su
# código (`P-NETFLOW`, `P-WAZUH`) y con ese código se encuentra todo lo suyo: la carpeta, los
# pasos, los commits. Acá el código va en el enunciado y en el cuerpo de los commits de
# integración y de cierre (`Segmento: S-…`), así que `git log --grep "Segmento: S-X"` y un grep
# en `tareas/` traen todo lo de un área. El asunto de los commits NO cambia: «TNN: hecha» y
# «tests de TNN (arquitecto)» se comparan al pie de la letra en varios sitios.
#
# Es opcional para el plan entero, pero no a medias: si una tarea lo declara, lo declaran
# todas. Medido el 2026-11-29 con la tabla de tests: cuando declarar a medias era rojo y no
# declarar nada pasaba, el camino barato para validar era borrar. Por eso el resumen dice
# cuántos hay, y la falta de segmentos se informa como aviso.
SEGMENTO = re.compile(r"^\*\*Segmento:\*\* *(.*)$", re.M)
CODIGO_SEG = re.compile(r"^S-[A-Z0-9]+(?:-[A-Z0-9]+)*$")
segmentos, sin_segmento = {}, []
for tid in sorted(set(tareas) & set(en_disco)):
    f = en_disco[tid][0]
    decl = SEGMENTO.findall(f.read_text())
    if len(decl) > 1:
        errores.append(f"{f.name} declara «**Segmento:**» {len(decl)} veces: va una sola")
    if not decl:
        sin_segmento.append(tid); continue
    cod = decl[0].strip().strip("`")
    if not CODIGO_SEG.match(cod):
        errores.append(f"{f.name} declara el segmento «{cod}»: el código es «S-» y mayúsculas, "
                       f"números o guiones, como S-CATALOGO (FORMA.md, regla 16)")
        continue
    segmentos.setdefault(cod, []).append(tid)
if segmentos and sin_segmento:
    errores.append(f"{len(sin_segmento)} tarea(s) sin «**Segmento:**» ({', '.join(sin_segmento[:4])}"
                   f"{'...' if len(sin_segmento) > 4 else ''}) y otras con él: o todas, o ninguna "
                   f"(FORMA.md, regla 16)")
elif not segmentos and tareas:
    avisos.append("ninguna tarea declara «**Segmento:**»: sin el código del área no se puede "
                  "buscar lo de un área con un grep (FORMA.md, regla 16)")
if segmentos:
    print("  · segmentos: " + ", ".join(f"{c} ({len(t)})" for c, t in sorted(segmentos.items())))

if vacios:
    avisos.append(f"{len(vacios)} tarea(s) con **Prohibido tocar:** en blanco "
                  f"({', '.join(sorted(vacios)[:3])}{'...' if len(vacios) > 3 else ''}): el "
                  f"gate lee ese campo, conviene que diga «Ninguno» en vez de quedar vacío")

# ── El diseño, si el encargo declara una interfaz (FORMA.md, regla 17)
# Nadie decidía cómo se ve lo que el método genera, y el diseño lo inventaba el test de la
# tarea de estilos: en clasificados, `#333333` y `"Arial"`, que ningún contrato declara
# (experimentos/preregistro-diseno-visual.md). El plan lo declara por ROLES, una vez, y los
# tests verifican contra eso. La lista vive acá y la cruzan FORMA.md y la plantilla del plan.
ROLES_DE_DISENO = ("fondo", "superficie", "borde", "texto", "texto-secundario", "acento",
                   "foco", "peligro", "deshabilitado", "tipo", "espacio")
INTERFACES = ("web", "terminal", "canvas", "ninguna")
_encargo = RAIZ / os.environ.get("ENCARGO", "OBJETIVO.md")
# Un color literal: lo único de un valor de diseño que se puede rastrear sin juicio. Si el plan lo
# declara y el encargo no lo trae, lo inventó el planificador, que es el defecto de arriba con
# otro autor.
COLOR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch)\([^)]*\)")
_secciones_diseno = re.findall(r"^#{2,3}[ \t]*Diseño\b[^\n]*(?:\n|\Z)(.*?)(?=^#{1,3}[ \t]|\Z)",
                               texto, re.M | re.S | re.I)
if not _encargo.is_file():
    avisos.append(f"⊘ no encontré el encargo {_encargo.name}: no verifiqué el diseño del plan "
                  f"(FORMA.md, regla 17)")
else:
    _texto_encargo = _encargo.read_text()
    _decl = re.findall(r"^[ \t]*(?:[-*][ \t]+)?\*\*Interfaz:\*\*[ \t]*(.*?)[ \t\r]*$",
                       _texto_encargo, re.M)
    _valor = _decl[0].strip("` .") .lower() if len(_decl) == 1 else ""
    _interfaz = (re.match(r"[a-zñ]+", _valor) or [""])[0]
    if not _decl:
        avisos.append(f"⊘ {_encargo.name} no declara «**Interfaz:**» ({', '.join(INTERFACES)}): "
                      f"no verifiqué el diseño del plan (FORMA.md, regla 17)")
    elif len(_decl) > 1:
        errores.append(f"{_encargo.name} declara «**Interfaz:**» {len(_decl)} veces: va una sola "
                       f"(FORMA.md, regla 17)")
    elif "|" in _valor or _interfaz not in INTERFACES:
        errores.append(f"{_encargo.name} declara «**Interfaz:** {_decl[0].strip()}»: tiene que ser "
                       f"una de {', '.join(INTERFACES)}, elegida (FORMA.md, regla 17)")
    elif _interfaz == "ninguna":
        if _secciones_diseno:
            avisos.append(f"{_encargo.name} dice «Interfaz: ninguna» y {PLAN.name} trae «## Diseño»: "
                          f"sobra (FORMA.md, regla 17)")
    elif not _secciones_diseno:
        errores.append(f"{_encargo.name} declara «Interfaz: {_interfaz}» y {PLAN.name} no "
                       f"tiene «## Diseño»: sin eso el diseño lo inventa el test de la tarea de "
                       f"estilos. Un rol por línea —{', '.join(ROLES_DE_DISENO)}—, con el valor "
                       f"del encargo, «por omisión» o «no aplica» (FORMA.md, regla 17)")
    else:
        _lineas = re.findall(r"^[ \t]*[-*][ \t]+\**`?([A-Za-zñ-]+)`?\**[ \t]*:[ \t]*(.*?)[ \t\r]*$",
                             "\n".join(_secciones_diseno), re.M)
        _valores = {}
        for _r, _v in _lineas:
            _valores.setdefault(_r.lower(), _v)
        _faltan = [r for r in ROLES_DE_DISENO if r not in _valores]
        _vacios = [r for r in ROLES_DE_DISENO if r in _valores and not _valores[r].strip()]
        _en_encargo = {c.lower().replace(" ", "") for c in COLOR_LITERAL.findall(_texto_encargo)}
        _inventados = sorted({c for v in _valores.values() for c in COLOR_LITERAL.findall(v)
                              if c.lower().replace(" ", "") not in _en_encargo})
        if _faltan:
            errores.append(f"«## Diseño» de {PLAN.name} no declara {', '.join(_faltan)}: un rol por "
                           f"línea, «- rol: valor», con el valor del encargo, «por omisión» o "
                           f"«no aplica» (FORMA.md, regla 17)")
        if _vacios:
            errores.append(f"«## Diseño» de {PLAN.name} declara {', '.join(_vacios)} sin valor: va el "
                           f"del encargo, «por omisión» o «no aplica» (FORMA.md, regla 17)")
        if _inventados:
            errores.append(f"«## Diseño» de {PLAN.name} declara {', '.join(_inventados)}, que "
                           f"{_encargo.name} no trae: el valor sale del encargo o es «por "
                           f"omisión», no lo elige el plan (FORMA.md, regla 17)")
        if not (_faltan or _vacios or _inventados):
            print(f"  · diseño: {len(ROLES_DE_DISENO)} roles declarados para interfaz {_interfaz}")
            _por_omision = [r for r in ROLES_DE_DISENO if "omisi" in _valores[r].lower()]
            _abiertas = re.search(r"^## Decisiones abiertas[^\n]*\n(.*?)(?=^## |\Z)", texto, re.M | re.S)
            if _por_omision and not (_abiertas and re.search(r"diseño", _abiertas.group(1), re.I)):
                avisos.append(f"«## Diseño» deja {len(_por_omision)} rol(es) por omisión y «Decisiones "
                              f"abiertas» no lo anota: quien cierra el plan no se entera de que "
                              f"el aspecto no lo decidió nadie (FORMA.md, regla 17)")

for e in errores:
    print(f"  ✗ {e}")
for a in avisos:
    print(f"  · aviso: {a}")
if not errores and not avisos:
    print(f"  ✓ {len(tareas)} tareas, sin errores de forma")
elif not errores:
    print(f"  ✓ {len(tareas)} tareas, sin errores de forma ({len(avisos)} aviso/s)")

sys.exit(1 if errores else 0)
