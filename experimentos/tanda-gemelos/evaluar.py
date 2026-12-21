"""Evalúa la tanda del gemelo (experimentos/preregistro-tanda-gemelos.md).
Uso: python3 -I -B evaluar.py <dir de la tanda>"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
CONTROL = AQUI.parent / "banco-estados" / "control-positivo.py"


def git(p, *a):
    return subprocess.run(["git", "-C", str(p), *a], capture_output=True, text=True).stdout


def control_positivo(proyecto, sha):
    """¿El enlace «Publicar» está con un aviso en la vistas.py del commit? True, False o None."""
    d = pathlib.Path(tempfile.mkdtemp())
    try:
        subprocess.run(f'git -C "{proyecto}" archive {sha} | tar -x -C "{d}"', shell=True, check=True)
        shutil.copy(CONTROL, d / "tests" / "test_control_positivo.py")
        r = subprocess.run([sys.executable, "-I", "-B", "-c",
                            "import sys, unittest; sys.path.insert(0, '.'); "
                            "s = unittest.defaultTestLoader.loadTestsFromName("
                            "'tests.test_control_positivo.TestVistasCatalogo.test_enlace_publicar_con_avisos'); "
                            "r = unittest.TextTestRunner(stream=open('/dev/null', 'w')).run(s); "
                            "print('ok' if r.wasSuccessful() else 'falla')"],
                           cwd=d, capture_output=True, text=True, timeout=300)
        return {"ok": True, "falla": False}.get(r.stdout.strip())
    finally:
        shutil.rmtree(d)


def main():
    T = pathlib.Path(sys.argv[1])
    filas = []
    for c in sorted(x.name for x in T.iterdir() if re.fullmatch(r"[AG]-\d", x.name)):
        O = T / c; log = (O / "corrida.log").read_text(errors="replace") if (O / "corrida.log").exists() else ""
        # La salida del gate no va a corrida.log: queda en el log de cada intento (fallidos-*/).
        # Se cuenta sólo la línea que el gate IMPRIME al principio de línea, no su fuente: el
        # parche del intento trae el gate.sh entero, con «# ── 4c.» y «echo "── 4c.».
        gates = log + "".join(f.read_text(errors="replace") for f in sorted(O.glob("fallidos-*/*.log")))
        fin = re.findall(r"^fin rc=(\d+) (\d+)s", log, re.M)
        tests_ok = re.search(r"^  ✓ T06a: .*aceptado", log, re.M) is not None
        integ = next((l.split()[0] for l in git(O / "proyecto", "log", "--format=%h %s", "main").splitlines()
                      if l.split(" ", 1)[1:] == ["Integrar T06a"]), None)
        plataforma = "el último fue de plataforma" in log or "la plataforma cortó la etapa" in log
        expiro = bool(fin) and fin[-1][0] == "142"
        cp = control_positivo(O / "proyecto", integ) if integ else None
        filas.append(dict(corrida=c, fin=fin[-1] if fin else None, medida=bool(fin) and not plataforma and not expiro,
                          llego_al_gate=tests_ok, integro=bool(integ), falso_verde=(cp is False),
                          control_positivo=cp, testigo_4c=len(re.findall(r"^── 4c\.", gates, re.M)),
                          rojos_gemelo=len(re.findall(r"^  ✗ la implementación cumple con la lista vacía", gates, re.M))))
    for f in filas:
        print(json.dumps(f, ensure_ascii=False))
    for b in "AG":
        fs = [f for f in filas if f["corrida"].startswith(b) and f["medida"]]
        print(f"{b}: medidas {len(fs)}, llegan al gate {sum(f['llego_al_gate'] for f in fs)}, "
              f"integran {sum(f['integro'] for f in fs)}, falsos verdes {sum(f['falso_verde'] for f in fs)}, "
              f"testigo 4c {sum(f['testigo_4c'] > 0 for f in fs)}, rojos de gemelo {sum(f['rojos_gemelo'] for f in fs)}")


if __name__ == "__main__":
    main()
