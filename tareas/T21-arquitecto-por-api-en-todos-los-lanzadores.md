# T21 — El arquitecto por API, igual en todos los lanzadores

**Estado:** hecha
**Depende de:** T20
**Archivos que podés tocar:** `scripts/replanificar-coherencia.sh`, `scripts/planificar.sh`, `pruebas/test_metodo.py`

## Objetivo

El piloto del 2026-12-03 mostró que el arquitecto de ColabHive no entra en su tope de
salida de 4600 tokens. Para el próximo piloto el arquitecto va por API con `MODELO=`, y
dos lugares no lo soportaban:

- `replanificar-coherencia.sh` armaba `colabhive/$MODELO` a mano y, con `MODELO=`
  puesto, dejaba de pasar `--agent arquitecto`. Es el defecto que `replanificar.sh`
  corrigió el 2026-11-22.
- La sonda de `planificar.sh` consultaba siempre el modelo de la config, aunque fuera a
  correr otro.

## Alcance

- `replanificar-coherencia.sh`: `--agent arquitecto` siempre, y `--model` armado con
  `modelo_con_proveedor` cuando hay `MODELO=`.
- `planificar.sh`: la sonda consulta el modelo de `MODELO=` si está puesto, y el de la
  config si no.

## Criterio de terminado

Ningún lanzador arma el prefijo del proveedor a mano ni pierde el papel con `MODELO=`.
La sonda de G0 nombra el modelo que va a correr.
