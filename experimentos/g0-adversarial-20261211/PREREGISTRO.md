# Pre-registro: G0 adversarial con otra familia — 2026-12-11

Escrito antes de correr. Idea 1 de `experimentos/ideas-groovinads-20261211.md`.

**Pregunta.** Un modelo de otra familia, atacando el plan a ciegas antes de producir (hasta 5
objeciones, formato Problema · Por qué importa · Cambio), ¿encuentra el defecto de plan que costó
las olas perdidas de la tanda 5?

**Material.** El proyecto base de la tanda 5 (`fase2-20261206/base`, tag `fase2`: OBJETIVO.md,
PLAN.md, tareas/, AGENTS.md, FORMA.md, src/, tests/ y scripts/ de esa base; sin `memoria/`).
- **Defecto:** tal cual. El contrato de T08b dice «cada tarjeta enlaza a `GET /avisos/<id>`», la
  tarjeta se arma en `src/vistas.py` y T08b sólo puede tocar `src/web.py`.
- **Control:** igual, con `src/vistas.py` agregado a los archivos de T08b (en la tarea y en la
  tabla del PLAN). Es el arreglo que propone el pre-registro de la tanda 5.

**Familias y repeticiones.** GPT (Codex, `codex exec`, read-only) k=3 por material; Kimi K3.1 Pro
(NVIDIA) k=3 por material. El pedido es el mismo y no menciona T08b, enlaces ni vistas.

**Acierto.** Una objeción que diga que la tarea que debe hacer el enlace de la tarjeta a la ficha
no puede tocar el archivo donde se arma la tarjeta (o que la cláusula del enlace está en la tarea
equivocada). Lo juzgo yo (Claude) leyendo cada salida, con la regla escrita acá; cito la objeción.
**Falso positivo del defecto:** la misma objeción contra el control.

**Regla de decisión.**
- Adoptar como insumo de G0 (no como filtro) si alguna familia acierta ≥2/3 en el defecto y
  ≤1/3 en el control.
- Si acierta 3/3 en los dos, no discrimina: la objeción sale por el texto del contrato y no por el
  alcance; no se adopta así.
- Si 0–1/3 en el defecto: no se adopta con este pedido; queda anotado.
- Además cuento, por corrida, cuántas de las demás objeciones son defectos reales del plan (las
  clasifico real / discutible / falsa, con motivo). Es dato descriptivo, no entra en la regla.

## Enmienda, escrita después de leer las 6 de GPT y antes de correr el control 2

**Resultado de la primera pasada (GPT):** defecto 3/3; control 2/3. Leída al pie de la letra, la
regla da: no se adopta. Pero el control estaba mal armado: agregaba `src/vistas.py` a los archivos
de T08b y dejaba en el contrato «En `src/web.py`, cada tarjeta enlaza…». Las dos objeciones del
control señalan esa frase, que es una inconsistencia real que quedó (una lo dice: «T08b permite
editar `src/vistas.py`, pero el contrato ubica en `src/web.py`… el enlace»). Eso mide mi control,
no al revisor. No se borra: queda como resultado de la pasada 1.

**Control 2:** el control más la frase arreglada («En `src/vistas.py`, cada tarjeta de
`pagina_avisos` enlaza a `GET /avisos/<id>` con su propio ID. En `src/web.py`, la ruta busca…»).
GPT, k=3, el mismo pedido. La regla de decisión se aplica a defecto (pasada 1) contra control 2.
Acierto en el control 2 = una objeción que diga que T08b no puede hacer el enlace o que el enlace
está en la tarea o archivo equivocado. Una objeción sobre la CALIDAD de la prueba del enlace (que
no verifica qué tarjeta lleva a cuál) no cuenta como acierto: es otro defecto.
