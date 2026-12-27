"""Pre-registro `preregistro-uso-por-frase.md`: el pedido al modelo autor de las pruebas de uso.

    python3 -I uso_por_frase.py pedir|pedir-con-pista <plan congelado> <salida.txt>

Sólo arma el texto; no llama a ningún modelo.
"""
import sys
from pathlib import Path

PEDIDO = """Sos quien escribe las pruebas de uso de un producto, desde el encargo y antes de que exista.
Recorré el encargo ENTERO__PISTA__ y escribí una prueba por cada frase que una persona podría comprobar usando el producto terminado.

Reglas:
1. Exigí sólo lo que el encargo dice. Si no fija un texto, una etiqueta HTML, un orden o un código, no
   lo exijas: comprobá lo que la persona consigue. Un texto literal va sólo si el encargo lo cita.
2. Si la frase vale en más de un estado del producto, comprobala en cada uno.
3. Una prueba no depende de otra: cada una arranca con datos vacíos y crea los suyos.
4. Que falle con un AssertionError que diga qué esperaba y qué obtuvo.
5. Sólo biblioteca estándar.

Entregá SÓLO un módulo de Python, sin explicación, con esta forma:

from avisos import servidor, pedir   # ya existen, abajo está su código

def prueba_x(base):          # base: ruta de un archivo de datos que todavía no existe
    with servidor(base) as conexion:
        estado, destino, html = pedir(conexion, "GET", "/")
        assert estado == 200, estado

PRUEBAS = [("nombre_corto", "frase citada del encargo", "TNN", prueba_x), ...]

TNN es la PRIMERA tarea del plan después de la cual, con todas las anteriores integradas, la prueba puede
pasar.
"""


def pedido(plan, pista=False):
    """El texto completo del pedido; con `pista` nombra las secciones del encargo (brazo informativo)."""
    uso = (plan / 'pruebas-de-uso' / 'avisos.py').read_text()
    ayudantes = uso[:uso.index('def publicar(')]
    tareas = ''.join(f'\n### {f.name}\n{f.read_text()}' for f in sorted((plan / 'tareas').glob('T0[5-8]*.md')))
    reglas = PEDIDO.replace('__PISTA__', ', incluidas las decisiones cerradas y el contrato,' if pista else '')
    return (f'{reglas}\n## ENCARGO\n{(plan / "OBJETIVO.md").read_text()}\n## TAREAS (T01 a T04 ya están hechas: '
            f'publicar y listar)\n{tareas}\n## avisos.py\n{ayudantes}')


if __name__ == '__main__':
    Path(sys.argv[3]).write_text(pedido(Path(sys.argv[2]), sys.argv[1] == 'pedir-con-pista'))
