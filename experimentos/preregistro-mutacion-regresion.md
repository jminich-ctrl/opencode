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
