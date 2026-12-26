# Plan de la próxima etapa — Claude y Codex, 2026-12-25

Dos planes escritos por separado con el método de Groovinads (fases 1–5), cruzados (cada uno atacó
el del otro) y fundidos. Los dos originales y el cruce están en
`/Users/jose/prueba-clasificados-metodo/herramientas/revisiones/` (`PLAN-CLAUDE.md`,
`PLAN-CODEX.md`, `resp-05.md`).

## Objetivo

Un encargo nuevo llega a **tronco integrado y verde, sin persona durante la corrida, con los
requisitos congelados verificados al final**, usando los modelos gratuitos de NVIDIA como
parámetro y sin hardware propio.

## En qué coincidimos desde el principio

Cerrar primero lo abierto sin regresiones; no sumar otro juez LLM ni búsqueda con k candidatos
antes de una línea de base; checkpoints tipados sólo si los datos muestran pérdida de progreso;
el diseño visual espera.

## Lo que cambió en el cruce

| Objeción | De | Resolución |
|---|---|---|
| Condicionar el A/B a la taxonomía de frenos lo vuelve discrecional; la fase 0 ya dio mutación como único rojo en 16/18 | Codex a Claude | Aceptada: la taxonomía ordena el trabajo de después, no cancela el A/B |
| «Integrado o una lista de frenos» llama terminado a no poder | Codex a Claude | Aceptada: sólo es éxito integrar sin persona; los frenos son diagnóstico |
| Dos encargos no prueban generalidad | Codex a Claude | Aceptada: es una transferencia inicial, no una tasa |
| La taxonomía puede forzar logs ambiguos | Codex a Claude | Aceptada: «sin clasificar» queda explícito con su evidencia |
| El examen de lectura como guardia de cada cambio gasta cuota | Codex a Claude | Aceptada: tests determinísticos en cada cambio; examen sólo ante cambios sustantivos de instrucciones |
| El A/B no corre tal como está: sus modelos (Ultra, MiniMax) ya no están y `MUTACION=senal` no existe | Claude a Codex | Aceptada: se construye el interruptor con su par y se actualiza el manifiesto sin tocar la regla |
| Repetir el examen sobre los pedidos guardados no mide el arreglo | Claude a Codex | Aceptada: los pedidos se regeneran con los scripts de hoy |
| Segundo encargo en Go (Codex) | Claude | Cambiado: no hay Go en la máquina, y `mutar.py` sólo muta Python. Con otro lenguaje el paso 4b declina y no se separa «el método generaliza» de «el juez quedó más débil». El segundo es un CLI de datos en Python stdlib con estado versionado y migración de formato; un tercero no-Python mide ese hueco aparte |

## El plan

| # | Etapa | Quién | Terminado (fijado antes) |
|---|---|---|---|
| 0 | Integrar 2e9b325 y `codex/trabajo` (650ddd6) | Claude: suite completa | Sólo los 3 rojos conocidos |
| 1 | Taxonomía de frenos (0 modelos) | Codex: clasificador con «sin clasificar» explícito, tests por clase y un desconocido; Claude: revisión | Cada freno de las corridas en disco cae en una clase o en «sin clasificar» con su línea |
| 1b | Examen de lectura, una pasada con pedidos regenerados | Claude corre; corrige otra familia | Las preguntas válidas del denominador congelado, bien |
| 2 | A/B de mutación preregistrado (18/12) | Codex: `MUTACION=senal` con su par de tests; Claude: manifiesto actualizado (sin tocar la regla) y las olas | La regla de decisión literal del pre-registro |
| 3 | Transferencia: clasificados-v2 y un CLI de datos en Python, escrito antes de ver resultados | Claude define y corre; Codex arma controles y analiza | Los dos integrados sin persona, suite limpia, requisitos congelados verificados al final. Si no, diagnóstico, no cierre |
| 4 | Checkpoints tipados, sólo con evidencia de pérdida de progreso | Codex implementa, un cambio por vuelta; Claude corre el par | Cero promociones regresivas y mejora contra el nulo; si no, se revierte o queda inconcluso |

Regla de trabajo: una corrida con modelos por vez, salvo los pares del A/B. Todo cambio entra a
main con test, mutante y la suite completa; Codex no commitea (su sandbox protege `.git`) y Claude
verifica y commitea lo suyo con su autoría.

## Corrección del 2026-12-26: la etapa 2 ya estaba hecha

Los dos planes —el de Claude y el de Codex— y el cruce entre ellos dieron por pendiente el A/B de
mutación, y por inexistente el interruptor `MUTACION=senal`. Las dos cosas eran falsas, y
ninguno de los dos leyó `experimentos/preregistro-fase2.md` antes de planificar:

- **El A/B corrió y se cerró el 2026-12-20:** fila 1, «H1 refutada por seguridad». B tuvo 20 % de
  falsos verdes y A 0 %. La causa de esos falsos verdes era el oráculo, que probaba el requisito
  en un solo estado; el interruptor no la explicaba.
- **La pregunta siguiente también se trabajó,** el 20 y el 21:
  - el banco de estados dio fila 4;
  - el gemelo de estado del gate (paso 4c, `GATE_GEMELOS=1`) dio fila 4 y quedó apagado por
    omisión;
  - la tanda de gemelos dejó abiertos el XSS de `foto_url` y «el cuello de botella es el
    ejecutor».

**Lección para el método de planificación:** la fase 2 (contexto sin huecos) tiene que empezar por
`ESTADO.md` y por los cierres de los pre-registros (`grep -l "^## Cierre\|^## Resultado"
experimentos/preregistro-*.md`). Un plan escrito sin leerlos repite experimentos cerrados. El
cruce entre dos planificadores no lo atrapa si los dos parten del mismo hueco.

**Lo que mide la etapa 1, ya hecha** (`scripts/frenos.py`, de1dd45). Último freno de cada intento
sin verde de clasificados-v2 (51 intentos, 4 sin clasificar):

| clase | intentos | dónde |
|---|---|---|
| tiempo | 20 | 13 del arquitecto, Qwen en la etapa de tests, entre 2000 y 3600 s por intento; 6 del ejecutor, por el límite de 1200 s o por inactividad; 1 sin etapa en el motivo |
| oráculo | 19 | sobre todo «el test obliga un contrato que el enunciado no declara» (8) |
| mutación | 4 | |
| ejecutor-rojo | 2 | |

**Nueva etapa 2, en lugar del A/B:**
- **El techo de tiempo como freno principal.** Primero se mide si el corte del arquitecto es por
  la longitud del pedido, por la velocidad de NVIDIA (que hoy se cae a más de 900 s con pedidos
  de 5 KB) o por el trabajo. Recién después se decide si se cambia el techo, el pedido o el modelo.
- **El contrato que el enunciado no declara,** el freno más frecuente del oráculo.

Las dos llevan pre-registro aparte. Codex queda sin cuota hasta el 2027-01-24: hasta esa fecha,
las revisiones G2 las hacen los modelos de NVIDIA.
