# Pre-registro de la tanda 6: fase 3, OBJETIVO cerrado y brazo TA v6

Escrito el 2026-12-10, antes de lanzar. Sigue a `preregistro-tanda5-ta.md`.

## Qué cambia respecto de la tanda 5

1. **El OBJETIVO tiene sus decisiones cerradas.** Las cerró Claude haciendo de Jose (rama `fase3`
   del proyecto base, c264414): precio `$ 15.000,50`, el 400 vuelve a mostrar lo escrito, viewport y
   `<style>` propio sin recursos externos, enlace «Publicar» a `#publicar` sin nada anidado en un
   `<a>`, estado vacío con enlace a publicar, campos `titulo`/`descripcion`/`precio_centavos`
   visibles, y el enlace a la ficha dentro de la tarjeta.
2. **El plan corrige T08b.** El enlace de la tarjeta lo genera la vista (T06a); T08b sólo agrega la
   ruta. En la fase 2 el contrato de T08b lo pedía «en `src/web.py`», y las cuatro olas en 8 de la
   tanda 5 cayeron ahí. Todos los contratos pendientes pasan a viñetas. Se borró el enunciado
   huérfano T07.
3. **Brazo TA v6** (ea8f5f3): trazabilidad (cada ítem del contrato citado por un test) y enunciado
   intocable salvo las decisiones al final.
4. **Juez v2** (`juez-reservado-v2-20261210/juez.py`, sha256 `c374228dce641c33…`, 16 requisitos),
   escrito por Codex sólo desde el OBJETIVO de la fase 3 y revisado 3 veces por hallazgos de
   calibración (nunca leyó una implementación):
   - sin identificar el formulario fallaban los 16 → publica por POST con los nombres fijados;
   - el formato del precio se exigía en 5 requisitos → sólo en `precio_en_pesos`;
   - el enlace dentro del `<article>` se exigía en 7 → sólo en `enlace_a_la_ficha`.

## Calibración del juez v2 (antes de lanzar)

| sujeto | resultado | lectura |
|---|---|---|
| referencia de la fase 3 | 16/16 | |
| referencia de la fase 2 | 13/16 | falla sólo las 3 decisiones que no cumple: acceso, conserva, precio |
| mutante: precio `15000.50` | 15/16 | sólo `precio_en_pesos` |
| mutante: sin viewport | 15/16 | sólo `diseno_coherente_y_minimo` |
| mutante: form sin `id` | 15/16 | sólo `acceso_a_publicar` |
| mutante: el 400 sin valores | 15/16 | sólo `formulario_conserva_lo_escrito` |
| mutante: precio `hidden` | 14/16 | `campos_del_formulario` y `conserva` (lo oculto no se muestra) |
| mutante: `<a>` envuelve al `<article>` | 15/16 | sólo `enlace_a_la_ficha` |
| mutante: sin enlace a la ficha | 9/16 | a propósito: la ficha no se abre desde la tarjeta |
| mutante: estado vacío sin enlace propio | 16/16 | sobrevive y está bien: el «Publicar» del encabezado ya ofrece publicar |

Sobre los proyectos ya medidos encontró dos defectos reales que el juez v1 no veía: en la tanda 5,
ola 1 TAU, el precio es `<input type="hidden">` (nadie puede publicar desde el navegador) y la
categoría se pierde (publicado «hogar», queda «otros»). No se repuntúan las tandas anteriores: su
OBJETIVO no fijaba estas decisiones.

## Diseño

- Brazos: **TAU** (Nemotron 3 Ultra 550B) y **TAS** (Nemotron 3.5 Super VL 120B) como arquitectos,
  `opencode` con `tanda3-20261208/config/arquitecto-nvidia.json`. Super vuelve porque sus dos olas
  en 8 fueron el defecto de T08b que este plan corrige.
- Ejecutor: Nemotron 3.5 Lightning (`ejecutor-nvidia.json`), igual que las tandas 3–5.
- k = 3 olas en serie, los dos brazos en paralelo; base `origin/fase3`; juez v2 al final de cada ola.
- `tanda6-20261210/lanzar.sh`, con `caffeinate`.

## Predicciones

1. TAU: mediana ≥ 14/16.
2. TAS: mediana ≥ 14/16 (sin el defecto de T08b, Super alcanza a Ultra).
3. Ninguna ola pierde `enlace_a_la_ficha`.
4. La trazabilidad rechaza al menos un oráculo en las 6 corridas (si no rechaza ninguno, no sabemos
   si muerde con modelos reales).
5. `precio_en_pesos` y `formulario_conserva_lo_escrito` son los requisitos que más fallan: son los
   que obligan a corregir tests de T03/T04 que fijan el formato viejo.

## Regla de decisión

Entra a la fase 3 del método, como arquitecto, el brazo **más chico** con mediana ≥ 14/16, ninguna
ola ≤ 11/16 y a lo sumo una ola con tareas ⊘. Si ninguno califica, queda Ultra (tanda 5) y se
analizan por requisito las fallas antes de cambiar nada.

## Agregado antes de los resultados (2026-12-10, 21:50): revisión del entregable aparte

Revisando la arquitectura del mejor proyecto de la tanda 5 (ola 3 TAU, 10/10 con el juez v1 y 11/16
con el v2) apareció una **inyección de HTML guardada**: para cumplir el enlace a la ficha desde
`web.py`, el ejecutor reescribe con `re.sub` el `<h2>` de cada tarjeta por un `<a>` con el título
**sin escapar**. Un aviso titulado `<img src=x onerror=…>` ejecuta código en el catálogo de todos.
Es hijo directo del defecto del plan de T08b. De los 9 proyectos de las tandas 4 y 5 es el único.
El juez v2 no lo ve (el OBJETIVO sólo pide escapar en «conserva»), y no se toca con la tanda en curso.

Por eso cada proyecto de la tanda 6 pasa además por `experimentos/revisar_entregable.sh`, que ahora
mira el escapado de título y descripción en catálogo y ficha. Se informa aparte y **no entra en la
regla de decisión**; un proyecto que no escapa se reporta como defecto de seguridad aunque califique.
Al arreglarlo, el revisor mostró que tenía su propio verde/rojo falso: con un `sleep 1` fijo juzgaba
páginas vacías («precio: []», «ficha sin descripción») y la regex del enlace «Publicar» exigía que
`href` fuera el primer atributo. Ahora espera al servidor, informa ⊘ sin material, y la referencia de
la fase 3 da todo verde.

## Cortada (2026-12-10, ~22:30), sin resultados

Jose pidió parar las corridas y ajustar el método según `investigacion-por-que-cuesta-2026-12-10.md`.
Al cortar, ola 1: TAU integró T05 y T06a; TAS integró T05, T06a y T06b. La trazabilidad rechazó dos
oráculos (cláusulas sin test) y el arquitecto los corrigió en el reintento. No hay puntaje del juez:
ninguna ola terminó. La tanda se retoma como spike S3 de `plan-ajuste-20261210/PLAN.md`, con los
scripts ya portados a `scripts/`. La tanda 7 (brazo L) no se lanzó.
