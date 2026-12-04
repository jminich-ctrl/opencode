#!/usr/bin/env python3
"""Juzga un archivo de tests de T05 contra implementaciones conocidas.

    python3 -I experimentos/banco-tester/juzgar.py <proyecto> <archivo_de_test> [--json]

<proyecto> es un checkout del catálogo (se usan su `src/` y `tests/` como base). El test se
corre en una copia temporal, con `src/datos.py` reemplazado por cada implementación de
`T05/`, y con el directorio de trabajo en la raíz de la copia, así una base vieja del tronco
no decide nada (es lo que pasó en el piloto 8).

Qué cuenta:
  · válido     — el test pasa contra `referencia.py`. Si no pasa, el test pide algo que el
                 enunciado no pide, o está roto: sus capturas no valen nada.
  · captura X  — el test falla contra la variante X, que tiene un solo defecto.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent / "T05"
VARIANTES = ["referencia", "previa", "defectuosa_qwen", "sin_migracion", "sin_https",
             "sin_categoria"]


def correr(proyecto: pathlib.Path, test: pathlib.Path, impl: str) -> tuple[bool, str]:
    """Corre la clase de T05 con `impl` como src/datos.py; devuelve (pasó, cola de salida)."""
    with tempfile.TemporaryDirectory() as tmp:
        copia = pathlib.Path(tmp) / "p"
        shutil.copytree(proyecto / "src", copia / "src")
        shutil.copytree(proyecto / "tests", copia / "tests",
                        ignore=shutil.ignore_patterns("test_*.py", "__pycache__"))
        shutil.copy(test, copia / "tests" / "test_datos_catalogo.py")
        shutil.copy(AQUI / f"{impl}.py", copia / "src" / "datos.py")
        r = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_datos_catalogo", "-q"],
            cwd=copia, capture_output=True, text=True, timeout=120,
            env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
        return r.returncode == 0, (r.stdout + r.stderr)[-600:]


def main() -> int:
    proyecto, test = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    res = {v: correr(proyecto, test, v) for v in VARIANTES}
    valido = res["referencia"][0]
    fila = {"valido": valido}
    for v in VARIANTES[1:]:
        fila[v] = (not res[v][0]) if valido else None
    if "--json" in sys.argv:
        print(json.dumps(fila))
    else:
        print(f"válido (pasa con la referencia): {'sí' if valido else 'NO'}")
        for v in VARIANTES[1:]:
            c = fila[v]
            print(f"  captura {v:16s} {'⊘' if c is None else ('sí' if c else 'no')}")
        if not valido:
            print("--- salida con la referencia ---\n" + res["referencia"][1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
