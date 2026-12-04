# Pre-registro — piloto autónomo 5: Luna de arquitecto, con T23

Escrito antes de lanzar. Es el piloto 4 repetido sin cambios de diseño
(`piloto-autonomo-4-luna.md`): copia nueva de `catalogo` en `d08764f`, Luna de arquitecto
con `MODELO=openai/gpt-6-luna`, y Qwen de tester y ejecutor. El método suma T23. Una sola
corrida, sin relanzar. Si G0 sale rojo, termina ahí.

Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-5-20261203/`.

## Predicción

G0 verde: 75 %. Llega a ejecutar tareas: 70 %. Cierre autónomo completo: 20 %, con el
cuello en las tareas de rutas que escribe e implementa Qwen.

## Resultado

**G0 rojo después de 3 vueltas (281 s). No se llegó a ejecutar.** Falló la predicción
principal (75 % de G0 verde): con el mismo modelo y el mismo encargo, el piloto 4 había
dado verde en una vuelta.

| Vuelta | Qué recibió para arreglar | Rojos al terminar la vuelta |
|---|---|---|
| 1 | escribir el plan | T09 cruza dos capas, T11 cruza dos capas, `buscar` sin nombrar en la tabla |
| 2 | sólo T09 | partió T09 bien; introdujo una dependencia (`T09` en el enunciado de T11, `T09b` en la tabla); quedan T11 y `buscar` |
| 3 | sólo la dependencia | la arregló; quedan T11 y `buscar` |

### Atribución

- **Del modelo:** T11 cruza dos capas y el plan no nombra `buscar` en la tabla (lo
  cubren T08, T09a y T09b, pero con otras palabras). También la dependencia que introdujo
  en la vuelta 2. El piloto 4 no cometió ninguno de estos errores: es variación entre
  corridas del mismo modelo.
- **Del método, y es el que decide el rojo:** cada vuelta arregla un defecto, pero el
  presupuesto se ajustaba una sola vez, antes de la vuelta 1, cuando el plan no existe.
  Los dos defectos que quedaron nunca tuvieron su vuelta. Se corrige en T24.
