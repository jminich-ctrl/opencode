"""Arnés del par discriminante (pre-registro del banco de estados).

par.py <partida> <tests.py> <mala.py> <buena.py>  →  JSON por método y veredicto de la corrida.
Cada implementación corre en su propia copia de la partida, en un proceso aparte."""
import json, pathlib, shutil, subprocess, sys, tempfile

CORREDOR = r'''
import json, sys, unittest
r = {}
class R(unittest.TextTestResult):
    def addSuccess(s, t): r[t.id()] = "ok"
    def addFailure(s, t, e): r[t.id()] = "falla"
    def addError(s, t, e): r[t.id()] = "error"
    def addSkip(s, t, why): r[t.id()] = "saltado"
try:
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_vistas_catalogo")
except Exception as e:
    print(json.dumps({"__carga__": "error: " + repr(e)[:200]})); sys.exit(0)
unittest.TextTestRunner(resultclass=R, stream=open("/dev/null", "w")).run(suite)
print(json.dumps(r))
'''

def correr(partida, tests, impl):
    d = pathlib.Path(tempfile.mkdtemp())
    try:
        shutil.copytree(partida, d / "p")
        shutil.copy(impl, d / "p" / "src" / "vistas.py")
        shutil.copy(tests, d / "p" / "tests" / "test_vistas_catalogo.py")
        p = subprocess.run([sys.executable, "-I", "-B", "-c", "import sys; sys.path.insert(0, '.')\n" + CORREDOR],
                           cwd=d / "p", capture_output=True, text=True, timeout=600)
        try:
            return json.loads(p.stdout.strip().splitlines()[-1])
        except Exception:
            return {"__carga__": "sin salida: " + (p.stderr or "")[-200:]}
    finally:
        shutil.rmtree(d)

def main():
    partida, tests, mala, buena = sys.argv[1:5]
    rm, rb = correr(partida, tests, mala), correr(partida, tests, buena)
    metodos = sorted((set(rm) | set(rb)) - {"__carga__"})
    discr = [m for m in metodos if rb.get(m) == "ok" and rm.get(m) in ("falla", "error")]
    sanos = [m for m in metodos if rm.get(m) in ("ok", "falla") and rb.get(m) in ("ok", "falla")]
    ambas = [m for m in metodos if rm.get(m) != "ok" and rb.get(m) != "ok"]
    print(json.dumps({"metodos": len(metodos), "discriminan": discr,
                      "por_asercion": [m for m in discr if rm[m] == "falla"],
                      "por_error": [m for m in discr if rm[m] == "error"],
                      "fallan_en_las_dos": len(ambas), "sin_error_en_las_dos": len(sanos),
                      "carga": {"mala": rm.get("__carga__"), "buena": rb.get("__carga__")},
                      "discrimina": bool(discr) and bool(sanos)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
