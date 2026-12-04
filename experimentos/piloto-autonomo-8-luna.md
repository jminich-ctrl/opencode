# Pre-registro — piloto autónomo 8: Luna de arquitecto, con T26 y T27

Escrito antes de lanzar. Es el piloto 7 repetido sin cambios de diseño
(`piloto-autonomo-4-luna.md`): copia nueva de `catalogo` en `d08764f`, Luna de arquitecto
y Qwen de tester y ejecutor. El método suma T26 (cosmético) y T27: los tests reanudan el
intento anterior si el único rojo fue la mutación. Una sola corrida, sin relanzar.

Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-8-20261204/`.

## Predicción

G0 verde: 80 %. Se integra al menos una tarea nueva (T05 o la primera del plan): 45 %.
Cierre autónomo completo: 10 %. El cuello sigue siendo Qwen escribiendo tests; T27 sólo
ayuda cuando un intento llega a «sólo mutantes».

## Resultado

**G0 verde y T05 llegó a verde en su worktree. La integración rechazó el merge por un
defecto real de T05, y la corrida se detuvo para que decida una persona.** No se integró
ninguna tarea. Falló la predicción de integrar al menos una (45 %).

| Fase | Resultado |
|---|---|
| G0 (Luna) | verde en 6 vueltas y 444 s. **T24 actuó dos veces** («presupuesto 4 → 5», «5 → 6»): sin T24, G0 habría salido rojo como en el piloto 5 |
| T05, tests (Qwen) | aceptados **en el primer intento** |
| T05, implementación (Qwen) | gate rojo en el intento 1 y verde en el 2 |
| Integración | «T05 agregó fallas NUEVAS al tronco, dos veces seguidas. Merge deshecho»: `test_web_base.test_sirve_la_pagina_inicial_en_utf8` da ERROR |

### Qué es el rojo de integración

Lo reproduje en una copia del tronco con la rama `tarea/T05` mergeada:
`sqlite3.OperationalError: no such column: categoria` al servir `GET /`. El
`inicializar` de T05 sólo cambia el `CREATE TABLE IF NOT EXISTS` y no migra una base que
ya existe; el comentario que dejó el ejecutor lo admite («asume que las bases nuevas se
crean correctamente»). El enunciado de T05 pide lo contrario: «añade las columnas
`categoria` y `foto_url` a bases existentes sin borrar avisos».

### Atribución

- **Del modelo, dos veces.** El autor de tests no escribió un test de migración sobre
  una base con el esquema viejo, aunque el enunciado lo pide. El ejecutor no implementó
  la migración. El gate del worktree no podía verlo: no hay código que mutar ni test que
  falle.
- **La integración hizo lo que tiene que hacer:** no dejó entrar un defecto al tronco.
- **⊘ del instrumento: el rojo salió de casualidad.** Apareció porque en el tronco
  quedaba un `avisos.sqlite3` con el esquema viejo, creado por la suite de línea base. Los
  tests de T01 abren `avisos.sqlite3` en el directorio del proyecto, sin aislarlo. En un
  tronco sin ese archivo, el merge habría entrado con el defecto adentro. No lo corrijo
  acá: son tests de T01, del proyecto, no del método.
- **Diseño, no defecto:** un rojo de integración lo decide una persona (HUMANO.md §4),
  así que la corrida no puede seguir sola desde acá.
