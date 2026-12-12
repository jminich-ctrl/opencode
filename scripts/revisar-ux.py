#!/usr/bin/env python3
"""revisar-ux.py <página.html>... : chequeos deterministas de UX/UI sobre HTML ya bajado.

Capa 1 del experto de UX (experimentos/preregistro-experto-ux.md). No levanta nada: la captura
de las páginas es del proyecto. La lista es cerrada y es la del pre-registro:

  1. sin estilos            ningún <style>, <link rel=stylesheet> ni atributo style
  2. sin viewport           falta <meta name=viewport>
  3. control sin nombre     input/select/textarea sin label, aria-label ni aria-labelledby
  4. imagen sin alt
  5. html sin lang
  6. acción sin texto       button o a[href] sin texto ni aria-label
  7. sin título             <title> ausente o vacío

Salida: 0 si no encontró nada, 1 si encontró algo, 2 (⊘) si no tuvo material para mirar. Un
directorio vacío o un HTML vacío no son «todo bien»: son «no miré nada».
"""
import sys
from html.parser import HTMLParser

SIN_NOMBRE = {"hidden", "submit", "button", "reset", "image"}
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
          "track", "wbr"}


class Pagina(HTMLParser):
    """Junta lo que los siete chequeos necesitan de una página."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.etiquetas = 0
        self.estilos = False
        self.viewport = False
        self.lang = None
        self.titulo = None
        self.en_titulo = False
        self.ids = set()
        self.ids_con_label = set()
        self.labels = []         # pila: [for, texto, índices de los controles que envuelve]
        self.controles = []      # [descripción, id, envuelto con texto, aria-label, aria-labelledby]
        self.imagenes_sin_alt = []
        self.acciones = []       # [descripción, texto acumulado, tiene_aria]
        self.pila_acciones = []

    def handle_starttag(self, t, attrs):
        a = {k: (v or "") for k, v in attrs}
        self.etiquetas += 1
        if "style" in a or t == "style" or (t == "link" and "stylesheet" in a.get("rel", "").lower().split()):
            self.estilos = True
        if t == "meta" and a.get("name", "").lower() == "viewport":
            self.viewport = True
        if t == "html":
            self.lang = a.get("lang", "").strip()
        if t == "title":
            self.en_titulo = True
            self.titulo = self.titulo or ""
        if a.get("id"):
            self.ids.add(a["id"])
        if t == "label":
            self.labels.append([a.get("for"), "", []])
        if (t == "input" and a.get("type", "text").lower() not in SIN_NOMBRE) or t in ("select", "textarea"):
            desc = f"<{t} name={a.get('name', '?')}>"
            for lab in self.labels:
                lab[2].append(len(self.controles))
            self.controles.append([desc, a.get("id"), False, bool(a.get("aria-label", "").strip()),
                                   a.get("aria-labelledby", "").split()])
        if t == "img" and "alt" not in a:
            self.imagenes_sin_alt.append(f"<img src={a.get('src', '?')[:60]}>")
        if t == "button" or (t == "a" and "href" in a):
            aria = bool(a.get("aria-label", "").strip())
            acc = [f"<{t}{' href=' + a['href'][:40] if t == 'a' else ''}>", "", aria]
            self.acciones.append(acc)
            if t not in VACIOS:
                self.pila_acciones.append(acc)
        if t == "img" and a.get("alt", "").strip():
            # Una imagen con alt dentro de un enlace le da nombre al enlace.
            for acc in self.pila_acciones:
                acc[1] += a["alt"]

    def handle_endtag(self, t):
        if t == "title":
            self.en_titulo = False
        if t == "label" and self.labels:
            # Un label cuenta sólo si tiene texto: `<label for="t"></label>` no nombra nada.
            para, texto, envueltos = self.labels.pop()
            if texto.strip():
                if para:
                    self.ids_con_label.add(para)
                for i in envueltos:
                    self.controles[i][2] = True
        if t in ("button", "a") and self.pila_acciones:
            self.pila_acciones.pop()

    def handle_data(self, d):
        if self.en_titulo:
            self.titulo += d
        for lab in self.labels:
            lab[1] += d
        for acc in self.pila_acciones:
            acc[1] += d


def revisar(ruta, texto):
    """Devuelve (hallazgos, controles inspeccionados) de una página; None si no hay HTML."""
    p = Pagina()
    p.feed(texto)
    p.close()
    if p.etiquetas == 0:
        return None
    h = []
    if not p.estilos:
        h.append("sin estilos: ningún <style>, <link rel=stylesheet> ni atributo style")
    if not p.viewport:
        h.append("sin <meta name=viewport>: en el teléfono se ve como escritorio achicado")
    for desc, ident, envuelto, aria, referidos in p.controles:
        # aria-labelledby vale si TODOS los ids a los que apunta existen en la página.
        por_ref = bool(referidos) and all(r in p.ids for r in referidos)
        if not (envuelto or aria or por_ref or (ident and ident in p.ids_con_label)):
            h.append(f"control sin nombre accesible: {desc}")
    for img in p.imagenes_sin_alt:
        h.append(f"imagen sin alt: {img}")
    if not p.lang:
        h.append("<html> sin lang")
    for desc, texto_acc, aria in p.acciones:
        if not (texto_acc.strip() or aria):
            h.append(f"acción sin texto: {desc}")
    if p.titulo is None or not p.titulo.strip():
        h.append("sin <title>, o vacío")
    return h, len(p.controles)


def main(rutas):
    """Revisa cada página, imprime los hallazgos y devuelve el código de salida."""
    if not rutas:
        print("  ⊘ no hay páginas que revisar: no se miró nada")
        return 2
    total, paginas, controles, sin_material = 0, 0, 0, []
    for ruta in rutas:
        try:
            with open(ruta, encoding="utf-8", errors="replace") as f:
                r = revisar(ruta, f.read())
        except OSError as e:
            sin_material.append(f"{ruta} ({e.strerror})")
            continue
        if r is None:
            sin_material.append(f"{ruta} (sin HTML)")
            continue
        hallazgos, n = r
        paginas += 1
        controles += n
        for x in dict.fromkeys(hallazgos):
            print(f"  ✗ {ruta}: {x}")
            total += 1
    for s in sin_material:
        print(f"  ⊘ {s}: no se miró")
    if paginas == 0:
        return 2
    print(f"     · inspeccionó: {paginas} página(s), {controles} control(es) de formulario")
    if total == 0 and not sin_material:
        print("  ✓ sin hallazgos de la lista cerrada (7 chequeos)")
    return 1 if total else (2 if sin_material else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
