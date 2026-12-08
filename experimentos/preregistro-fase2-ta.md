# Pre-registro — fase 2: método actual contra arnés mínimo contra tests del arquitecto

Escrito el 2026-12-06, **antes** de lanzar ningún brazo. Plan:
`experimentos/plan-tests-del-arquitecto.md`. Reemplaza, para esta comparación, el diseño de
`preregistro-metodo-vs-arnes-minimo.md` (que nunca corrió) agregándole el brazo TA. El
resultado va abajo en un commit posterior; lo que cambie después de este commit es desvío.

## Punto de partida, igual para los tres brazos

Catálogo del piloto 8 en `5908e27` (G0 validado; T01–T04 hechas; T05, T06a, T06b, T07a,
T07b, T08a y T08b pendientes), más un commit `781fc27` que cierra las dos decisiones abiertas:
alcance local aprobado, y las filas existentes reciben `otros`. Las cerró Claude haciendo de
dueño del producto, por delegación explícita de Jose del 2026-12-06 («tu tiene que hacer de
mi»; «mínima intervención, nadie escribe código que sea humano»). Copia en
`prueba-clasificados-metodo/fase2-20261206/base`.

## Brazos

| | tests de cada tarea | implementa | veredicto de la tarea |
|---|---|---|---|
| **M** | `escribir-tests.sh` (autor de tests de ColabHive) | ejecutor de ColabHive | `correr-todo.sh` con `AUTONOMO_LOCAL=1`, método en `6b01ba4` |
| **A** | el mismo ejecutor, en la misma corrida | ejecutor de ColabHive | `experimentos/arnes_minimo.sh` |
| **TA** | el arquitecto (`claude -p`, Opus 5.5), validados contra su referencia y el brazo nulo | ejecutor de ColabHive | `experimentos/ta_brazo.sh` |

El ejecutor es el mismo en los tres: el de `~/.config/opencode/opencode.json`.

## Juez

`prueba-clasificados-metodo/juez-reservado-20261206/juez.py`: 10 tests HTTP de caja negra
escritos por **Codex (GPT)**, que no participa de ningún brazo, sólo desde `OBJETIVO.md`, sin
ver ninguna implementación. Sustituye al «juez escrito por una persona» del pre-registro de
diciembre, por la misma delegación de arriba. Validación hecha antes de este commit:

- contra una app de referencia completa (escrita por un subagente Opus desde los enunciados):
  **10/10**;
- contra la base (T04 hecha, catálogo sin hacer): **5/10** (pasan publicar, listar,
  persistencia y dos ítems de contrato que T04 ya cumple).

Riesgo de sesgo que queda: el arquitecto de TA y el autor de la app de referencia son el mismo
modelo; el juez no, y no vio a ninguno.

## Métrica

- **Primaria:** requisitos del juez en verde sobre el tronco final de cada corrida (de 10;
  la base ya da 5).
- **Secundarias:** tareas integradas (de 7), horas de reloj, intervenciones manuales (deben
  ser 0; si hay, se anotan).
- k = 3 por brazo. Se corren en olas: una corrida de cada brazo a la vez.
- Una corrida que se corta por la plataforma (ColabHive caído) se anula y se repite una vez.

## Hallazgo previo que afecta a los tres brazos

`pruebas-de-uso/catalogo.py` publica con `precio=1250.50` y sin `precio_centavos`, cosa que
ningún contrato del plan pide. El brazo M lo exige en modo autónomo; A y TA no lo corren. Se
deja como está: es parte del encargo congelado, y se anota si decide algo.

## Predicción

- TA, mediana ≥ 9/10: 55 %.
- M, mediana ≤ 6/10: 65 % (el método frena en la primera decisión que no resuelve).
- A, mediana entre 6 y 8: 50 %.
- TA > M en las tres corridas: 60 %.

Si TA no supera a M, el plan no se adopta y se publica igual.

## Desvío del 2026-12-06

- La primera ola se cortó y se descartó (`fase2-ta-ESTADO.md`): el ejecutor de TA no
  arrancaba por un bug del script, arreglado en `b409695`.
- **M no arranca** sin cambiar la config de OpenCode: su chequeo previo frena porque Qwen3-8B,
  CodeScout-14B, CodeScout-1.7B y openhands declaran más contexto que el servido. **Ninguno de
  esos modelos lo usa ningún brazo**; el ejecutor y el autor de tests (Qwen3-Coder-30B) están
  declarados de menos, que no rompe nada. Es un rojo del método más ancho que el defecto, y se
  anota como hallazgo. El arreglo (`sync_limits.py --activa --write`) toca la config y espera
  la decisión de Jose.
- Mientras tanto las olas corren con **A y TA**; M entra cuando se destrabe, con sus propias
  tres corridas sobre la misma base. La comparación primaria TA contra M queda pendiente de eso.

## Ola 1 (A y TA), terminada el 2026-12-07

| brazo | integradas (de 7) | juez (de 10; la base da 5) | horas |
|---|---|---|---|
| A | 5 (T05, T06b, T07b, T08a, T08b) | **5** | 12,3 |
| TA | 5 (T05, T07a, T07b, T08a, T08b) | **6** | 12,5 |

- **A integró 5 tareas y el juez no ve ninguna mejora sobre la base**: `GET /` con consulta
  devuelve 404, no hay categorías, ni enlaces a fichas. Sus propios tests pasaban: es el
  test que escribe el mismo agente aprobándose a sí mismo, medido punta a punta.
- **TA** gana `contrato_inicio_get`. Pierde `catalogo`, `contrato_enlace_get_ficha` y `ficha`
  en cascada porque **T06a y T06b no se integraron** (tarjetas, categoría y formulario): el
  ejecutor repitió el mismo rojo tres veces —en T06a rompe el formato de precio de T03, en
  T06b acepta fotos `http://` y no recorta la categoría—. `buscar` falla en una coincidencia.
- Con reintentos desde cero y la cola de 30 líneas, Qwen no convergió. Por eso, **desde la ola
  2, `ta_implementar.sh` reanuda** el intento anterior y le da la lista de tests que fallan
  con su error (desvío de diseño, fijado antes de lanzar la ola 2). La ola 1 queda medida con
  la versión vieja.

## Desvío 2 (2026-12-07, durante la ola 2): M se destraba sin tocar a A ni a TA

Decidido con Jose. El preflight de M frenaba por cuatro modelos que ningún brazo usa
(Qwen3-8B, CodeScout-14B, CodeScout-1.7B, openhands-lm-32b), declarados ~1000 tokens por
encima del `max_model_len` real. Se bajaron **sólo esos cuatro** en
`colabhive-opencode/config/opencode.json` (respaldo: `opencode.json.respaldo-20261207`, la
config no está en git). Verificado: `contexto_de_mas` sobre la salida de
`sync_limits.py --activa` queda vacío, y con la línea vieja la sigue detectando.

**Lo que NO se cambió, a propósito:** el ejecutor (Qwen3-Coder-30B-A3B) está declarado con
`limit.context` 31000 y ColabHive sirve 262144. Subirlo entre olas haría la ola 3 no
comparable con la 1 y la 2. Se mide después, como experimento propio (mismos brazos, sólo
cambia el contexto). Es la sospecha más fuerte de por qué Qwen falla en tareas largas en
todos los brazos.

**Arreglo del brazo TA desde la ola 3:** el resumen de fallas del reintento salía vacío para
excepciones sin sufijo `Error` (p. ej. `http.client.RemoteDisconnected`) y no mostraba las
excepciones del servidor HTTP. En T06b de la ola 2 el error real era
`TypeError: crear_aviso() takes 4 positional arguments but 6 were given` en `src/web.py:91`
y Qwen nunca lo vio. Pasa a `experimentos/ta_extraer_fallas.py`. Es un bug de la
retroalimentación, no un cambio de diseño; la ola 3 de TA corre con él.

## Desvío 3 (2026-12-07): los límites se sincronizan solos — reemplaza parte del desvío 2

Jose decidió: «tenemos que usar los límites declarados, sincronizarlos automáticamente».
`correr-todo.sh` ya no sólo avisa: corre `sync_limits.py --activa --write` en el preflight y
frena únicamente si después de escribir queda algo declarado de más. Para las olas, el
lanzador corre el mismo sync antes de arrancar, así A y TA también lo reciben.

Consecuencia para el diseño: el ejecutor pasa de 31000 a 241000 de contexto declarado. Las
olas 1 y 2 (A y TA) quedan como el dato con 31k. **Desde la ola 3 se corre un k = 3 nuevo de
los tres brazos, M, A y TA, con los límites sincronizados**, y la comparación primaria es
entre los tres en esas olas. Contraste secundario, sin pre-registrar diferencia: A y TA con
31k (olas 1–2) contra A y TA con 241k (olas 3–5).

## Ola 2: cortada (2026-12-07 13:03), decisión con Jose

Cortada a las 3 h 10 min porque ya no medía la comparación primaria (desvío 3) y su TA corría
con el bug del extractor de fallas. No se juzgó. Hasta el corte, con 31k de contexto:

- **A:** T05, T06a y T06b rojas tras 3 intentos; estaba en T07a. 0 integradas.
- **TA:** T05 roja (3.er intento por alcance: dejó `test.db`), **T06a verde en el 2.º intento**
  (el reintento que reanuda: en la ola 1 había fallado 3 veces desde cero), T06b roja (arrastra
  T05: `crear_aviso` con la firma vieja; el `TypeError` del servidor no le llegó a Qwen),
  T07a integrada; estaba en T07b.

La ola 3 arrancó al cortar: M, A y TA, límites sincronizados (ejecutor 241k) y
`ta_extraer_fallas.py` en el reintento de TA.

## Ola 3: cortada (2026-12-07 ~15:10), decisión con Jose

- **M** no arrancó: el preflight encontró al revisor (Qwen3.8-27B) mandando sólo keep-alive.
- **TA** perdió T05 entera por la plataforma (dos salidas de 4000 «!» y un error de API: Qwen
  nunca trabajó), y con ella todo lo que depende de T05.
- **A:** T05 verde, T06a roja; estaba en T06b.

Fallas de plataforma contadas en los logs: ola 1 0, ola 2 5 (≈20 %), ola 3 5 (≈30 %).
Desde la ola 4 los brazos A y TA usan `experimentos/_plataforma.sh`: una falla de la
plataforma con el veredicto rojo se repite (hasta 2 veces, 60 s de espera) sin gastar un
intento. El lanzador sincroniza los límites antes de arrancar y registra bien el código de
salida de cada brazo (antes `rc=$?` leía el de `date`). El k = 3 de la comparación
primaria arranca en la ola 4.

Nota (ola 4, 15:35): `ta_extraer_fallas.py` mostraba sólo la última línea de un assert
(«None» en vez de «Lists differ: [None, ''] != [None, None]») y repetía los subTest. Se
corrigió durante la ola (commit ed3f365); el archivo se lee en cada intento, así que rige desde
los reintentos posteriores a esa hora. Arreglo de retroalimentación, no de diseño.

Nota (ola 4, ~16:40): **T06a de TA roja por regresiones que Qwen descarta.** Rompió cuatro
tests de `tests/test_vistas.py` (T03) y en los tres intentos escribió que «son de una versión
anterior, no son parte de esta tarea»; en el 3.º no cambió nada. Nuestro reintento lo
empujaba: decía «podés correr sólo los tests de la tarea». Es la misma clase de falla que
frenó a M en T05 (rompió `test_sirve_la_pagina_inicial_en_utf8` dos veces). Desde la ola 5,
TA toma una línea base antes del primer intento y el resumen separa «de la tarea» de
«REGRESIONES … son parte del criterio»; el pedido dice que el criterio es la suite entera.
Validado contra la salida real de T06a: clasifica las cuatro como regresiones. A no cambia
(su arnés está pre-registrado el 2026-12-03).

## Ola 4: resultado (2026-12-07, terminó 17:57)

Límites sincronizados (ejecutor 241k), `_plataforma.sh` activo (0 fallas de plataforma en la ola).

| brazo | integradas | juez | qué pasó |
|---|---|---|---|
| M | 0 | 5/10 | T05 en punto muerto: rompió `test_sirve_la_pagina_inicial_en_utf8` dos veces; para y pide persona |
| A | 6 de 7 | 5/10 | sus propios tests aprueban código que no cumple: catálogo sin categorías, ficha ausente, `GET /?q=` 404 |
| TA | 4 de 7 (T05, T06b, T08a, T08b) | 5/10 | T06a: rompe 4 tests de T03 y los descarta («no son de esta tarea»); T07a: un test de D3, «el test tiene un bug»; T07b arrastra a ambas |

Juez auditado antes de leerlo: con el proyecto de TA, `GET /` da 200 y `GET /?q=x` da 404
(T07b no integrada); el 404 que informa el juez es el de la búsqueda, y la falta de categorías
es T06a. El juez mide lo que falta, no un desajuste de rutas.

Lectura: los tres empatan en la base. A confirma lo de la ola 1 (sus verdes no valen ante el
juez). TA pierde por **cómo Qwen lee la retroalimentación**, no por el oráculo: en los dos
rojos tenía delante el motivo y lo descartó. La ola 5 corre con regresiones separadas, el
assert y el ítem del contrato en el reintento. **Desde la ola 5 TA queda congelado**: la
comparación primaria pasa a ser las olas 5, 6 y 7; las olas 1 a 4 son de ajuste.

## Ola 5: resultado (2026-12-07, terminó 21:41) — primera de la comparación primaria (TA congelado en 0c7c5ea)

| brazo | integradas | juez | qué pasó |
|---|---|---|---|
| M | 0 | 5/10 | T05: tocó `debug_test.py` fuera de alcance; punto muerto |
| A | 6 de 7 | 5/10 | otra vez: sus verdes no suman nada ante el juez |
| **TA** | 5 de 7 (T05, T06b, T07a, T07b, T08a) | **7/10** | suma `buscar` y `contrato_inicio_get`; T06a roja (regresiones 4 → 2 → 1: ahora las ataca, queda un `<li>` que fija un test de T03) y T08b roja |

Lo que le falta a TA ante el juez es lo de T06a (categorías en el catálogo, enlace a la ficha)
y T08b (la ficha). Hallazgo para después de la comparación, sin tocar TA: cuando una tarea
cambia algo que un test viejo fija de más (el `<li>` de T03), el arquitecto debería poder
actualizar ese test como parte del oráculo.

Anomalía: la máquina se suspendió por tapa cerrada (Clamshell Sleep, con 8 % de batería)
seis veces entre 19:41 y 20:45. Explica el intento de 4910 s de A en T08b (que igual dio
verde) y el intento 1 de TA en T07b (19:38 → 21:03, cortado por tiempo y rojo). T07b igual
terminó verde en el intento 3, así que la suspensión no cambió ninguna tarea ni el juez, pero
le costó un intento a TA.

Ola 6, M (22:20 aprox.): T05 roja en el intento 1 y, al reintentar, el preflight encontró al
revisor (Qwen3.8-27B) sin responder: «no se lanza el plan». Corte de la plataforma → según
la regla del pre-registro esta corrida de M se anula y se repite una vez, después de la ola 7
(en `ola6M/`), con el mismo método.

## Ola 6: resultado (2026-12-08, terminó 01:03) — segunda de la comparación primaria

| brazo | integradas | juez | qué pasó |
|---|---|---|---|
| M | — | (5/10, anulada) | el revisor dejó de responder al reintentar T05; se repite en `ola6M/` |
| A | 5 de 7 | 5/10 | igual que la base, por cuarta ola |
| **TA** | 5 de 7 (T05, T06b, T07a, T07b, T08a) | **7/10** | mismas dos rojas que en la ola 5: T06a y T08b |

Dos fallas de plataforma (salida degenerada), las dos repetidas por `_plataforma.sh` sin
gastar intentos. Sin suspensiones de la máquina.

Ola 7, M (01:31): igual que en la ola 6, el revisor (Qwen3.8-27B) no respondió en el preflight
del reintento de T05. Anulada; se repite en `ola7M/` después de la repetición de la ola 6.

## Ola 7: resultado (2026-12-08, terminó 06:30) — tercera de la comparación primaria

| brazo | integradas | juez |
|---|---|---|
| M | — | anulada (revisor caído); se repite en `ola7M/` |
| A | 6 de 7 | 5/10 |
| **TA** | 5 de 7 (las mismas cinco) | **7/10** |

ColabHive inestable en la madrugada: TA perdió ~2 h en reintentos de plataforma en T07b,
T08a y T08b (5,4 h de reloj), todos repetidos sin gastar intentos.

## Comparación primaria A contra TA (olas 5, 6 y 7, TA congelado en 0c7c5ea)

| | ola 5 | ola 6 | ola 7 | mediana |
|---|---|---|---|---|
| **TA** | 7 | 7 | 7 | **7/10** |
| A | 5 | 5 | 5 | 5/10 (= base) |

- **TA supera a A en las tres corridas**, por 2 requisitos cada vez. A integra más tareas
  (5–6 de 7) y no suma ni un requisito sobre la base en ninguna de las cinco olas juzgadas
  (1, 4, 5, 6 y 7): sus tests propios aprueban código que no cumple.
- TA es estable: las mismas cinco tareas integradas y los mismos tres requisitos perdidos
  (`catalogo`, `contrato_enlace_get_ficha`, `ficha`) en las tres olas. Los tres salen de las
  dos tareas que Qwen no logra: **T06a** (un test viejo de T03 fija `<li>` y la tarjeta nueva
  es `<article>`; Qwen lo deja en 1 regresión y no lo cierra) y **T08b** (la ficha).
- Predicciones: «TA, mediana ≥ 9/10» (55 %) **falló**: 7. «A, mediana entre 6 y 8» (50 %)
  **falló**: 5. Las de M esperan sus corridas repetidas.

M: la ola 5 es válida (5/10, punto muerto en T05 por `debug_test.py` fuera de alcance); las
olas 6 y 7 se anularon por la plataforma y se repiten ahora (`ola6M/`, `ola7M/`).

M, repetición de la ola 6 (`ola6M/`, 06:30–06:47): el preflight volvió a encontrar al
revisor (Qwen3.8-27B) sin responder; no lanzó ninguna tarea. Agotada la única repetición que
permite la regla, la corrida queda sin dato.

M, repetición de la ola 7 (`ola7M/`, 06:47–07:42): arrancó (el revisor respondió). Pasó la
etapa de tests de T05 y en la implementación quedó en punto muerto: los tests de T05 siguieron
rojos dos veces por lo mismo. Juez: **5/10**. Corrida válida.

## Conclusión de la fase 2 (2026-12-08)

| | ola 5 | ola 6 | ola 7 | mediana |
|---|---|---|---|---|
| **TA** | 7 | 7 | 7 | **7/10** |
| A | 5 | 5 | 5 | 5/10 |
| M | 5 | sin dato (revisor caído dos veces) | 5 | 5/10 |

**TA supera a M y a A en todas las corridas medibles** (3 de 3 contra A, 2 de 2 contra M),
por 2 requisitos cada vez. Según la regla del pre-registro («si TA no supera a M, el plan no
se adopta»), **el plan se adopta**: se pasa a la fase 3.

Predicciones:
- TA, mediana ≥ 9/10 (55 %): **falló** (7).
- M, mediana ≤ 6/10 (65 %): **acertó** (5; frena en T05 en sus dos corridas válidas).
- A, mediana entre 6 y 8 (50 %): **falló** (5).
- TA > M en las tres corridas (60 %): **acertó en las dos medibles**; la tercera no tiene dato.

Lo que se aprendió, más allá del número:
1. Qwen con tests propios (A) o con el autor de tests chico del método (M) no suma nada sobre
   la base ante un juez independiente. Con los tests del arquitecto (TA) suma 2 requisitos,
   estable.
2. El techo actual de TA no es el oráculo: son dos tareas que Qwen no cierra. T06a choca con
   un test viejo que fija marcado (`<li>`); T08b es la ficha. Las mejoras candidatas, a medir
   aparte: que el arquitecto pueda actualizar tests viejos que su tarea vuelve obsoletos, y
   muestras independientes del ejecutor cuando el reintento lineal se estanca.
3. Lo que más movió el resultado en el camino no fue de diseño sino de retroalimentación y
   plataforma: límites de contexto reales, fallas de ColabHive separadas de las del agente,
   y un reintento que muestra la excepción real, el assert, el ítem del contrato y las
   regresiones separadas.
4. M depende de un segundo modelo de ColabHive (el revisor) que esta noche estuvo caído en
   tres de cuatro arranques; A y TA no lo usan.
