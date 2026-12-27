# Pre-registro — pruebas de uso escritas desde cada frase del encargo

Escrito el 2026-12-26, después del resultado de `preregistro-uso-contra-mutacion.md` y antes de pedirle
las pruebas a ningún modelo.

**Lo que ya se vio, y limita la lectura.** Son las mismas 66 unidades y ya sé cuáles están rotas y por
qué (14 de 17 por `acceso_a_publicar`). El autor de las pruebas no lo sabe: es un modelo que recibe
el encargo y el plan, sin el juez, sin las unidades y sin este archivo. El pedido lo escribe Claude, que
sí lo sabe: por eso pide reglas generales y no nombra ningún requisito. Un resultado a favor habilita
probarlo en otro producto; no confirma nada.

## Diseño

- **Autor:** Nemotron 3 Ultra 550B por NVIDIA, el arquitecto por omisión. Tres muestras con el mismo
  pedido (`uso_por_frase.py pedir`). Si una no trae un módulo que cargue, se repite una vez; si tampoco,
  cuenta como muestra que no cumple.
- **Entrega:** un módulo con una prueba por frase verificable: nombre, frase citada, primera tarea del
  plan después de la cual puede pasar, y la función.
- **Filtro, el único:** se descarta la prueba que pasa contra el servidor de página fija. No se
  descarta por fallar en el producto completo: en un proyecto real ese producto no existe. Se informa
  cuántas fallan ahí, que son rojos falsos seguros.
- **Exigidas a una unidad:** las que pasan en la base más las asignadas a su tarea.
- **Verdad, mutación y población:** las del estudio anterior, sin tocar. Dos pasadas; inestable, afuera.

## Regla

Una muestra **cumple** si detecta ≥ 80 % de las rotas, rechaza ≤ 10 % de las sanas y supera a la mutación
en las dos (9/17 y 22/49). **A favor** si cumplen al menos 2 de 3. Si no, **no alcanza**. Se informan las
tres, sin elegir la mejor, y la detección por requisito, porque 14 de 17 son el mismo.

**Predicción:** al menos 2 de 3 detectan ≥ 80 %, pero no más de 1 rechaza ≤ 10 % de las sanas: van a
exigir textos o marcado que el encargo no fija. Lectura esperada: «no alcanza».

**Desvío, 2026-12-26, antes de tener ninguna muestra.** NVIDIA contesta 404 para Nemotron 3 Ultra con
esta cuenta («Function … Not found for account»), aunque lo lista en el catálogo: los tres pedidos
volvieron vacíos. El autor pasa a ser Nemotron 3.5 Super VL 120B, el reemplazo que ya había declarado la
fase 2. De los grandes sondeados es el único que contestó (MiniMax, Kimi, GLM y Step no lo hicieron en
50 s). El pedido no cambia.

**Corrección, mismo día.** Dije que Ultra es el arquitecto por omisión, y ya no lo era: NVIDIA lo retiró el
2026-12-21 y `scripts/_modelos.sh` apunta desde entonces a Super VL. El autor nuevo es, entonces, el
modelo grande que el método usa hoy.
