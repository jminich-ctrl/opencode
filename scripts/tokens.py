#!/usr/bin/env python3
"""Los tokens de diseño de un proyecto: verificarlos y emitirlos para cada interfaz.

  python3 scripts/tokens.py verificar diseno/tokens.json
  python3 scripts/tokens.py css    diseno/tokens.json > static/tokens.css
  python3 scripts/tokens.py js     diseno/tokens.json > src/tokens.js
  python3 scripts/tokens.py python diseno/tokens.json > src/tokens.py
  python3 scripts/tokens.py terminal diseno/tokens.json > src/colores.py

`tokens.json` es la única fuente (experimentos/preregistro-diseno-visual.md, E3): un subconjunto
de DTCG 2025.10 —`$type` color, dimension, fontFamily y number; temas `claro` y `oscuro` bajo
`color`— con los roles de FORMA.md, regla 17. Lo demás se GENERA, así que un valor no puede
estar en el CSS y no en los tokens.

`verificar` es un juez: sale 0 si cumple, 1 si no, 2 si no hay material. Cumplir es la regla de
los valores por omisión del pre-registro, la misma para cualquier paleta: cada rol en los dos
temas, cada par de `$extensions.metodo.pares` con el contraste WCAG 2.2 que declara, escala de
tipo con razón entre 1,1 y 1,6 y espacio en múltiplos enteros de px. Al pasar dice qué miró.
"""
import json
import math
import pathlib
import sys

ROLES_DE_COLOR = ("fondo", "superficie", "borde", "texto", "texto-secundario", "acento", "foco",
                  "peligro", "deshabilitado")
TEMAS = ("claro", "oscuro")
PASOS_DE_TIPO = (-1, 0, 1, 2, 3, 4)          # pequeño, cuerpo, h4… h1
PASOS_DE_ESPACIO = (1, 2, 3, 4, 6, 8, 12, 16)  # múltiplos de la unidad
# Los pares que se miden SIEMPRE, con el mínimo de WCAG 2.2: texto (1.4.3) y componentes de
# interfaz (1.4.11). `$extensions.metodo.pares` puede agregar pares o subir un mínimo, nunca
# bajarlo: si el umbral lo escribiera el autor de la paleta, `[texto, fondo, 1.0]` pasaría
# (revisión G2 de Qwen). `deshabilitado` no tiene mínimo: WCAG lo exime.
PARES_MINIMOS = tuple((a, b, 4.5) for a in ("texto", "texto-secundario", "acento", "peligro")
                      for b in ("fondo", "superficie")) + \
                tuple((a, b, 3.0) for a in ("foco", "borde") for b in ("fondo", "superficie"))
GENERICAS = ("serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif",
             "ui-monospace", "cursive", "fantasy")
TIPO_MINIMO = 12   # el paso más chico de la escala, en px


def hex_a_rgb(valor):
    """`#rgb` o `#rrggbb` → (r, g, b) en 0..255. ValueError si no es un color hex."""
    v = valor.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6 or any(c not in "0123456789abcdefABCDEF" for c in v):
        raise ValueError(f"«{valor}» no es un color #rrggbb")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def luminancia(rgb):
    """Luminancia relativa de WCAG 2.2."""
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    """La razón de contraste WCAG entre dos colores hex, de 1 a 21."""
    la, lb = sorted((luminancia(hex_a_rgb(a)), luminancia(hex_a_rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def valor(token):
    """El `$value` de un token DTCG; una dimensión se devuelve en px como número."""
    v = token["$value"]
    tipo = token.get("$type")
    if tipo == "dimension":
        if isinstance(v, dict):
            if v.get("unit") != "px":
                raise ValueError(f"dimensión en «{v.get('unit')}»: este subconjunto usa px")
            v = v.get("value")
        elif isinstance(v, str) and v.endswith("px"):
            v = v[:-2]
        tipo = "number"
    if tipo == "number":
        # Un número es un número: "16" pasaba `float()` en el verificador y reventaba en el
        # emisor, que hacía cuentas con el valor crudo. Verde y CSS vacío.
        try:
            return float(v)
        except (TypeError, ValueError):
            raise ValueError(f"«{v}» no es un número")
    return v


def leer(ruta):
    """Los tokens normalizados: {'color': {tema: {rol: hex}}, 'familia', 'base', 'razon', 'unidad', 'pares'}."""
    datos = json.loads(pathlib.Path(ruta).read_text())
    colores = {t: {r: valor(tok) for r, tok in datos["color"][t].items()}
               for t in datos.get("color", {})}
    return {
        "color": colores,
        "familia": valor(datos["tipo"]["familia"]),
        "base": valor(datos["tipo"]["base"]),
        "razon": valor(datos["tipo"]["razon"]),
        "unidad": valor(datos["espacio"]["unidad"]),
        "pares": pares_a_medir(datos.get("$extensions", {}).get("metodo.pares", [])),
    }


def pares_a_medir(extra):
    """Los mínimos fijos, más los pares que agrega el proyecto; de dos mínimos, el mayor."""
    minimos = {(a, b): m for a, b, m in PARES_MINIMOS}
    for a, b, m in extra:
        minimos[(a, b)] = max(float(m), minimos.get((a, b), 0.0))
    return [[a, b, m] for (a, b), m in minimos.items()]


def problemas(t):
    """La lista de incumplimientos de la regla; vacía si cumple."""
    malos = []
    for tema in TEMAS:
        if tema not in t["color"]:
            malos.append(f"falta el tema «{tema}»")
            continue
        faltan = [r for r in ROLES_DE_COLOR if r not in t["color"][tema]]
        if faltan:
            malos.append(f"tema {tema}: faltan los roles {', '.join(faltan)}")
        for rol, v in t["color"][tema].items():
            try:
                hex_a_rgb(v)
            except ValueError as e:
                malos.append(f"tema {tema}, {rol}: {e}")
    for par in t["pares"]:
        a, b, minimo = par
        for tema in TEMAS:
            c = t["color"].get(tema, {})
            if a in c and b in c:
                try:
                    r = contraste(c[a], c[b])
                except ValueError:
                    continue
                if r < minimo:
                    # Truncado y no redondeado: 4,499 no se informa como «4.50» al lado de un 4,5.
                    malos.append(f"tema {tema}: {a} sobre {b} tiene contraste "
                                 f"{math.floor(r * 100) / 100:.2f}, y el par pide {minimo}")
            else:
                malos.append(f"tema {tema}: el par {a}/{b} nombra un rol que no está")
    if not (1.1 <= float(t["razon"]) <= 1.6):
        malos.append(f"la razón de la escala de tipo es {t['razon']}: fuera de 1,1–1,6")
    if float(t["base"]) < 14:
        malos.append(f"el tipo base es {_num(t['base'])}px: por debajo de 14 no se lee")
    elif min(escala_de_tipo(t).values()) < TIPO_MINIMO:
        malos.append(f"el paso más chico de la escala de tipo da {min(escala_de_tipo(t).values())}px: "
                     f"por debajo de {TIPO_MINIMO} no se lee")
    fam = t["familia"] if isinstance(t["familia"], list) else [t["familia"]]
    if not fam or fam[-1] not in GENERICAS:
        malos.append(f"la familia de tipo no termina en una genérica ({', '.join(GENERICAS[:3])}…): "
                     f"si la primera no está, el navegador cae en la suya")
    if float(t["unidad"]) != int(t["unidad"]) or t["unidad"] <= 0:
        malos.append(f"la unidad de espacio es {_num(t['unidad'])}px: tiene que ser un entero positivo")
    return malos


def escala_de_tipo(t):
    """{paso: px} con la escala modular, redondeada a medio píxel."""
    return {n: math.floor(t["base"] * t["razon"] ** n * 2 + 0.5) / 2 for n in PASOS_DE_TIPO}


def escala_de_espacio(t):
    """{paso: px}: múltiplos enteros de la unidad."""
    return {n: int(t["unidad"]) * n for n in PASOS_DE_ESPACIO}


def _num(x):
    return int(x) if float(x) == int(x) else x


def _familia(t):
    f = t["familia"]
    # Sólo se cita un nombre con espacios: `system-ui` o `-apple-system` citados dejan de ser
    # palabras clave y pasan a ser el nombre literal de una fuente que no existe.
    return ", ".join(f'"{x}"' if " " in x else x for x in f) if isinstance(f, list) else f


def css(t):
    """Custom properties: el tema claro en :root, el oscuro por preferencia del sistema y por
    `data-tema="oscuro"` (que gana si está)."""
    def colores(tema, sangria):
        return "".join(f"{sangria}--color-{r}: {v};\n" for r, v in t["color"][tema].items())
    fuera = [":root {\n", colores("claro", "  "), f"  --tipo-familia: {_familia(t)};\n"]
    # El tipo en rem, sobre los 16px del navegador: respeta el tamaño que eligió quien lee.
    fuera += [f"  --tipo-{n if n >= 0 else 'menos' + str(-n)}: {_num(round(px / 16, 4))}rem;\n"
              for n, px in escala_de_tipo(t).items()]
    fuera += [f"  --espacio-{n}: {_num(px)}px;\n" for n, px in escala_de_espacio(t).items()]
    # `color-scheme` por tema: con «light dark» fijo, data-tema="claro" en un sistema oscuro
    # pintaba barras y controles en oscuro sobre variables claras (revisión G2 de Qwen).
    fuera += ["  color-scheme: light;\n}\n",
              "@media (prefers-color-scheme: dark) {\n  :root:not([data-tema=\"claro\"]) {\n",
              colores("oscuro", "    "), "    color-scheme: dark;\n  }\n}\n",
              ":root[data-tema=\"oscuro\"] {\n", colores("oscuro", "  "), "  color-scheme: dark;\n}\n"]
    return "".join(fuera)


def como_dict(t):
    """Lo que emiten js y python: colores por tema, escalas y familia."""
    return {"color": t["color"], "tipo": {str(n): _num(px) for n, px in escala_de_tipo(t).items()},
            "espacio": {str(n): px for n, px in escala_de_espacio(t).items()},
            "familia": t["familia"]}


def ansi_mas_cercano(hexa):
    """El índice 0..7 del color básico de terminal más cercano (curses.COLOR_*)."""
    basicos = [(0, 0, 0), (205, 0, 0), (0, 205, 0), (205, 205, 0), (0, 0, 238), (205, 0, 205),
               (0, 205, 205), (229, 229, 229)]
    r, g, b = hex_a_rgb(hexa)
    return min(range(8), key=lambda i: (basicos[i][0] - r) ** 2 + (basicos[i][1] - g) ** 2 + (basicos[i][2] - b) ** 2)


def terminal(t):
    """Un módulo Python para curses: por rol, el color en 0..1000 (para `init_color`) y el
    básico más cercano (para terminales sin colores redefinibles). Tema oscuro: el de terminal."""
    filas = []
    for rol, v in t["color"]["oscuro"].items():
        r, g, b = (round(c * 1000 / 255) for c in hex_a_rgb(v))
        filas.append(f'    "{rol}": {{"rgb1000": ({r}, {g}, {b}), "basico": {ansi_mas_cercano(v)}}},\n')
    return ('"""Colores por rol para curses. Generado por scripts/tokens.py: no se edita a mano."""\n'
            "COLORES = {\n" + "".join(filas) + "}\n")


def main(argv):
    if len(argv) != 3 or argv[1] not in ("verificar", "css", "js", "python", "terminal"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    ruta = pathlib.Path(argv[2])
    if not ruta.is_file():
        print(f"⊘ no hay {ruta}: no verifiqué ningún token")
        return 2
    try:
        t = leer(ruta)
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        print(f"✗ {ruta} no se puede leer como tokens: {type(e).__name__}: {e}")
        return 1
    malos = problemas(t)
    if argv[1] == "verificar":
        for m in malos:
            print(f"  ✗ {m}")
        if malos:
            return 1
        print(f"  ✓ tokens: {len(ROLES_DE_COLOR)} roles en {len(TEMAS)} temas, "
              f"{len(t['pares'])} pares de contraste en cada tema, escala de tipo "
              f"{_num(t['base'])}×{_num(t['razon'])}, espacio de {_num(t['unidad'])}px")
        return 0
    if malos:
        print(f"✗ {ruta} no cumple la regla; no emito nada: {malos[0]}", file=sys.stderr)
        return 1
    aviso = "Generado por scripts/tokens.py desde tokens.json: no se edita a mano."
    if argv[1] == "css":
        sys.stdout.write(f"/* {aviso} */\n" + css(t))
    elif argv[1] == "js":
        sys.stdout.write(f"// {aviso}\nexport const tokens = {json.dumps(como_dict(t), ensure_ascii=False, indent=2)};\n")
    elif argv[1] == "python":
        sys.stdout.write(f'"""{aviso}"""\nTOKENS = {json.dumps(como_dict(t), ensure_ascii=False, indent=4)}\n')
    else:
        sys.stdout.write(terminal(t))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
