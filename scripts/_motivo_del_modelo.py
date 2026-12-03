#!/usr/bin/env python3
"""Saca del motivo lo que NO es del modelo, y dice qué sacó.

    printf '%s\n' "$LINEAS" | python3 -I scripts/_motivo_del_modelo.py

En stdout quedan las líneas que el arquitecto puede usar para rediseñar la tarea. En stderr va
el reparto de lo descartado, con su categoría: filtrar en silencio sería cambiar «no miré» por
«no encontré», que es lo que este repo persigue.

Por qué existe. `replanificar.sh` arma el motivo con tres fuentes: el veredicto del arnés
—autoritativo— y dos greps del transcript del AGENTE. El transcript incluye lo que imprimieron
los tests del proyecto, así que arrastra errores que son NUESTROS. Visto el 2026-12-01: el
pedido que recibió el arquitecto para T16 incluía

    E   ModuleNotFoundError: No module named 'fastapi'

que era el defecto de PATH del propio método —arreglado ese mismo día, `interprete_del_proyecto`
en _comun.sh— y el arquitecto estaba siendo mandado a rediseñar una tarea para esquivar algo que
ya no existe. Peor: ese motivo quedaba guardado, así que el dato caducado sobrevive a su causa.

Un motivo que no es del modelo no se le puede pedir al modelo que lo arregle. Las categorías las
decide `_atribucion.py`, que ya existía y es el único lugar que clasifica: acá no se reimplementa
nada, sólo se usa. Las que se descartan son las cuatro que apuntan a nosotros o a la plataforma;
`sin_clasificar` y `del_modelo` PASAN, porque no saber de quién es no autoriza a tirarlo.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _atribucion import de_quien_es  # noqa: E402

# No es del modelo y por lo tanto no es rediseñable por el arquitecto.
NUESTRAS = {"entorno_del_proyecto", "nuestro_instrumento", "nuestro_techo", "plataforma",
            "herramienta"}


def main():
    quedan, fuera = [], []
    for linea in sys.stdin.read().split("\n"):
        if not linea.strip():
            continue
        quien = de_quien_es(linea)
        (fuera if quien in NUESTRAS else quedan).append((quien, linea))
    for _, linea in quedan:
        print(linea)
    if fuera:
        print(f"     ⊘ saqué {len(fuera)} línea(s) del motivo: no son del modelo, así que "
              f"pedirle que las rediseñe es mandarlo a arreglar lo nuestro", file=sys.stderr)
        for quien, linea in fuera:
            print(f"        [{quien}] {linea.strip()[:110]}", file=sys.stderr)
    if quedan or not fuera:
        return 0
    # Todo lo que había era nuestro: eso NO es un motivo para replanificar, y decirlo es el
    # punto. `replanificar.sh` ya frena cuando el motivo queda vacío.
    print("     ⊘ el motivo entero era nuestro: no hay nada que el arquitecto pueda "
          "rediseñar. Arreglá el entorno o el instrumento y reintentá la tarea.", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
