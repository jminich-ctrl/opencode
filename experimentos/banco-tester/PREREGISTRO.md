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
