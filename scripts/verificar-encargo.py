#!/usr/bin/env python3
"""¿El ENCARGO funciona? No «¿las tareas cerraron?».

    python3 $AGENTES/scripts/verificar-encargo.py
    python3 $AGENTES/scripts/verificar-encargo.py --exigir    # un ⊘ también es rojo
    python3 $AGENTES/scripts/verificar-encargo.py --solo-cobertura  # sin ejecutar pruebas

POR QUÉ EXISTE. El 2026-11-26 levantamos `ejemplo-clasificados` desde cero: 19 de 34 tareas
cerradas, 46 tests de backend y 27 de frontend en verde, `smoke.sh` en 0 — y el sitio
publicaba UNA ruta (`/salud`), el frontend no se podía ni construir («Could not resolve entry
module "index.html"»), y `App.jsx` entero era un `<h1>`. Nada de eso lo vio ninguno de los
1041 tests del método ni ninguno de los 73 del proyecto. Lo vio levantar el sitio y mirarlo.

Y ahí está el hueco, que es de nivel y no de cantidad: **el método verifica TAREAS.** Cada
tarea contra su propio test, cada test contra su propia reversión. Lo que nadie verifica es
el encargo, que es lo único que le importa a quien lo pidió. Agregar un chequeo por cada
defecto encontrado es una rueda de hámster: lo que corta la rueda es subir un nivel.

CÓMO, sin que el método sepa nada del stack. El encargo YA declara sus requisitos con clave
—es lo que `cobertura.py` usa para verificar que cada uno tenga al menos una tarea— y acá se
usa para lo otro: que cada uno tenga algo que lo EJERCITE contra el producto corriendo. El
método trae el corredor; el proyecto trae la prueba, en `pruebas-de-uso/<clave>.sh`. Es el
mismo seam que `scripts/entorno.sh` (los servicios) y `scripts/smoke.sh` (el arranque): el
método no sabe qué base de datos usa nadie, y tampoco sabe qué significa «login» acá.

LOS TRES VEREDICTOS, los de siempre:

    ✓  se ejercitó y pasó
    ✗  se ejercitó y falló
    ⊘  no hay con qué ejercitarlo

**El ⊘ es la mitad del valor.** Hoy «nadie probó `registro` nunca» y «`registro` funciona»
se imprimen igual —los dos como silencio— y es exactamente el defecto que el método persigue
en todas sus otras formas. Por omisión un ⊘ no es rojo, igual que el paso 8 del gate con la
suite reservada; `--exigir` lo vuelve rojo, para antes de desplegar.
"""
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _encargo

SOLO_COBERTURA = "--solo-cobertura" in sys.argv
# --calibrar: el brazo nulo de las pruebas de uso, ANTES de que exista el producto. La prueba la
# escribe el guía (un modelo), y hasta acá se ejecutaba recién al final: una prueba que pasa sin
# producto, o que se cae por una herramienta que esta máquina no tiene, daba su veredicto falso
# después de horas de corrida. Medido el 2026-12-26 manejando a `metodo` desde afuera: el guía
# escribió `python gastos.py …` en una máquina con `python3` y sin `python`, y dijo «ahora fallan
# todas» sin correrlas. --sin-producto: además exige que fallen (sólo antes de la primera tarea).
CALIBRAR = "--calibrar" in sys.argv
SIN_PRODUCTO = "--sin-producto" in sys.argv
EXIGIR = SOLO_COBERTURA or "--exigir" in sys.argv
BASE = pathlib.Path(os.environ.get("BASE", ".")).resolve()
ENCARGO = BASE / os.environ.get("ENCARGO", "OBJETIVO.md")
DIR_PRUEBAS = BASE / "pruebas-de-uso"
TOPE_S = int(os.environ.get("TOPE_PRUEBA_S", "120"))

if not ENCARGO.exists():
    print(f"  ✗ no existe {ENCARGO}")
    print("     El encargo lo escribe una persona, en sus palabras (HUMANO.md §1).")
    sys.exit(1)

texto = ENCARGO.read_text()
reqs = _encargo.requisitos(texto)
if not reqs:
    if not _encargo.tiene_seccion(texto):
        print(f"  ⊘ {ENCARGO.name} no declara «## Requisitos» con claves: no hay nada que")
        print("     verificar a nivel encargo. Sin esas claves, que el producto cumpla lo")
        print("     pedido queda entero en manos de quien lo pruebe a mano (G3).")
    else:
        print(f"  ⊘ la sección «## Requisitos» de {ENCARGO.name} no tiene claves entre backticks")
    sys.exit(1 if EXIGIR else 0)


def prueba_de(clave):
    """El archivo que ejercita esta clave, o None. Cualquiera de sus alternativas sirve."""
    if not DIR_PRUEBAS.is_dir():
        return None
    for nombre in _encargo.alternativas(clave):
        for cand in (DIR_PRUEBAS / f"{nombre}.sh", DIR_PRUEBAS / nombre / "prueba.sh"):
            if cand.is_file():
                return cand
    return None


# `bash: línea 3: X: command not found` (o «orden no encontrada») y `env: X: No such file or
# directory` (el shebang `#!/usr/bin/env X`): la herramienta X no está. El «No such file» suelto
# NO: `cat datos.json` sin el producto también lo imprime, y ésa es la falla esperada. Un `./gastos`
# que falta es el producto y no casa (el nombre no lleva /). Un `gastos` suelto que falta tampoco
# es el producto: el método no instala el programa en el PATH, así que la prueba lo llama por su
# ruta en el proyecto, y un nombre suelto que no está da rojo también al final.
# Y las formas de otros shells que una prueba puede invocar (G2 de Qwen): `sh: 1: X: not found`
# (dash, el /bin/sh de Debian, el de las recetas de make) y `zsh: command not found: X`.
FALTA_HERRAMIENTA = (
    re.compile(r"(?:^|: )([A-Za-z0-9_.+-]+): (?:command not found|orden no encontrada)\s*$", re.M),
    re.compile(r"^env: ([A-Za-z0-9_.+-]+): No such file or directory\s*$", re.M),
    re.compile(r"^\S+: \d+: ([A-Za-z0-9_.+-]+): not found\s*$", re.M),
    re.compile(r"^zsh: command not found: ([A-Za-z0-9_.+-]+)\s*$", re.M),
)


def parecidos(nombre):
    """Los comandos del PATH cuyo nombre empieza como el que falta: `python` → python3, python3.12.
    Es la pista para corregir la prueba sin adivinar qué hay instalado."""
    vistos = set()
    for d in os.environ.get("PATH", "").split(os.pathsep):
        try:
            for f in os.listdir(d or "."):
                if f.startswith(nombre) and f != nombre and os.access(os.path.join(d, f), os.X_OK) \
                        and not f.endswith("-config"):
                    vistos.add(f)
        except OSError:
            continue
    return sorted(vistos, key=lambda f: (len(f), f))[:4]


def herramientas_faltantes(salida):
    """Los comandos sueltos que la prueba llamó y esta máquina no tiene."""
    faltan = []
    for nombre in [n for patron in FALTA_HERRAMIENTA for n in patron.findall(salida)]:
        if nombre not in faltan:
            faltan.append(nombre)
    return faltan


def calibrar():
    """Corre cada prueba de uso como su brazo nulo; devuelve el código de salida."""
    malas, buenas = [], 0
    for clave, _resto in reqs:
        nombre = _encargo.alternativas(clave)[0]
        prueba = prueba_de(clave)
        if prueba is None:
            # Un ⊘ y no un ✗: la falta de prueba la informa la verificación del final, y frenar
            # acá a un proyecto que nunca las tuvo sería una regresión.
            print(f"  ⊘ {nombre:12} ninguna prueba de uso en pruebas-de-uso/")
            continue
        # stdin cerrado: una prueba que pregunta algo se colgaba hasta el tope y se comía lo que
        # se tipeara en la terminal. Y bytes que no son UTF-8 no tumban al calibrador (G2 de Qwen).
        try:
            r = subprocess.run(["bash", str(prueba)], cwd=str(BASE), timeout=TOPE_S,
                               capture_output=True, text=True, errors="replace",
                               stdin=subprocess.DEVNULL)
            salida = (r.stdout.strip() + "\n" + r.stderr.strip()).strip()
        except subprocess.TimeoutExpired:
            malas.append(clave)
            print(f"  ✗ {nombre:12} la prueba no terminó en {TOPE_S}s")
            continue
        primera = next((l for l in salida.splitlines() if l.strip()), "")
        # Sólo si la prueba falló: una que sondea una herramienta opcional y sigue no es rota.
        faltan = herramientas_faltantes(salida) if r.returncode else []
        if faltan:
            malas.append(clave)
            print(f"  ✗ {nombre:12} usa {', '.join(f'`{f}`' for f in faltan)}, que no está en esta máquina:")
            print("       con el producto terminado también daría rojo. Usá un comando que esté")
            print("       instalado (y el mismo en el contrato de uso del encargo); si es el")
            print("       programa mismo, llamalo por su ruta en el proyecto: nadie lo instala.")
            for f in faltan:
                hay = parecidos(f)
                if hay:
                    print(f"       En esta máquina, en lugar de `{f}`, hay: {', '.join(hay)}")
        elif r.returncode == 0 and SIN_PRODUCTO:
            malas.append(clave)
            print(f"  ✗ {nombre:12} pasa sin el producto: no distingue si el requisito anda")
            print(f"       {primera[:90]}")
        else:
            buenas += 1
            estado = "falla sin el producto" if r.returncode else "pasa"
            print(f"  ✓ {nombre:12} {estado} (rc {r.returncode}): {primera[:70]}")
    print()
    print(f"  calibración: {buenas} de {len(reqs)} prueba(s) de uso sanas")
    return 1 if malas else 0


if CALIBRAR:
    sys.exit(calibrar())

def huella():
    """Tamaño y fecha de cada archivo del proyecto, salvo `.git`: para ver qué tocó una prueba."""
    h = {}
    for raiz, dirs, archivos in os.walk(BASE):
        dirs[:] = [d for d in dirs if d != ".git"]
        for a in archivos:
            ruta = os.path.join(raiz, a)
            try:
                st = os.stat(ruta)
            except OSError:
                continue
            h[os.path.relpath(ruta, BASE)] = (st.st_size, st.st_mtime_ns)
    return h


def cambiaron(antes, despues):
    """Los archivos que aparecieron, desaparecieron o cambiaron de contenido entre dos huellas.

    Con el mismo tamaño se compara el contenido contra la copia de `antes` (G2 de Qwen: un archivo
    reescrito igual no es estado); por eso `antes` guarda los bytes de los archivos chicos."""
    salida = []
    for r in sorted(set(antes) | set(despues)):
        a, d = antes.get(r), despues.get(r)
        if a and d and a[:2] == d[:2]:
            continue
        if a and d and a[0] == d[0] and len(a) > 2:
            try:
                if (BASE / r).read_bytes() == a[2]:
                    continue
            except OSError:
                pass
        salida.append(r)
    return salida


def con_contenido(h, tope=1 << 20):
    """La misma huella con los bytes de cada archivo de hasta `tope` bytes, para `cambiaron`."""
    for r, (tam, mt) in list(h.items()):
        if tam <= tope:
            try:
                h[r] = (tam, mt, (BASE / r).read_bytes())
            except OSError:
                pass
    return h


def correr(prueba):
    """Corre una prueba de uso contra el producto: (rc, salida), o None si no terminó a tiempo."""
    try:
        r = subprocess.run(["bash", str(prueba)], cwd=str(BASE), timeout=TOPE_S,
                           capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None
    return r.returncode, (r.stdout + r.stderr).strip()


verdes, rojos, vacuos, a_correr = [], [], [], []
for clave, _resto in reqs:
    nombre = _encargo.alternativas(clave)[0]
    prueba = prueba_de(clave)
    if prueba is None:
        vacuos.append(clave)
        print(f"  ⊘ {nombre:12} ninguna prueba de uso declarada en pruebas-de-uso/")
        continue
    if SOLO_COBERTURA:
        print(f"  ✓ {nombre:12} {prueba.relative_to(BASE)}")
        continue
    a_correr.append((clave, nombre, prueba))

primeras = {}
for clave, nombre, prueba in a_correr:
    res = primeras[clave] = correr(prueba)
    if res is None:
        rojos.append(clave)
        print(f"  ✗ {nombre:12} la prueba no terminó en {TOPE_S}s: no hay veredicto")
        print(f"       {prueba.relative_to(BASE)} · subí TOPE_PRUEBA_S si de verdad tarda")
        continue
    rc, salida = res
    primera = next((l for l in salida.splitlines() if l.strip()), "")
    if rc == 0:
        verdes.append(clave)
        print(f"  ✓ {nombre:12} {primera[:84]}")
    else:
        rojos.append(clave)
        print(f"  ✗ {nombre:12} {primera[:84]}")
        for l in salida.splitlines()[1:6]:
            print(f"       {l[:96]}")

# Una prueba de uso tiene que dar lo mismo si se corre dos veces seguidas. Medido el 2026-12-26
# manejando a `metodo` desde afuera: la prueba hacía `cd` a un temporal creyendo que así se
# aislaba, y el programa guardaba sus datos en el proyecto (el contrato lo pedía así): el total
# que la prueba esperaba valía sólo la primera vez, y con un archivo que dejara cualquier corrida
# anterior daba ✗ con el producto bien. Se corren TODAS de nuevo, en el mismo orden, para ver
# también la que ensucia a la siguiente. Los archivos que cambian en la segunda vuelta son el
# estado que las pruebas comparten: lo generado (bytecode, cachés) casi siempre ya quedó hecho en
# la primera, y un archivo reescrito con el mismo contenido no cuenta. Límites (G2 de Qwen): sólo
# se mira el código de salida, no si la salida fue la misma (fechas y temporales la cambian); lo
# que se escribe fuera del proyecto no se ve; un límite que se rompe en la tercera vuelta, tampoco.
if not SOLO_COBERTURA and verdes:
    antes = con_contenido(huella())
    segundas = {clave: correr(prueba) for clave, _n, prueba in a_correr
                if primeras.get(clave) is not None}
    despues = huella()
    tocados = cambiaron(antes, despues)
    no_repetibles = []
    for clave, nombre, prueba in a_correr:
        if clave not in verdes:
            continue
        res = segundas.get(clave)
        if res is not None and res[0] == 0:
            continue
        verdes.remove(clave)
        rojos.append(clave)
        no_repetibles.append(clave)
        lineas = [] if res is None else [l.strip() for l in res[1].splitlines() if l.strip()]
        motivo = (f"no terminó en {TOPE_S}s" if res is None else
                  next((l for l in lineas if l.startswith("✗")), lineas[0] if lineas else
                       f"rc {res[0]}"))
        print(f"  ✗ {nombre:12} no es repetible: pasó y, corrida otra vez, falló: {motivo[:60]}")
        print("       O deja estado (lo que guarda va a su temporal; si el contrato no dice cómo")
        print("       elegir dónde, que lo diga), o depende de algo de afuera que no se repite")
        print("       (un puerto que queda tomado, el reloj, el azar).")
    if tocados:
        resto = f" (y {len(tocados) - 5} más)" if len(tocados) > 5 else ""
        print(f"  {'✗' if no_repetibles else '⚠'} cambiaron en el proyecto mientras las pruebas "
              f"corrían de nuevo (entre todas):")
        print(f"       {', '.join(tocados[:5])}{resto}")
        if not no_repetibles:
            print("       Pasaron igual las dos veces: si eso es estado que guardan, ninguna lo mira.")

if SOLO_COBERTURA:
    sys.exit(1 if vacuos else 0)

print()
print(f"  {len(verdes)} de {len(reqs)} requisito(s) del encargo se ejercitaron y pasaron.")
if vacuos:
    # El ⊘ dicho con todas las letras. Un verde que no distingue «pasó» de «nadie lo probó»
    # es el veredicto vacío que este método persigue, y acá sería el más caro de todos:
    # el encargo es lo único que le importa a quien lo pidió.
    print(f"  ⊘ {len(vacuos)} NUNCA se ejercitaron: {', '.join(vacuos)}")
    print("     Este verde NO dice que el encargo esté cumplido: dice que no se preguntó.")
    print("     Cada clave se ejercita con un pruebas-de-uso/<clave>.sh que salga 0 o 1")
    print("     contra el producto corriendo. Lo escribe el proyecto: el método no sabe qué")
    print("     significa esta clave acá.")
if rojos:
    print(f"  ✗ {len(rojos)} falló/fallaron: {', '.join(rojos)}")

sys.exit(1 if rojos or (vacuos and EXIGIR) else 0)
