# T36 — El formulario que el test manda no es contrato

**Estado:** hecha
**Depende de:** T35
**Archivos que podés tocar:** `scripts/_contrato.py`, `pruebas/test_metodo.py`

## Objetivo

En la tanda 6 del banco (2026-12-05), el enunciado v2 de T04 aclara que los campos de más se
ignoran. Luna y super escribieron el test que ese enunciado pide: mandar un campo extra con
`urlencode({..., "campo_extra": "x"})` y esperar 303.

El cruce de contrato lo rechazó tres veces como «clave que el enunciado no declara». Es un rojo
falso: esa clave es un dato que el test le manda al servidor, no algo que la implementación
tenga que devolver.

## Alcance

- Las claves de un diccionario literal que se pasa a `urlencode` (como `urlencode(...)` o como
  `urllib.parse.urlencode(...)`) no se cruzan con el enunciado.
- Las demás claves se siguen cruzando como antes: las de un diccionario esperado, las que se
  leen con un subíndice y las de un `.get`.

Lo que se pierde: detectar un test que manda un campo no declarado y espera un rechazo. Ese
caso tampoco se detectaba antes: el test de mini de la tanda 4 armó el cuerpo como texto y pasó.

## Criterio de terminado

`TestElFormularioQueElTestMandaNoEsContrato` en verde (2 tests). Contra el código anterior
falla el primero. El segundo es guarda.
