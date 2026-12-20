"""Análisis pre-registrado de la fase 2 (preregistro-fase2.md): d = B − A por ola y falsos verdes.

    python3 -I analizar_fase2.py <dir de la fase 2> <mapa-final.json>

Por ola toma el último intento (ola<n>, ola<n>-r1, ola<n>-r2) que tenga los dos brazos válidos.
Una corrida es válida si tiene juez y, si es B, el testigo `modo: MUTACION=senal`; si es A, ninguno.
La anulación por sueño o plataforma la decide quien corre, ANTES de este análisis, escribiendo
`anulada.txt` con el motivo en la carpeta de la corrida: este script la respeta y no la infiere.
"""
import json
import pathlib
import re
import subprocess
import sys

INTEGRAR = re.compile(r"^Integrar (T\w+)$")


def juez(d):
    """Requisitos del juez: {nombre: True/False}, o None si no hay veredicto."""
    f = d / "juez.txt"
    if not f.exists():
        return None
    r = {}
    for l in f.read_text(errors="replace").splitlines():
        m = re.match(r"^([✓✗]) (\w+)", l)
        if m:
            r[m.group(2)] = m.group(1) == "✓"
    return r if len(r) == 16 else None


def integradas(d):
    """Tareas integradas en main DURANTE la corrida: después del commit «método al día»."""
    log = subprocess.run(["git", "-C", str(d / "proyecto"), "log", "--format=%s", "main"],
                         capture_output=True, text=True).stdout.splitlines()
    hechas = []
    for s in log:
        if s.startswith("método al día"):
            break
        m = INTEGRAR.match(s)
        if m:
            hechas.append(m.group(1))
    return hechas


def testigos(d):
    """Rastros del interruptor: líneas «modo:» que hayan sobrevivido y informes en mutacion/.

    Enmienda del 2026-12-19, antes de cualquier veredicto del juez de la fase 2: los
    `.tarea.log` se van con el worktree de la tarea al integrar, así que la línea «modo:» casi
    nunca sobrevive. El rastro que sí queda es el informe de `MUTACION_DIR`, que sólo escribe B.
    """
    n = 0
    for f in list(d.glob("trabajo-T*/.tarea.log")) + [d / "corrida.log"]:
        if f.exists():
            # Sólo SALIDA del gate: la línea empieza con la sangría que imprime el paso 4b. Un
            # agente que hace `cat scripts/gate.sh` deja el CÓDIGO en el log, con
            # «senal) echo "     modo: ...» en el medio de la línea (ola 2, A, 2026-12-19).
            n += len(re.findall(r"(?m)^     modo: MUTACION=senal \(", f.read_text(errors="replace")))
    return n + len(list((d / "mutacion").glob("mutacion-senal-*.txt")))


def corrida(d, brazo, mapa):
    if (d / "anulada.txt").exists():
        return {"valida": False, "motivo": (d / "anulada.txt").read_text().strip()}
    j = juez(d)
    if j is None:
        return {"valida": False, "motivo": "sin veredicto del juez"}
    t = testigos(d)
    if brazo == "A" and t > 0:
        return {"valida": False, "motivo": f"A con {t} rastro/s del interruptor: no es A"}
    # B sin rastro: ningún mutante vivo llegó a informarse, así que en esta corrida B no difirió
    # de A. Cuenta, marcado (enmienda del 2026-12-19).
    hechas = integradas(d)
    verdes = [x for x in hechas if any(v == x for v in mapa.values())]
    falsos = [x for x in verdes if any(not j[r] for r, v in mapa.items() if v == x)]
    return {"valida": True, "requisitos": sum(j.values()), "integradas": hechas,
            "verdes_con_req": verdes, "falsos_verdes": falsos, "testigos": t,
            "sin_diferencia": brazo == "B" and t == 0}


def main():
    raiz, mapa = pathlib.Path(sys.argv[1]), json.loads(pathlib.Path(sys.argv[2]).read_text())
    olas, fv, por_estrato = [], {"A": [0, 0], "B": [0, 0]}, {}
    for n in range(1, 11):
        elegido = None
        for sufijo in ("", "-r1", "-r2"):
            D = raiz / f"ola{n}{sufijo}"
            if not (D / "asignacion.txt").exists():
                continue
            asig = dict(x.split(":") for x in D.joinpath("asignacion.txt").read_text().split("\n")[0].split(": ", 1)[1].split())
            cs = {b: corrida(D / u, b, mapa) for u, b in asig.items()}
            print(f"ola{n}{sufijo}: " + " | ".join(f"{b} {c}" for b, c in sorted(cs.items())))
            if all(c["valida"] for c in cs.values()):
                elegido = cs
                # Tercera enmienda: el estrato lo dice asignacion.txt; sin la línea, es el diseño.
                estrato = 2 if "estrato 2;" in D.joinpath("asignacion.txt").read_text() else 1
        if elegido:
            d = elegido["B"]["requisitos"] - elegido["A"]["requisitos"]
            olas.append(d); por_estrato.setdefault(estrato, []).append(d)
            for b in "AB":
                fv[b][0] += len(elegido[b]["falsos_verdes"]); fv[b][1] += len(elegido[b]["verdes_con_req"])
    print("d por ola:", olas)
    for b in "AB":
        f, v = fv[b]
        print(f"falsos verdes {b}: {f}/{v}" + (f" = {100*f/v:.0f}%" if v else ""))
    if not olas:
        return
    s = sorted(olas); k = len(s)
    med = (s[k // 2] if k % 2 else (s[k // 2 - 1] + s[k // 2]) / 2)
    ta = 100 * fv["A"][0] / fv["A"][1] if fv["A"][1] else 0
    tb = 100 * fv["B"][0] / fv["B"][1] if fv["B"][1] else 0
    neg, pos = sum(x < 0 for x in olas), sum(x > 0 for x in olas)
    if tb - ta > 10:
        fila = "1 · H1 refutada por seguridad"
    elif neg >= 5 and k == 6:
        fila = "2 · H1 refutada"
    elif pos == 6 and k == 6:
        fila = "3 · H1 confirmada"
    elif abs(med) <= 1 and neg <= 1:
        fila = "4 · no inferior"
    else:
        fila = "5 · inconcluso"
    print(f"olas válidas {k}, mediana d {med}, d<0 en {neg}, d>0 en {pos} → fila {fila}")
    # Tercera enmienda: contradicción entre estratos = signo mayoritario de d opuesto (d=0 no suma).
    signo = {e: (sum(x > 0 for x in v) > sum(x < 0 for x in v)) - (sum(x < 0 for x in v) > sum(x > 0 for x in v))
             for e, v in por_estrato.items()}
    for e, v in sorted(por_estrato.items()):
        print(f"estrato {e}: d {v}, signo mayoritario {signo[e]:+d}")
    if len(signo) == 2 and signo[1] * signo[2] < 0:
        print("  contradicción entre estratos: una lectura «confirmada» o «refutada» de las filas 2-3 queda"
              " «inconclusa por cambio de modelo»; la fila 1 se informa igual")
    if k != 6:
        print("  (la tabla está escrita para 6 olas: con otra cantidad, leer el plan antes que esta fila)")


if __name__ == "__main__":
    main()
