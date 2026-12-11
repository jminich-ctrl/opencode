# U02 — escribir-tests.sh con el arquitecto como autor

**Estado:** pendiente
**Depende de:** U01
**Archivos que podés tocar:** scripts/escribir-tests.sh, scripts/_comun.sh, pruebas/test_autor_arquitecto.py, pruebas/test_metodo.py (sólo si un test viejo del autor chico necesita `AUTOR_TESTS=chico` explícito: se dice cuáles)
**Prohibido tocar:** plantillas/, experimentos/, scripts/ta-tarea.sh (lo saca U03)

## Por qué así y no un script nuevo

`escribir-tests.sh` ya arma el worktree con venv, node_modules y base de datos propia, toma la
línea base con `scripts/correr-suite.sh --fallas`, corre la suite con el corredor del proyecto,
clasifica las fallas de plataforma y deja el test en el tronco. Eso es lo que `ta-tarea.sh` no
tiene (clava `unittest` sobre `tests/`). Lo que `ta-tarea.sh` tiene y éste no es el AUTOR y sus
reglas: eso es lo que se trae (fuente: `scripts/ta-tarea.sh`, función `validar_oraculo` y el
pedido del arquitecto; medido en experimentos/preregistro-tanda3/5-ta.md).

## Contrato

- [C1] `AUTOR_TESTS` elige el autor: `arquitecto` (por omisión) o `chico` (la conducta de hoy,
  sin cambios). Otro valor: error y salida 1.
- [C2] Con `arquitecto`, el agente se lanza como en `ta-tarea.sh`: `ARQ_MOTOR=claude` (por
  omisión: `claude -p` con `MODELO_ARQ`, por omisión `claude-opus-5-5`, `--permission-mode
  acceptEdits` y las mismas `--allowedTools`) o `ARQ_MOTOR=opencode` (`opencode run --agent
  build --model "$MODELO_ARQ"`, con `OPENCODE_CONFIG="$ARQ_OPENCODE_CONFIG"` si está). Con el
  techo `con_limite "${LIMITE_ARQ:-1800}"`, en el directorio del proyecto dentro del worktree.
- [C3] El pedido del arquitecto es el de `ta-tarea.sh` (decidir ambigüedades al final del
  enunciado en «## Decisiones del arquitecto», escribir el test con la clase que pide el plan,
  referencia sólo en los archivos de la tarea, corregir tests anteriores obsoletos anotándolos,
  ítems [Cn] citados), adaptado: la suite se corre con `bash scripts/correr-suite.sh` y el test
  con `bash scripts/correr-suite.sh <ruta>::<Clase>`. Con motivo del intento anterior, si hay.
- [C4] Validación con `arquitecto`, además de las que ya aplican (alcance, el test falla contra
  el código actual, pasa con la referencia, archivo y clase del plan, trazabilidad):
  a) el alcance admite el enunciado de la tarea y tests anteriores ya en el tronco;
  b) el enunciado sólo crece al final (el texto original es prefijo del nuevo);
  c) una decisión que recorta el contrato («fuera de alcance», «no se puede cumplir», «no se
     verifica en esta tarea») es rojo;
  d) un test anterior corregido no pierde métodos `test`, existía en el tronco, y está nombrado
     en las decisiones;
  e) con la referencia, la suite entera no tiene fallas NUEVAS respecto de la línea base del
     worktree (`.tests-base`): los tests hermanos de la etapa ya están rojos por diseño;
  f) la mutación sobre la referencia NO corre (retirada como chequeo del oráculo: METODO.md §P2);
  g) las decisiones no repiten una cabecera que el gate cuenta (`# T`, `**Estado:`, `**Depende de:`,
     `**Archivos que podés tocar:`, `## Tests`): el paso 0 la leería como documento duplicado.
- [C4bis] Con `arquitecto`, las tareas se procesan EN SERIE y cada oráculo aceptado se commitea al
  tronco («tests de TNN (arquitecto)») antes de crear el worktree de la siguiente: así su línea
  base (`.tests-base`) ya ve rojos los tests hermanos y [C4e] compara contra eso (revisión G0 de
  Codex: hoy los aceptados quedan sin commitear hasta el final de la fase).
- [C5] Con `arquitecto`, al tronco van el test, el enunciado con sus decisiones y los tests
  anteriores corregidos; la referencia nunca.
- [C6] Con `chico`, la salida y los archivos que deja son byte a byte los de hoy en los tests
  existentes de escribir-tests.sh (pruebas/test_metodo.py verdes sin tocarlos, o con sólo la
  variable agregada y dicho).

## Tests

`pruebas/test_autor_arquitecto.py`, clase `TestAutorArquitecto`, con un proyecto mínimo en un
directorio temporal (con `scripts/correr-suite.sh` copiado de `plantillas/`) y un `claude` FALSO en
PATH que escribe lo que el caso necesita. Casos: oráculo válido → test y enunciado en el tronco,
referencia no; decisión que recorta → rechazado; enunciado reescrito → rechazado; test anterior
corregido sin anotar → rechazado; test que pasa sin la referencia → rechazado; un hermano de la
etapa ya rojo no impide aceptar; `AUTOR_TESTS=raro` → error. Cada uno falla contra `main`.
