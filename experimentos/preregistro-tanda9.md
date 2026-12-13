# Pre-registro: tanda 9, el pipeline unificado con los arreglos del 2026-12-12 y el G0 adversarial

Escrito el 2026-12-12, antes de lanzar.

## Pregunta

¿El método destraba solo lo que trabó a la tanda 8 (mediana 2/16 en los dos brazos)? En la tanda 8
el pipeline se detuvo en dos lugares:

- **La mutación.** Mutantes de código que cubría un test de una tarea anterior. Arreglado:
  `SUITE_REGRESION`, `preregistro-mutacion-regresion.md`.
- **T06a.** El plan no declara que `tests/test_vistas.py` (T03) y `tests/test_web_avisos.py` (T04)
  fijan el HTML que T06a reemplaza. Hay dos arreglos, y ninguno lo hace una persona:
  1. El método acepta la anotación por el nombre del test cuando no es ambiguo. El rojo falso
     de la ola 4 UU venía de eso.
  2. El plan pasa antes por el **G0 adversarial**. En `g0-adversarial-20261211`, Kimi marcó la
     compatibilidad de T06a en 6/9 corridas, y el arquitecto de cada brazo responde las
     objeciones.

**El plan no se arregla a mano.** Si lo arreglara Claude, la tanda mediría a Claude y no al método.

## Diseño

- **Plan:** el de la fase 3 sin tocar (`fase2-20261206/base`, rama `fase3`, c264414).
- **Juez:** v2 (sha256 `c374228dce641c33…`).
- **Brazos:** iguales a los de la tanda 8. **UU**: Nemotron 3 Ultra como arquitecto. **US**:
  Nemotron 3.5 Super VL. Lightning de ejecutor en los dos. Las configs son las de la tanda 3.
- **Etapa 0 (nueva), G0 adversarial sobre el plan existente:**
  1. `objetar-plan.sh` con el objetor por omisión del método (Codex, otra familia).
  2. `OBJETANDO=1 planificar.sh`, con la instrucción de `planificar.sh`: el arquitecto del brazo
     responde cada objeción y aplica las que acepta. Si no queda verde, la ola se detiene ahí y se
     cuenta 0/16 con el motivo.
- **Después:** `correr-todo.sh` como en la tanda 8, con el método congelado en un worktree. Al
  final, el juez y `revisar_entregable.sh`, que ya incluye la capa 1 de UX.
- **Aparte, sin entrar en la regla:** la capa 2 de UX (`critico.sh`) sobre el producto de cada ola.
- k = 3 olas en serie, los dos brazos en paralelo.

## Predicciones

1. **Ningún rojo falso del método.** Ninguna ola se detiene por mutantes que mata un test que ya
   pasaba, ni porque una anotación nombra el test sólo por su nombre de archivo. Se verifica
   leyendo el motivo de cada detención.
2. **G0 sobre T06a.** En al menos 3 de las 6 olas el objetor marca la compatibilidad de T06a, y el
   arquitecto la acepta y cambia T06a o PLAN.md.
3. **Más plan corrido.** En al menos 4 de las 6 olas el pipeline pasa T06a. En la tanda 8 no la
   pasó ninguna ola de las 2–4.
4. **Puntaje.** La mediana de cada brazo sube respecto de la tanda 8 (2/16). No se predice cuánto.

## Regla de decisión

- **Calificar** es lo mismo que en la tanda 8, para poder comparar: un brazo califica con mediana de
  al menos 14/16.
- **Si ningún brazo califica**, se dice dónde se detuvo cada ola, con esta clasificación:
  - (a) rojo falso del método;
  - (b) defecto del plan que el G0 no atajó;
  - (c) el arquitecto o el ejecutor no lo resolvieron con un contrato correcto.

  El próximo arreglo va a la clase con más detenciones. Si es (a), se arregla y se re-juega antes
  de la tanda 10.
- **Veto U1 de la revisión G0 (2026-12-12).** Si en 2 o más olas la detención es (a) por
  mutación, la mutación del paso 4b pasa a aviso que no bloquea hasta que una tanda la mida a
  favor. Esta tanda es la medición que el veto pide; no se cambia el gate mientras corre.
- **Ola que no cuenta:** la que tenga más de una tarea ⊘ por la plataforma. Se repite al final.
- **Si el objetor no corre (⊘)** en una ola, la ola cuenta igual (el método lo permite y lo
  informa), y se dice cuántas olas corrieron sin G0 adversarial.

## Lo que esta tanda no puede decir

Cambian tres cosas a la vez respecto de la tanda 8: el arreglo de la mutación, la anotación por
nombre y el G0 adversarial. Una mejora no se atribuye a una sola de ellas, salvo por el motivo de
cada detención, que sí se puede leer.
