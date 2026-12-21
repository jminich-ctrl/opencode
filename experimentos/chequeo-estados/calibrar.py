"""Calibración del chequeo de estados (experimentos/preregistro-chequeo-estados.md).
Uso: python3 -I -B calibrar.py"""
import pathlib, re, sys
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
import _estados  # noqa: E402

PC = pathlib.Path("/Users/jose/prueba-clasificados-metodo")


def casos():
    """(etiqueta, tarea, test) del corpus pre-registrado."""
    for c in sorted((PC / "banco-estados-20261220-r1").glob("P?-?")):
        t = c / "proyecto" / "tests" / "test_vistas_catalogo.py"
        if not t.exists():
            alt = sorted(c.glob("tests-T06a/tests/test_vistas_catalogo.py"))
            t = alt[0] if alt else None
        tarea = next((c / "proyecto" / "tareas").glob("T06a-*.md"))
        if t:
            yield f"banco/{c.name}", tarea, t
    for p in sorted((PC / "fase2-ab-20261218").glob("ola*/U*/proyecto")):
        plan = (p / "PLAN.md").read_text(errors="replace") if (p / "PLAN.md").exists() else ""
        for tarea in sorted((p / "tareas").glob("T*.md")):
            tid = tarea.name.split("-")[0]
            m = re.search(rf"^\| *{tid} *\| *`?([^ |`]+)`? *\|", plan, re.M)
            if not m or not _estados.parametros_de_estado(tarea.read_text(errors="replace")):
                continue
            t = p / m.group(1)
            if t.exists():
                yield f"fase2/{p.parent.parent.name}/{p.parent.name}/{tid}", tarea, t


def main():
    filas = []
    for etiqueta, tarea, test in casos():
        rc, msj = _estados.chequear(tarea.read_text(errors="replace"), test.read_text(errors="replace"))
        marcados = [int(x) for x in re.findall(r"^  \[C(\d+)\]", msj, re.M)]
        textos = re.findall(r"^  \[C\d+\] (.*)$", msj, re.M)
        cita = bool(re.search(r"\[C\d+\]", test.read_text(errors="replace")))
        filas.append((etiqueta, marcados, textos, cita))
        print(f"{etiqueta:32} {'cita' if cita else 'NO CITA'} marcados {marcados}")
    # El par: el test aceptado de P1-3 y la misma copia con [C6] llamado con un aviso.
    c = PC / "banco-estados-20261220-r1" / "P1-3" / "proyecto"
    tarea = next((c / "tareas").glob("T06a-*.md")).read_text()
    test = (c / "tests" / "test_vistas_catalogo.py").read_text()
    i = test.index("def test_c6_")
    j = test.index("\n    def ", i + 1)
    corregido = test[:i] + test[i:j].replace("vistas.pagina_avisos([])",
        'vistas.pagina_avisos([{"id": 1, "titulo": "t", "descripcion": "d", "categoria": "hogar", '
        '"precio_centavos": 100, "foto_url": ""}])') + test[j:]
    assert corregido != test
    sin = [int(x) for x in re.findall(r"^  \[C(\d+)\]", _estados.chequear(tarea, corregido)[1], re.M)]
    pub = lambda ts: any("«Publicar»" in t for t in ts)
    vac = lambda ts: any(t.startswith("Sin avisos") for t in ts)
    banco = [f for f in filas if f[0].startswith("banco/")]
    citan = [f for f in banco if f[3]]
    print(f"literal (8 del banco, por número): C6 en {sum(6 in f[1] for f in banco)}/{len(banco)}")
    par = all(pub(f[2]) for f in citan) and 6 not in sin and not any(vac(f[2]) for f in filas)
    print(f"par por texto: «Publicar» en {sum(pub(f[2]) for f in citan)}/{len(citan)} de los que citan; "
          f"corregido marca {sin}; «Sin avisos» marcado en {sum(vac(f[2]) for f in filas)} "
          f"→ {'se cumple' if par else 'FALLA'}")
    for f in filas:
        for t in f[2]:
            print(f"   {f[0]:28} {t[:90]}")
    ns = sorted(len(f[1]) for f in filas if f[3])
    print(f"ítems marcados por test: mediana {ns[len(ns) // 2] if ns else '-'}, n={len(ns)}, {ns}")


if __name__ == "__main__":
    main()
