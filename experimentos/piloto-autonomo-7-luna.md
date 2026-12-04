# Pre-registro — piloto autónomo 7: Luna de arquitecto, con T25

Escrito antes de lanzar. Es el piloto 6 repetido sin cambios de diseño
(`piloto-autonomo-4-luna.md`): copia nueva de `catalogo` en `d08764f`, Luna de arquitecto
y Qwen de tester y ejecutor. El método suma T25: el rojo de cobertura dice que la clave
va en la fila de la tabla. Una sola corrida, sin relanzar.

Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-7-20261203/`.

## Predicción

G0 verde: 80 %. Llega a ejecutar tareas: 75 %. Cierre autónomo completo: 20 %.

## Resultado

**G0 verde y la ejecución arrancó, pero se cortó en la primera tarea: Qwen no pudo
escribir tests aceptables para T05 en 4 intentos.** No cerró. Se cumplieron «G0 verde»
(80 %) y «llega a ejecutar tareas» (75 %).

- **G0: 455 s, sin intervención.** 8 tareas nuevas, en 6 etapas. T17 commiteó el plan
  (`9d3a9eb`).
- **T05, tests (Qwen, «tarea completa»: implementación y tests):**

| Intento | Duración | Veredicto | De quién |
|---|---|---|---|
| 1 | 1200 s | el agente no respondió: no imprimió nada después del encabezado y cortó el techo | ⊘: el modelo estaba «warm»; no se distingue un cuelgue de la plataforma de uno del modelo |
| 2 | ~12 min | 2 mutantes vivos (`src/datos.py:62-63`, un `try` y un `SELECT` de detección de columna) | del modelo: el test no verifica la migración |
| 3 | ~1,5 min | 1 mutante vivo: borrar `cursor.execute("PRAGMA table_info(avisos)")` | del modelo: sin ese `execute`, `fetchall()` devuelve vacío y el `ALTER` se repite. Lo mata un test que llame dos veces a `inicializar`, y el enunciado pide migrar «bases existentes» |
| 4 | ~2 min | «importa paquetes que los requirements no declaran: datos» | del modelo: `sys.path` a mano y `from datos import …`, cuando la convención del repo es `from src import datos` |

### Atribución

- **El cuello es el autor de tests: Qwen.** Los intentos 2 y 3 se acercaron (de 2
  mutantes a 1) y el 4 retrocedió a un error de importación. Cada reintento empieza de
  cero: no hereda el test del intento anterior, al que le faltaba una sola aserción.
- **Del método, cosmético:** `.sucio-antes` se contaba a sí mismo y viajaba en los
  parches conservados. Se corrige en T26, sin efecto sobre los veredictos.
- Ninguno de G0 ni del arquitecto.
