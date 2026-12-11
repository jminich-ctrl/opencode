#!/usr/bin/env python3
"""Las objeciones de G0 y sus respuestas (METODO.md §G0, «El plan lo ataca otra familia»).

Un revisor de otra familia ataca el plan antes de producir y deja hasta cinco objeciones en
`OBJECIONES-G0.md`. Son INSUMO para el arquitecto, no un veredicto: el arquitecto acepta o
descarta cada una con su motivo. Lo único que se exige es que ninguna quede sin respuesta.

Uso:
    objeciones.py armar <salida-del-objetor> <OBJECIONES-G0.md> <motor>
        Escribe el archivo con las objeciones y una respuesta «pendiente» por cada una.
        Sale 0 si encontró al menos una objeción; 2 si la salida no trae ninguna con la forma
        pedida (el objetor no dijo nada útil, o no corrió).
    objeciones.py respuestas <OBJECIONES-G0.md>
        Imprime un «✗ …» por cada objeción sin respuesta válida y sale 1 si hay alguna; 0 si
        todas están respondidas. Respuesta válida: «N. acepto: <qué cambió>» o
        «N. descarto: <por qué>», con al menos diez caracteres de motivo.

Medido el 2026-12-11 (`experimentos/g0-adversarial-20261211/`): sobre el plan de la tanda 5, GPT
marcó el defecto que costó tres olas en 3/3 corridas y no lo marcó en el control arreglado
(0/3), y además encontró tres defectos reales que el G0 automático dejó pasar.
"""
import re
import sys

# «1. Problema: …», «1. **Problema:** …», «**1. Problema:**». El número es el de la objeción.
OBJECION = re.compile(r"^\s*\**\s*(\d+)\.\s*\**\s*Problema\b", re.IGNORECASE)
RESPUESTA = re.compile(r"^\s*(\d+)\.\s*(acepto|descarto)\s*:\s*(.+?)\s*$", re.IGNORECASE)
MINIMO = 10
TITULO_RESPUESTAS = "## Respuestas del arquitecto"


def numeros_de_objeciones(texto):
    """Los números de las objeciones del texto, en orden y sin repetir."""
    vistos = []
    for linea in texto.splitlines():
        m = OBJECION.match(linea)
        if m and int(m.group(1)) not in vistos:
            vistos.append(int(m.group(1)))
    return vistos


def armar(salida, destino, motor):
    """Escribe OBJECIONES-G0.md con la salida del objetor y una respuesta pendiente por objeción."""
    with open(salida, encoding="utf-8") as f:
        texto = f.read().strip()
    numeros = numeros_de_objeciones(texto)
    if not numeros:
        print("⊘ el objetor no devolvió ninguna objeción con la forma «N. Problema: …»")
        return 2
    with open(destino, "w", encoding="utf-8") as f:
        f.write(f"# Objeciones de G0\n\nObjetor: {motor}. Son insumo para el arquitecto, no un veredicto:\n"
                "cada una se acepta (y se aplica al plan) o se descarta, con su motivo.\n\n"
                f"## Objeciones\n\n{texto}\n\n{TITULO_RESPUESTAS}\n\n")
        for n in numeros:
            f.write(f"{n}. pendiente\n")
    print(f"✓ {len(numeros)} objeción/es en {destino}")
    return 0


def respuestas(archivo):
    """Imprime las objeciones sin respuesta válida; devuelve 1 si hay alguna, 0 si no."""
    with open(archivo, encoding="utf-8") as f:
        texto = f.read()
    if TITULO_RESPUESTAS not in texto:
        print(f"✗ {archivo} no tiene la sección «{TITULO_RESPUESTAS}»")
        return 1
    objeciones, resp = texto.split(TITULO_RESPUESTAS, 1)
    numeros = numeros_de_objeciones(objeciones)
    if not numeros:
        print(f"✗ {archivo} no tiene objeciones con la forma «N. Problema: …»")
        return 1
    dadas = {}
    for linea in resp.splitlines():
        m = RESPUESTA.match(linea)
        if m and len(m.group(3)) >= MINIMO:
            dadas[int(m.group(1))] = m.group(2).lower()
    faltan = [n for n in numeros if n not in dadas]
    for n in faltan:
        print(f"✗ la objeción {n} de OBJECIONES-G0.md no tiene respuesta: escribí en «{TITULO_RESPUESTAS}» "
              f"«{n}. acepto: <qué cambiaste en el plan>» o «{n}. descarto: <por qué no aplica>»")
    if not faltan:
        aceptadas = sum(1 for v in dadas.values() if v == "acepto")
        print(f"✓ {len(numeros)} objeción/es respondidas: {aceptadas} aceptada/s, "
              f"{len(numeros) - aceptadas} descartada/s")
    return 1 if faltan else 0


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "armar":
        sys.exit(armar(sys.argv[2], sys.argv[3], sys.argv[4]))
    if len(sys.argv) == 3 and sys.argv[1] == "respuestas":
        sys.exit(respuestas(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
