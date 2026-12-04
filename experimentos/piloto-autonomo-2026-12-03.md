# Pre-registro — piloto autónomo del catálogo, 2026-12-03

Escrito y commiteado **antes** de lanzar la corrida. El resultado va en un commit
posterior, en este mismo archivo, debajo de «Resultado». Si el resultado contradice
la predicción, se publica igual.

## Pregunta

¿El método lleva el encargo del catálogo de G0 a G3 sin que una persona edite
prompts, contratos, código ni tests, con modelos chicos de ColabHive en todos los
roles?

## Punto de partida

- Proyecto: copia del checkout `arquitecto-api-gj8z_88p/catalogo` en el commit
  `d08764f` («Fijar la aceptación HTTP antes de convocar al arquitecto»). Tiene
  T01–T04 hechas (publicar y listar con SQLite) y el encargo con seis requisitos y
  sus pruebas de uso HTTP congeladas en `0cf5751` y `d08764f`. No tiene búsqueda,
  categoría, catálogo ni ficha: eso es lo que se evalúa.
- Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-20261203/`.
- Método: el commit de `metodo-agentes` que contiene este archivo.
- Suite reservada: `/Users/jose/prueba-clasificados-metodo/reservados-catalogo-respaldo`,
  fuera del repo del proyecto.

## Roles y modelos

Los de `~/.config/opencode/opencode.json`, sin tocar:

| Rol | Modelo |
|---|---|
| arquitecto (plan y replanificación) | `colabhive/1af07b1f-5832-4451-a61c-76d1fe43115a` |
| tester (escribe los tests) | `colabhive/f5d76140-5b4d-41c0-88da-dad6d11f341a` |
| ejecutor (implementa) | `colabhive/f5d76140-5b4d-41c0-88da-dad6d11f341a` |

**Desvío respecto del handoff:** el piloto anterior usó `openai/gpt-6-luna` como
arquitecto. Esta sesión no tiene credenciales de ese proveedor (`opencode auth list`:
0 credenciales; `opencode models` lista sólo ColabHive y los gratuitos de OpenCode).
> **Corrección del 2026-12-03, posterior a la corrida: este motivo era falso.** La clave
> de OpenAI estaba en `~/.config/openai/env`, que el método carga solo
> (`cargar_entorno_colabhive`, `_comun.sh:544`; lo dice `planificar.sh:54`). Yo la busqué
> en `opencode auth list` y en las variables de mi shell, que no la tienen. Luna respondía:
> una sonda posterior dio 7 KB en 15 s. El desvío respecto del handoff no fue forzado.

Así que esta corrida mide otra cosa: autonomía con **todos** los roles en modelos
chicos propios, que es la apuesta del método. No se compara con el cierre asistido
de Luna.

## Presupuesto

Los valores por omisión, sin cambiar: `INTENTOS=3` vueltas de G0,
`REINTENTOS_TESTS=3` por tarea al escribir tests, `REINTENTOS=2` por tarea al
implementar, `LIMITE_AGENTE=1200` s por llamada. Una sola corrida, sin relanzar.

## Comandos

```bash
export AGENTES=/Users/jose/metodo-agentes AUTONOMO_LOCAL=1 PYTHONDONTWRITEBYTECODE=1
export RESERVADOS=/Users/jose/prueba-clasificados-metodo/reservados-catalogo-respaldo
cd /Users/jose/prueba-clasificados-metodo/piloto-autonomo-20261203/catalogo
bash "$AGENTES/scripts/planificar.sh"      > ../g0.log 2>&1
bash "$AGENTES/scripts/correr-todo.sh"     > ../ejecucion.log 2>&1
```

Si `planificar.sh` sale distinto de cero, la corrida termina ahí: no se relanza.

## Criterio de cierre

Autónomo **sí** sólo si se cumplen las cuatro cosas, sin edición humana intermedia:

1. G0: plan válido en forma, coherencia y cobertura.
2. Todas las tareas nuevas integradas en el tronco.
3. Gate del tronco verde, con su suite reservada.
4. `verificar-encargo.py --exigir`: 6 de 6 requisitos por HTTP.

## Qué se registra por separado

Cada rojo se atribuye a una de estas causas, con el log que la sostiene:
error de herramienta o de plataforma; rojo del plan (G0); rojo del autor de tests;
rojo del ejecutor; defecto del método.

## Predicción

Que **no** cierra autónomo. Lo más probable es que se corte en G0 o al escribir los
tests de rutas. Motivos registrados antes de correr: el arquitecto `1af07b1f` tuvo
corridas de 1200 s sin escribir (`HANDOFF.md` §4); en el piloto anterior, Qwen
(`f5d76140`) quedó rojo en T05b y nunca cerró una ruta; la capa de rutas no cerró
ninguna tarea en `ejemplo-clasificados` (0 de 6 intentadas). Probabilidad que le
asigno a un cierre autónomo completo: 10 %.

## Resultado

**No cerró autónomo: G0 rojo en la vuelta 1, con 0 de 4 criterios cumplidos.** Se cumplió la
predicción, en su primer escenario («se corta en G0»). Corrió del 2026-12-03T19:50:54Z al
20:17:18Z (1578 s según `planificar.sh`). `correr-todo.sh` no llegó a correr y el tronco del
proyecto quedó en `d08764f`, sin commits nuevos. Ninguna persona intervino durante la corrida.

Los logs están en `piloto-autonomo-20261203/`: `g0.log` es la consola, y `catalogo/.plan.log`
(37 KB) es el transcript del arquitecto.

| Criterio | Resultado |
|---|---|
| 1. G0 válido | ✗: la cobertura sigue en rojo, porque `catalogo`, `buscar` y `ficha` no tienen tarea |
| 2. Tareas integradas | no se llegó |
| 3. Gate del tronco verde | no se llegó |
| 4. 6 de 6 por HTTP | no se llegó |

### Qué pasó

1. **Vuelta 1, pedido único (16:51 → 17:03, unos 720 s).** El arquitecto leyó `OBJETIVO.md`,
   `PLAN.md`, `FORMA.md` y los tres módulos de `src/`. Deliberó en texto y llegó a una
   descomposición razonable de 9 tareas (T05–T13, de a una capa por archivo, en serie por
   archivo). Se cortó a mitad de palabra en `- **T13 — Web: ficha`, sin ningún write.
2. **Fase de decisión de `dos_fases` (17:03 → 17:17, unos 840 s).** Se le pidió contestar en
   30 líneas entre marcadores. Volvió a leer los mismos archivos, deliberó otra vez la
   descomposición y se cortó a mitad de frase (`Plus`) antes del marcador
   `---DECISION---`. El arnés informó «no devolvió nada entre los marcadores» y no hubo
   fase 2.
3. Con el plan sin cambios, `planificar.sh` salió con G0 ROJO y no dio más vueltas: el
   presupuesto era de 3, pero sin cambio no hay segunda.

### Atribución de cada rojo

| Rojo | Causa | Evidencia |
|---|---|---|
| Vuelta 1 sin escribir | **tope de salida, no reloj**: `limit.output = 4600` tokens del modelo `1af07b1f`, en `~/.config/opencode/opencode.json` | el transcript termina a mitad de palabra sin error de `con_limite`. Duró unos 720 s, menos que los 1200 s del techo, y el tramo pesa 17,7 KB (unos 4,4–5k tokens con la regla `bytes/4 × 1,17` de `PLAN-MEJORAS.md`) |
| Decisión sin marcadores | la misma: agotó el tope deliberando, e **ignoró el presupuesto declarado de 30 líneas**, que es la parte del modelo | unos 840 s, también menos que 1200 s. Cortado en `Plus` |
| Diagnóstico final del arnés | **defecto del método** | el mensaje dice «un pedido que no entra en el reloj: a 6.1 tok/s, 1200s no alcanzan», pero ninguna de las dos llamadas llegó al reloj. Acusa al techo equivocado y repite lo que `PLAN-MEJORAS.md:19` ya había corregido: «el que corta es `limit.output` = 4600» |
| `line 494: …/.plan.log: No such file or directory` | defecto del método, cosmético | `wc -c` sobre un log que todavía no existe; corregido en T18 |
| `fallidos-plan-.` | defecto del método | el pedido se guardó en un directorio llamado `.` porque `basename` recibe `…/catalogo/.` |

Ningún rojo fue de la plataforma: no hubo errores HTTP, cortes del gateway ni sonda en rojo.

### Qué dice y qué no

- Con todos los roles en ColabHive, **el arquitecto no llega a transcribir un plan de 9
  tareas** dentro de su tope de salida, ni de una vez ni partido en dos. La partición en dos
  no ayuda si la fase de decisión vuelve a deliberar todo en texto: el pensamiento está
  apagado (`enable_thinking: false`), así que el modelo razona en la respuesta y lo cobra
  contra los mismos 4600 tokens.
- Es **una** corrida. No separa «este modelo no puede» de «este pedido no entra»: el pedido
  era cubrir 3 requisitos que tocan 3 capas cada uno.
- Se arregla el diagnóstico (T20), no el resultado. La corrida no se relanza bajo este
  pre-registro. Subir `limit.output` es una decisión sobre la config global de la persona
  (`PLAN-CONSISTENCIA-MODELOS.md:75`: «el output NO se toca» sin medir `tok_s` primero), y
  no la toma un agente.
