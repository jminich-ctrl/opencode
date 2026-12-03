# T15 — El cruce de contrato no acusa datos internos del test

**Estado:** hecha
**Depende de:** —
**Archivos que podés tocar:** `scripts/_contrato.py`, `pruebas/test_metodo.py`

## Objetivo

`_contrato.py` dio rojo en T07 del piloto de catálogo por seis claves:
`descripcion, href, name, poll_interval, titulo, value`. Ninguna era un
contrato inventado por el test:

- `href`, `name`, `value` son atributos del DOM que lee un `HTMLParser` del
  propio test (`attrs.get("href")` dentro de la subclase).
- `poll_interval` es un argumento de `serve_forever`, pasado como
  `threading.Thread(..., kwargs={"poll_interval": 0.01})`.
- `titulo` y `descripcion` el enunciado sí los declara, escritos «título» y
  «descripción».

El rojo empujó al autor de tests a reescribir su parser y costó intervención.

## Alcance

- No contar las claves que se leen dentro de una clase que hereda de
  `HTMLParser`.
- No contar las claves de un diccionario literal que se entrega como argumentos
  con nombre: el valor de `kwargs=` o un `**{...}`.
- Buscar la clave en el enunciado sin distinguir tildes.
- Seguir marcando una clave de producto que el test obliga fuera de esos casos
  y que el enunciado no declara.

## Criterio de terminado

El test real del intento (`fallidos-T07/parche-20261202T233609Z.diff`) contra su
enunciado sale 0. Cada exclusión tiene un control que sigue en rojo cuando la
misma clave es un campo de producto sin declarar.
