# Pre-registro — tanda 3 de TA: los arreglos pendientes y un arquitecto de NVIDIA

Escrito el 2026-12-08, **antes** de lanzar la tanda. El piloto de abajo es exploratorio: sirve
para elegir el modelo de NVIDIA y no cuenta como resultado. Lo que cambie después del commit
que fija este documento con el modelo elegido es desvío.

Lo pidió Jose el 2026-12-08: «resolver temas pendientes y lanzar otra tanda; usar un
planificador de NVIDIA y un codificador open de ColabHive para ver si mejora la cosa».

## De dónde se parte

Fase 2 (`preregistro-fase2-ta.md`): TA, con Opus de arquitecto y `ta_brazo.sh` en `0c7c5ea`,
integró 7 de 10 en las olas 5, 6 y 7. En las tres falló lo mismo:

- **T06a**: el enunciado pide tarjetas `<article>`, y un test de T03 (`tests/test_vistas.py`)
  exige `<li>`. Las dos cosas no pueden pasar a la vez. El ejecutor lo ve como una regresión
  suya y no lo puede arreglar sin tocar un test.
- **T08b**: es una **cascada de T06a**, no un problema propio. Las tarjetas con su enlace a la
  ficha las arma T06a. Como T06a no entra, el test de T08b sólo pasa tocando `src/vistas.py`,
  que está fuera del alcance de T08b. En la ola 7 el ejecutor tocó `src/vistas.py` en los tres
  intentos. La referencia del arquitecto sí lo había tocado, y la validación del oráculo no lo
  notó, porque no miraba qué archivos cambiaba la referencia.

## Cambios a `ta_brazo.sh` (los dos pendientes)

1. **El arquitecto puede corregir un test anterior que su tarea vuelve obsoleto.** Para que
   la validación lo acepte se tienen que cumplir tres cosas:
   - lo anota en «## Decisiones del arquitecto»;
   - el test no pierde métodos;
   - no agrega archivos de test nuevos fuera del suyo.

   El test corregido viaja al tronco junto con el de la tarea. El ejecutor sigue sin poder
   tocar ningún test, porque su alcance es sólo `src/`.
2. **La referencia no puede tocar nada fuera de la tarea.** Si la necesita, el oráculo exige
   algo que el ejecutor no puede hacer, así que la validación lo rechaza con el motivo y el
   arquitecto reintenta.
3. **El motor del arquitecto se elige**: `ARQ_MOTOR=opencode` con `MODELO_ARQ`, para un
   modelo de NVIDIA que corre a través de `OPENCODE_CONFIG`. Por omisión sigue `claude -p`.

Probado antes de lanzar con un proyecto de juguete y cuatro escenarios que tienen que dar
veredictos opuestos:

| escenario | resultado |
|---|---|
| la referencia toca un archivo fuera de la tarea | rechazada |
| corrige el test viejo y lo anota | aceptada; el test corregido llega al tronco y la suite queda verde |
| corrige el test viejo borrando un método | rechazada |
| corrige el test viejo sin anotarlo | rechazada |

Riesgo que queda: el arquitecto podría **debilitar** un test viejo sin borrar métodos. El juez
no lo ve como un pase, porque es independiente (Codex) y no lee los tests. Cada corrección se
lista en la corrida («↻ el arquitecto corrigió …») y se revisa a mano en el resultado.

## Brazos

| | arquitecto | ejecutor | script |
|---|---|---|---|
| **TA2** | Opus 5.5 (`claude -p`) | ColabHive, el de la config | `ta_brazo.sh` con los cambios de arriba |
| **TAN** | Nemotron 3 Ultra por NVIDIA (OpenCode, `ARQ_OPENCODE_CONFIG`) | ColabHive, el mismo | ídem, `ARQ_MOTOR=opencode` |

- **TA2 contra el TA de la fase 2** mide los arreglos.
- **TAN contra TA2** mide el cambio de planificador, con todo lo demás igual.

Mismo punto de partida que la fase 2 (`fase2-20261206/base`, rama `fase2`). Mismo juez
reservado (`juez-reservado-20261206/juez.py`, 10 tests de Codex; la base da 5/10).

## Reglas

- **Repeticiones:** k = 3 olas, con los dos brazos en paralelo en cada una.
- **Anulaciones:** como en la fase 2. Una corrida que corta la plataforma (ColabHive o NVIDIA
  caído) se anula y se repite una vez. Si el arquitecto de NVIDIA falla por la API (no por
  el contenido), cuenta como plataforma.
- **Métrica:** tests del juez que pasan (de 10), más las tareas integradas (de 7).

## Predicciones

- **TA2:** 9/10 o más en al menos 2 de 3 olas. T06a entra porque el arquitecto corrige el
  test de T03, y T08b entra detrás. Si TA2 no supera los 7/10, los arreglos no alcanzan y el
  diagnóstico de la cascada estaba mal.
- **TAN:** igual a TA2 o como mucho 1 punto debajo en la mediana. Si queda 2 o más puntos por
  debajo, el planificador de NVIDIA no reemplaza a Opus.

## Reglas de decisión

- **Los arreglos** se quedan en TA si la mediana de TA2 es mayor que 7.
- **El planificador de NVIDIA** puede reemplazar a Opus si:
  - la mediana de TAN es mayor o igual que la de TA2 menos 1;
  - y no tiene más anulaciones de plataforma que TA2.

## Piloto (exploratorio, no cuenta), 2026-12-08 10:55–14:30

Parte del estado final de la ola 7 de TA, con T06a y T08b pendientes. El ejecutor es siempre
el mismo, el de ColabHive. Carpeta: `prueba-clasificados-metodo/tanda3-20261208/piloto/`.

| piloto | arquitecto | T06a | T08b | juez |
|---|---|---|---|---|
| `opus` | Opus, prompt de la primera versión | oráculo ✓, ejecutor ✗ ×3 | oráculo ✓, ejecutor ✗ ×3 | — |
| `opus2` | Opus, prompt corregido (abajo) | oráculo ✓, **ejecutor ✓ al 1.º** | oráculo ✓, ejecutor ✗ ×3 | **8/10** |
| `ultra` | Nemotron 3 Ultra, primera versión | sin oráculo válido (3 intentos) | oráculo ✓ al 3.º, **ejecutor ✓** | 7/10 |
| `kimi` | Kimi K3.1 Pro | la API de NVIDIA cortó las 4 sesiones a los ~20 min | — | — |
| `minimax` | MiniMax M3.1 Flash | sin oráculo válido (3 intentos) | no escribió el test | — |

Mistral Large 4, GLM 5.3 Flash y Step-5 no respondieron en 170 s a un pedido trivial.

Lo que el piloto cambió del diseño (todo antes de este commit):

1. **El prompt del arquitecto.** En `opus`, Opus corrigió el precio del test de T03 pero le
   dejó el `<li>`, porque su referencia usaba `<li><article>`. Sus decisiones decían sólo
   `<article>`, Qwen siguió las decisiones y quedó rojo tres veces. El prompt agrega que el
   implementador sigue las DECISIONES y no la referencia: un assert viejo que exige una
   estructura que las decisiones reemplazan también se corrige. Con ese prompt, en `opus2`,
   Opus cambió el `<li>` por `<article>` y T06a entró al primer intento.
2. **La etiqueta de `ta_extraer_fallas.py`.** En TA el tronco siempre está verde. Entonces un
   test anterior que falla en la línea base es uno que el arquitecto ajustó a esta tarea. Se
   listaba como «ya fallaban antes de la tarea» y Qwen lo ignoró dos veces. Ahora la etiqueta
   dice que es parte del criterio de la tarea.
3. **El arquitecto por OpenCode** corre con su propia config (`ARQ_OPENCODE_CONFIG`), que
   pone `"external_directory": "deny"`. Con `ask`, `opencode run` rechaza el permiso y corta
   la sesión: le pasó a Ultra, que inventó una ruta absoluta. El ejecutor no cambia de config.
4. **Las caídas de la API del arquitecto** (sobrecarga, 429, error de API) se repiten hasta 3
   veces desde una copia limpia y no gastan intento.
5. **El mensaje de rechazo por alcance** nombra el archivo que sobra, no el permitido. Ultra
   leyó el primero al revés.

**Lo que no resolvió el piloto: T08b.** Con T06a adentro, el oráculo de Opus es válido, pero
Qwen quedó en las mismas 5 fallas en los tres intentos. Son todas del mismo tipo: los enlaces
a la ficha. El plan pone la tarjeta en `vistas.py` (T06a) y la ruta en `web.py` (T08b), y T08b
sólo puede tocar `web.py`. Eso obliga a inyectar los enlaces en el HTML de la vista desde
`web.py`, y a Qwen eso no le sale. Es un problema de cómo está partido el plan, no de los
tests. Se anota y no se toca en esta tanda.

**Modelo de NVIDIA elegido: Nemotron 3 Ultra** (`nvidia/nemotron-3-ultra-550b-a55b`). Es el
único de los tres con oráculos válidos que la API dejó trabajar: respondió rápido y sin
cortes, y su oráculo de T08b lo integró el ejecutor. Kimi se descarta por disponibilidad, no
por calidad: sus decisiones de T06a eran buenas.

### Predicciones corregidas por el piloto (reemplazan a las de arriba)

- **TA2:** 8/10 en al menos 2 de 3 olas (T06a entra, T08b no). Con 9 o más, T08b también
  entró.
- **TAN:** por debajo de TA2. Ultra no sacó T06a con el prompt viejo: si con el nuevo tampoco
  la saca, queda en 7/10, igual que el TA de la fase 2.

## Desvío 1 (2026-12-08 ~20:00): la ola 1 se anula porque ColabHive dejó de servir al ejecutor

La ola 1 arrancó a las 14:35 con `f6236e2`. A las 16:59 el modelo del ejecutor
(Qwen3-Coder-30B) quedó en «cached», es decir frío, mientras los otros dos modelos del
equipo seguían en «warm». Desde ahí, cada intento del ejecutor esperó los 20 min del tope y
terminó sin una sola línea de respuesta: el log de 61 bytes trae sólo el encabezado de
`opencode run`. `_plataforma.sh` no lo reconocía como falla de plataforma, porque sólo
buscaba salida degenerada o un error de la API, así que esos intentos contaron como rojos:

- **TA2:** los intentos 2 y 3 de T08a y los tres de T08b.
- **TAN:** los tres de T07b, de T08a y de T08b. Uno de T07b falló además con «database is
  locked», la base local de OpenCode bloqueada por el otro brazo.

Por la regla de anulación, la ola se anula y se repite. Al frenarla se colaron los arranques
de las olas 2 y 3; también se anulan, porque no llegaron a correr nada válido. Las tres
quedan en `tanda3-20261208/ola{1,2,3}.anulada/`.

El juez sobre la ola 1, sólo como registro y sin que cuente: **TA2 8/10, TAN 5/10**. TA2
integró T05, T06a, T06b, T07a y T07b. TAN perdió T06a porque Ultra no anotó la corrección del
test viejo en los tres intentos, que es un rechazo legítimo y revisado. Perdió también T07b,
T08a y T08b, con la plataforma caída.

Cambios antes de repetir, ninguno a la lógica de TA:

1. `_plataforma.sh` también cuenta como falla de plataforma un intento en el que el modelo no
   escribió nada, y la base de OpenCode bloqueada. Ante el primer caso calienta los modelos
   (`colabhive/scripts/warm.sh`) antes de repetir. Comparada con la regla anterior sobre los
   247 logs de intentos de la fase 2 y de esta tanda, la regla nueva sólo agrega los 15 de la
   tarde de hoy: ningún intento real de la fase 2 cambia de clase.
2. `lanzar-ola.sh` calienta los modelos del equipo al empezar cada ola.

Me corrijo: en el momento atribuí el rojo de T08a en TA2 a la variación del ejecutor
(«la misma falla tres veces») y lo tomé como evidencia para las muestras independientes. Era
la plataforma: el código no cambió porque los intentos 2 y 3 no corrieron.

## Pausa (2026-12-08 23:51): ColabHive no carga el ejecutor

`tanda3-20261208/esperar-y-lanzar.sh` intentó calentar el modelo del ejecutor
(Qwen3-Coder-30B) en 8 rondas, de 20:20 a 23:51. En todas, `warm.sh` esperó unos 20 min y
recibió «HTTP 200 sin ningún token». El modelo sigue en «cached» desde las 16:59, mientras
los otros dos modelos del equipo están en «warm». La tanda no se relanzó, y nada de esto
cuenta como resultado.

Para retomar, de las tres opciones la primera es la recomendada:

1. Esperar a que ColabHive se recupere y correr de nuevo `esperar-y-lanzar.sh`. Mantiene
   la comparación con la fase 2.
2. Anclar el modelo con `colabhive/scripts/anclar.sh`. Cambia la config de la cuenta, así
   que la decide Jose.
3. Cambiar el ejecutor. Rompe la comparación con la fase 2 y pide otro pre-registro.

## Segundo intento (2026-12-09 03:17–07:18): sigue frío

Se corrió `esperar-y-lanzar.sh` otra vez: 8 rondas más, de 03:17 a 07:18. Las que
terminaron dieron otra vez «HTTP 200 sin ningún token» tras unos 20 min; las rondas 5 a 8
las cortó la alarma de 30 min. El ejecutor lleva más de 14 h en «cached». La tanda no se
lanzó. Esperar no alcanza: para seguir hace falta la opción 2 o la 3, y las dos las decide
Jose.

## Desvío 2 (2026-12-09): el ejecutor pasa a NVIDIA

Por qué: el 2026-12-09 ColabHive no sirve ningún modelo. Los 104 de la lista están en 0
nodos «warm», incluido el del arquitecto del equipo. Anclar ya no se puede: la API
contesta «replica floors are not supported» y no cambió nada en la cuenta.

Qué cambia:

- **Ejecutor:** `nemotron-3.5-lightning-30b-a3b` (NVIDIA build) en los dos brazos, en lugar
  de Qwen3-Coder-30B. Es la misma clase de tamaño (30B, 3B activos). En el banco del tester
  fue el único de NVIDIA que se comportó como el Qwen.
- **Config:** va por `OPENCODE_CONFIG`
  (`tanda3-20261208/config/ejecutor-nvidia.json`), que sólo cambia el modelo. El agente
  `ejecutor` conserva su prompt y sus permisos, y la config global no se toca.
- **Los agentes de títulos y resúmenes** también pasan a Lightning, para que ninguna sesión
  dependa de ColabHive.
- **Fallas de plataforma:** `_plataforma.sh` también cuenta como tal el «Error: Service
  Unavailable / Too Many Requests / rate limit» con que opencode corta cuando la cola de
  NVIDIA se llena. Contra los 247 logs previos no cambia ninguna clasificación nueva.
- **Resultados:** van a `tanda3-20261208/lightning/ola{1,2,3}`.

Qué se puede comparar:

- **Se mantiene:** TA2 (Opus) contra TAN (Nemotron Ultra) dentro de esta tanda, con el
  mismo ejecutor, la misma base y el mismo juez.
- **Se pierde:** la comparación con la fase 2 y con la piloto, porque el ejecutor es otro.

Predicciones, escritas antes de correr:

- TA2 llega a 7/10 o más en al menos 2 de 3 olas.
- TAN queda por debajo de TA2 en al menos 2 de 3 olas.
- T08b no se integra en ningún brazo: el problema de partición del plan sigue sin tocar.

Ajuste del mismo día, ya con la ola 1 en curso: por pedido de Jose, ningún modelo de
ColabHive. Las dos configs de NVIDIA (`ejecutor-nvidia.json`, `arquitecto-nvidia.json`) pasan
a llevar los 15 agentes y el modelo por omisión a Lightning, no sólo los que la tanda usa.
No cambia ningún modelo que la tanda use: los logs de la ola 1 ya mostraban
`ejecutor · nvidia/nemotron-3.5-lightning-30b-a3b` y ninguna mención a ColabHive.

## Ola 1 con ejecutor Lightning (2026-12-09)

| brazo | arquitecto | integradas | juez |
|---|---|---|---|
| TA2 | Opus | 7/7 | **10/10** |
| TAN | Nemotron Ultra | 7/7 | **8/10** |

Es el primer 10/10 del banco y la primera vez que T08b se integra en los dos brazos. Con
esto ya falló la predicción «T08b no se integra en ningún brazo».

Los dos requisitos que pierde TAN (`contrato_enlace_get_ficha` y `ficha`) son una sola
falla, y es del arquitecto. En T08b, Nemotron anotó como decisión que «los enlaces en las
tarjetas son responsabilidad de la vista (fuera de alcance de esta tarea)». El oráculo quedó
más débil que el contrato: el ejecutor lo cumplió y el juez lo reprobó. Opus, en cambio, puso
el enlace en las tarjetas desde T06a, que sí podía tocarlas.

Entre las olas 1 y 2 se perdieron unas 2 h: el script que esperaba el fin de la ola 1 se
encontraba a sí mismo con `pgrep -f`. No afecta lo medido.

### Arreglo pendiente (v5, no se usa en esta tanda)

`validar_oraculo` rechaza un oráculo cuyas decisiones recortan el contrato. La regla busca
las fórmulas «fuera de(l) alcance», «no se puede cumplir» y «no se verifica en esta tarea».

- Medida sobre las 88 tareas con decisiones (fase 2 y tanda 3) acusa exactamente 2, y las
  dos son este defecto en T08b: Opus en la ola 1 de la fase 2 y Nemotron acá.
- Probada con un par discriminante en el escenario de juguete: el oráculo válido pasa y el
  que recorta se rechaza con el motivo.
- El parche está en `tanda3-20261208/ta_brazo-v5.patch`. Se promueve cuando termine la
  tanda.

## Resultados (2026-12-09 17:10): tres olas con ejecutor Lightning

| ola | TA2 (Opus) | TAN (Nemotron Ultra) |
|---|---|---|
| 1 | 7/7 tareas, **10/10** | 7/7 tareas, **8/10** |
| 2 | 7/7 tareas, **10/10** | 5/7 tareas, **8/10** |
| 3 | 6/7 tareas, **9/10** | 7/7 tareas, **10/10** |
| **mediana** | **10** | **8** |

Qué pasó en cada falla:

- **TAN, ola 1:** el arquitecto recortó el contrato de T08b (ver la ola 1). Pierde
  `contrato_enlace_get_ficha` y `ficha`.
- **TAN, ola 2:** T08a quedó sin oráculo. En el intento 1 el arquitecto agotó el tope de
  tiempo. En los intentos 2 y 3, NVIDIA respondió 503 («no JetStream ack within 5000 ms»)
  en las 8 repeticiones. El script v4 contó eso como 2 intentos fallidos del arquitecto: es
  una anulación de plataforma, no un error suyo. T08b dependía de T08a y tampoco se
  integró. Pierde los mismos 2 requisitos.
- **TA2, ola 3:** el ejecutor no logró T06a en 3 intentos. Quedaron 14 tests rojos:
  categorías, etiquetas del formulario y el enlace «#publicar». Es una falla legítima del
  ejecutor, con un oráculo válido. Pierde `catalogo`.

Contra las predicciones:

- **TA2 llega a 7/10 o más en al menos 2 de 3 olas:** se cumple, lo logra en las 3.
- **TAN queda por debajo de TA2 en al menos 2 de 3 olas:** se cumple en las olas 1 y 2.
- **T08b no se integra en ningún brazo:** falla. Se integró en 5 de 6 corridas.

Contra las reglas de decisión:

- **Los arreglos se quedan:** la mediana de TA2 es 10, mayor que 7.
- **El planificador de NVIDIA NO reemplaza a Opus**, porque no cumple ninguna de las dos
  condiciones:
  - su mediana es 8, y hacía falta 9 o más (la de TA2 menos 1);
  - tiene 1 anulación de plataforma (ola 2) y TA2 ninguna.
  - Aun sin contar la ola 2, el defecto de la ola 1 es del arquitecto y no de la plataforma.

Qué no se puede concluir:

- **El salto respecto de la fase 2 no tiene una causa única.** En la fase 2, TA dio entre
  5 y 7. Ahora TA2 da 10, pero cambiaron a la vez los arreglos del brazo y el ejecutor
  (Lightning en lugar de Qwen3-Coder). Para atribuirlo hace falta una tanda con los arreglos
  y el Qwen, cuando ColabHive vuelva, o una con Lightning y el brazo de la fase 2.

Arreglos promovidos tras la tanda: `ta_brazo.sh` v5. Los dos se probaron con un par
discriminante en el escenario de juguete.

- **Las decisiones que recortan el contrato se rechazan.**
- **Una caída de la plataforma se informa como ⊘ «sin medir»**, ya no como ✗ del
  arquitecto. La versión v4 sobre la misma caída daba «✗ el arquitecto no produjo un
  oráculo válido».

## El entregable más allá del juez (revisión del 2026-12-09)

Usé los 6 sitios como un usuario, con `experimentos/revisar_entregable.sh`: publicar,
listar, buscar, filtrar, abrir la ficha, reiniciar, y cargar datos malos y HTML hostil.

**Lo que anda en los 6:**

- Publicar responde 303. Los datos malos (precio negativo o no numérico, título vacío, foto
  `http://`) dan 400.
- Listado del más nuevo al más antiguo, búsqueda por texto y filtro por categoría.
- `GET /avisos/<id>` muestra la ficha y un id inexistente da 404.
- Los avisos sobreviven al reinicio.
- Todo el texto del usuario se escapa: `<script>` llega como `&lt;script&gt;`.
- La suite pasa en verde: 170 tests en el de ola1/TA2.

**Lo que no cumple el OBJETIVO** («diseño coherente», «fácil de usar desde el teléfono»,
«precios en pesos», «el formulario conserva título y descripción»), y que el juez no mide:

| defecto | proyectos |
|---|---|
| sin CSS: HTML crudo, sólo con `meta viewport` | 6 de 6 |
| precio como `15000.00`, sin formato de pesos (`$ 15.000,00`) | 6 de 6 (uno pone «$ 15000.00») |
| tras un error, el formulario vuelve vacío y el mensaje es genérico | 6 de 6 |
| HTML mal formado: `<a href="#publicar">` sin cerrar y sin texto, envuelve el formulario | 1 de 6 (ola1/TA2, 10/10) |

Por qué pasa:

- **Los arquitectos leyeron «conserva título y descripción» como «tiene esos campos».**
  Kimi lo dejó explícito en la piloto (su D6).
- **Ningún oráculo pide estilos ni formato de precio,** y el juez tampoco.
- **El 10/10 del juez mide los 10 requisitos funcionales, no la calidad del producto.**

El entregable es un prototipo funcional y seguro, pero no un sitio terminado.

**Qué se hace con esto (corregido tras leer las NOTAS del juez):**

- **No se puntúa otra vez con un juez más exigente.** El juez dejó afuera a propósito el
  aspecto, el formato de precio y los mensajes de error: el OBJETIVO no los fija, y un juez
  que exige de más castiga implementaciones correctas. Medir los proyectos contra
  requisitos que los agentes nunca recibieron sería injusto.
- **Lo que falta es cerrar el OBJETIVO.** Su sección «Decisiones cerradas» sigue diciendo
  «Pendientes de la revisión de G0». Para la próxima iteración del producto, esa revisión
  tiene que fijar tres cosas:
  - qué significa «conserva título y descripción»: lo tipeado vuelve tras un error;
  - el formato de los precios: `$ 15.000,00`;
  - un mínimo de diseño medible: hoja de estilos y un acceso a «Publicar» con texto.
- **Después, una versión 2 del juez sobre ese OBJETIVO,** escrita sin ver los proyectos.
  No se cambia la base de las tandas en curso.
