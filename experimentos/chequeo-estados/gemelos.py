"""Medición del gemelo de estado sin LLM (experimentos/preregistro-chequeo-estados.md).
Uso: python3 -I -B gemelos.py"""
import json, pathlib, sys, tempfile
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "experimentos" / "banco-estados"))
sys.path.insert(0, str(RAIZ / "experimentos" / "chequeo-estados"))
import _gemelos, par, calibrar  # noqa: E402

B = RAIZ / "experimentos" / "banco-estados"
PARTIDA = pathlib.Path("/Users/jose/prueba-clasificados-metodo/banco-estados-20261220/_partida")


def main():
    detecta = falso = n = 0
    for etiqueta, tarea, test in calibrar.casos():
        texto = test.read_text(errors="replace")
        if "[C" not in texto:
            continue
        n += 1
        nuevo, hechos = _gemelos.gemelos(tarea.read_text(errors="replace"), texto)
        if not hechos:
            print(f"{etiqueta:28} sin gemelos"); continue
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(nuevo)
        rm, rb = par.correr(PARTIDA, f.name, B / "mala.py"), par.correr(PARTIDA, f.name, B / "buena.py")
        pathlib.Path(f.name).unlink()
        if "__carga__" in rm or "__carga__" in rb:
            print(f"{etiqueta:28} NO CARGA {rm.get('__carga__')} {rb.get('__carga__')}"); continue
        idd = lambda c, m: next((k for k in rm if k.endswith(f".{c}.{m}")), None)
        det, fal = [], []
        for c, g, o, its in hechos:
            ko, kg = idd(c, o), idd(c, g)
            if rm.get(ko) == rb.get(ko) == "ok" and rm.get(kg) != "ok" and rb.get(kg) == "ok":
                det.append(its)
            if rb.get(ko) == "ok" and rb.get(kg) != "ok":
                fal.append((its, rb.get(kg)))
        detecta += bool(det); falso += bool(fal)
        print(f"{etiqueta:28} gemelos {len(hechos)}  detecta {det}  falso rojo {fal}")
    print(f"detecta en {detecta}/{n}; falso rojo en {falso}/{n}")


if __name__ == "__main__":
    main()
