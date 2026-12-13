# Pre-registro: los tests que ya pasaban también matan mutantes

Escrito el 2026-12-12, antes de implementar y de re-jugar nada.

## El defecto

En la tanda 8 (ola 2, los dos brazos) T06b quedó roja por «sobreviven mutantes, y hay líneas que
TestWebCatalogo NO EJECUTA». Las líneas eran la validación de `POST /avisos` que T04 ya había
entregado: el ejecutor la reescribió para sumar categoría y foto, y esa validación la verifica
`TestWebAvisos`, que pasaba. `gate.sh` le pasa a `mutar.py` sólo la clase de la tarea
(`SUITE=… "$RUTA_M::$CLASE_M"`), así que ningún test que mata esos mutantes corre. El rojo acusa
al test de la tarea de no cubrir comportamiento que otro test ya cubre.

## El cambio

`mutar.py` acepta `SUITE_REGRESION`, un comando que imprime las fallas de la suite, una por línea
(`bash scripts/correr-suite.sh --fallas`). Sólo para los mutantes que sobreviven a la clase de la
tarea, corre ese comando con el mutante puesto y lo compara con la lista tomada una vez sin mutar.
Una falla NUEVA mata al mutante, y se dice qué test lo mató. El gate lo pasa en el paso 4b.

## Qué se mide

1. **Par discriminante (en la suite del método).** Un proyecto con `f` cubierta por `TestViejo`; la
   tarea reescribe `f` y agrega `g`, y su clase sólo cubre `g`. Sin el cambio: rojo. Con el cambio:
   verde. Variante: `TestViejo` no afirma nada sobre `f` → sigue rojo. Variante: una hermana
   tests-first ya fallaba antes de mutar → no mata a nadie.
2. **Re-jugar la tanda 8.** Los intentos rojos sólo por mutación que se puedan reconstruir (parche
   conservado y base conocida), con el gate de antes y el de después.
3. **Brazo nulo.** El mismo re-juego con la clase de la tarea vaciada (un test que no afirma
   nada): tiene que seguir rojo.

## Predicciones

1. El par discriminante da los veredictos opuestos que se esperan, y las dos variantes quedan rojas.
2. En el re-juego, los intentos de T06b cuyos sobrevivientes están todos en líneas que reescriben lo
   de T04 pasan a verde.
3. Los sobrevivientes en validaciones duplicadas (la web chequea la categoría y `datos.py` también,
   así que borrar el chequeo de la web no cambia la respuesta) siguen vivos: ningún test puede
   matarlos, porque ese código es redundante. Lo que corresponde ahí es sacar el código, no un test.
4. El brazo nulo queda rojo en todos.

## Regla de decisión

Entra al gate si se cumplen 1 y 4, y si en el re-juego no hay ningún rojo que pase a verde sin que
un test nombrado mate a sus mutantes. Si 2 no se cumple (los intentos siguen rojos por otra cosa), se
dice cuál y el cambio entra igual sólo si 1 y 4 se cumplen: corrige un rojo falso medido en el par.

## Resultados (2026-12-12)

**1. El par discriminante** (`pruebas/test_mutacion_regresion.py`, 4 tests).

- Con el cambio pasan los 4. Con el `mutar.py` de antes (brazo nulo del arreglo) falla exactamente
  `test_con_la_regresion_lo_mata_el_test_que_ya_pasaba`, y las dos variantes siguen rojas.
- La primera versión de la variante débil usaba `m.f(1)` sin afirmar nada, y aun así «mataba» al
  mutante: el mutante borraba `y = x + 1`, `return y` levantaba NameError y el test
  daba ERROR, que es una muerte legítima. La variante pasó a `callable(m.f)`.

**2. Re-juego de la tanda 8.** Se re-jugaron los tres intentos rojos sólo por mutación que se
pueden reconstruir con su parche y su base: el último intento de cada uno, con el gate de antes
(el worktree congelado 846b21a) y el de después.

| intento | gate de antes | gate de después | por qué |
|---|---|---|---|
| ola 2 US T06b | ✗ sobreviven (web.py:41, 47…) | **✓** | los mata `TestWebAvisos` (4 tests nombrados en la salida: `test_post_missing_field`, `test_post_long_title`, …) |
| ola 2 UU T06b | ✗ | ✗ | `web.py:72` es código muerto: `has_foto_url = "foto_url" is not None …` compara un literal, siempre da verdadero, y la rama `else` no corre nunca. El rojo es real. |
| ola 3 UU T05 | ✗ | ✗ | `datos.py:49`: el `isinstance(foto_url, str)` que va después del chequeo de `None` no lo ejercita ningún test. Es la validación redundante de la predicción 3. |

**3. El brazo nulo**, con la clase de la tarea vaciada: rojo en los tres (2–3 fallos cada uno).

| | predicción | resultado |
|---|---|---|
| 1 | par discriminante y variantes | se cumple |
| 2 | los T06b con sobrevivientes en lo de T04 pasan a verde | se cumple en ola 2 US. Ola 2 UU no era de ese tipo: su sobreviviente es código muerto que escribió el ejecutor |
| 3 | lo redundante sigue vivo | se cumple (ola 3 UU) |
| 4 | brazo nulo rojo | se cumple (3/3) |

**Regla:** entra. Ningún rojo pasó a verde sin que un test nombrado matara a sus mutantes: el gate
nuevo, cuando pasa por esta vía, lista cuál test mató a cada mutante.

**Arneses del re-juego, corregidos antes de contar.** La primera corrida dio verde en los 9, el
brazo nulo incluido: no se le pasaba `TAREA` al gate y el gate corría en modo integración. La
segunda dio un rojo de alcance en el gate nuevo, porque el arnés copiaba el gate nuevo sin
commitearlo y quedaba como cambio de la tarea. Las dos se descartaron. Cuenta la tercera.

**Fuera de este cambio:** `TestMutar::test_invalidar_bytecode_*` y `…_no_sobrevive_por_bytecode_viejo`
fallaban porque la suite se corrió con `PYTHONDONTWRITEBYTECODE=1`, y esos dos tests necesitan el
`.pyc` en disco. Corridos con bytecode habilitado, pasan. No es un defecto.

### Revisión G2 (Codex), después de medir

Codex encontró 14 problemas; 13 eran del cambio y se corrigieron. Cada corrección de `mutar.py`
tiene un test que falla si se la saca (verificado sacándolas de a una):

- **Una falla que ya estaba mataba al mutante** cuando pasaba de FAIL a ERROR. Ahora las fallas se
  comparan por test, sin el prefijo. Lo cubre `test_una_hermana_que_ya_fallaba_no_mata_a_nadie`
  con una hermana que da FAIL y, con el mutante, ERROR.
- **Una línea base que no corrió se leía como «suite limpia».** Ahora el comando tiene que salir
  con 0. El gate y `escribir-tests.sh` usan `correr-suite.sh --fallas-estricto`, que sale con 3
  si no hubo «Ran N tests»; `--fallas` queda igual para sus otros seis usos. Lo cubre
  `test_una_linea_base_que_no_corrio_no_es_una_suite_limpia`.
- **Colgarse, no correr o no poder re-aplicar el mutante lo «mataba»** con un test llamado
  «(la suite colgó)». Ahora sigue vivo y se informa ⊘. Lo cubre
  `test_si_la_suite_no_corre_con_el_mutante_no_lo_mata`.
- **La línea base no tenía tope.** Ahora tiene un tope, y el segundo `communicate` después de
  matar el grupo también. Si llega una señal, se mata el grupo antes de restaurar.
- **El validador del arquitecto decía «el test distingue»** cuando el mutante lo había matado
  otro test. Ahora lo dice y nombra al test, igual que el gate. Los testigos se listan todos, sin
  `DETALLE`.
- **Las dos variantes de control** ahora exigen ver `src/m.py:2`, para que un mutador que aborta
  antes no las deje pasar.
- **B: si la copia al tronco fallaba, el archivo viejo quedaba idéntico a HEAD** y se daba por
  idéntico el oráculo nuevo. Ahora se compara con `cmp` contra lo que se validó en el worktree.

Preexistente, y arreglado después: `mutar.py` partía por espacios las rutas de archivo
(`src/mi modulo.py`). Ahora usa `git diff -z` y `ARCHIVOS` con una ruta por línea; lo cubre
`pruebas/test_mutar_rutas_con_espacios.py`, que falla con el código anterior.

### Segunda revisión G2 (Codex): rutas con espacios y la anotación por nombre

- **Rutas con espacios en el resto del gate.** El alcance, la reversión y la higiene parten por
  espacios. Es un problema anterior y no se soporta: el gate ahora da **rojo** con «hay rutas con
  espacios» cuando la tarea las declara o las cambia, en vez de leer el alcance mal y en silencio
  (declarar `src/mi modulo.py` habilitaba todo `src/`). Lo cubre
  `pruebas/test_gate_rutas_con_espacios.py`, que falla sin el arreglo. `mutar.py` sí las soporta.
- **La anotación por nombre y los tests declarados.** Pasaron a `scripts/_tests_del_plan.py`,
  porque con `grep -E` no se escribían bien. Los cuatro defectos que reprodujo Codex:
  - `test_viejo.py.disabled` anotaba `test_viejo.py`;
  - `otros/tests/test_viejo.py` anotaba `tests/test_viejo.py`;
  - un título de tarea contaba como homónimo;
  - `+` en el nombre rompía la regex.

  Hay un caso para cada uno en `pruebas/test_tests_del_plan.py`.
- **Límite declarado:** una ruta con retorno de carro (`\r`) en el nombre no se soporta.
