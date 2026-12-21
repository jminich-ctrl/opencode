"""Gemelo de estado contra la implementación de la misma corrida (pre-registro, segunda medición).
Uso: python3 -I -B gemelos_fase2.py"""
import json, pathlib, re, shutil, subprocess, sys, tempfile
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
import _gemelos  # noqa: E402

F2 = pathlib.Path("/Users/jose/prueba-clasificados-metodo/fase2-ab-20261218")
BRAZOS = {"ola2/U1": "✗", "ola3/U2": "✗", "ola1/U2": "✓", "ola4-r2/U2": "✓"}
CORREDOR = r'''
import json, sys, unittest
sys.path.insert(0, ".")
r = {}
class R(unittest.TextTestResult):
    def addSuccess(s, t): r[t.id()] = "ok"
    def addFailure(s, t, e): r[t.id()] = "falla"
    def addError(s, t, e): r[t.id()] = "error"
unittest.TextTestRunner(resultclass=R, stream=open("/dev/null", "w")).run(
    unittest.defaultTestLoader.loadTestsFromName("tests.test_vistas_catalogo"))
print(json.dumps(r))
'''


def main():
    for b, juez in BRAZOS.items():
        p = F2 / b / "proyecto"
        sha = subprocess.run(["git", "-C", p, "log", "--all", "--format=%h %s"], capture_output=True,
                             text=True).stdout
        sha = next(l.split()[0] for l in sha.splitlines() if l.split(" ", 1)[1] == "Integrar T06a")
        d = pathlib.Path(tempfile.mkdtemp())
        try:
            subprocess.run(f'git -C "{p}" archive {sha} | tar -x -C "{d}"', shell=True, check=True)
            tarea = next((d / "tareas").glob("T06a-*.md")).read_text()
            test = d / "tests" / "test_vistas_catalogo.py"
            nuevo, hechos = _gemelos.gemelos(tarea, test.read_text())
            test.write_text(nuevo)
            r = json.loads(subprocess.run([sys.executable, "-I", "-B", "-c", CORREDOR], cwd=d,
                                          capture_output=True, text=True, timeout=600).stdout.splitlines()[-1])
        finally:
            shutil.rmtree(d)
        k = lambda c, m: next((x for x in r if x.endswith(f".{c}.{m}")), None)
        items = {}
        for l in re.findall(r"^- (.*)$", tarea.split("## Contrato", 1)[1].split("\n## ", 1)[0], re.M):
            pass
        rojos = [(its, o) for c, g, o, its in hechos if r.get(k(c, o)) == "ok" and r.get(k(c, g)) != "ok"]
        print(f"{b:12} juez {juez}  {sha}  gemelos {len(hechos)}  originales ok "
              f"{sum(r.get(k(c, o)) == 'ok' for c, g, o, _ in hechos)}  rojos de gemelo {rojos}")


if __name__ == "__main__":
    main()
