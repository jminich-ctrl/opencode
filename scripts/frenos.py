#!/usr/bin/env python3
"""Dónde se detuvo cada intento de un proyecto, y por qué, en una lista CERRADA de clases.

Lee `.metricas/intentos.csv`, que el método escribe una fila por intento (`anotar_intento` en
_comun.sh), y la última detención del pipeline en `.metodo/correr.log`. Clasifica por la
ESTRUCTURA de la fila —su veredicto y su etapa— antes que por el texto del motivo:

- VERDE no es un freno.
- ROJO en la etapa de los tests (`escribir-tests`) lo da el arnés al validar el oráculo del
  arquitecto: es «oráculo», salvo que el motivo sea el rojo de mutantes vivos del gate.
- ROJO en la implementación lo da el gate contra el ejecutor: «ejecutor-rojo», salvo mutantes
  vivos. La integración no escribe filas en este registro (`integrar.sh` no llama a
  `anotar_intento`), así que no hay clase de integración que inventarle.
- IMPOSIBLE lo declara el agente (AGENTS.md, regla 7): es su propia clase, no un rojo.
- ERROR es un intento que no llegó a juzgarse: su causa la decide `_atribucion.de_quien_es`,
  el único lugar del método que decide de quién es un corte. Si `de_quien_es` no lo sabe, va
  «sin-clasificar» con su motivo a la vista: no se adivina.

Un motivo del texto del agente («printf '%s' …», «✗ mv …») no cambia una clase estructural;
en un ERROR, `de_quien_es` lo deja sin clasificar, que es lo correcto.

Salida: tabla por intento, último freno por tarea, conteo por clase y lo que quedó sin
clasificar. Código 0 si había filas, 2 si no había material (con ⊘ y motivo).

Límite declarado: lee el motivo registrado, no los logs de cada intento. Un motivo truncado o
vacío en un ERROR queda sin clasificar.
"""
import argparse
import collections
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _atribucion import de_quien_es  # noqa: E402

CLASES = ("sin-freno", "imposible", "plataforma", "tiempo", "entorno", "instrumento", "oráculo",
          "ejecutor-rojo", "mutación", "sin-clasificar")

# Las categorías de `_atribucion` en la lista cerrada. Tabla explícita: si `_atribucion` suma
# una categoría que no está acá, la clase es «sin-clasificar» y el test de cobertura lo ve.
DE_ATRIBUCION = {
    "plataforma": "plataforma",
    "nuestro_techo": "tiempo",
    "entorno_del_proyecto": "entorno",
    "nuestro_instrumento": "instrumento",
    "herramienta": "instrumento",
    "del_modelo": "ejecutor-rojo",
}

# Anclada a la línea con la que el GATE informa el rojo (`✗ sobreviven mutantes…`), no a la
# palabra: «no sobreviven mutantes» casaba (revisión G2 de Qwen, 2026-12-26).
MUTACION = re.compile(r"^\s*✗\s*sobreviven mutantes", re.I)
ETAPA_DE_TESTS = "escribir-tests"


def clasificar(veredicto, etapa, motivo):
    """La clase de UNA fila del registro y la razón, en una frase."""
    v = (veredicto or "").strip().upper()
    m = (motivo or "").strip()
    if v == "VERDE":
        return "sin-freno", "veredicto VERDE"
    if v == "ROJO":
        # Un ROJO cuyo motivo es nuestro reloj o la plataforma no es un juicio sobre el oráculo
        # ni sobre el ejecutor: el arnés escribió ROJO porque el agente no llegó a entregar.
        # Medido el 2026-12-26: 13 filas ROJO de la etapa de tests de clasificados-v2 decían
        # «el agente no respondió: cortado por tiempo» y la regla estructural las daba
        # «oráculo». Sólo estas dos categorías ganan: son frases del arnés, no del modelo.
        causa = DE_ATRIBUCION.get(de_quien_es(m))
        if causa in ("tiempo", "plataforma"):
            return causa, f"ROJO con motivo de {causa}: el agente no llegó a entregar"
        if MUTACION.search(m):
            return "mutación", "el rojo nombra mutantes vivos"
        if (etapa or "").strip() == ETAPA_DE_TESTS:
            return "oráculo", "ROJO en la etapa de los tests: el arnés rechazó el oráculo"
        return "ejecutor-rojo", "ROJO en la implementación: el gate reprobó al ejecutor"
    if v == "IMPOSIBLE":
        return "imposible", "el agente declaró la tarea imposible (AGENTS.md, regla 7)"
    if v == "ERROR":
        categoria = de_quien_es(m)
        if categoria in DE_ATRIBUCION:
            return DE_ATRIBUCION[categoria], f"_atribucion: {categoria}"
        return "sin-clasificar", f"_atribucion: {categoria}"
    return "sin-clasificar", f"veredicto desconocido «{v}»"


def ultima_detencion(correr_log):
    """La última línea con la que el pipeline se detuvo (`⏸ …`), o None."""
    if not correr_log.is_file():
        return None
    ultima = None
    for numero, linea in enumerate(correr_log.read_text(errors="replace").splitlines(), 1):
        if linea.startswith("⏸"):
            ultima = {"linea": numero, "texto": linea.strip()}
    return ultima


def cargar(proyecto):
    """Filas clasificadas del registro del proyecto; lista vacía si no hay registro."""
    registro = proyecto / ".metricas" / "intentos.csv"
    if not registro.is_file():
        return []
    filas = []
    with registro.open(newline="", errors="replace") as f:
        for numero, fila in enumerate(csv.DictReader(f), 2):
            clase, razon = clasificar(fila.get("veredicto"), fila.get("etapa"), fila.get("motivo"))
            filas.append({"linea": numero, "fecha": fila.get("fecha", ""),
                          "tarea": fila.get("tarea", ""), "etapa": fila.get("etapa", ""),
                          "veredicto": fila.get("veredicto", ""), "clase": clase,
                          "razon": razon, "motivo": (fila.get("motivo") or "").strip()})
    return filas


def resumen(filas):
    """Conteo por clase, último estado por tarea y filas fallidas sin clasificar."""
    # El último por FECHA, no por posición en el archivo (revisión G2 de Qwen): un registro
    # reordenado o con escrituras concurrentes no puede cambiar dónde terminó una tarea.
    # Orden estable: a igual fecha, manda la posición.
    por_tarea = {}
    for f in sorted(filas, key=lambda f: f["fecha"]):
        por_tarea[f["tarea"]] = f
    fallidas = [f for f in filas if f["clase"] != "sin-freno"]
    sin = [f for f in fallidas if f["clase"] == "sin-clasificar"]
    return {"conteo": dict(collections.Counter(f["clase"] for f in filas)),
            "ultimo_por_tarea": por_tarea, "fallidas": len(fallidas), "sin_clasificar": sin}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("proyecto", nargs="?", default=".", help="raíz del proyecto")
    ap.add_argument("--json", action="store_true", help="salida JSON")
    a = ap.parse_args(argv)
    proyecto = pathlib.Path(a.proyecto).resolve()
    filas = cargar(proyecto)
    if not filas:
        print(f"⊘ {proyecto}: no hay filas en .metricas/intentos.csv: no hay frenos que "
              f"clasificar (no es lo mismo que «no hubo frenos»)", file=sys.stderr)
        return 2
    r = resumen(filas)
    detencion = ultima_detencion(proyecto / ".metodo" / "correr.log")
    if a.json:
        json.dump({"proyecto": str(proyecto), "intentos": filas, "conteo": r["conteo"],
                   "ultimo_por_tarea": r["ultimo_por_tarea"], "detencion": detencion,
                   "fallidas": r["fallidas"], "sin_clasificar": len(r["sin_clasificar"])},
                  sys.stdout, ensure_ascii=False, indent=1)
        print()
        return 0
    print(f"Frenos de {proyecto} — {len(filas)} intento(s), {r['fallidas']} sin verde")
    print()
    print("Por intento")
    for f in filas:
        print(f"  {f['linea']:>4} {f['tarea']:<10} {f['etapa']:<15} {f['veredicto']:<6} "
              f"{f['clase']:<14} {f['motivo'][:60]}")
    print()
    print("Último intento de cada tarea")
    for tarea, f in r["ultimo_por_tarea"].items():
        print(f"  {tarea:<10} {f['clase']:<14} intentos.csv:{f['linea']}  {f['motivo'][:60]}")
    if detencion:
        print(f"\nEl pipeline se detuvo (correr.log:{detencion['linea']}): {detencion['texto']}")
    print("\nConteo por clase")
    for clase in CLASES:
        if r["conteo"].get(clase):
            print(f"  {clase:<14} {r['conteo'][clase]}")
    if r["sin_clasificar"]:
        print(f"\nSin clasificar: {len(r['sin_clasificar'])} de {r['fallidas']} sin verde")
        for f in r["sin_clasificar"]:
            print(f"  intentos.csv:{f['linea']}  {f['razon']}  «{f['motivo'][:70]}»")
    return 0


if __name__ == "__main__":
    sys.exit(main())
