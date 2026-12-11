# Ideas de metodología tomadas del método de Groovinads — 2026-12-11

Fuente: el skill `groovinads-metodo` (ocho fases para pedidos con varias partes) y, de
`groovinads-qa-review`, el procedimiento del revisor y las reglas de ingeniería de skills. Los
leyó un agente sin contexto previo contra `METODO.md`, `ESTADO.md` y `HUMANO.md`; las citas de
Groovinads son de esos archivos, que viven fuera de este repo.

Estado (2026-12-11, al cierre): **1 adoptada** después de medirla (`experimentos/g0-adversarial-20261211/`:
`scripts/objetar-plan.sh`, METODO.md §G0); **2 y 3 adoptadas como texto** (la plantilla de
`PLAN.md` y METODO.md §0), sin medición propia; **4** espera a la tanda 7.

## Para adoptar

1. **Atacar el plan antes de producir (G0 adversarial).** Groovinads cambia de papel a «revisor
   exigente» y saca hasta cinco objeciones ordenadas por gravedad, en el formato
   `Problema · Por qué importa · Cambio`; acepta o descarta cada una con una línea de motivo, y en
   planes técnicos ataca el caso de error, no el camino feliz. Acá G0 mira forma, cobertura y
   etapas, y nada ataca el plan: la revisión de factibilidad de Codex del plan de unificación
   fue de esa vez, no del método. Las olas perdidas de la tanda 5 caen todas en T08b, un defecto
   del plan.
   *Límite:* un juez LLM como filtro está medido en contra (METODO.md §«Qué está medido»), así que
   las objeciones son INSUMO para el arquitecto, nunca un veredicto que frene.
   *Experimento:* darle a ciegas el plan de la tanda 5 a otra familia y ver si señala T08b o el
   enlace del catálogo a la ficha.

2. **Una respuesta por omisión con su motivo en cada decisión abierta.** Groovinads pregunta con
   «si no me decís otra cosa, asumo…», y antes de preguntar averigua si el dato se puede sacar
   solo. Acá `plantillas/PLAN.md` pide las opciones A/B sin recomendación, y las cierra Claude
   haciendo de Jose. Un default con motivo convierte la lectura de Jose en un veto rápido.
   *Riesgo:* el que señala HUMANO.md — elegir como si fuera obvio, ahora con sello. El default
   nunca cierra la decisión solo.
   *Medida:* en qué proporción de defaults el que cierra cambia la decisión. Si nunca cambia
   ninguno, la revisión es decorativa.

3. **Reglas de admisión para METODO.md.** Groovinads admite una regla nueva sólo si ningún
   principio escrito la explica, se vio más de una vez y dice el mecanismo; un caso visto una
   vez entra como observación fechada. Los números llevan valor, de dónde salió, qué lo mueve y
   cuándo re-medirlo. METODO.md tiene 1336 líneas y muchas secciones de un solo caso en tono de
   regla. Es higiene, no se mide; el costo es bajo.

## Para después de la tanda 7

4. **Versión corta y versión completa.** Groovinads decide al arrancar si alcanza la corta, y
   dice que aplicar el método entero a una tarea de un paso es tan malo como no aplicarlo. Acá no
   hay criterio de entrada; lo da el brazo de techo (tanda 7), no copiar el de Groovinads.

## Lo que este método ya cubre mejor

- El revisor que no se finge («QA salteado por <razón>»): acá un chequeo que no pudo correr es rojo.
- El criterio de terminado fijado antes: acá son tests escritos antes del código y pre-registros.
- Una regla en un solo lugar: acá se cruza mecánicamente (el test de las copias de `gate.sh`).
- Datos confirmados, estimados o por verificar al entregar: equivale al ✓/✗/⊘ de
  `verificar-encargo.py`, que además se ejecuta.
- «Corregir dos veces es señal de algo torcido»: acá, «falla dos veces → modelo grande o a mano».
