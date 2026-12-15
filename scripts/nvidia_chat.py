"""nvidia_chat.py <modelo> <pedido.txt> <salida.txt>: un pedido de chat a la API de NVIDIA.

Va en streaming, así que una respuesta lenta no corta por lectura. Deja el texto en <salida.txt>
y los datos de la llamada (segundos, estado, motivo de fin) en <salida.txt>.meta. La clave se lee
de ~/.config/nvidia/api_key y nunca se imprime. Sale con 0 si hubo texto, 2 si no.
"""
import json
import os
import sys
import time
import urllib.request

URL = "https://integrate.api.nvidia.com/v1/chat/completions"


def main():
    """Hace la llamada, con hasta tres intentos, y devuelve el código de salida."""
    modelo, pedido, salida = sys.argv[1:4]
    try:
        clave = open(os.path.expanduser("~/.config/nvidia/api_key")).read().strip()
    except OSError:
        print("sin clave de NVIDIA en ~/.config/nvidia/api_key", file=sys.stderr)
        return 2
    cuerpo = {"model": modelo, "messages": [{"role": "user", "content": open(pedido).read()}],
              "max_tokens": 32768, "temperature": 0.6, "stream": True}
    inicio = time.time()
    partes, fin, estado = [], None, "sin intentos"
    for intento in range(3):
        partes, fin = [], None
        try:
            req = urllib.request.Request(URL, data=json.dumps(cuerpo).encode(), headers={
                "Authorization": "Bearer " + clave, "Content-Type": "application/json",
                "Accept": "text/event-stream"})
            with urllib.request.urlopen(req, timeout=300) as r:
                for linea in r:
                    linea = linea.decode().strip()
                    if not linea.startswith("data:") or linea == "data: [DONE]":
                        continue
                    d = json.loads(linea[5:])
                    if not d.get("choices"):
                        continue
                    fin = d["choices"][0].get("finish_reason") or fin
                    texto = d["choices"][0].get("delta", {}).get("content")
                    if texto:
                        partes.append(texto)
            estado = "ok" if intento == 0 else f"ok (intento {intento + 1})"
            break
        except Exception as e:  # la red o la plataforma: se reintenta y se informa
            estado = "error: " + str(e)[:300]
            time.sleep(20)
    # Un corte a mitad del último intento deja texto a medias: no se entrega como respuesta
    # (revisión G2 de Ultra).
    texto = "".join(partes) if estado.startswith("ok") else ""
    with open(salida, "w") as f:
        f.write(texto)
    with open(salida + ".meta", "w") as f:
        json.dump({"modelo": modelo, "segundos": round(time.time() - inicio, 1), "fin": fin,
                   "estado": estado}, f)
    print(f"{modelo}: {estado}, {round(time.time() - inicio, 1)} s", file=sys.stderr)
    return 0 if texto.strip() else 2


if __name__ == "__main__":
    sys.exit(main())
