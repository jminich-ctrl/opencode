# ¿Por qué nos cuesta tanto? Investigación del 2026-12-10

Pregunta de Jose: «¿por qué nos cuesta tanto mientras otros hacen maravillas?». Tres agentes de
investigación en paralelo (afuera, consistencia interna, evidencia propia) y después el enjambre del
método (la misma pregunta a cinco modelos de NVIDIA; el acuerdo es el dato). Lo que sigue es la
síntesis; cada afirmación lleva de dónde sale.

## Lo que encontraron

**Afuera (fuentes públicas; evidencia media, casi todo autorreportado).**
- En arquitecto/editor (Aider) **el que resuelve es el modelo fuerte** y el editor sólo transcribe;
  ningún resultado publicado usa un editor de ~3B activos. Nosotros invertimos los roles: el grande
  fija el comportamiento con tests y el chico decide todo lo demás (estructura, HTML, formato).
- Techo del ejecutor: Lightning 30B-A3B da 52 % en SWE-bench Verified según su propio fabricante
  (Ultra 74, Super 71). Pedirle calidad de producto es pedirle más de lo que da.
- «Agregar complejidad sólo cuando demostrablemente mejora el resultado» (Anthropic) y harnesses de
  ~100 líneas que rinden con modelos fuertes (mini-swe-agent).
- Lo que no verifica un test (diseño, UX) se resuelve afuera con referencias visuales y un evaluador
  que **realimenta** al generador, no sólo puntúa al final.

**Evidencia propia (k=3, un proyecto; recuentos del agente sobre los pre-registros).**
- Lo único que movió el puntaje: el ejecutor (+3/10, confundido con el proveedor) y que el
  arquitecto escriba los tests (+2/10, ganó en todas las corridas medibles).
- El gate de 8 pasos con autor de tests chico (M) dio 5/10 = arnés mínimo de 95 líneas = base.
  Mutación, juez LLM, replanificador e instrucciones contra el sesgo: sin efecto o en contra.
- De los 15 puntos perdidos con Lightning, 8 fueron el defecto de T08b del plan.
- ~¼ de las corridas desde la fase 2 se anularon por la plataforma (ColabHive, revisor caído).
- **Nunca se midió el techo**: un modelo grande haciendo el encargo con el arnés simple (brazo L
  del pre-registro método-vs-arnés-mínimo).

**Consistencia interna (verificado contra el código).**
- **El método escrito no es el que ganó.** Hay cinco versiones de quién escribe los tests
  (METODO.md:93 y :99, HUMANO.md:187, PIPELINE.md:138, el brazo TA) y ningún documento raíz nombra a
  TA. La fase 3 (llevar TA a `scripts/`) no se hizo.
- **«Un chequeo que no pudo ejecutarse da rojo» (METODO.md:28) es falso en el código**:
  `plantillas/gate.sh` sale 0 con «GATE VERDE — con N ⊘» (verificado; p. ej. «mutar.py no pudo
  correr» termina en verde).
- Peso: `scripts/` tiene ~19.300 líneas (≈14.100 en el camino de una tarea) y el gate 1.159; el
  brazo TA, que rindió más, son ~430 líneas más `_trazabilidad.py`. 175 comentarios «Medido el…»:
  casi cada chequeo nació de un incidente; no hay conteo de cuántos rojos verdaderos dio cada uno.
- Tres copias de `gate.sh` que divergen; seis documentos de estado/handoff superpuestos.

**El enjambre (cinco modelos, temperatura 0).**

| modelo | orden | primer experimento |
|---|---|---|
| Ultra | H3>H4>H1>H2 | grande con arnés mínimo |
| Super | H3>H1>H4>H2 | el grande fija la forma, el chico transcribe |
| Mistral Large 4 | H3>H2>H1>H4 | grande con arnés mínimo |
| Kimi K3.1 | H3>H1>H4>H2 | grande con arnés mínimo |
| Lightning | H3>H4>H1>H2 | grande con arnés mínimo |

H1 roles invertidos · H2 se invirtió en el instrumento más que en la especificación · H3 la
especificación queda abierta · H4 el ejecutor es demasiado chico. **Cinco de cinco ponen H3
primero; cuatro de cinco piden primero el brazo de techo.** Una repetición de Super a temperatura 0
dio otro orden para H1/H2/H4 (H3 siguió primero): sólo el primer lugar es estable.

De paso, el enjambre mostró un rojo falso del método: `pedir.py` pedía 400 tokens, los modelos que
razonan se los gastaban pensando y devolvían `content: null`, y el script moría con
`'NoneType' object has no attribute 'strip'`. Arreglado (MAX_TOKENS por ENV y un mensaje que dice
qué pasó); el caso viejo ahora dice «finish_reason=length; subí MAX_TOKENS».

## La respuesta corta

Cuesta porque **pusimos el esfuerzo donde no estaba el problema**: meses afinando el instrumento
(gates, jueces, mutación) que no movió el resultado, mientras lo que sí lo mueve —un buen ejecutor,
que el grande decida lo que el test no fija, y una especificación cerrada— quedó abierto o se
descubrió tarde. Y nunca medimos el techo, así que no sabemos cuánto del «cuesta» es del método y
cuánto de usar un ejecutor de 3B activos.

## Qué se hace (decidido haciendo de Jose)

1. **Tanda 7, brazo de techo** (`preregistro-tanda7-L.md`): Ultra y Super hacen cada tarea entera con
   el arnés mínimo, mismo plan de la fase 3, mismo juez v2. Se lanza al terminar la tanda 6.
2. Según el resultado: si el techo no supera a TA, el método se queda con TA + Lightning y se poda;
   si lo supera claramente, el próximo brazo es **H1** (el arquitecto entrega la forma —esqueleto,
   plantillas HTML— y el ejecutor transcribe), que es lo que ataca el producto tosco sin pagar un
   ejecutor grande.
3. Consolidación (no bloquea las tandas): un solo documento dice que el arquitecto escribe los
   tests; decidir ⊘ en el gate (rojo, o corregir METODO.md:28); un solo `gate.sh`; los chequeos sin
   medición a favor salen del camino por omisión hasta que se mida cuántos rojos verdaderos dan.
   El brazo TA no detecta `IMPOSIBLE` del ejecutor (`ta_implementar.sh:76`): se arregla cuando no
   haya una tanda usándolo.
