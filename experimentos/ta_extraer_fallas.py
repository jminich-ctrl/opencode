"""Resume la salida de `unittest` para el reintento del ejecutor (brazo TA).

Por cada test rojo: su excepción y la última línea del proyecto que la lanzó. Además, las
excepciones del lado del servidor HTTP, que el cliente sólo ve como «conexión cortada».
Medido en la ola 2 de la fase 2: el extractor anterior buscaba líneas `\w*Error` y devolvía
vacío para `http.client.RemoteDisconnected`; Qwen repitió el mismo rojo tres veces sin ver
el `TypeError` del servidor que lo causaba.
"""
import re, sys
t = sys.stdin.read()
def excepcion(lineas):
    """Última línea de excepción de un traceback, con el último archivo del proyecto que lo lanzó."""
    exc = [l for l in lineas if l and not l[0].isspace() and re.match(r"[\w.]+(:|$)", l)
           and not l.startswith(("Traceback", "FAIL:", "ERROR:", "Exception occurred"))]
    donde = [l.strip() for l in lineas if l.strip().startswith('File "') and "/lib/python" not in l]
    m = re.match(r'File ".*?/((?:src|tests)/[^"]+)", line (\d+), in (\S+)', donde[-1]) if donde else None
    lugar = f"{m.group(1)}:{m.group(2)} en {m.group(3)}" if m else ""
    return ((exc[-1].strip() if exc else "") + (f"  [{lugar}]" if lugar else ""))[:300]
for b in re.split(r"\n=+\n", t):
    m = re.match(r"(FAIL|ERROR): (\S+)", b.strip())
    if m:
        print(f"- {m.group(1)} {m.group(2)}: {excepcion((b.split(chr(10)+'-'*70) + [''])[1].splitlines())}")
vistos = []
for m in re.finditer(r"Exception occurred during processing of request.*?\n(.*?)\n-{40}", t, re.S):
    e = excepcion(m.group(1).splitlines())
    if e not in vistos: vistos.append(e)
for e in vistos[:5]:
    print(f"- excepción en el servidor (el cliente vio la conexión cortada): {e}")
