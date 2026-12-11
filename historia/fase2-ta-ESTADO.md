# Estado — 2026-12-08: fase 2 terminada, el plan se adopta

**Resultado** (`experimentos/preregistro-fase2-ta.md`, «Conclusión de la fase 2», `de884e7`):
TA 7/10 en las tres olas válidas (5, 6, 7); A 5/10 en las tres; M 5/10 en las dos medibles
(la ola 6 quedó sin dato: el revisor de ColabHive estuvo caído dos veces). La base da 5/10.
TA supera a M y a A en todas las corridas medibles → **se pasa a la fase 3**.

Versión de TA medida: `0c7c5ea` (`ta_brazo.sh`, `ta_implementar.sh`, `ta_extraer_fallas.py`,
`_plataforma.sh`). Datos: `prueba-clasificados-metodo/fase2-20261206/ola{5,6,7,6M,7M}/`.

## Lo que sigue

1. **Fase 3** del plan: reducir `escribir-tests.sh` a lo que TA usa y llevar el arquitecto
   que escribe tests al método (`correr-todo.sh`). Hacerlo con tareas y gate, como siempre.
2. Mejoras de TA a medir aparte, con su propio pre-registro: que el arquitecto actualice
   tests viejos que su tarea vuelve obsoletos (T06a, el `<li>` de T03) y muestras
   independientes del ejecutor cuando el reintento se estanca (T08b).
3. Config de OpenCode: los `limit.context` se sincronizan solos desde `cf06e57`. Respaldo de
   la config anterior: `colabhive-opencode/config/opencode.json.respaldo-20261207`.

---

## Historia (estado al cortar el 2026-12-06)


Documento para retomar. Jose pidió cortar («se va a cortar, cortalo y dejá todo documentado»).
Todo lo que corría se detuvo a mano; no queda ningún proceso del experimento vivo.

## Dónde estamos

El plan `experimentos/plan-tests-del-arquitecto.md` (aprobado: «ok adelante con todo») va así:

| paso | estado | dónde |
|---|---|---|
| Auditoría del gate de tests | ✅ ~20 tests válidos rechazados, uno 13/13 | `banco-tester/PREREGISTRO-T04.md` (tanda 6) |
| Fase 1: el arquitecto escribe tests | ✅ T04 12/13, T05 5/5 | `banco-tester/PREREGISTRO-TA.md` |
| Fase 2a: Qwen implementa contra ellos | ✅ T05 3/3, T04 1/3 (el ítem ambiguo) | ídem |
| T36 y T37 | ✅ integrados en `6b01ba4` | `tareas/T36-*`, `tareas/T37-*` |
| Juez de la fase 2 (Codex) | ✅ validado: referencia 10/10, base 5/10 | `prueba-clasificados-metodo/juez-reservado-20261206/` |
| Pre-registro de la fase 2 | ✅ `7a5ceb2` | `experimentos/preregistro-fase2-ta.md` |
| **Fase 2, ola 1** | ⛔ **interrumpida y descartada** | `prueba-clasificados-metodo/fase2-20261206/ola1/` |

## Qué pasó en la ola 1 (no cuenta como resultado)

- **TA:** el arquitecto produjo oráculos válidos al primer intento en T05, T06a y T06b
  (validados contra su referencia y el brazo nulo), pero el ejecutor **nunca arrancó**: bug
  de `ta_implementar.sh`, que hacía `git commit` sin `--allow-empty` sobre un repo ya limpio
  y salía. **Arreglado** en el commit de este documento. Logs en `ola1/TA/ta-logs/`.
- **M:** `correr-todo.sh` frenó a los 76 s en su chequeo previo: «hay contextos declarados
  MAYORES que los que sirve la plataforma» (Qwen3-8B, CodeScout-14B y CodeScout-1.7B: 37000
  declarados contra 36000 servidos). El arreglo que propone el método es
  `python3 colabhive/scripts/sync_limits.py --activa --write`, que **modifica la config de
  OpenCode**. No se corrió: tocar esa config la decide Jose (regla de credenciales/config).
- **A:** estaba en T05 cuando se cortó.

## Para retomar

1. **Decisión de Jose:** autorizar `sync_limits.py --activa --write` (o no). Sin eso el brazo M
   no arranca y la comparación queda en A contra TA.
2. La ola 1 ya quedó renombrada a
   `ola1.descartada`.
3. Lanzar: `bash /Users/jose/prueba-clasificados-metodo/fase2-20261206/lanzar-ola.sh 1`, después
   2 y 3 (k = 3, una corrida de cada brazo por ola). Al final de cada ola corre el juez solo.
4. Escribir el resultado debajo de `experimentos/preregistro-fase2-ta.md` y, si TA gana, la
   fase 3 del plan (reducir `escribir-tests.sh`).

## Hallazgos que quedan anotados

- `pruebas-de-uso/catalogo.py` publica con `precio=1250.50` sin `precio_centavos`, cosa que
  ningún contrato pide (lo encontró el subagente que escribió la app de referencia).
- Un test de T01 deja `avisos.sqlite3` en la raíz cuando T04 está implementada.
- Corrección del diagnóstico del 2026-12-05: `ruta_bd="avisos.sqlite3"` y `--base` **sí** son
  del contrato de T04.

## Reglas vigentes (de Jose, 2026-12-06)

- Mínima intervención: ninguna persona escribe código, ni el juez. Los papeles de «persona»
  los hace Claude, con artefactos de un modelo que no compite (Codex para el juez).
- El arquitecto es el único modelo de API del equipo; tester y ejecutor siguen en ColabHive.
