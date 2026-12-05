# T33 — El reintento de tests converge con la mutación

**Estado:** hecha
**Depende de:** T27
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `scripts/_comun.sh`, `pruebas/test_metodo.py`

## Objetivo

En la segunda tanda del autor de tests (T04, 2026-12-04/05) ningún modelo consiguió tests
aceptados en tres intentos, y los sobrevivientes de la mutación no bajaban entre intentos
(mini-k2: 12 → 16 → 17). Una revisión con tres agentes independientes encontró por qué, y
lo verifiqué en el código:

1. T27 reanuda el intento sólo si el rojo empieza con «sobreviven mutantes». Basta UN
   mutante en una línea no ejecutada para que `mutar.py` devuelva 3 y el rojo salga como «el
   test NO EJECUTA…»: en T04 eso pasó en los nueve rechazos, y no se reanudó ninguno. Cada
   intento reescribía la implementación y el reintento citaba líneas que ya no existían.
2. El reintento recibía 3 sobrevivientes (`head -3`) de entre 8 y 17, sin separar «ninguna
   prueba pasa por acá» de «pasa y ningún assert lo nota».
3. Con el código 3 el mensaje aconsejaba «Mockeá lo de ABAJO» aunque el test no usara mocks.
4. `DETALLE_TESTS` no se limpiaba entre intentos: un rojo sin detalle heredaba el anterior
   (control-k2: un rechazo por mutación llegó con el texto «HUECO del plan»).

## Alcance

- El código 3 también reanuda, con las mismas condiciones de T27 (un solo rojo, misma base).
- `mutar.py` corre con `DETALLE=todos`, y el reintento recibe la lista entera en el detalle,
  partida en «líneas que ningún test ejecuta» y «líneas que se ejecutan y ningún assert
  nota». El motivo queda igual, porque el detector de ciclos compara motivos.
- El consejo del mock sale sólo si el test usa `mock` o `patch(`.
- El detalle se limpia al empezar los chequeos de cada intento.

Queda fuera, a propósito: dejar que el agente «pode» de su implementación descartable las
ramas que el enunciado no pide. Abre una puerta para que entren tests flojos y necesita su
propio pre-registro.

## Criterio de terminado

`TestElReintentoDeTestsConvergeConLaMutacion` en verde (5 tests), y en rojo los 5 contra
el código anterior.
