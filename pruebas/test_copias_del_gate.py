"""T08 del plan de ajuste: las copias de gate.sh no divergen de la plantilla sin que un test lo diga.

Regla ([C1], [C2]): fuera de los bloques `# DIFERENCIA-INICIO reemplaza N` … `# DIFERENCIA-FIN`,
las líneas de lógica (sin comentarios ni blancos, sin sangría) de cada copia son las de
`plantillas/gate.sh`, en el mismo orden. Cada bloque reemplaza exactamente N líneas de lógica
contiguas de la plantilla (0 = se inserta) y tiene su `# DIFERENCIA: <motivo>` al principio del
archivo. El N es lo que impide que un bloque «absorba» una línea de la plantilla borrada a su lado
(revisión G2 de Codex, 2026-12-11).
"""
import difflib
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTILLA = os.path.join(RAIZ, "plantillas", "gate.sh")
# Descubiertas, no listadas: una copia nueva quedaba fuera de la regla sin que nada lo dijera
# (revisión G2 de Codex, 2026-12-25). Toda copia del repo es un `<dir>/scripts/gate.sh`.
import glob
COPIAS = sorted(p for p in glob.glob(os.path.join(RAIZ, "*", "scripts", "gate.sh"))
                if os.path.realpath(p) != os.path.realpath(PLANTILLA))


def logica(texto):
    """Las líneas de lógica de un script: sin blancos ni comentarios de línea entera, sin sangría."""
    return [l.strip() for l in texto.splitlines() if l.strip() and not l.strip().startswith("#")]


def divergencias(plantilla, copia):
    """Devuelve la lista de problemas de `copia` contra `plantilla`; vacía si cumple la regla."""
    problemas, tokens, bloque, n_bloques, reemplaza = [], [], None, 0, {}
    declaradas = sum(1 for l in copia.splitlines() if l.strip().startswith("# DIFERENCIA:"))
    for l in copia.splitlines():
        s = l.strip()
        if s.startswith("# DIFERENCIA-INICIO"):
            if bloque is not None:
                problemas.append("un bloque DIFERENCIA abre adentro de otro")
            bloque = n_bloques = n_bloques + 1
            m = re.match(r"# DIFERENCIA-INICIO reemplaza (\d+)$", s)
            if not m:
                problemas.append(f"el bloque DIFERENCIA {bloque} no dice cuántas líneas de la "
                                 f"plantilla reemplaza («# DIFERENCIA-INICIO reemplaza N»)")
            reemplaza[bloque] = int(m.group(1)) if m else 0
            tokens.append(f"\0BLOQUE {bloque}")
        elif s.startswith("# DIFERENCIA-FIN"):
            if bloque is None:
                problemas.append("un DIFERENCIA-FIN sin su INICIO")
            bloque = None
        elif bloque is None and s and not s.startswith("#"):
            tokens.append(s)
    if bloque is not None:
        problemas.append(f"el bloque DIFERENCIA {bloque} no se cierra")
    if declaradas != n_bloques:
        problemas.append(f"{n_bloques} bloque(s) DIFERENCIA y {declaradas} «# DIFERENCIA: <motivo>»: "
                         f"cada bloque declara su motivo")
    p = logica(plantilla)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, p, tokens, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        propias = [t for t in tokens[j1:j2] if not t.startswith("\0BLOQUE")]
        bloques = [int(t.split()[-1]) for t in tokens[j1:j2] if t.startswith("\0BLOQUE")]
        if bloques and not propias and sum(reemplaza[b] for b in bloques) != i2 - i1:
            problemas.append(f"el/los bloque(s) {bloques} declaran reemplazar "
                             f"{sum(reemplaza[b] for b in bloques)} línea(s) y en ese lugar faltan "
                             f"{i2 - i1} de la plantilla: " + " | ".join(p[i1:i2][:5]))
        if propias:
            problemas += [f"línea de la copia que la plantilla no tiene, fuera de bloque: {t}"
                          for t in propias]
        elif j1 == j2:
            problemas += [f"línea de la plantilla que falta en la copia, fuera de bloque: {t}"
                          for t in p[i1:i2]]
    return problemas


class TestCopiasDelGate(unittest.TestCase):
    def leer(self, ruta):
        with open(ruta, encoding="utf-8") as f:
            return f.read()

    def test_las_copias_se_descubren(self):
        """Si el descubrimiento no encuentra ninguna, los tests de copias pasan sobre nada."""
        self.assertGreaterEqual(len(COPIAS), 2, COPIAS)
        self.assertNotIn(os.path.realpath(PLANTILLA), [os.path.realpath(c) for c in COPIAS])

    def test_las_copias_reales_cumplen(self):
        """[C1][C2][C3] Cada copia = la plantilla, salvo sus bloques declarados."""
        plantilla = self.leer(PLANTILLA)
        for copia in COPIAS:
            with self.subTest(copia=os.path.relpath(copia, RAIZ)):
                problemas = divergencias(plantilla, self.leer(copia))
                self.assertEqual(problemas, [], "\n".join(problemas[:30]))

    def test_las_copias_traen_el_vacio_rojo(self):
        """[C3] La regla de T04 llega a las copias: no puede quedar adentro de un bloque."""
        for copia in COPIAS:
            with self.subTest(copia=os.path.relpath(copia, RAIZ)):
                texto = self.leer(copia)
                self.assertIn("VACIOS_LEGITIMOS=", texto)
                self.assertIn('rojo "⊘ no declarado como legítimo: $1"', texto)

    def test_una_linea_cambiada_fuera_de_bloque_da_rojo_y_la_nombra(self):
        """[C2] La siembra: una línea de lógica cambiada sin bloque."""
        plantilla = self.leer(PLANTILLA)
        original = 'rojo() { echo "  ✗ $1"; FALLOS=$((FALLOS+1)); }'
        self.assertIn(original, plantilla)
        sembrada = plantilla.replace(original, 'rojo() { echo "  ✗ $1"; FALLOS=$((FALLOS+0)); }')
        problemas = divergencias(plantilla, sembrada)
        self.assertTrue(any("FALLOS+0" in p for p in problemas), problemas)

    def test_una_linea_borrada_fuera_de_bloque_da_rojo(self):
        """[C2] Borrar un chequeo de la copia también es divergir."""
        plantilla = self.leer(PLANTILLA)
        linea = 'verde() { echo "  ✓ $1"; }'
        self.assertIn(linea, plantilla)
        problemas = divergencias(plantilla, plantilla.replace(linea + "\n", ""))
        self.assertTrue(any("falta en la copia" in p and "verde()" in p for p in problemas), problemas)

    def test_un_bloque_declarado_se_admite(self):
        """[C1] Reemplazar un tramo dentro de un bloque con su motivo es legítimo."""
        plantilla = self.leer(PLANTILLA)
        original = 'CODIGO="src"'
        self.assertIn(original, plantilla)
        copia = ("# DIFERENCIA: el código vive en backend/app\n"
                 + plantilla.replace(original, '# DIFERENCIA-INICIO reemplaza 1\nCODIGO="backend/app"\n# DIFERENCIA-FIN'))
        self.assertEqual(divergencias(plantilla, copia), [])

    def test_un_bloque_no_absorbe_una_linea_borrada_a_su_lado(self):
        """[C2] Borrar la línea que sigue a un bloque no se esconde en el bloque."""
        plantilla = self.leer(PLANTILLA)
        original = 'CODIGO="src"'
        i = plantilla.index(original)
        sigue = plantilla.index("\n", i) + 1
        # la próxima línea de lógica después de CODIGO="src"
        resto = plantilla[sigue:].splitlines(keepends=True)
        k = next(n for n, l in enumerate(resto) if l.strip() and not l.strip().startswith("#"))
        borrada = resto[k].strip()
        copia_resto = "".join(resto[:k] + resto[k + 1:])
        copia = ("# DIFERENCIA: el código vive en backend/app\n" + plantilla[:i]
                 + '# DIFERENCIA-INICIO reemplaza 1\nCODIGO="backend/app"\n# DIFERENCIA-FIN\n'
                 + copia_resto)
        problemas = divergencias(plantilla, copia)
        self.assertTrue(problemas, f"se absorbió el borrado de: {borrada}")

    def test_un_bloque_sin_motivo_no_vale(self):
        """[C1] Un bloque sin «# DIFERENCIA: <motivo>» es una diferencia sin declarar."""
        plantilla = self.leer(PLANTILLA)
        copia = plantilla.replace('CODIGO="src"', '# DIFERENCIA-INICIO reemplaza 1\nCODIGO="backend/app"\n# DIFERENCIA-FIN')
        self.assertTrue(any("declara su motivo" in p for p in divergencias(plantilla, copia)))


if __name__ == "__main__":
    unittest.main()
