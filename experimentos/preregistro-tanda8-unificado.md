# Pre-registro de la tanda 8: el pipeline unificado sobre el plan de la fase 3

Escrito el 2026-12-11, antes de lanzar. Es el spike S3 que quedó de la tanda 6 (cortada sin puntaje
el 2026-12-10), pero con el método tal como quedó después del plan de unificación: ya no se corre
el brazo experimental (`experimentos/ta_brazo.sh`) sino `scripts/correr-todo.sh`.

## Qué se mide

Si el pipeline unificado —el arquitecto escribe los tests y `escribir-tests.sh` valida el oráculo,
Lightning implementa en un worktree, `gate.sh` lo juzga, `integrar.sh` integra— puntúa lo que el
pre-registro de la tanda 6 le pedía al brazo TA v6. Hasta hoy corrió de punta a punta una sola vez
con agentes reales, en un proyecto de 3 tareas (U05).

## Diseño

- **Plan y juez:** los de la tanda 6. Base `fase2-20261206/base`, rama `fase3` (c264414); juez v2
  (`juez-reservado-v2-20261210/juez.py`, sha256 `c374228dce641c33…`, 16 requisitos); además
  `experimentos/revisar_entregable.sh`, que se informa aparte y no entra en la regla.
- **El método al día en el proyecto:** antes de lanzar, se copian `plantillas/gate.sh`,
  `correr-suite.sh` y `_arquitectura.py` al `scripts/` del proyecto y se commitea (EMPEZAR.md §1).
  Prueba en seco: el plan valida (11 tareas, 6 etapas) y la suite de la base da verde.
- **Brazos:** **UU** (arquitecto Nemotron 3 Ultra 550B) y **US** (Nemotron 3.5 Super VL 120B), por
  `ARQ_MOTOR=opencode` con `tanda3-20261208/config/arquitecto-nvidia.json`. Ejecutor Nemotron 3.5
  Lightning con `ejecutor-nvidia.json`. Los mismos modelos que TAU y TAS.
- `AUTONOMO_LOCAL=1`, `SONDA_PLATAFORMA=0` (los agentes van por NVIDIA, no por ColabHive).
- **Sin G0 adversarial:** el plan es el de la tanda 6 tal cual, para que sea el mismo sujeto. El G0
  adversarial se mide aparte (`experimentos/g0-adversarial-20261211/`).
- k = 3 olas en serie, los dos brazos en paralelo, con `caffeinate`. El método corre desde un
  worktree congelado en el commit que se anota en `version.txt`: lo que cambie en `main` durante
  la tanda no la toca.
- Al terminar, la tanda 7 (brazo L, `experimentos/preregistro-tanda7-L.md`) con su propio
  lanzador, en serie después de ésta para no competir por la API.

## Predicciones

1. UU: mediana ≥ 14/16.
2. US: mediana ≥ 14/16.
3. Ninguna ola pierde `enlace_a_la_ficha` (el plan de la fase 3 ya corrige T08b).
4. `precio_en_pesos` y `formulario_conserva_lo_escrito` son los requisitos que más fallan.
5. Ningún proyecto deja de escapar el título (revisión del entregable).

## Regla de decisión

- El pipeline unificado **queda como el método** si al menos un brazo tiene mediana ≥ 14/16, ninguna
  ola ≤ 11/16 y a lo sumo una ola con tareas ⊘ por la plataforma. Entre los que califiquen, el
  arquitecto por omisión del pipeline para NVIDIA es el más chico.
- Si ninguno califica: se analizan las fallas por requisito y por paso del gate antes de cambiar
  nada, y se dice si el rojo vino del gate (rechazó trabajo que el juez aprueba) o del producto.
- Con la tanda 7: L contra el pipeline, brazo a brazo con el mismo modelo grande (LU contra UU, LS
  contra US), con la regla de decisión de su pre-registro.
- Una ola con más de una tarea ⊘ por la plataforma no cuenta y se repite.

## Enmienda del 2026-12-12, antes de ver las olas 2 y 3

La ola 1 corrió durante un corte de red de la noche del 11 al 12. En US el ejecutor murió dos veces
en `Cannot connect to API` en T05 y la etapa se detuvo: el método de la versión congelada
(`846b21a`) lo contó como rojo de la tarea («falló por otra cosa»). En UU el arquitecto perdió 5
intentos por corte y siguió.

- **La ola 1 no cuenta en ninguno de los dos brazos** (regla de arriba: más de una tarea ⊘ por la
  plataforma; acá el ⊘ quedó mal rotulado como rojo, que es el defecto). Se repite como ola 4,
  con la MISMA versión congelada, después de la tanda 7.
- El defecto se arregló en `main` (`d90ec96`, correr-plan separa los cortes del ejecutor), pero
  la tanda sigue con la versión congelada: cambiarla a mitad de tanda cambia el sujeto. Si las
  olas 2–4 vuelven a tener un rojo que es en realidad un corte, esa ola no cuenta y se dice.

## Resultados (2026-12-12)

| ola | UU | US | dónde se detuvo |
|---|---|---|---|
| 1 (no cuenta: corte de red) | 2/16 | 2/16 | UU: T06a, tests del arquitecto en ciclo · US: T05, corte del ejecutor rotulado rojo |
| 2 | 4/16 | 4/16 | los dos en T06b: mutantes vivos y líneas que el test no ejecuta; la vuelta al arquitecto (C5) no lo arregló |
| 3 | 2/16 | 2/16 | UU: T05, mutantes vivos; la vuelta al arquitecto reescribió el mismo test · US: T06a, tests del arquitecto rechazados |

| 4 (repite la 1) | 2/16 | 2/16 | los dos en T06a: «cambiaste tests/test_vistas.py sin anotarlo» (UU: punto muerto; US: ciclo). Es el defecto de compatibilidad que el G0 adversarial marca. No hubo cortes de plataforma: las líneas «plataforma» del log son de la sonda apagada |

Con la ola 4, la mediana de las olas 2–4 es **2/16 en los dos brazos**. La regla no cambia: ningún
brazo califica.

**Regla:** ningún brazo califica (mediana ≥ 14/16): con las olas 2 y 3 la mediana es 3/16 en los dos.
Predicciones 1 y 2, falsas. La 3 no se puede evaluar: ninguna ola llegó a T08b.

**De dónde viene el rojo** (lo que la regla pide decir antes de cambiar nada): **del gate y de la
etapa de tests, no del producto.** Ninguna ola cayó porque el código no funcionara; cayeron porque el
pipeline se detiene en la primera etapa roja, y lo rojo fue:
- la mutación (3 de 4 detenciones válidas): el ejecutor escribe código que el oráculo del arquitecto
  no ejercita, y la vuelta única al arquitecto no lo resuelve;
- la validación de los tests del arquitecto en T06a (2 de 5 contando la ola 1): T06a cambia el HTML
  que `tests/test_vistas.py` fija, el contrato no lo declara, y el arquitecto edita esos tests sin
  anotarlo. Es el defecto del plan que GPT y Kimi marcan como objeción de G0.

Defecto del método visto de paso: en la ola 3 (UU, T05) la vuelta al arquitecto reescribió un test
idéntico, `git commit` no tuvo nada que commitear y el método lo informó como «no pude commitear el
oráculo: es del entorno». No es del entorno: es «la vuelta no cambió el oráculo».
