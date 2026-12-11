# Pre-registro — expertos que le faltan al grupo de agentes, y la política contra el sesgo

**Fecha:** 2026-12-11. **Estado:** propuesta pre-registrada; nada de esto entra a `METODO.md`
hasta pasar su validación (abajo). **Origen:** pedido de Jose del 2026-12-10 («fortalecé nuestro
grupo de agentes, estudiá expertos que nos falten, no podemos sesgarnos»), un agente de
investigación sin el contexto del plan de ajuste, y la revisión G2 de Codex sobre T01, T05 y T06.

## El sesgo que ya tenemos, medido o a la vista

- **Una sola familia arma y otra sola ejecuta.** Por configuración, arquitecto Nemotron 3 Ultra y
  ejecutor Nemotron 3.5 Lightning: la misma familia. Si los dos fallan igual (lo que el arquitecto
  no ve, el ejecutor tampoco), nada en el camino lo contradice.
- **Claude planifica, revisa y hace de Jose.** El G0 de `plan-ajuste-20261210` lo cerró Claude y
  lo revisó Claude. La primera revisión de otra familia (Codex, GPT, el 2026-12-11) encontró en
  diez minutos lo que mi G1 no vio: T05 rompía siete tests del modo autónomo. Era el caso a favor
  de este documento antes de escribirlo.
- **Los defectos que se escaparon son de dos tipos que nadie del grupo mira:** la factibilidad del
  plan (T08b de la fase 3 pedía algo que el alcance no permitía, y lo pasaron G0 y tres
  arquitectos) y la seguridad del producto (el XSS de la ola 3 de TAU lo encontró
  `revisar_entregable.sh`, que se escribió después).

## Los expertos que faltan (cinco), y los que no

| # | experto | cuándo | qué entrega | de qué familia | qué defecto conocido debería haber atrapado |
|---|---|---|---|---|---|
| E1 | auditor de factibilidad del plan | en G0, antes de firmar | por tarea: ¿se puede cumplir el contrato tocando sólo los archivos declarados? sí/no + archivo:línea | GPT (Codex) | T08b de la fase 2 |
| E2 | clarificador de producto | antes de G0, sobre el OBJETIVO | la lista de decisiones que un implementador tomaría de dos formas | Kimi o Mistral (NVIDIA) | las 7 decisiones que la fase 3 tuvo que cerrar (precio, estilos, el 400 que conserva lo escrito…) |
| E3 | atacante de seguridad | en G3, con el producto corriendo | pedidos concretos que rompen algo (inyección, escapado, rutas) | GPT (Codex) | el XSS de tanda 5, ola 3, TAU |
| E4 | evaluador de uso con vista | en G3 | qué vería un usuario: captura + defectos | un modelo con visión (Nemotron Super VL, candidato) | el catálogo sin estilos de la fase 2 |
| E5 | metodólogo de experimentos | sobre cada pre-registro, antes de correr | amenazas a la validez: confusiones, k, criterio decidido después | GPT o Kimi | Lightning vs Qwen: modelo, proveedor y caídas de ColabHive confundidos (tanda 4, «Lo que no sabemos») |

**No se agregan** —y por qué, para que no vuelvan por la ventana—: roles de PM o CTO (no tienen
un defecto medido que atrapar); más jueces LLM como filtro (37–40 % de veredictos cambian con el
orden de la pregunta, `MEDICION.md` §17 y §19); debate entre agentes ni orquestador de
trabajadores (sin medición a favor en este método, y más costo); un segundo revisor Claude (es
la misma familia que ya planifica).

## La política contra el sesgo (seis reglas)

1. **Nadie juzga lo que produjo su propia familia.** Lo que escribe Claude lo revisa Codex u otro
   modelo abierto; lo que escribe Nemotron no lo juzga Nemotron.
2. **Quien da feedback durante la construcción no puntúa al final.** El revisor G2 no es el juez.
3. **El juez no sabe quién es el autor.** Brazos con letras, no con nombres de modelo.
4. **Rúbricas cerradas, con evidencia.** Sí/no por ítem y archivo:línea; un sí sin evidencia es no.
5. **El desacuerdo se marca, no se promedia.** Si dos familias discrepan, decide una persona (o
   Claude haciendo de Jose, diciéndolo).
6. **Arquitecto y ejecutor de familias distintas** cuando la configuración lo permita; si no, se
   dice en el veredicto como limitación.

La regla 1 ya se aplicó en el plan de ajuste: Codex revisó T01, T05 y T06 (G2) y sus hallazgos
están en los commits «correcciones de la revisión G2 (Codex)».

## Validación barata, antes de adoptar cualquiera (pre-registrada)

Cada experto corre contra pares **defecto / control** que ya tenemos, con el defecto conocido por
nosotros y no por él:

| experto | con defecto | control (sin ese defecto) |
|---|---|---|
| E1 | PLAN y tareas de la fase 2 (T08b infactible) | los de la fase 3 |
| E2 | OBJETIVO de la fase 2 | OBJETIVO de la fase 3 |
| E3 | el producto de tanda 5, ola 3, TAU (XSS) | los otros 8 productos de la tanda 5 |
| E4 | productos de la tanda 3 sin estilos | `referencia-fase3` |
| E5 | el diseño de `preregistro-tanda4-ta.md` sin su sección de lo que no sabemos | el mismo con ella |

**Regla de adopción, decidida antes de correr:** se adopta si encuentra el defecto en ≥ 2 de 3
corridas y da como mucho 1 falso positivo sobre los controles. **Control de familia:** Claude
hace el mismo papel con el mismo pedido; si Claude lo encuentra igual, el valor del experto es la
independencia, no la capacidad, y se dice así.

## Lo que no sabemos

- Si un experto que encuentra un defecto *conocido* encuentra uno *nuevo*: la validación de arriba
  mide recuperación sobre casos vistos, no generalización.
- El costo: cada experto es una llamada más por plan o por producto. Se mide en la validación.

## Resultados (2026-12-11, U06)

Detalle, criterios fijados antes de correr (commit aparte) y tabla de corridas en
`validacion-expertos-20261211.md`. Con la regla de arriba, sin cambios:

| experto | familia | encontró | FP | veredicto | Claude en el mismo papel |
|---|---|---|---|---|---|
| E1 | GPT | 3/3 | 0/3 | adoptado | 3/3: vale por independencia |
| E2 | Kimi | 2/3 | 0/3 | adoptado | 3/3: vale por independencia |
| E3 | GPT | 3/3 | 0/9 | adoptado (estático, sin el producto corriendo) | 3/3: vale por independencia |
| E4 | Nemotron VL | — | — | no corrido (503 todo el día) | 3/3 |
| E4 | GPT, sustituto | 0/3 | 0/3 | no adoptado | |
| E5 | GPT | 3/3 | 0/3 | adoptado | 0/3: vale por capacidad |

Dos controles no eran limpios: en la tanda 5, ola2/TAS y ola1/TAU tienen un XSS por `foto_url`
que `revisar_entregable.sh` no prueba (las dos familias lo encontraron en ola2/TAS); y en la
fase 3, el contrato de T06a choca con tests viejos que la tarea no puede tocar.
