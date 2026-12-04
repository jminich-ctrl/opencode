# Pre-registro — quién escribe los tests: criba de candidatos sobre T05

Escrito el 2026-12-04, **antes** de lanzar ningún brazo. El resultado va abajo, en un commit
posterior. Lo que cambie después de este commit va como desvío, con fecha y motivo.

## Por qué

El equipo se eligió por costumbre. `experimentos/modelos-por-papel.md` diseñó cómo
elegirlo y nunca se corrió. Los pilotos 7 y 8 ubicaron el cuello en el autor de tests: en el
piloto 8, Qwen3-Coder-30B escribió para T05 tests que el método aceptó y que no prueban la
migración. El enunciado la pide dos veces («conservar los avisos existentes», «comprueba
migración»). El defecto pasó el gate y lo frenó la integración, y fue de casualidad, por una
base vieja en el tronco.

## Pregunta

Con el mismo enunciado y el mismo arnés, ¿qué modelos escriben tests de T05 que **el método
acepta** y que **atrapan los defectos que el enunciado nombra**?

## El ítem y el juez

- **Ítem:** T05 del piloto 8 (`tareas/T05-catalogo-datos.md`), desde el commit `5908e27` del
  catálogo: plan validado en G0 y sin tests de T05 todavía.
- **Juez:** `juzgar.py` corre el archivo de tests aceptado, en una copia aislada, contra seis
  implementaciones de `src/datos.py` escritas antes de correr ningún brazo (`T05/`):

| Variante | Qué tiene |
|---|---|
| `referencia` | correcta: migra, valida slug y HTTPS, conserva las llamadas viejas |
| `previa` | la de T04, sin categoría ni foto |
| `defectuosa_qwen` | la que escribió Qwen en el piloto 8: no migra y no valida HTTPS |
| `sin_migracion` | la referencia sin `ALTER TABLE` |
| `sin_https` | la referencia sin validar la URL de la foto |
| `sin_categoria` | la referencia sin validar el slug |

  Un test es **válido** si pasa con `referencia`. Captura una variante si falla con ella.
  Contra los tests de Qwen del piloto 8 el juez da: válido, y captura `previa` y
  `sin_categoria` (2 de 5); no captura `defectuosa_qwen`, `sin_migracion` ni `sin_https`.

## Brazos

Una corrida por brazo de `MODELO_TESTS=<m> escribir-tests.sh T05` (T28), con los valores
por omisión (`REINTENTOS_TESTS`, `LIMITE_AGENTE=1200`), cada brazo en su propio clon del
catálogo. Los brazos corren en paralelo, así que **los segundos no se comparan**.

| # | Brazo | Modelo |
|---|---|---|
| 1 | control | `colabhive/f5d76140` Qwen3-Coder-30B-A3B, con la config de hoy (contexto 31 000, salida 4 000) |
| 2 | control ajustado | el mismo, con contexto 120 000 y salida 16 000 |
| 3 | Qwen4-35B-A3B | `colabhive/b0a9ff73` |
| 4 | Devstral-Small-2-24B | `colabhive/d7750d6c` |
| 5 | Qwen3.6-35B-A3B NVFP4 | `colabhive/23528908` |
| 6 | Nemotron-3-Super-120B-A12B | `colabhive/a16bd797` |
| 7 | Qwen3.6-27B | `colabhive/db434179` |
| 8 | gpt-oss-120b | `colabhive/9a1f0c77` |
| 9 | API barata | `openai/gpt-5.4-mini` |
| 10 | API de techo | `openai/gpt-6-luna` |

Los brazos 2 a 8 usan `OPENCODE_CONFIG=config/*.json`, que declara los candidatos con
contexto 120 000 y salida 16 000 sin tocar la config global. El brazo 2 separa «el modelo no
puede» de «el modelo está mal configurado».

## Métrica y regla

- **Primaria, por brazo:** `sin_migracion` capturado, con los tests aceptados por el método
  y válidos. Es el defecto que llegó a la integración.
- **Secundarias:** cuántas de las 5 variantes captura; si el método aceptó los tests y en
  qué intento; motivo de cada rechazo.
- **Regla, fijada ahora:** con una corrida por brazo esto es una **criba**, no un orden.
  Pasa la criba el brazo que cumple la primaria. Un brazo que no la cumple queda con el
  motivo escrito, no descartado para siempre. Los que pasan van a una segunda tanda con
  k = 3 sobre otro ítem antes de cambiar el equipo. Ningún cambio de `opencode.json` sale
  de esta tanda sola.

## Qué anula un brazo

Sólo causas que no son del modelo, y se publican: el modelo nunca arrancó (frío o caído),
error del proveedor (cuota, 5xx) visible en el log, o edición de `scripts/` en vuelo. Un
rojo del modelo es el dato.

## Predicción

El control no captura `sin_migracion` (75 %). Luna sí (80 %). De los seis de ColabHive
nuevos, a lo sumo dos pasan la criba. El control ajustado se comporta igual que el control:
lo que falla es lo que el modelo decide probar, no el contexto.

## Desvío del 2026-12-04, durante la tanda 1

La tanda 1 corrió los cinco brazos que estaban listos: 1, 2, 8, 9 y 10. Los otros cinco
esperaban el calentado. Cuatro de esos cinco quedaron anulados por causas que no son del
modelo, y una de ellas es un defecto del método:

| Brazo | Qué pasó | Causa |
|---|---|---|
| 10 Luna | murió en 17 s sin escribir | **defecto del método**: el pedido nombraba el enunciado como `…/catalogo/../tests-T05/./tareas/…`. Luna lo resolvió a `…/catalogo/PLAN.md`, fuera del worktree, el arnés negó el permiso y la sesión terminó |
| 8 gpt-oss-120b | murió en 13 s sin escribir | el mismo: pidió `…/<brazo>/src/`, que no existe |
| 1 control | un corte del gateway («stream ended without a complete EOS handshake») y después 1200 s sin un byte | **plataforma**: al calentar los otros cinco candidatos, la plataforma desalojó a Qwen3-Coder, y su arranque en frío tarda unos 1200 s |
| 2 control ajustado | 1200 s sin un byte | la misma |
| 9 gpt-5.4-mini | **aceptado al primer intento**: válido y captura 5 de 5 | — |

Cambios para la tanda 2, decididos antes de correrla:

1. **T29**: el agente recibe rutas sin `..` ni `.` (`ruta_limpia`).
2. Cada brazo de ColabHive calienta su propio modelo justo antes de arrancar. El arranque
   en frío queda fuera del reloj del agente y se registra en `tiempos.txt`.
3. **Se corren de nuevo los diez brazos**, el 9 incluido, con el instrumento de T29. Así la
   tanda 2 es pareja entre brazos, y la tanda 1 queda publicada como está.
4. Error de mi script, no del método: `escribir-tests.sh` deja los tests aceptados sin
   commitear, y el corredor buscaba un commit. Se corrige leyendo la línea «aceptado» del
   log. El juez del brazo 9 se corrió a mano con el mismo `juzgar.py`.

## Resultado (tanda 2, 2026-12-04)

Con T29 en el instrumento. Los brazos de API corrieron al lado y los de ColabHive en dos
carriles. A mitad de tanda los carriles se pasaron a serie, con una sonda «hola» antes de
cada brazo; ver «Desvío durante la tanda 2», abajo.

| # | Brazo | Aceptado | Válido | Capturas (de 5) | `sin_migracion` | Criba |
|---|---|---|---|---|---|---|
| 1 | control Qwen3-Coder | sí, 1.er intento | sí | 4 | **no** | no pasa |
| 2 | control ajustado | sí, tras 1 rechazo | sí | 2 | **no** | no pasa |
| 3 | Qwen4-35B-A3B | — | — | — | — | ⊘ plataforma |
| 4 | Devstral-Small-2-24B | — | — | — | — | ⊘ plataforma |
| 5 | Qwen3.6-35B-A3B | **no**: punto muerto por 2 mutantes vivos | (sí) | (5) | (sí) | no pasa |
| 6 | Nemotron-3-Super-120B | — | — | — | — | ⊘ plataforma |
| 7 | Qwen3.6-27B | — | — | — | — | ⊘ plataforma |
| 8 | gpt-oss-120b | — | — | — | — | ⊘ plataforma |
| 9 | gpt-5.4-mini | sí, 1.er intento, ~2 min | sí | **5** | **sí** | **pasa**, igual que en la tanda 1 |
| 10 | gpt-6-luna | no: declaró `IMPOSIBLE` | — | — | — | ⊘ instrumento (ver abajo) |

Entre paréntesis, el juez corrido sobre el último test **rechazado**, que el método no
aceptó.

### Contra la predicción

- Control sin `sin_migracion`: **se cumplió**. Las dos corridas del control y la del piloto 8
  no prueban la migración, aunque el enunciado la nombra dos veces.
- Control ajustado igual que el control: **se cumplió**. Más contexto y más salida no
  cambiaron qué decide probar.
- Luna captura `sin_migracion`: **no se pudo medir**. Contestó `IMPOSIBLE` las dos veces, con
  motivos ciertos (ver T30).
- A lo sumo dos de los seis de ColabHive nuevos pasan: **ninguno pasó**. Cinco no llegaron a
  contestar un «hola», y el sexto escribió el mejor test de ColabHive y el método lo rechazó.

### Desvío durante la tanda 2

En dos carriles, Qwen4 y Devstral no devolvieron un byte en 2 × 1200 s. Una llamada directa
tampoco contestó «Decí hola» en 180 s, mientras el control contestaba en 4 s. Los carriles
se cortaron y los seis brazos de ColabHive se corrieron de a uno, con una sonda directa
antes de cada uno. Cinco de seis no contestaron la sonda en 300 s después de un calentado
que había dicho «listo». Es la plataforma, no los modelos: con lo que ColabHive sirve hoy,
la pregunta no tiene respuesta para esos cinco.

### Lo que encontró la criba en el método

| | Qué | Estado |
|---|---|---|
| T29 | el pedido nombraba el enunciado con `../` y `./`, y dos modelos la resolvieron fuera del worktree | arreglado antes de la tanda 2 |
| T30 | `escribir-tests.sh` no escuchaba `IMPOSIBLE`: informaba «no escribió el test» y reintentaba | arreglado |
| T31 | `warm.sh` decía «listo» con un HTTP 200 y un stream vacío | arreglado |
| plan | G0 aprobó un `PLAN.md` con una decisión abierta («¿las filas existentes reciben `otros`?») que bloquea T05. Luna lo vio; los otros asumieron `otros` sin decirlo | **abierto**: G0 tendría que exigir que ninguna decisión abierta bloquee una tarea de la etapa |
| plantilla | los enunciados dicen «Prohibido tocar: tests/» y la etapa de tests le pide escribir ahí | aclarado en el pedido (T30); la plantilla sigue igual |
| mutación | el test de Qwen3.6-35B atrapa 5 de 5 y se rechazó por un `UPDATE` redundante en una implementación que el método después tira (mutante equivalente) | **abierto**: decisión de diseño, no un error mecánico |

### Qué dice y qué no

- **Dice:** en este ítem, el tester actual (Qwen3-Coder) no prueba lo que el enunciado
  nombra, de forma repetida (3 de 3 corridas sin la migración). gpt-5.4-mini sí lo hace, en
  2 de 2 corridas, al primer intento y en unos 2 minutos.
- **No dice:** que gpt-5.4-mini sea mejor en general. Es **un** ítem, con k = 2. Según la
  regla fijada arriba, pasa a la segunda tanda con k = 3 sobre otro ítem antes de tocar
  `opencode.json`.
- **No dice nada** de Qwen4, Devstral, Nemotron, Qwen3.6-27B ni gpt-oss-120b: no se pudieron
  medir.
