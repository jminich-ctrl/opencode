# Pre-registro: chequeo mecánico de estados en el oráculo del arquitecto

Escrito el 2026-12-20, antes de correr el chequeo sobre ningún test.

## De dónde sale

El banco de estados (`preregistro-banco-estados.md`) quedó en la fila 4, y lo exploratorio dio que
los 8 tests finales piden el enlace «Publicar» ([C6] de T06a) solamente con `pagina_avisos([])`.
Agregar una oración al pedido no cambió nada. La otra salida es un rojo con motivo en la etapa de
tests, que no depende de que el modelo lea el pedido.

## El chequeo (`scripts/_estados.py`)

Se apoya en lo que ya existe: la trazabilidad (`_trazabilidad.py`) numera los ítems del contrato,
y cada test cita en su docstring el ítem que verifica.

1. Las funciones del contrato son los `def` del bloque de código de `## Contrato`. Los parámetros
   de estado son los anotados `list[...]` o `list`. Si no hay ninguno, el chequeo no aplica.
2. Para cada método de test se toman sus llamadas a esas funciones, y para cada parámetro de
   estado se clasifica el argumento:
   - **vacía:** `[]`, `list()`, o un nombre asignado a eso en el mismo método;
   - **con elementos:** una lista literal no vacía, una comprensión, o un nombre asignado a una de
     esas en el método, en `setUp`, en la clase o en el módulo;
   - **desconocido:** cualquier otra cosa.
3. Un ítem se marca cuando se cumplen las tres:
   - todas las llamadas de los métodos que lo citan son **vacía**, sin ninguna con elementos ni
     desconocida;
   - el ítem no habla del estado vacío: no dice «sin <parámetro>», «vací…» ni «no hay»;
   - el ítem es de **conducta de la página**. Se excluye el ítem que sólo fija cómo se importa
     («Usar `from …`»), porque el estado no lo cambia.

Lo desconocido no se marca, a propósito: un falso rojo frena al arquitecto, y el chequeo tiene que
preferir el silencio a la duda.

## Calibración, antes de enchufarlo al gate

El corpus son los tests ya aceptados o rechazados que existen hoy:
- los 8 tests finales del banco de estados (`banco-estados-20261220-r1`);
- los tests de T06a de las olas de la fase 2;
- los tests de las tareas que tienen funciones con parámetros de lista (T03, T07a, T08a, si
  declaran alguna), en las mismas olas.

**Par discriminante, que tiene que cumplirse o el chequeo no sirve:**
- `[C6]` marcado en los 8 tests del banco, que lo piden sólo con la lista vacía;
- `[C6]` sin marcar en `experimentos/banco-estados/control-positivo.py`, que lo pide con
  elementos;
- `[C9]` («Sin avisos…») sin marcar en ninguno.

**Ancho.** Se cuentan los ítems marcados por test y se lee cada uno a mano. Las clases son
«legítimo» (el ítem vale en todos los estados y se probó en uno solo) y «falso» (el ítem en
realidad depende del estado y el chequeo no lo vio).

| condición | qué se hace |
|---|---|
| falla el par discriminante | no se enchufa; se revisa el chequeo |
| algún «falso» | se acota la exención y se recalibra una vez; si vuelve a haber, no se enchufa |
| mediana de ítems marcados por test > 3 | se enchufa sólo como aviso (⚠, no rojo) y se mide aparte |
| si no | se enchufa como rojo, detrás de `GATE_ESTADOS=1`, y se mide en un banco |

## El banco, si se enchufa como rojo

Es el mismo diseño del banco de estados, con P0 = pedido de siempre y P2 = `GATE_ESTADOS=1`.
k = 4 por brazo, de a 2, el mismo punto de partida, Super VL de arquitecto, y el evaluador y el par
corregidos. La regla de decisión es la misma, y se lee contra P2:

| # | condición | veredicto |
|---|---|---|
| 0 | un brazo con 0 corridas medidas | se aborta |
| 1 | P2 valida en 2 corridas o más por debajo de P0 | rechazado por costo |
| 2 | P2 discrimina en 3 o más de 4 y P0 en 1 o menos | pasa a una tanda completa |
| 3 | los dos discriminan en 3 o más | no se adopta |
| 4 | cualquier otro caso | inconcluso |

**Predicción de quien escribe esto.** El par discriminante se cumple. La mediana de ítems marcados
queda entre 2 y 4, porque [C5], [C7] y [C8] también se piden sólo con la lista vacía, así que lo
más probable es la fila «aviso». Si se llega al banco, la predicción es la fila 1: el rojo nuevo le
cuesta validación a un arquitecto que ya valida 2 de 8.

## Calibración, 2026-12-20: aviso, no rojo

Corrida con `experimentos/chequeo-estados/calibrar.py` sobre 17 tests (8 del banco y 9 de T06a de
la fase 2).

**El par, leído literal, falla. Las tres causas son mías, no del chequeo:**
- `[C6]` marcado en 6 de 8 del banco. Los otros dos (P0-2, P1-2) no citan ningún `[Cn]`: la
  trazabilidad ya los rechaza, y este chequeo corre después y por diseño no los ve. Entre los que
  citan, 6 de 6.
- «`[C9]` marcado en 1». En ola4-r2/U1 el contrato tiene un ítem más: su `[C9]` es el `<h1>`, y
  «Sin avisos» es `[C10]`, que no se marca. El pre-registro identificó los ítems por número y tenía
  que identificarlos por texto. Releído por texto: «Sin avisos» se marca en 0 de 17.
- El corregido de P1-3 no marca `[C6]`.

Esto lo leí después de ver los datos, y por eso lo digo. Hay un desvío y queda nombrado: el par se
cumple por texto y entre los tests que citan ítems, no como estaba escrito.

**Un falso, y la recalibración que se había previsto.** `[C11]` en ola2/U2 habla de otros archivos
de test, no de la página. Acotado una vez: un ítem que nombra `tests/` no se marca. Después de eso
no quedan falsos. Los marcados son viewport (15), «Publicar» (15), campos del formulario (15),
valores y error (15) y el `<h1>` (1). Los leí uno por uno y todos son legítimos: cada uno vale con
avisos y sin avisos, y una implementación podría ponerlo sólo en la rama vacía, como pasó con el
enlace.

**Mediana de ítems marcados por test: 4 (n = 15).** Como es más de 3, va la fila «aviso»: no se
enchufa como rojo. Era la predicción. Pedirle al arquitecto 4 ítems más por test es caro cuando
valida 2 de 8.

## Segundo mecanismo: el gemelo de estado (pre-registro, antes de medirlo)

**La idea.** El chequeo estático le pide más al arquitecto. El gemelo, en cambio, le pide a la
implementación. Por cada método de test que llama a la función del contrato sólo con la lista
vacía (y cuyos ítems no hablan del estado vacío, ni del import, ni de `tests/`), se arma una copia
que llama con una lista no vacía tomada del mismo archivo: el primer literal de lista de dicts
constantes pasado a ese parámetro. Se corren el original y el gemelo contra la implementación:

- si el original pasa y el gemelo falla, la implementación cumple el ítem sólo con la lista vacía,
  y eso es un rojo;
- si el original falla, ya es rojo por la suite y el gemelo no agrega nada.

Al arquitecto no le cuesta nada: no cambia su pedido ni su validación.

**Medición, sin LLM** (`experimentos/chequeo-estados/gemelos.py`). Usa los mismos 15 tests que citan
ítems, contra `mala.py` (la implementación del falso verde de la fase 2) y `buena.py`, con la
partida `28a1145`.
- **Detecta:** el test genera al menos un gemelo que falla en `mala` y pasa en `buena`, con su
  original pasando en las dos.
- **Falso rojo:** en `buena`, algún gemelo falla con su original pasando.

| condición | qué se hace |
|---|---|
| detecta en 12 de 15 o más, y falso rojo en 1 de 15 o menos | se enchufa en el gate detrás de `GATE_GEMELOS=1`, con sus tests, y se pre-registra una tanda |
| falso rojo en más de 1 | se acota una vez (por ejemplo, sólo gemelos que pasan contra la referencia del arquitecto) y se remide; si sigue, no se enchufa |
| detecta en menos de 12 | no se enchufa |

**Predicción.** Detecta en 15 de 15 y el falso rojo queda entre 0 y 2.

## Gemelo, primera medición, 2026-12-20: no se enchufa, y el arnés tenía un defecto

`experimentos/chequeo-estados/gemelos.py` sobre los 15 tests que citan ítems, contra `mala.py` y
`buena.py`. Detecta en 6 de 15 y da falso rojo en 3 de 15. Por la tabla, **no se enchufa**.
Predicción ✗.

Al leer los casos aparecieron dos cosas, y ninguna cambia el veredicto:
- **El arnés estaba mal diseñado.** En 9 de los 15, el *original* de «Publicar» ya falla contra
  `mala` y contra `buena`. Cada arquitecto escribió su test contra su propia referencia (por
  ejemplo, `<form id="publicar" method="post" action="/avisos">` literal), y `mala` y `buena` son
  una sola implementación, la de ola2. En el gate real, el ejecutor implementa contra ese mismo
  test. El par tenía que salir de la misma corrida que el test.
- **Los falsos rojos son reales, y acusan al que no corresponde.**
  - En P1-1, el parser del propio test mete en la pila los `<img>` y los `<input>` y nunca los
    saca, así que con una foto en la tarjeta todo lo que sigue cuenta como «dentro de un `<a>`».
    El HTML está bien.
  - En P0-4, `test_sin_avisos_no_tiene_article` cita `[C2]`, pero es un test del estado vacío.
  - En los dos casos el rojo le caería al ejecutor, que no puede arreglarlo.

## Gemelo, segunda medición: la del gate real (pre-registro, antes de correrla)

En la fase 2 hay 4 brazos que integraron T06a, y el juez reservado es la verdad:

| brazo | juez `acceso_a_publicar` |
|---|---|
| ola2/U1 | ✗ (falso verde del gate) |
| ola3/U2 | ✗ (falso verde del gate) |
| ola1/U2 | ✓ |
| ola4-r2/U2 | ✓ |

Para cada brazo, en su commit «Integrar T06a», se toma su propio test de T06a y su propia
`src/vistas.py`. Se generan los gemelos y se corren el original y los gemelos contra esa
implementación. Rojo de gemelo = original ok y gemelo no ok.

- **Se cumple** si hay rojo de gemelo en un método de «Publicar» en los dos ✗, y ningún rojo de
  gemelo en los dos ✓.
- Si se cumple, se enchufa detrás de `GATE_GEMELOS=1`. El rojo va al ejecutor y nombra el ítem,
  con el texto «la implementación cumple [Cn] con la lista vacía y no con elementos». Ese
  mecanismo se pre-registra aparte en una tanda.
- Si falla en un ✗, el gemelo no ve el defecto que motivó todo esto, y se cierra.
- Si da rojo en un ✓, se lee el caso. Si es un defecto real de la implementación que el juez no
  mira, se dice así. Si es un defecto del test (como el parser de P1-1), cuenta como falso rojo y
  se cierra.

**Predicción.** Rojo de «Publicar» en los dos ✗. En los ✓, ninguno en ola1/U2 (que no tiene
literal de lista de dicts, así que no genera gemelos) y, en ola4-r2/U2, 50 % de que salga algún
rojo de otro ítem.

## Gemelo, segunda medición, resultado: se cumple

`experimentos/chequeo-estados/gemelos_fase2.py`:

| brazo | juez | gemelos | originales ok | rojos de gemelo |
|---|---|---|---|---|
| ola2/U1 | ✗ | 13 | 13 | 2, los dos de «Publicar» ([C6] visible, [C6] sin anidación) |
| ola3/U2 | ✗ | 12 | 12 | 1, de «Publicar» ([C6] visible) |
| ola1/U2 | ✓ | 0 | — | ninguno (no tiene literal de lista de dicts) |
| ola4-r2/U2 | ✓ | 7 | 7 | ninguno |

**Se cumple, y la predicción ✓.** El gemelo ve los dos falsos verdes de la fase 2 y no acusa a los
dos brazos sanos. Además, para descartar que el segundo rojo de ola2/U1 fuera otro parser roto
(como el de P1-1), corrí ese mismo test con gemelos contra `buena.py`, que es esa implementación
con el enlace movido. Los tres gemelos de [C6] pasan, así que el par queda cerrado adentro del mismo
archivo: con el defecto da 2 rojos, corregido da 0.

**Límites, dichos de frente.** Son n = 2 + 2, y todo es T06a. ola1/U2 muestra que sin literal de
lista de dicts no hay gemelo, y que ahí el mecanismo no mira nada. Lo de P1-1 muestra que un test
con un helper roto da un rojo que el ejecutor no puede arreglar. Por eso el rojo tiene que decir qué
gemelo falló y cómo correrlo, y el que lo lee tiene que poder ver si el roto es el test.

**Siguiente:** se enchufa en el gate del ejecutor detrás de `GATE_GEMELOS=1` (apagado por omisión),
con sus tests. La tanda que decide si va por omisión se pre-registra aparte.
