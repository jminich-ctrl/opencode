# T04 — vacio-rojo: ⊘ es rojo salvo la lista de vacíos legítimos

**Estado:** pendiente
**Depende de:** T01
**Archivos que podés tocar:** plantillas/gate.sh
**Prohibido tocar:** scripts/, METODO.md

## Objetivo

Que el gate cumpla METODO.md §0: un chequeo que no pudo correr da rojo; sólo es ⊘ lo que, por construcción, no tenía nada que chequear, y eso está en una lista con nombre.

## Contrato

Clasificación decidida por el arquitecto (las 17 llamadas a `vacuo` de plantillas/gate.sh al 2026-12-10):

- [C1] **Pasan a rojo** (el chequeo no pudo correr, o el plan está mal): «no hay tareas/$TAREA-*.md para leer» (:165), «cuál de las declaraciones de test vale» (:216), «$CLASE no corrió ningún test» (:930), «el corredor falló por el entorno» (:931), «no pude correr $RUTA_T::$CLASE» (:932), «la tarea no declara su archivo/clase» (:938), «la tarea no declara su test: no sé qué suite correr contra los mutantes» (:978), «mutar.py no pudo correr» (:1008).
- [C2] **Siguen ⊘, en la lista nombrada** `VACIOS_LEGITIMOS` al principio del gate, cada uno con una línea de por qué: sin límite de alcance (modo integración, :664); la tarea no cambió archivos donde buscar TODO (:858); no hay implementación que revertir (:901); archivos nuevos, nada que revertir (:902); la implementación ya está en HEAD (:904); no hay archivos .py que mutar (:976); nada que mutar con provecho (:991); el proyecto no declara `_arquitectura.py` (:1032); el proyecto no tiene suite reservada (:1123).
- [C3] `vacuo` con un motivo que no esté en la lista da **rojo** con el mensaje «⊘ no declarado como legítimo: <motivo>» — así un ⊘ nuevo no se cuela en verde.
- [C4] El final del gate: «GATE VERDE — con N ⊘» sólo puede salir con ⊘ de la lista.

## Tests

Archivo: `pruebas/test_vacio_rojo.py`, clase `TestVacioEsRojo`. Un proyecto de juguete donde se fuerza un caso de [C1] (p. ej. `mutar.py` ausente) → código ≠ 0; uno de [C2] (archivo nuevo) → 0 con «⊘»; y un `vacuo` con motivo inventado → rojo con el mensaje de [C3].

## Criterio de terminado

- [ ] Los tres casos del test, verdes.
- [ ] `python3 -m pytest -q pruebas/` verde; si un test viejo esperaba verde con un ⊘ que ahora es rojo, se cambia el test diciendo qué regla cambió.
