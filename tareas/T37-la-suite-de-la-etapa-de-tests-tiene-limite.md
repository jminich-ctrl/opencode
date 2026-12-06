# T37 — La suite de la etapa de tests tiene límite de tiempo

**Estado:** hecha
**Depende de:** T35
**Archivos que podés tocar:** `scripts/escribir-tests.sh`, `pruebas/test_metodo.py`

## Objetivo

En la tanda 6 del banco (2026-12-05), un test de lightning levantó el servidor y nunca lo
apagó. El paso «pasa con la implementación» esperó 75 minutos, hasta que lo maté a mano.

La mutación ya cortaba por tiempo: un mutante que cuelga cuenta como muerto. Los pasos que
corren la suite entera no tenían límite. Un test que cuelga la suite es un test malo, y el
corte da el rojo que corresponde.

## Alcance

Las cuatro corridas de la suite en la etapa de tests van con `con_limite`, con
`LIMITE_SUITE`, que por omisión es 300 s:
- «falla sin la implementación»;
- «pasa con la implementación»;
- el brazo nulo;
- el detalle del rojo.

## Criterio de terminado

`TestLaSuiteDeLaEtapaDeTestsTieneLimite` en verde. Contra el código anterior, la etapa sigue
esperando y el test falla en su propio límite de 240 s.
