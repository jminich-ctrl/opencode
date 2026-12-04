# Pre-registro — piloto autónomo 6: Luna de arquitecto, con T24

Escrito antes de lanzar. Es el piloto 5 repetido sin cambios de diseño
(`piloto-autonomo-4-luna.md`): copia nueva de `catalogo` en `d08764f`, Luna de arquitecto
y Qwen de tester y ejecutor. El método suma T24: el presupuesto de vueltas de G0 se
recalcula después de cada vuelta, con un tope de 8. Una sola corrida, sin relanzar.

Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-6-20261203/`.

## Predicción

G0 verde: 80 %. Llega a ejecutar tareas: 75 %. Cierre autónomo completo: 20 %.

## Resultado

**G0 rojo por punto muerto en la vuelta 2 (275 s). No se llegó a ejecutar.** Falló la
predicción (80 % de G0 verde).

- **Vuelta 1:** Luna escribió 9 tareas, una capa por tarea, sin rojos de forma ni de
  coherencia. Quedó un rojo de cobertura: `buscar`.
- **Vuelta 2:** un pedido dedicado sólo a «1 sin ninguna tarea que los cubra: buscar».
  El plan quedó con el mismo rojo, y el arnés cortó por punto muerto.

### Atribución

**Defecto del método.** `buscar` estaba cubierto: T08 «Filtrar avisos en datos», T09
«Representar filtros de búsqueda» y T10 «Aplicar filtros por HTTP». `cobertura.py` pide
que la **clave** aparezca tal cual en una fila de la tabla de tareas, y «búsqueda» no
contiene «buscar». El rojo afirmaba algo falso («sin ninguna tarea que los cubra») y no
decía el mecanismo; `FORMA.md` tampoco lo dice. El arquitecto no tenía cómo saber qué
cambiar. Se corrige en T25.

T24 no llegó a actuar: con un solo defecto pendiente el presupuesto no crece, y el punto
muerto corta antes.
