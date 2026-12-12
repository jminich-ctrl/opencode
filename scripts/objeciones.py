#!/usr/bin/env python3
"""Las objeciones de G0 y sus respuestas (METODO.md §G0, «El plan lo ataca otra familia»).

Un revisor de otra familia ataca el plan antes de producir y deja hasta cinco objeciones en
`OBJECIONES-G0.md`. Son INSUMO para el arquitecto, no un veredicto: el arquitecto acepta o
descarta cada una con su motivo. Se exige que ninguna quede sin respuesta, y que si aceptó alguna
el plan haya cambiado.

Uso:
    objeciones.py armar <salida-del-objetor> <OBJECIONES-G0.md> <motor>
        Escribe el archivo con las objeciones, una respuesta «pendiente» por cada una y la huella
        del plan de ese momento. Sale 0 si quedó armado; 2 si la salida no sirve (ninguna
        objeción con la forma pedida, números repetidos, o una objeción sin «Por qué importa» o
        sin «Cambio»): el objetor se informa como que no corrió, nunca como un filtro.
    objeciones.py respuestas <OBJECIONES-G0.md>
        Imprime un «✗ …» por cada problema y sale 1 si hay alguno; 0 si están todas respondidas.
        Respuesta válida, en la sección de respuestas: «N. acepto: <qué cambió>» o
        «N. descarto: <por qué>», con un motivo de al menos tres palabras.

Medido el 2026-12-11 (`experimentos/g0-adversarial-20261211/`): sobre el plan de la tanda 5, GPT
marcó el defecto que costó tres olas en 3/3 corridas y no lo marcó en el control arreglado
(0/3), y además encontró tres defectos reales que el G0 automático dejó pasar.
"""
import hashlib
import pathlib
import re
import sys

# «1. Problema: …», «1) **Problema:** …», «### 1. Problema», «**1. Problema:**».
OBJECION = re.compile(r"^\s*(?:>\s*)?(?:#+\s*)?\**\s*(\d+)\s*[.)]\s*\**\s*Problema\b", re.IGNORECASE)
# El motivo puede faltar: «1. acepto:» vacío tiene que VERSE como respuesta (inválida) y no
# desaparecer (revisión G2, 4ª vuelta).
RESPUESTA = re.compile(r"^\s*(\d+)\s*[.)]\s*(acepto|descarto)\b\s*:?\s*(.*?)\s*$", re.IGNORECASE)
SECCION_OBJECIONES = "## Objeciones"
SECCION_RESPUESTAS = "## Respuestas del arquitecto"
HUELLA = re.compile(r"^<!-- huella-plan: ([0-9a-f]{64}) -->$", re.M)
# Los números que armó el objetor, fijados al armar: borrar una objeción del cuerpo no la
# responde (revisión G2, 3ª vuelta).
NUMEROS = re.compile(r"^<!-- objeciones: ([\d,]+) -->$", re.M)


def campo(nombre, texto):
    """True si `texto` tiene «nombre:» con algo en la MISMA línea (no el campo de abajo).

    Con al menos una letra o un dígito en esa línea, o un fragmento de código no vacío:
    «Cambio: `PLAN.md`…» y «Cambio: `>=`» valen; «Cambio: ...» no (revisión G2, 5ª y 6ª vuelta)."""
    return re.search(r"%s[ \t*]*:[^\n]*?(?:[^\W_]|`[^`\s][^`\n]*`)" % nombre, texto, re.I) is not None
MAXIMO = 5
PALABRAS = 3


def huella_del_plan(base):
    """sha256 de PLAN.md y de cada tareas/*.md (nombre y contenido), en orden."""
    h = hashlib.sha256()
    base = pathlib.Path(base)
    for p in [base / "PLAN.md"] + sorted((base / "tareas").glob("*.md")):
        if p.is_file():
            h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def bloques(texto):
    """[(número, texto del bloque)] de cada objeción, en orden."""
    lineas, salida, actual = texto.splitlines(), [], None
    for linea in lineas:
        m = OBJECION.match(linea)
        if m:
            actual = [int(m.group(1)), [linea]]
            salida.append(actual)
        elif actual:
            actual[1].append(linea)
    return [(n, "\n".join(ls)) for n, ls in salida]


def seccion(texto, titulo, siguiente=None):
    """El texto bajo la línea exacta `titulo` hasta la línea exacta `siguiente` (o el final)."""
    m = re.search(r"^%s\s*$" % re.escape(titulo), texto, re.M)
    if not m:
        return None
    resto = texto[m.end():]
    if siguiente:
        f = re.search(r"^%s\s*$" % re.escape(siguiente), resto, re.M)
        if f:
            resto = resto[:f.start()]
    return resto


def armar(salida, destino, motor):
    """Escribe OBJECIONES-G0.md; devuelve 0 si quedó armado, 2 si la salida no sirve."""
    with open(salida, encoding="utf-8", errors="replace") as f:
        texto = f.read().strip()
    # Un título de sección dentro del texto del objetor movería el corte de las secciones: con
    # «## Respuestas del arquitecto» adentro, sus líneas contarían como respuestas (revisión G2).
    # `[ \t]*` y no `\s*`: con re.M, `\s*` se come el salto de una línea en blanco anterior y
    # el «> » quedaba en la línea vacía, con el título intacto abajo (revisión G2).
    texto = re.sub(r"^([ \t]*#+[ \t])", r"> \1", texto, flags=re.M)
    bs = bloques(texto)
    if not bs:
        print("⊘ el objetor no devolvió ninguna objeción con la forma «N. Problema: …»")
        return 2
    numeros = [n for n, _ in bs]
    if len(set(numeros)) != len(numeros):
        print(f"⊘ el objetor repitió números de objeción ({numeros}): no se puede responder una por una")
        return 2
    if len(bs) > MAXIMO:
        print(f"· el objetor devolvió {len(bs)} objeciones; quedan las {MAXIMO} primeras")
        bs = bs[:MAXIMO]
    # Con texto después de los dos puntos: «Cambio:» vacío no es un cambio.
    # «Problema» en SU línea, la primera del bloque: en otro campo puede decir «Problema: …».
    incompletas = [n for n, b in bs if not campo(r"\bProblema", b.split("\n", 1)[0])
                   or not campo(r"Por qu[eé] importa", b)
                   or not campo(r"\bCambio", b)]
    if incompletas:
        print(f"⊘ objeción/es sin «Por qué importa» o sin «Cambio» con contenido: {incompletas}")
        return 2
    base = pathlib.Path(destino).resolve().parent
    with open(destino, "w", encoding="utf-8") as f:
        f.write(f"# Objeciones de G0\n\nObjetor: {motor}. Son insumo para el arquitecto, no un veredicto:\n"
                "cada una se acepta (y se aplica al plan) o se descarta, con su motivo.\n\n"
                f"<!-- huella-plan: {huella_del_plan(base)} -->\n"
                f"<!-- objeciones: {','.join(str(n) for n, _ in bs)} -->\n\n"
                f"{SECCION_OBJECIONES}\n\n" + "\n\n".join(b for _, b in bs) +
                f"\n\n{SECCION_RESPUESTAS}\n\n")
        for n, _ in bs:
            f.write(f"{n}. pendiente\n")
    print(f"✓ {len(bs)} objeción/es en {destino}")
    return 0


def respuestas(archivo):
    """Imprime los problemas de las respuestas; devuelve 1 si hay alguno, 0 si no."""
    try:
        texto = pathlib.Path(archivo).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"✗ no pude leer {archivo}: {e}")
        return 1
    objeciones = seccion(texto, SECCION_OBJECIONES, SECCION_RESPUESTAS)
    resp = seccion(texto, SECCION_RESPUESTAS)
    if objeciones is None or resp is None:
        print(f"✗ {archivo} no tiene las secciones «{SECCION_OBJECIONES}» y «{SECCION_RESPUESTAS}»")
        return 1
    numeros = [n for n, _ in bloques(objeciones)]
    if not numeros:
        print(f"✗ {archivo} no tiene objeciones con la forma «N. Problema: …»")
        return 1
    fijados = NUMEROS.search(texto)
    if not fijados or sorted(int(x) for x in fijados.group(1).split(",")) != sorted(numeros):
        print(f"✗ las objeciones de {archivo} no son las que dejó el objetor "
              f"({fijados.group(1) if fijados else 'sin la línea «<!-- objeciones: … -->»'} contra "
              f"{','.join(map(str, numeros))}): se responden, no se borran ni se agregan")
        return 1
    dadas, vistas, problemas = {}, set(), 0
    for linea in resp.splitlines():
        m = RESPUESTA.match(linea)
        if not m or int(m.group(1)) not in numeros:
            continue
        n, veredicto = int(m.group(1)), m.group(2).lower()
        # Una sola línea por objeción, válida o no: con dos, ¿cuál vale? (revisión G2).
        if n in vistas:
            problemas += 1
            print(f"✗ la objeción {n} tiene más de una respuesta: dejá una sola")
        vistas.add(n)
        # Tres palabras DISTINTAS: «bla bla blabla» no es un motivo (revisión G2). No mide si el
        # motivo es bueno —eso lo lee quien firma G0—, sólo que haya uno.
        if len({w.lower() for w in re.findall(r"[^\W\d_]{2,}", m.group(3))}) >= PALABRAS:
            dadas[n] = veredicto
    for n in numeros:
        if n not in dadas:
            problemas += 1
            print(f"✗ la objeción {n} de OBJECIONES-G0.md no tiene respuesta: escribí en «{SECCION_RESPUESTAS}» "
                  f"«{n}. acepto: <qué cambiaste en el plan>» o «{n}. descarto: <por qué no aplica>»")
    aceptadas = sum(1 for v in dadas.values() if v == "acepto")
    h = HUELLA.search(texto)
    if not h:
        problemas += 1
        print("✗ OBJECIONES-G0.md perdió la línea «<!-- huella-plan: … -->»: sin ella no se puede ver "
              "si lo aceptado cambió el plan. Volvé a armarlo (borralo y corré planificar.sh)")
    # Limitación declarada: esto ve que el plan CAMBIÓ, no que cambió en lo que la objeción pedía.
    elif aceptadas and h.group(1) == huella_del_plan(pathlib.Path(archivo).resolve().parent):
        problemas += 1
        print(f"✗ OBJECIONES-G0.md acepta {aceptadas} objeción/es y ni PLAN.md ni las tareas cambiaron: "
              "aplicá lo que aceptaste, o descartalo con su motivo")
    if not problemas:
        print(f"✓ {len(numeros)} objeción/es respondidas: {aceptadas} aceptada/s, "
              f"{len(numeros) - aceptadas} descartada/s")
    return 1 if problemas else 0


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "armar":
        sys.exit(armar(sys.argv[2], sys.argv[3], sys.argv[4]))
    if len(sys.argv) == 3 and sys.argv[1] == "respuestas":
        sys.exit(respuestas(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
