"""Evalúa el banco de estados: validación, verificación del pedido y par discriminante.
Uso: python3 -I -B evaluar.py <dir del banco>"""
import json, pathlib, re, subprocess, sys

AQUI = pathlib.Path(__file__).resolve().parent
ORACION = "Un ítem que no dice en qué estado vale, vale en todos"


def main():
    T = pathlib.Path(sys.argv[1])
    partida = T / "_partida"
    if not partida.exists():
        p = T / "P0-1" / "proyecto"
        partida.mkdir()
        subprocess.run(f'git -C "{p}" archive 28a1145 | tar -x -C "{partida}"', shell=True, check=True)
    filas = []
    for c in sorted(x.name for x in T.iterdir() if re.fullmatch(r"P[01]-\d", x.name)):
        O = T / c; log = (O / "tests.log").read_text(errors="replace")
        fin = re.findall(r"^fin rc=(\d+) (\d+)s", log, re.M)
        rc, seg = (int(fin[-1][0]), int(fin[-1][1])) if fin else (None, None)
        # Un test aceptado se lleva su worktree: su pedido queda en `fallidos-T06a/exito-*.pedido.txt`.
        pedidos = sorted(set(O.rglob("*pedido.txt")))
        n_con = sum(ORACION in x.read_text(errors="replace") for x in pedidos)
        # Todos los intentos de P1 llevan la oración y ninguno de P0: uno solo no alcanza.
        con = n_con == len(pedidos) if c.startswith("P1") else n_con > 0
        tests = O / "proyecto" / "tests" / "test_vistas_catalogo.py"
        if not tests.exists():
            alt = list(O.glob("tests-T06a/tests/test_vistas_catalogo.py"))
            tests = alt[0] if alt else None
        # El rc de `escribir-tests.sh` es 0 aunque la tarea termine en ✗: medido hoy, las 8
        # corridas cortadas por 429 dieron «fin rc=0». La aceptación se lee del log, y el corte
        # de plataforma o el tope de 2 h dejan la corrida sin medir (se repone, no cuenta).
        cortada = (rc is None or rc == 142 or "el último fue de plataforma" in log
                   or "Y la plataforma no responde" in log)
        aceptado = re.search(r"^  ✓ T06a: ", log, re.M) is not None
        validado = not cortada and aceptado and tests is not None
        par = None
        if validado:
            r = subprocess.run([sys.executable, "-I", "-B", str(AQUI / "par.py"), str(partida), str(tests),
                                str(AQUI / "mala.py"), str(AQUI / "buena.py")], capture_output=True, text=True)
            par = json.loads(r.stdout)
        filas.append(dict(corrida=c, rc=rc, segundos=seg, pedidos=len(pedidos), oracion=con,
                          medida=not cortada, validado=validado, discrimina=bool(par and par["discrimina"]), par=par))
    # Sin `.pedido.txt` en una corrida no hay verificación: se dice, no se da por buena.
    if not all(f["pedidos"] for f in filas):
        bien = "no verificable: falta .pedido.txt en " + ", ".join(f["corrida"] for f in filas if not f["pedidos"])
    else:
        bien = all(f["oracion"] == f["corrida"].startswith("P1") for f in filas)
    for f in filas:
        print(json.dumps(f, ensure_ascii=False))
    print("pedido verificado:", bien)
    for b in ("P0", "P1"):
        fs = [f for f in filas if f["corrida"].startswith(b)]
        m = [f for f in fs if f["medida"]]
        print(f"{b}: medidas {len(m)}/{len(fs)}, validan {sum(f['validado'] for f in m)}/{len(m)}, "
              f"discriminan {sum(f['discrimina'] for f in m)}/{len(m)}")


if __name__ == "__main__":
    main()
