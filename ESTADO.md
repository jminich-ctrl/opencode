# Estado — 2026-12-10

Dónde está el método hoy, qué se midió y qué falta. Es el único documento de estado: lo que
estaba en `experimentos/fase2-ta-ESTADO.md` quedó absorbido acá, y los estados, handoffs,
auditorías y planes viejos están en [`historia/`](historia/LEEME.md). Se actualiza al cerrar
cada sesión de trabajo.

- El método: [`METODO.md`](METODO.md); qué pieza está medida y cuál no, en su §«Qué está
  medido y qué no».
- Los experimentos: [`experimentos/README.md`](experimentos/README.md) y los pre-registros
  `experimentos/preregistro-*.md`.
- Por qué se frenaron las tandas: [`experimentos/investigacion-por-que-cuesta-2026-12-10.md`](experimentos/investigacion-por-que-cuesta-2026-12-10.md).

---

## En una frase

Lo único medido a favor es **TA**: el arquitecto (un modelo grande) escribe los tests de
aceptación, el oráculo se valida y un ejecutor chico implementa. El método escrito y el camino
por omisión de `scripts/` todavía no son eso, y el **plan de ajuste** del 2026-12-10 existe para
que lo sean.

## Dónde está el método

- **TA está medido** (k=3, un solo proyecto, el sitio de clasificados): ganó a la base, al
  arnés mínimo y al método viejo en la fase 2, y con el ejecutor Lightning llegó a 10/10 en
  mediana. La tabla de abajo tiene los números; las fuentes son los pre-registros.
- **El brazo TA es el camino por omisión** desde el 2026-12-11: `scripts/ta-tarea.sh` (portado de
  `experimentos/ta_brazo.sh` v6, que queda para reproducir las tandas) es lo que lanza
  `correr-todo.sh`; `METODO_TESTS=autor-chico` vuelve al camino retirado. El porte todavía no se
  midió contra el brazo experimental (spike S3, abajo).
- **Plan de ajuste** (T01–T07 integradas el 2026-12-11, T08 en curso): [`experimentos/plan-ajuste-20261210/PLAN.md`](experimentos/plan-ajuste-20261210/PLAN.md),
  con su encargo en `OBJETIVO.md`. G0 lo pasó con decisiones cerradas por Claude haciendo de
  Jose; falta que Jose lo lea.

| tarea | qué | estado |
|---|---|---|
| T01 | `METODO.md` cuenta el método medido | hecha, revisada por Codex (G2) |
| T02 | los demás documentos dicen lo mismo que `METODO.md` | hecha, revisada por Codex (G2) |
| T03 | un solo estado; lo retirado a `historia/` | hecha, revisada por Codex (G2) |
| T04 | ⊘ es rojo salvo la lista de vacíos legítimos (`plantillas/gate.sh`) | hecha, revisada por Codex (G2) |
| T05 | G0 rechaza un OBJETIVO con decisiones sin cerrar | hecha, revisada por Codex (G2) |
| T06 | portar el brazo TA a `scripts/` (`ta-tarea.sh`), con detección de `IMPOSIBLE` | hecha, revisada por Codex (G2) |
| T07 | el camino por omisión usa `ta-tarea.sh`; `escribir-tests.sh` desenchufado | hecha; revisión G2 en curso |
| T08 | un test cruza las copias de `gate.sh` contra la plantilla | pendiente |

## Resultados: tandas 3 a 6

Puntaje del juez reservado por ola. Juez v1: 10 requisitos (la base da 5/10); juez v2: 16
requisitos. Ejecutor Nemotron 3.5 Lightning (NVIDIA) en todas.

| tanda | brazo | arquitecto | ola 1 | ola 2 | ola 3 | mediana | fuente |
|---|---|---|---|---|---|---|---|
| 3 | TA2 (brazo v4) | Opus 5.5 | 10 | 10 | 9 | **10**/10 | `experimentos/preregistro-tanda3-ta.md` |
| 3 | TAN (brazo v4) | Nemotron 3 Ultra | 8 | 8 | 10 | 8/10 | ídem |
| 4 | TAV (brazo de la fase 2) | Opus 5.5 | 10 | 10 | 10 | **10**/10 | `experimentos/preregistro-tanda4-ta.md` |
| 5 | TAU (brazo v5) | Nemotron 3 Ultra 550B | 10 | 8 | 10 | **10**/10 | `experimentos/preregistro-tanda5-ta.md` |
| 5 | TAS (brazo v5) | Nemotron 3.5 Super VL 120B | 10 | 8 | 8 | 8/10 | ídem |
| 5 | TAM (brazo v5) | Mistral Large 4 | 6 | — | — | — | ídem (olas 2 y 3 sin correr) |
| 6 | TAU, TAS (brazo v6, juez v2) | Ultra, Super | — | — | — | sin puntaje | `experimentos/preregistro-tanda6-ta.md` |

Para comparar, la fase 2 (ejecutor Qwen3-Coder-30B, `experimentos/preregistro-fase2-ta.md`): TA
7/7/7, arnés mínimo A 5/5/5, método viejo M 5/sin dato/5.

Lo que dicen, según la regla de decisión de cada pre-registro:

- **Tanda 3:** los arreglos del brazo se quedan; Nemotron Ultra no reemplaza a Opus (mediana 8
  y una anulación de plataforma). El salto desde la fase 2 no tiene causa única: cambiaron a la
  vez el brazo y el ejecutor.
- **Tanda 4:** con el brazo de la fase 2 y Lightning da 10/10/10, así que **el salto es del
  ejecutor**. Por qué Lightning rinde más que Qwen (modelo, proveedor o caídas de ColabHive) no
  está medido.
- **Tanda 5:** **Ultra reemplaza a Opus como arquitecto** (al nivel de Opus, no por encima).
  Las olas perdidas de TAU y TAS caen todas en T08b y el enlace del catálogo a la ficha: un
  defecto del plan, no del arquitecto.
- **Tanda 6:** cortada el 2026-12-10 ~22:30, sin puntaje del juez. En la ola 1 la trazabilidad
  rechazó dos oráculos que callaban cláusulas y el arquitecto los corrigió en el reintento.

Lo que el juez no mide (revisión del entregable de la tanda 3): los 6 sitios funcionan y
escapan el texto, pero ninguno tiene CSS, formato de pesos ni conserva el formulario tras un
error. Y en la tanda 5, ola 3 TAU (10/10 con el juez v1), el ejecutor arma el enlace a la ficha
con el título **sin escapar**: inyección de HTML guardada, el único caso de 9 proyectos de las
tandas 4 y 5.

## Pendientes

1. **El plan de ajuste**: T08 (tabla de arriba), y su G3, la prueba de uso de
   `METODO.md` con un explorador sin contexto.
2. **Jose lee el plan y el encargo** (G0); puede vetar cualquier decisión cerrada.
3. **Spike S3, después de T07 y cuando Jose lo pida**: terminar la tanda 6 con `ta-tarea.sh`
   (tiene que reproducir el brazo experimental) y correr la tanda 7, el brazo de techo
   (`experimentos/preregistro-tanda7-L.md`), que nunca se corrió.
4. **Según la tanda 7**: si el techo no supera a TA, el método queda TA + Lightning y se poda;
   si lo supera claramente, el próximo brazo es H1 (el arquitecto entrega la forma y el
   ejecutor transcribe).
5. **Sin medir todavía**: si los arreglos v4 ayudan con un ejecutor más débil que Lightning; y
   las muestras independientes del ejecutor cuando el reintento lineal se estanca (pendiente
   de la fase 2).
6. **Rojo falso de `validar-plan.py`**: acusa a una tarea de «pedir escribir» archivos que sólo
   nombra para citarlos. Se arregla cuando se toque ese script.
7. Config de OpenCode: los `limit.context` se sincronizan solos desde `cf06e57`; respaldo de la
   config anterior en `colabhive-opencode/config/opencode.json.respaldo-20261207`.

## Lo que NO se toca

- **Orion**: no se entra por ssh.
- **Una corrida activa**: no se edita ni se commitea mientras hay una.
- **El plan**: lo reescribe el arquitecto. Si no puede, se arregla el método o lo decide una
  persona; no se infiere en su lugar.
