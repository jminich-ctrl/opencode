# Pre-registro: ¿otra familia ve lo que una prueba de uso exige de más?

**Fecha:** 2026-12-27, 10:35, antes de la primera llamada. **Origen:** `preregistro-de-plan-a-producto.md`, Desvíos.

La calibración de las pruebas de uso mira que fallen sin producto. No mira que un producto correcto las pueda pasar: contra un
producto sano, 8 de las 15 de hoy dan rojo por algo que ni el encargo ni el plan dicen.

- **Material:** esas 15. De más, según la corrida contra el producto sano: turnos/reservar, turnos/choques y las 6 de gastos.
  Las otras 7 son el control. turnos/cancelar cuenta como control porque el plan fija su ruta.
- **Medida:** Qwen4-35B, una llamada por prueba, dos vueltas, con el encargo, las tareas y la prueba. No sabe las etiquetas.
- **Sirve** si en cada vuelta detecta al menos 7 de 8 por la causa verdadera (leída a mano) y acusa en falso a lo sumo a 1 de 7.
- **Si sirve**, entra como aviso en `metodo pruebas`, para que el agente corrija la prueba o complete el contrato. No frena.
- **Si no sirve**, no se ajusta el pedido sobre estas mismas 15: se cierra y se busca un control que no dependa de un modelo.
- **Límite:** las 6 de gastos comparten una sola causa, así que son tres causas distintas y no ocho.

## Resultado (2026-12-27, 10:50): no sirve

**Primera vuelta completa:** detecta 3 de 8 y acusa en falso a 2 de 7. No llega al 7 de 8. La segunda se cortó en la primera
prueba porque ya no podía cambiar el cierre («en cada vuelta»), y usaba la misma cuota que la corrida de turnos.

**Las etiquetas estaban mal.** Salieron de un solo producto sano por encargo. Con dos productos más por encargo, escritos por un agente
que no vio pruebas ni jueces, tres pruebas de recetas que eran «control» también reprueban productos correctos: `escalar` y
`leer` exigen el rótulo literal `porciones: N` en la salida, y `errores` llama a `escalar` sin la cantidad de porciones. Son 11 de
15, no 8. Con las etiquetas corregidas detecta 4 de 11 y acusa en falso a 1 de 4: el cierre no cambia.

**Lo que sí las encontró** fue ejecutarlas contra productos correctos escritos sin verlas. No se ajusta el pedido sobre estas 15.
