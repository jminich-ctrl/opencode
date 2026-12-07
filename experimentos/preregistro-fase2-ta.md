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
