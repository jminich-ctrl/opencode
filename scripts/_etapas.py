#!/usr/bin/env python3
"""Deduce las etapas de un PLAN.md a partir de la tabla de tareas y sus dependencias.

Imprime una etapa por línea: las tareas que se pueden lanzar juntas, separadas por espacio.

Dos reglas, las mismas que el método pide a mano:
  1. una tarea espera a sus dependencias;
  2. dos tareas que escriben el mismo archivo NO van en la misma etapa, aunque sus
     dependencias lo permitan (es el error más común al paralelizar).
"""
import os
import re
import sys
from collections import OrderedDict

# El directorio de este script, para que `_grafo` se encuentre igual corra desde donde corra:
# estos scripts se invocan con `python3 "$AQUI/_etapas.py"` desde el directorio del PROYECTO.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _grafo import un_ciclo
from _arquitectura_motor import censo_de_la_tabla

texto = open(os.environ.get("PLAN", "PLAN.md")).read()

# El parseo de la tabla vive en `_arquitectura_motor.censo_de_la_tabla`: es el UNICO censo
# de la tabla del plan, y lo importan tambien los jueces. Estaba aca, y `coherencia.py` no
# lo tenia: por eso los dos jueces de G0 contaban distinto y el lazo no podia cerrar.
tareas = censo_de_la_tabla(texto)

# EL CENSO de la tabla: quien existe y quien esta pendiente. Un solo modo que contesta las
# dos preguntas, para que quien declara etapas a mano pueda cruzar su cobertura sin inventar
# un segundo parser de la tabla. Un censo mas es exactamente el defecto que este repo
# persigue: `correr-plan.sh` PREGUNTA, no vuelve a parsear.
if "--censo" in sys.argv:
    for _tid, _t in tareas.items():
        print(_tid, "hecha" if _t["hecha"] else "pendiente")
    sys.exit(0 if tareas else 2)

if not tareas:
    # No hay tabla de tareas que leer: es un problema del plan, y quien nos llama tiene
    # que poder distinguirlo de "el plan está terminado".
    sys.exit(2)

# Una tarea sin archivos detectados es invisible para la regla del choque: puede salir
# en paralelo con otra que escribe lo mismo. No es un error del plan necesariamente —una
# tarea puede no declarar archivos— pero es la única forma de enterarse de que la regla
# no se está aplicando. Nos pasó: el plan listaba los archivos sin backticks, este script
# no los veía, y dos tareas sobre el mismo archivo quedaron en la misma etapa.
sin_archivos = [k for k, v in tareas.items() if not v["archivos"]]
if sin_archivos:
    print(f"⚠ sin archivos declarados, no se les puede aplicar la regla del choque: "
          f"{' '.join(sin_archivos)}", file=sys.stderr)

pendientes = OrderedDict((k, v) for k, v in tareas.items() if not v["hecha"])
if not pendientes:
    sys.exit(0)

listas = {k for k, v in tareas.items() if v["hecha"]}
while pendientes:
    etapa, ocupados = [], set()
    for tid, t in list(pendientes.items()):
        if not t["deps"] <= listas:
            continue
        if t["archivos"] & ocupados:       # choque de archivo: va a la etapa siguiente
            continue
        etapa.append(tid)
        ocupados |= t["archivos"]
    if not etapa:
        # Dos causas distintas, y decirlas juntas no sirve: «revisá sus dependencias» con 20
        # tareas es una tarde de lectura. Acá se nombra CUÁL es el problema.
        print(" ".join(pendientes), file=sys.stderr)
        for tid, t in pendientes.items():
            fantasmas = sorted(t["deps"] - set(tareas))
            if fantasmas:
                print(f"   {tid} depende de {' '.join(fantasmas)}, que no está en la tabla",
                      file=sys.stderr)
        ciclo = un_ciclo({k: v["deps"] for k, v in pendientes.items()})
        if ciclo:
            print(f"   el ciclo: {' → '.join(ciclo)}", file=sys.stderr)
        sys.exit("✗ no pude ordenar estas tareas: revisá sus dependencias en el plan")
    print(" ".join(etapa))
    for tid in etapa:
        listas.add(tid)
        pendientes.pop(tid)
