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

## Resultados (se completan ola por ola)

### Ola 1 (2026-12-13): UU 2/16, US 2/16

**Etapa 0, G0 adversarial.** En los dos brazos el objetor (Codex) marcó la compatibilidad de T06a
con `tests/test_vistas.py` y `tests/test_web_avisos.py`. El arquitecto aceptó las 5 objeciones en
cada brazo. Predicción 2: 2 de 2 olas hasta acá.

T05 pasó y se integró en los dos brazos. Los dos se detuvieron en T06a:

- **UU, clase (c).** El arquitecto corrigió y anotó los dos tests viejos, y el oráculo quedó
  aceptado. El ejecutor dejó los tests de T06a en verde, pero el paso 4b dio rojo con 4 mutantes
  vivos en `src/vistas.py`: borrar el `</select>`, el label de la foto, el botón «Publicar» o un
  `val_categoria = ""`. Ningún test de la suite los mata: el paso imprime la regresión y no hubo
  líneas «lo mata». La vuelta al arquitecto dejó el mismo oráculo. Es un oráculo flojo en la
  forma del formulario. No es un rojo falso según la definición (a) del pre-registro: el producto
  podría perder el botón y ningún test lo notaría.
  - **Defecto (a) secundario, que no cambió el resultado.** `correr-plan.sh` diagnosticó «el entorno
    se movió». El ejecutor había hecho `cat scripts/gate.sh`, y el literal `ENTORNO_MOVIDO` del
    código fuente quedó en su parte del log. El diagnóstico salteó el reintento del ejecutor, pero
    la vuelta al arquitecto corrió igual, y un reintento del ejecutor no arregla mutantes de un
    oráculo flojo. Se arregló después en el repo, sin tocar el método congelado: `parte_del_gate`
    en `_comun.sh`, con `pruebas/test_marcadores_del_gate.py` (el brazo nulo da 3 de 4 rojos).
- **US, clase (c).** El arquitecto (Super VL):
  - en dos intentos no escribió `tests/test_vistas_catalogo.py`;
  - en el tercero cambió `tests/test_vistas.py` sin nombrarlo en sus decisiones: D1 a D11 no lo
    mencionan. Es un rojo genuino;
  - después entró en ciclo.

**Predicción 1:** sin rojos falsos que detengan una ola, hasta acá. El defecto de entorno es
falso pero no fue la detención.

### Ola 2 (2026-12-13): UU 2/16, US 2/16

El G0 marcó T06a en los dos brazos, con 10 y 7 menciones, y el arquitecto aceptó las 5
objeciones. T05 se integró en los dos. Los dos se detuvieron en la validación del oráculo de
T06a.

- **UU, clase (c).** Dos veces «cambiaste `tests/test_vistas.py` sin anotarlo»: lo marca como punto
  muerto. La sección de decisiones del parche no nombra ningún archivo de `tests/`, así que el rojo
  es genuino.
- **US, clase (c).** Tres intentos, tres rojos distintos:
  - sin anotación;
  - el test no cubre los ítems del contrato;
  - el test obliga un contrato que el enunciado no declara.

**Patrón, descriptivo.** En las olas 1–2 y en el banco de arquitectos, cinco modelos distintos
cambian un test viejo y no lo anotan, aun con el motivo exacto en el reintento. Es (c) según la
definición. Pero la repetición entre familias apunta a que el pedido podría hacerlo mecánico:
darle la línea literal que tiene que agregar. Va como candidato al próximo arreglo, después del
banco.

### Ola 3 (2026-12-13): UU 2/16, US 2/16

- **UU, clase (b).** El plan no salió del G0: lo cortó el validador después de 8 vueltas. Para
  responder la objeción («que alguien actualice los tests viejos antes de T06a»), el arquitecto
  creó una tarea T03b que edita `tests/test_vistas.py` y `tests/test_web_avisos.py`. El método no
  lo permite: un test viejo se corrige anotándolo en la tarea que lo contradice. El validador lo
  atajó bien y el arquitecto no convergió. Es un defecto de plan inducido por la objeción, y el
  arreglo propuesto no cabe en el método.
- **US, clase (c).** El oráculo se aceptó al cuarto intento. El paso 4b dio rojo con mutantes vivos y
  la vuelta al arquitecto dejó el mismo oráculo: es el mismo patrón que la ola 1 UU.

## Veredicto (2026-12-13)

- **Puntajes:** las 6 olas dieron 2/16, con mediana 2/16 en cada brazo. **Ningún brazo califica.**
- **Predicción 1 (sin rojos falsos que detengan una ola): se cumple.** El diagnóstico falso de
  entorno de la ola 1 UU no fue la detención, y ya está arreglado (`parte_del_gate`).
- **Predicción 2 (el G0 marca T06a en al menos 3 de 6): se cumple, 6/6.** El arquitecto aceptó
  todas las objeciones.
- **Predicción 3 (al menos 4 de 6 pasan T06a): falla, 0/6.**
- **Predicción 4 (la mediana sube): falla.**
- **Detenciones:** (a) 0, (b) 1, (c) 5.
  - Las (c) son de dos formas:
    - tres por un oráculo que no pasa su propia validación: cambia tests viejos sin anotarlo o no
      cubre el contrato;
    - dos por mutantes vivos en el HTML del formulario, con una vuelta al arquitecto que no
      refuerza el oráculo.
  - La cláusula del veto U1 no se dispara: los mutantes son genuinos (borrar el botón «Publicar»
    no lo nota ningún test). No son rojos falsos.
- **Lo que sigue, por la regla:** el arreglo va a la clase (c), así que no se cambia el gate. Hay
  dos candidatos:
  - que el reintento le dé al arquitecto la línea literal de la anotación;
  - que la vuelta por mutantes le muestre al arquitecto las líneas vivas como ítems a verificar.

  El banco de arquitectos de NVIDIA decide antes si el cuello es el modelo.
