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

## Enmienda antes de medir (2026-12-14)

La primera pasada anuló sus 4 corridas: `objetar-plan.sh` corre el objetor con `env -i` y una
lista blanca de variables, así que `MODELO_OBJ` no llegaba y `nvs.py` recibió un modelo vacío.
Las cuatro dieron 400 en 62 s. Fue un error del banco, no de los modelos; quedaron apartadas
en `anuladas/` con su motivo. El modelo ahora va dentro del comando
(`OBJETOR_CMD="MODELO_OBJ=… bash …"`), y el banco se relanzó igual, sin otros cambios. Corre a
la vez que el banco de la vuelta por mutantes, porque la tanda 13 ya terminó.

## Resultado (2026-12-14)

| modelo | k1 | k2 | objeciones verificables |
|---|---|---|---|
| **MiniMax M3.1 flash** | ✓ 574 s | ✓ 702 s | 5/5 y 5/5 |
| Step 5 preview | ✗ 819 s | ✓ 710 s | 5/5 (sólo k2) |
| Laguna XS 2.1 | ✗ 247 s | ✓ 32 s | 5/5 (sólo k2) |
| Inkling 2 small | ✗ tope | ✗ tope | — |
| Mistral Large 4 | ✗ tope | ✗ tope | — |
| Kimi K3.1 Pro (control) | ✗ tope | ✗ 63 s | — |

**Regla: hay reemplazo.** MiniMax es el único que responde 2 de 2, por debajo de 900 s y con 5
objeciones verificables por corrida. Pasa a ser el objetor por omisión
(`objetor-minimax.sh`), y Kimi queda de respaldo, con una llamada si MiniMax no responde.

Sus objeciones de la k1 incluyen la causa que viene trabando T06a desde hace tandas: los tests
viejos (`test_vistas.py`, `test_web_avisos.py`) contradicen el contrato nuevo, y el plan no
dice quién los corrige.

## Enmienda 2 (2026-12-14, antes de medir): brazo Lightning

Pregunta de Jose: ¿el modelo que entra en 2×3090 (Nemotron 3.5 Lightning 30B-A3B, open weight)
puede tomar otro papel además de ejecutor? Se agrega como brazo, por la API de NVIDIA. Si por
la API no sirve, cuantizado a 8 bits tampoco, y medirlo local sobra. Mismo plan, mismo
`objetor-nvs.sh`, k = 2, misma regla (2 de 2 respuestas, < 900 s, ≥ 3 objeciones
verificables). Lanzador: `banco-objetores-20261214/lanzar-lightning.sh`.

Predicción: responde 2 de 2 (80 %, es rápido); llega a ≥ 3 verificables en las dos (40 %).

### Resultado de la enmienda 2 (brazo Lightning)

| corrida | tiempo | objeciones | válidas (leídas) |
|---|---|---|---|
| k1 | 95 s | 2 | 2: aserciones de `tests/test_vistas.py` que T06a contradice (`<li>`, `<h2>`) |
| k2 | 153 s | 5 | 2: las mismas; las otras 3 acusan a `src/web.py` de no hacer todavía lo que T06b y T07b van a implementar |

**Regla: no califica.** k1 no llega a ≥ 3 verificables. Las predicciones: respondió 2 de 2 (se
cumplió el 80 %), y ≥ 3 verificables en las dos (le daba 40 %) no se cumplió.

**Límite de la regla, que este brazo deja a la vista:** «verificable» cuenta citas a archivos y
tareas que existen, no que la objeción sea correcta. Contó 5 de 5 en k2, con 3 falsas. Para
MiniMax no cambia la decisión: sus 5 de k1 están leídas una por una y son defectos reales. En
el próximo banco de objetores la validez se juzga leyendo, o con defectos plantados.
