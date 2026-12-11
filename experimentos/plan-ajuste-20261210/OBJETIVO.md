# Qué queremos

Que el método escrito sea el que funcionó, y nada más. Hoy los documentos describen un método (el
autor de tests chico, el gate de ocho pasos) que medido no le ganó a un arnés de 95 líneas, y no
nombran el que sí ganó: el arquitecto escribe los tests de aceptación, se valida su oráculo, y un
ejecutor chico implementa contra ellos (brazo TA, +2/10 en todas las corridas medibles). Además
hay reglas que el código no cumple, como «un chequeo que no pudo correr da rojo».

Cuando esto termine, quien llegue (persona o agente) lee un solo documento y encuentra el camino
que corre `scripts/`, con cada pieza respaldada por una medición o marcada como no medida; y G0 no
deja pasar un encargo con decisiones sin cerrar, que es donde se perdió la mayoría de los puntos
que quedaban.

**No queremos:** chequeos nuevos en el gate; tocar el juez reservado ni sus resultados; correr
tandas nuevas dentro de este plan (las mediciones van aparte, como spikes, cuando se decida);
borrar historia (se mueve, no se borra); cambiar de modelos.

## Requisitos

- `una-verdad|un-documento` — un solo documento dice qué es el método, quién escribe los tests y qué corre
- `ta-en-scripts|camino-ta` — el camino por omisión de `scripts/` es el del brazo TA
- `vacio-rojo|vacio-es-rojo` — el gate y METODO.md dicen lo mismo sobre un chequeo que no pudo correr
- `encargo-cerrado|objetivo-cerrado` — G0 rechaza un OBJETIVO con decisiones sin cerrar
- `poda` — lo que no tiene medición a favor sale del camino por omisión, sin borrarse
- `una-copia|gate-unico` — las copias de `gate.sh` no divergen sin que un test lo diga
- `imposible` — el camino TA detecta `IMPOSIBLE` del ejecutor y no reintenta

## Cómo lo queremos hecho

- **bash + python3 de biblioteca estándar**, como el resto de `scripts/`.
- La suite del método (`pruebas/test_metodo.py`) termina verde después de cada tarea: es el gate
  de este plan. Un test que hay que cambiar se cambia porque la regla cambió, y se dice en el diff.
- Lo que se retira va a `historia/` con una línea de por qué; nada se borra.

## Lo que ya está

- `experimentos/ta_brazo.sh` (v6), `ta_implementar.sh`, `_plataforma.sh`, `ta_extraer_fallas.py`:
  el brazo TA, ~430 líneas, usado en las tandas 3–6.
- `scripts/` con ~19.300 líneas; `plantillas/gate.sh` (1.159) y dos copias en los ejemplos.
- La investigación que origina este plan: `experimentos/investigacion-por-que-cuesta-2026-12-10.md`.

## Decisiones cerradas

Cerradas por Claude haciendo de Jose el 2026-12-10, con su porqué. Jose puede vetar cualquiera.

- **⊘ en el gate.** Un chequeo que no pudo correr da **rojo**, salvo una lista explícita y corta de
  vacíos legítimos declarada en el gate (hoy: «archivo nuevo, no se puede revertir»). Así
  METODO.md:28 queda verdadero y la excepción queda a la vista. — La regla fue la que más los mordió;
  sacarla del documento sería esconder el agujero.
- **El autor de tests chico (`escribir-tests.sh` y sus auxiliares) sale del camino por omisión.**
  Queda en `scripts/` pero desenchufado, con la medición que lo retiró (fase 2: M = A = base, 5/10);
  se mueve a `historia/` recién cuando nada lo llame (hoy lo nombran 21 archivos, y sus auxiliares
  `_mocks`, `_imports`, `_contrato`, `_suprimidas` los usan también el gate y la coherencia, así
  que ésos se quedan). — Sin medición a favor y con un rojo falso medido (tiró ~20 tests válidos).
- **La mutación no corre en el camino TA.** El script queda. — En el diseño TA se descartó a
  propósito; sobre el borrador tiró tests válidos y aceptó uno inválido.
- **Modelos por omisión:** arquitecto Nemotron 3 Ultra, ejecutor Nemotron 3.5 Lightning, ambos por
  configuración (`OPENCODE_CONFIG`), nada clavado en el código. — Tanda 5; con k=3, así que es una
  configuración, no una verdad.
- **Documentos:** `METODO.md` es la única descripción del método; `ESTADO.md` el único estado.
  `HANDOFF*.md`, `AUDITORIA-*.md`, `PLAN-MEJORAS.md`, `PLAN-CONSISTENCIA-MODELOS.md` y
  `experimentos/fase2-ta-ESTADO.md` (fundido en `ESTADO.md`) van a `historia/`.
- **Copias de `gate.sh`:** la plantilla es la fuente; un test compara las líneas de lógica (sin
  comentarios) de cada copia contra ella y sólo admite las diferencias declaradas en la copia.
- **Las mediciones pendientes (terminar la tanda 6 y el brazo de techo L) no son tareas de este
  plan**: son spikes que se corren cuando Jose lo pida, con los scripts ya portados.
- **«El arquitecto entrega la forma» (H1) no entra todavía:** se decide con el resultado del brazo
  de techo.
