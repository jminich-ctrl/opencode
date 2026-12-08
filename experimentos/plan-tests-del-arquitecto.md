# Plan — los tests de aceptación los escribe el arquitecto

Escrito el 2026-12-05. Reemplaza la línea de arreglos sobre `escribir-tests.sh` (T01…T37)
por un cambio de diseño, y fija de antemano cómo se mide si funciona.

> **Estado al 2026-12-08.** Aprobado por Jose el 2026-12-05. Fases 1 y 2 hechas; **TA ganó
> la fase 2 y el plan se adopta**: TA 7/10 en sus tres corridas válidas contra 5/10 de A y de
> M (la base da 5). Resultado completo y desvíos en `preregistro-fase2-ta.md`; estado y
> próximos pasos en `fase2-ta-ESTADO.md`. Lo que se hizo distinto de lo escrito abajo: los
> tests retenidos, la mutación sobre la referencia y las 3 implementaciones independientes
> no entraron en la versión medida (TA = tests visibles + referencia + brazo nulo + test
> protegido por hash + suite entera + alcance); el juez lo escribió Codex por delegación
> de Jose («tu tiene que hacer de mi»). Sigue la fase 3.

## Por qué

### Lo que medimos (auditoría del gate de tests, 2026-12-05)

Se rejuzgaron los intentos que el gate **rechazó** en las tandas 4, 5 y 6 de T04 contra la
implementación de referencia y las 13 variantes de un defecto (`experimentos/banco-tester/juzgar.py`).
Corte con 40 de 51 intentos juzgados:

| tanda | rechazados | válidos entre los rechazados | con ≥ 10 capturas |
|---|---|---|---|
| 4 | 15 | 6 | 1 (Luna-k3: 12/13) |
| 5 | 17 | 6 | 0 |
| 6 (parcial) | 8 | 0 | 0 |

Y en sentido contrario el gate **aceptó** tests malos: en la tanda 5 uno válido con 5/13
capturas que no verificaba la persistencia, y en la tanda 6 uno inválido (mini-k3, usa un
atributo `servidor.ruta_bd` que el contrato no declara).

### El defecto de fondo

El gate juzga el test contra la implementación que escribió **el mismo agente en el mismo
turno**, y esa implementación después se descarta. Es la falla «juez que compara contra
material del propio evaluado» más «veredicto sobre un sujeto provisional»:

- lo que el borrador tiene de más (nombre de base por defecto, el `main`, un header) la
  mutación exige testearlo → rechaza tests buenos, y contradice a T35 («no escribas tests de
  algo que el contrato no pide»);
- lo que al borrador le falta (la persistencia) no genera mutantes → acepta tests malos.

Ningún parche arregla esto porque está en el material de comparación, no en el chequeo.

### Lo que dice la investigación externa

Relevamiento del 2026-12-05 (fuentes completas en el informe del agente; las cifras marcadas
* salen de abstracts, no del texto completo):

- Darle al modelo tests escritos antes mejora el éxito, **y más en el modelo más chico**:
  Llama 3 70B en MBPP 46,4 % → 75,9 % con tests en el prompt, 85,0 % con loop de
  corrección (Mathews y Nagappan 2024, arXiv 2402.13521). Casi todo se arregla en 1–2
  vueltas; nada se resolvió en la 5.ª.
- Un test escrito mirando el código hereda lo que el código hace, no lo que debería hacer
  (arXiv 2410.21136*). Es nuestra circularidad, medida por otros.
- Los tests generados por LLM no son confiables solos: ~71 % válidos con GPT-4o en MBPP
  (VALTEST, 2411.08254); la mayoría de los inválidos fallan por el valor esperado* (Nexus,
  2510.26423). Con tests malos el loop empeora (Reflexion en MBPP: 0,77 vs 0,80 base).
- Contra la trampa del implementador: tests de solo lectura frenan la modificación sin costo;
  tests retenidos la llevan a casi cero; una salida explícita de «esto es imposible» bajó a
  GPT-5 de 54 % a 9 % de trampa (ImpossibleBench, ICLR 2026, 2510.20270). En Qwen3-Coder más
  del 79 % de la trampa fue modificar los tests.
- Con un verificador confiable, muestras independientes rinden más que vueltas lineales
  (Large Language Monkeys, 2407.21787: 15,9 % → 56 % con 250 muestras).

**No hay estudio de este esquema exacto** (tests de un modelo fuerte, implementación de un
modelo ≤ 32B, tareas de este tamaño). Por eso hay que medirlo nosotros.

## El diseño nuevo

Roles: el arquitecto sigue siendo el único modelo de API; el ejecutor sigue en ColabHive.
Desaparece el papel de autor de tests chico.

1. **El arquitecto escribe, desde el contrato y sin ninguna implementación a la vista:**
   - tests **visibles**, que van al ejecutor en modo solo lectura;
   - tests **retenidos**, que el ejecutor no ve y sólo corre el gate;
   - una **implementación de referencia**, que no se entrega a nadie.
   Cada test cita el ítem del contrato que verifica (se conserva `_trazabilidad.py`).
2. **El oráculo se valida antes de usarlo, con material que no es del evaluado:**
   - todos los tests pasan con la referencia y fallan sin implementación (brazo nulo);
   - mutación sobre la **referencia**: un mutante que sobrevive es un hueco del test o una
     línea de la referencia que el contrato no pide, y lo resuelve el arquitecto;
   - 3 implementaciones independientes del ejecutor: un test que **las tres** fallan se
     revisa (puede ser el valor esperado mal, el error más común según la evidencia).
3. **El ejecutor implementa** con los tests visibles, hasta 3 vueltas con la salida real.
   Si no pasa, en vez de más vueltas, hasta 2 muestras independientes más.
   Se mantiene `IMPOSIBLE:`.
4. **Gate de la tarea:** visibles + retenidos verdes, tests sin tocar (hash), alcance,
   imports y dependencias, como hoy. La mutación del borrador deja de existir.

## Cómo se mide (a pre-registrar antes de correr)

**Fase 1 — calidad del oráculo, barata, con el banco que ya existe.** El arquitecto escribe
los tests de T04 y T05 desde el enunciado; `juzgar.py` los mide igual que a los demás.
Criterio: válido y ≥ 11/13 capturas en T04; mejor o igual que el mejor test de mini en T05.
Si no lo logra, el plan se revisa antes de seguir.

**Fase 2 — punta a punta.** Mismo encargo, mismo plan congelado, mismo ejecutor:

| brazo | tests | veredicto |
|---|---|---|
| M | `escribir-tests.sh` actual | `gate.sh` |
| A | arnés mínimo (pre-registro del 2026-12-03) | pytest + ruff + alcance |
| TA | este diseño | gate de la tarea, punto 4 |

Métrica primaria: requisitos aceptados por el **juez reservado escrito por una persona**,
fuera del repo. Secundarias: tareas integradas, horas de ColabHive, costo de API. k = 3 por
brazo. TA gana si supera a M y a A en la primaria con al menos la diferencia que se fije en
el pre-registro.

**Fase 3 — si TA gana:** `escribir-tests.sh` se reduce a lo que TA usa (trazabilidad,
alcance, imports, brazo nulo, mutación sobre la referencia) y lo demás se borra, con sus
tests. Si no gana, se publica el resultado y se decide con números.

## Lo que hacía falta de Jose (resuelto)

- Aprobar este plan: aprobado el 2026-12-05 («ok adelante con todo»).
- El juez reservado: lo escribió Codex (GPT, fuera de todos los brazos) desde `OBJETIVO.md`,
  por delegación de Jose; validado 10/10 contra una referencia y 5/10 contra la base.

## Riesgos

- El arquitecto especifica de más (nombres internos, formatos que el contrato no fija) y le
  cierra al ejecutor soluciones válidas. Mitigación: tests contra la interfaz del contrato;
  la prueba de las 3 implementaciones lo detecta.
- El arquitecto se equivoca en valores esperados. Mitigación: referencia + 3
  implementaciones; lo que queda es la revisión humana de los retenidos.
- Costo de API: tests + referencia por tarea. Se mide en la fase 2.
