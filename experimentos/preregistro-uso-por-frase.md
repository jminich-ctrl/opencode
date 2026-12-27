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

## Enmienda tras la G2 de Qwen (2026-12-26), antes de ejecutar ninguna prueba generada

- **2, aceptado.** El pedido nombraba «las decisiones cerradas», la sección donde está el requisito que
  ya sé que falta: es una pista. Las tres muestras hechas con ese texto pasan a ser el brazo **con pista**,
  informativo. **Decide un brazo nuevo sin pista**, tres muestras del mismo modelo, con el mismo pedido
  menos esa frase. La regla del texto literal queda: es general, pero sale de los rechazos falsos ya
  vistos y se declara como tal.
- **3, aceptado en la lectura.** 14 de 17 son un requisito, así que «a favor» habla de ese hueco. Se
  informa aparte cuántas de las otras 3 rotas se detectan.
- **5, aceptado.** Una prueba sin tarea válida se exige sólo donde la base la pasa. Se cuenta cuántas son.
- **6, aceptado.** La unidad T06b de la tanda 8 (ola 2, US) que publica un precio de −1 sale de las sanas:
  quedan 48. Se informa también con ella adentro.
- **1, rechazado.** La predicción es una apuesta, no una condición: si 2 muestras cumplen, da «a favor» y
  la predicción falla.
- **4, rechazado.** Los umbrales absolutos ya impiden el caso que describe (21/49 no pasa el 10 %).

**Desvío, 2026-12-26, antes de ejecutar ninguna prueba generada.** Ninguna de las tres muestras ciegas
cargó: dos se cortaron en mi tope de 32.768 tokens y la tercera, entera, tiene una comilla mal puesta en
una línea. Es un defecto del pedido de un solo tiro, no de las pruebas. La regla de repetir una vez se
cambia por una igual para todas: el tope sube a 65.536 y, si el módulo no compila, el autor recibe su
propio texto y el error de sintaxis (o «quedó cortado»), hasta 3 vueltas. **Nunca recibe un resultado de
ejecución.** Si a la tercera no compila, la muestra no cumple. Las muestras 1 y 2 se piden de nuevo; la
3 sigue desde su texto. El brazo con pista se queda con la única muestra que cargó, como dato suelto.

## Resultado (2026-12-26, 23:33)

Sin unidades inestables. Decide el brazo ciego:

| muestra | pruebas | detecta rotas | rechaza sanas | cumple |
|---|---|---|---|---|
| ciega 1 | 41 | 2/17 = 12 % | 17/47 = 36 % | no |
| ciega 2 | 37 | 16/17 = 94 % | 42/47 = 89 % | no |
| ciega 3 | 41 | 16/17 = 94 % | 45/47 = 96 % | no |
| con pista (informativa) | 42 | 16/17 = 94 % | 39/47 = 83 % | no |

**No alcanza: 0 de 3.** Las que «detectan» casi todo es porque rechazan casi todo. La predicción
acertó la lectura y que ninguna iba a ser precisa; falló en la causa de los rojos falsos.

**Error en la enmienda:** el filtro de la unidad del precio −1 saca dos unidades de esa corrida, no una:
quedan 47 sanas y no 48. Con todas: 19, 44 y 47 de 49. No cambia nada.

Posterior, no decide:

- **Los rojos falsos vienen sobre todo de exigir demasiado temprano.** «La foto se ve» se asigna a T06a
  (la vista), pero por HTTP recién puede pasar después de T06b: rechaza 25 de 25 sanas de T06a. Las
  otras fallan incluso en el producto completo: exigen algo que el juez no pide o están mal escritas.
- **Ninguna detecta el defecto por el defecto.** En 12 de los 14 rotos por `acceso_a_publicar`, las pruebas
  del enlace asignadas a T06a pasan: lo buscan en `GET /` sin avisos, y esos productos lo ponen
  sólo con el catálogo vacío. La ciega 1 no trae ninguna. El pedido decía «comprobala en cada estado».
- Es el mismo punto ciego que ya se había visto en los tests del arquitecto (fase 2): se prueba con datos vacíos.
