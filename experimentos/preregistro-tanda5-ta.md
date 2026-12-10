# Pre-registro, tanda 5 de TA: ¿un modelo abierto de NVIDIA puede reemplazar a Opus como arquitecto?

Escrito el 2026-12-10, antes de correr.

## Por qué

En las tandas 3 y 4, Opus como arquitecto dio mediana 10. Pero Opus es un modelo muy grande
y cerrado, y el método busca funcionar con modelos abiertos. En la tanda 3, Nemotron Ultra
dio mediana 8. Uno de sus dos defectos fue la decisión que recorta el contrato, que v5
ahora rechaza; el otro, una caída de la plataforma, ahora queda como «sin medir».

## Diseño

- **Brazo:** `experimentos/ta_brazo.sh` v5, con el commit de este pre-registro.
- **Ejecutor:** Lightning (NVIDIA), en todos los brazos.
- **Corrida:** misma base (`fase2-20261206/base`, rama `fase2`), mismo juez reservado y
  k=3. Olas en serie, brazos en paralelo.
- **Carpeta:** `prueba-clasificados-metodo/tanda5-20261210/`.

Brazos, todos de NVIDIA build, con `ARQ_OPENCODE_CONFIG = tanda3-20261208/config/arquitecto-nvidia.json`:

| brazo | arquitecto | tamaño |
|---|---|---|
| TAU | Nemotron 3 Ultra | 550B, 55B activos |
| TAM | Mistral Large 4 | 1T, 52B activos |
| TAS | Nemotron 3.5 Super VL | 120B, 12B activos |

Quedan afuera:

- **Kimi K3.1 Pro:** la cola gratuita estaba llena en la prueba del 2026-12-10, y en la
  piloto lo cortó 4 veces.
- **GLM 5.3 Flash y MiniMax M3.1 Flash:** no respondieron en 90 s.

Pruebas previas, con la misma tarea chica (escribir y correr un test):

- **Super:** la resolvió en 16 s.
- **Mistral:** la primera vez leyó los archivos y se detuvo sin escribir nada. La segunda
  la resolvió en 74 s. Hubo además un intento anulado por el bloqueo de la base de
  OpenCode.

Cambio de esta tanda: la repetición del arquitecto por falla de plataforma ahora también
reconoce «database is locked» y «Cannot connect to API». Se probó en el escenario de
juguete, donde una caída queda «⊘ sin medir».

## Referencia

Opus con Lightning: 10, 10 y 9 en la tanda 3 (v4), y 10, 10 y 10 en la tanda 4 (brazo de
la fase 2). Mediana 10.

## Predicciones

- **TAU:** mediana 9 o más. Con v5 ya no puede recortar el contrato, que fue lo que le
  costó la ola 1 de la tanda 3.
- **TAM:** mediana entre 7 y 9. Sigue mal las instrucciones, como mostró la primera prueba.
- **TAS:** mediana de 8 o menos. Es 4 veces más chico que Ultra.
- **Al menos un modelo abierto** llega a mediana 9 o más.

## Regla de decisión

Un modelo abierto puede reemplazar a Opus como arquitecto del método si cumple las tres
condiciones:

- mediana de 9 o más;
- a lo sumo una ola con alguna tarea «⊘ sin medir»;
- ninguna ola con 6/10 o menos.

Si cumplen varios, gana el más chico.

## Desvío 1 (2026-12-10, 16:20): TAM sale de las olas en serie

TAM (Mistral Large 4) tarda ~1 h por tarea y, con las olas en serie, frenaba a TAU y TAS (que habían
terminado la ola 1 a los 84 y 54 min). En la ola 1, TAM no produjo oráculo para T05 en 3 intentos: el 1.º
se pasó de los 30 min del arquitecto, el 2.º escribió las decisiones pero no el test, el 3.º terminó con
`Error: Bad Request: Invalid request` (respuesta del proveedor a un pedido del modelo; no lo cuento como
⊘ porque no es caída ni cola). Desde ahí: TAM termina sólo su ola 1, que se juzga igual; TAU y TAS siguen
con las olas 2 y 3 (`tanda5-20261210/seguir-sin-tam.sh`). Si la ola 1 de TAM da ≤6/10 queda descalificado
por la regla pre-registrada y sus olas 2 y 3 no se corren; si da más, se corren después.

Ola 1 juzgada: TAU 10/10, TAS 10/10.

## Resultados (2026-12-10, 19:30)

| brazo | arquitecto | ola 1 | ola 2 | ola 3 | mediana | ⊘ |
|---|---|---|---|---|---|---|
| TAU | Nemotron 3 Ultra 550B (55B activos) | 10 | 8 | 10 | **10** | 0 |
| TAS | Nemotron 3.5 Super VL 120B (12B activos) | 10 | 8 | 8 | 8 | 0 |
| TAM | Mistral Large 4 1T (52B activos) | 6 | — | — | — | 0 |

Predicciones: TAU ≥9 ✓; TAM 7–9 ✗ (6); TAS ≤8 ✓ (mediana 8, aunque empató a TAU en la ola 1);
«al menos un abierto ≥9» ✓.

**Regla aplicada:** califica sólo TAU (mediana 10, sin ⊘, ninguna ola ≤6). TAS no llega a 9; TAM queda
descalificado por la ola 1 (6/10) y sus olas 2 y 3 no se corrieron (desvío 1). **Ultra reemplaza a Opus
como arquitecto del brazo TA.** Referencia con el mismo ejecutor: Opus 10/10/9 (tanda 3) y 10/10/10
(tanda 4). Ultra queda al nivel de Opus, no por encima.

**Las tres olas perdidas de TAU y TAS caen en el mismo lugar: T08b y el enlace del catálogo a la ficha**
(requisitos `contrato_enlace_get_ficha` y `ficha` del juez). El contrato de T08b dice que cada tarjeta
enlaza a `GET /avisos/<id>`, pero T08b sólo puede tocar `src/web.py` y la tarjeta se arma en `vistas.py`.
Los tres casos:
- ola 2 TAU: la guarda v5 atajó el recorte («Enlace en tarjetas fuera de alcance»); el reintento dio un
  oráculo válido y el ejecutor no lo integró.
- ola 3 TAS: el recorte se escapó de la guarda: «(T06a/T07a, fuera de este alcance)» no casa con
  `fuera de(l)? alcance`.
- ola 2 TAS: ninguna decisión lo menciona; el test simplemente no cubre el enlace.

La guarda por frases es más angosta que el defecto: atrapa un recorte cuando el arquitecto lo confiesa
y no cuando lo calla. El arreglo de fondo no es ensanchar la regex sino el plan: la cláusula del enlace
le pertenece a la tarea de las vistas (T07a), o T08b tiene que poder tocar `vistas.py`. Queda pendiente
junto con el cierre de las decisiones del OBJETIVO; no se aplica retroactivamente.
