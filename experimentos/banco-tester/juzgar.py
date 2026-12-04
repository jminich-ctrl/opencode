#!/usr/bin/env python3
"""Juzga un archivo de tests de un ítem del banco contra implementaciones conocidas.

    python3 -I experimentos/banco-tester/juzgar.py <proyecto> <archivo_de_test> [--item T05] [--json]

<proyecto> es un checkout del catálogo (se usan su `src/` y `tests/` como base). El test se
corre en una copia temporal, con el archivo objetivo del ítem (`<item>/item.json`)
reemplazado por cada implementación de `<item>/`, y con el directorio de trabajo en la raíz
de la copia, así una base vieja del tronco no decide nada (es lo que pasó en el piloto 8).
Sin `--item` es T05, el ítem de la primera criba.

Qué cuenta:
  · válido     — el test pasa contra `referencia.py`. Si no pasa, el test pide algo que el
                 enunciado no pide, o está roto: sus capturas no valen nada.
  · captura X  — el test falla contra la variante X, que tiene un solo defecto. Colgarse más
                 de 120 s cuenta como fallar.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

BANCO = pathlib.Path(__file__).resolve().parent


def correr(proyecto: pathlib.Path, test: pathlib.Path, item: str, impl: str) -> tuple[bool, str]:
    """Corre el test con `impl` como archivo objetivo; devuelve (pasó, cola de salida)."""
    conf = json.loads((BANCO / item / "item.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        copia = pathlib.Path(tmp) / "p"
        shutil.copytree(proyecto / "src", copia / "src",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(proyecto / "tests", copia / "tests",
                        ignore=shutil.ignore_patterns("test_*.py", "__pycache__"))
        shutil.copy(test, copia / conf["test"])
        shutil.copy(BANCO / item / f"{impl}.py", copia / conf["objetivo"])
        modulo = conf["test"][:-3].replace("/", ".")
        try:
            r = subprocess.run(
                [sys.executable, "-m", "unittest", modulo, "-q"],
                cwd=copia, capture_output=True, text=True, timeout=120,
                env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:
            return False, "colgado: más de 120 s"
        return r.returncode == 0, (r.stdout + r.stderr)[-600:]


def main() -> int:
    proyecto, test = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    item = sys.argv[sys.argv.index("--item") + 1] if "--item" in sys.argv else "T05"
    variantes = json.loads((BANCO / item / "item.json").read_text())["variantes"]
    res = {v: correr(proyecto, test, item, v) for v in variantes}
    valido = res["referencia"][0]
    fila = {"valido": valido}
    for v in variantes[1:]:
        fila[v] = (not res[v][0]) if valido else None
    if "--json" in sys.argv:
        print(json.dumps(fila))
    else:
        print(f"válido (pasa con la referencia): {'sí' if valido else 'NO'}")
        for v in variantes[1:]:
            c = fila[v]
            print(f"  captura {v:22s} {'⊘' if c is None else ('sí' if c else 'no')}")
        if not valido:
            print("--- salida con la referencia ---\n" + res["referencia"][1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
