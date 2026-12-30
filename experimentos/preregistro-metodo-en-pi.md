# Pre-registro — el mismo método con pi en lugar de OpenCode

Escrito el 2026-12-30, antes de lanzar. Lo pidió Jose. Es **exploratorio**: una corrida por brazo no compara tasas.

- **Encargo:** recetas, desde `58f8d4d` (plan verde, sin código), el mismo punto de partida de la segunda ronda. **Método:** `1f7fce2` en los dos.
- **Brazos:** OpenCode 1.19.6 y pi 1.12.0, éste con un adaptador (`~/pi-nvidia/adaptador`) que contesta a `opencode run`, `run --continue` y `agent list`. El método no cambia.
- **Modelos, iguales:** Ultra 550B escribe los tests y Lightning 30B implementa. Super VL, el de antes, hoy da 404 en NVIDIA: no se compara con las rondas anteriores.
- **Diferencia que no se puede sacar:** OpenCode corre sin acceso fuera del proyecto y pi no tiene ese límite. Se revisa en los registros si pi leyó el juez; si lo hizo, se anula.
- Corren a la vez, así que comparten la cola de NVIDIA. Tope: 8 h.

**Qué se mira:** si termina, tareas integradas, minutos, dónde y por qué frena, y la nota del juez (12).
**Lectura:** si los dos frenan por el gate, el programa que mueve al modelo no era el problema. Si uno termina y el otro no, se mira la causa concreta y se repite tres veces antes de creerlo.
**Predicción:** frenan los dos, o ninguno. Ultra pesa más que el cambio de programa.

## Registro
