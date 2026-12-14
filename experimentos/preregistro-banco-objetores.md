# Pre-registro: banco de objetores de NVIDIA (2026-12-14)

Escrito antes de lanzar.

## Por qué

El objetor del G0 es Kimi K3.1 Pro y quedó ⊘ en 4 de 8 corridas entre las tandas 12 y 13:
503, y llamadas que no vuelven ni en 1100 s. Con reintentos no se arregla. Para responder
cuando Kimi responde, el objetor tiene que ser de **otra familia que el arquitecto** (Ultra,
Nemotron).

## Diseño

- **Candidatos:** los modelos de la config de NVIDIA que no son Nemotron: MiniMax M3.1 flash,
  Step 5 preview, Inkling 2 small, Laguna XS 2.1 y Mistral Large 4. Kimi entra como control.
- **Material:** el plan de clasificados tal como llega al G0 (la base `fase3` con las
  plantillas del método `d25053d`), y `objetar-plan.sh` de ese método, sin cambios. Cada
  modelo recibe el mismo pedido, por el mismo envoltorio que Kimi (`nvs.py`).
- **Corrida:** k = 2 por modelo, de a 2 en paralelo, con tope de 1100 s por llamada y sin
  reintentos. Va después de la tanda 13, para no sumarle carga a NVIDIA mientras corre.
- **Qué se mide:**
  1. **Responde:** sale 0 y deja `OBJECIONES-G0.md`.
  2. **Tiempo.**
  3. **Objeciones verificables:** cuántas nombran un archivo, una tarea o un campo que existe
     en el plan. Lo cuenta un script: busca en el plan cada ruta `src/…` o `tests/…` y cada id
     `T\d+[a-z]?` que la objeción cita.

## Regla

- **Hay reemplazo** si un modelo responde 2 de 2, en menos de 900 s cada vez, y con al menos 3
  objeciones verificables por corrida. Entre varios, gana el de más objeciones verificables, y
  si empatan, el más rápido. Pasa a ser el objetor por omisión, y Kimi queda de respaldo.
- **Si ninguno cumple:** Kimi sigue, y el ⊘ del objetor queda como límite de la plataforma
  gratuita.
