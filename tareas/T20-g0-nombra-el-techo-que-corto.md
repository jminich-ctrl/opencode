# T20 — G0 nombra el techo que cortó, y el pedido suelto va a su directorio

**Estado:** hecha
**Depende de:** T18
**Archivos que podés tocar:** `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

En el piloto autónomo del 2026-12-03 (`experimentos/piloto-autonomo-2026-12-03.md`),
las dos llamadas del arquitecto se cortaron a mitad de frase en unos 720 s y 840 s, y
el techo es de 1200 s. Lo que se agotó fue `limit.output` = 4600 tokens. El mensaje de
G0 ROJO dijo igual «un pedido que no entra en el reloj», y así manda a mirar el techo
equivocado. Además, el pedido de la vuelta se guardó en `fallidos-plan-.` porque
`basename` recibía `…/catalogo/.`.

## Alcance

- Medir cuántos segundos duró la llamada principal de la vuelta.
- Si la llamada que habló sin escribir terminó lejos del reloj (menos del 90 % de
  `LIMITE_AGENTE`), el mensaje nombra el tope de salida del modelo, con su valor si la
  config lo declara. Si llegó al reloj, el mensaje del reloj queda como estaba.
- El directorio del pedido suelto se nombra con el nombre real del proyecto, no con `.`.

## Criterio de terminado

Una llamada de 720 s con un límite de 1200 s se informa como tope de salida, y una de
1195 s como reloj. Con `PROYECTO=.`, el pedido queda en `fallidos-plan-<directorio>`.
