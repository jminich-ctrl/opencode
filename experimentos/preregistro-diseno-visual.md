# Pre-registro: diseño visual decidido por el método

Escrito el 2026-12-25, antes de escribir el código de las etapas E2–E4 y antes de sembrar ningún
par. Lo que se fija acá no se cambia después de ver resultados; si algo se cambia, se dice dónde
y por qué, con fecha.

## Por qué

Nadie en el método decide cómo se ve lo que se genera. Las tres señales, medidas en el repo:

- El test de T13 de `ejemplo-clasificados` fija `#333333` y `"Arial"`, que el contrato no
  declara: el diseño lo inventó el test (`frontend/tests/test_design_system_frontend.test.ts`).
- La paleta de `frontend/src/design/_variables.scss` es la de Bootstrap 4.
- `revisar-ux.py` (capa 1 de `preregistro-experto-ux.md`) encuentra «sin estilos» 6/6 en la
  tanda 3: el método sabe ver la ausencia de estilo, no decidir uno.

La evidencia de afuera (relevada el 2026-12-23, `reports/Experto de diseño visual para el
método.md`): un crítico visual fuerte y separado con mejor-de-N subió +18% en un estudio con un
generador de 14B (medido, un estudio); la autorrevisión del mismo modelo, ~0; los jueces con
vista que no son Claude, cerca del azar (nuestro E4: GPT y Nemotron VL 0/3). Que un sistema de
diseño fijo mejore lo que genera un modelo chico **no lo midió nadie**: es la hipótesis.

## Lo que se agrega (fijado ahora)

- **E2, el brief.** `plantillas/OBJETIVO.md` declara la interfaz (`web`, `terminal`, `canvas` o
  `ninguna`) y, opcional, cómo se tiene que ver. `plantillas/PLAN.md` lleva el brief por ROLES
  —fondo, superficie, borde, texto, texto secundario, acento, foco, peligro, deshabilitado;
  escala de tipo y de espacio—, nunca por literales. Sin dirección del pedido, el brief toma los
  valores por omisión de `tokens.json` y lo anota en «Decisiones abiertas»; el ejecutor no
  inventa. Se informa en cuántos planes pasó. `FORMA.md`: un test de estilo
  verifica propiedades contra lo que el brief o los tokens declaran (usa los roles, el contraste
  alcanza), nunca un literal que no esté declarado.
- **E3, el sustrato.** `plantillas/diseno/tokens.json` (subconjunto del formato DTCG 2025.10:
  `$value`, `$type` color/dimension/fontFamily/number, alias `{grupo.token}`, y temas claro y
  oscuro) es la única fuente. Los valores por omisión se eligen por REGLA, no por gusto, y se
  commitean antes de la primera corrida: contraste ≥4,5:1 en cada par texto/fondo declarado y
  ≥3:1 en los de interfaz, en los dos temas; escala de tipo modular de razón 1,25 sobre 16 px;
  espacio en múltiplos de 4 px. La regla la verifica un test, así que también la cumple N. `scripts/tokens.py` (biblioteca estándar) emite lo que la interfaz
  declarada usa: custom properties CSS para `web`, una constante para JS o Python, pares de
  color por rol para `terminal`. Una hoja base propia, sin clases, sin dependencias.
- **E4, el revisor.** Un script de revisión de estilo en `scripts/` (biblioteca estándar; se escribe en E4), lista cerrada:
  (1) color literal en una hoja o atributo que no es un valor de los tokens; (2) atributo
  `style=` en el HTML; (3) `font-size` fuera de la escala; (4) contraste WCAG 2.2 AA en los
  pares de roles que el brief declara adyacentes, en los dos temas; (5) falta de
  `<meta name=viewport>`; (6) elementos y atributos de presentación obsoletos en HTML5
  (`<font>`, `<center>`, `bgcolor`, `align`). ⊘ sin material, testigo con números. **En E6 todo
  es registro, nada bloquea**: mide adopción. Si después bloquea, es una decisión nueva con
  esos datos, no parte de este pre-registro.

Genericidad, como restricción de diseño y no como esperanza: nada de lo anterior nombra un
proyecto, una tarea ni un color. Los tokens por omisión son un default reemplazable por el brief.

**Lo fijo de la medición**, commiteado antes de la primera corrida de E5 y el mismo en E5 y E6:
el guion de captura (ancho 1280 y 390, rutas del manifiesto del proyecto, datos semilla, espera
a la carga), el pedido al juez palabra por palabra y su esquema de salida (`A`, `B` o
`no puedo decidir`). El hash del método del brazo A se congela al empezar E6, y los tres brazos
corren contra la misma suite de gates congelada.

## Pregunta 1 — ¿hay un juez que vea diseño? (E5)

Sin un juez que acierte, E6 no mide nada, así que va primero y puede parar todo.

- **Material:** 12 pares de capturas de apps reales que generó el método. Regla de selección,
  sin elegir a mano: las pantallas de los proyectos con interfaz web en `~/` y en el banco, en
  orden de fecha, hasta 12, a lo sumo 4 de un mismo proyecto; la lista sale a un archivo
  commiteado antes de sembrar. En cada par, una versión es la original y la
  otra tiene una **degradación estética sellada**: la siembra un subagente que no conoce el
  sustrato ni el revisor, con la consigna «degradá el aspecto sin romper la función, una
  degradación por par, variadas», y deja escrita la descripción antes de cualquier corrida.
- **Jueces:** Claude Sonnet 5.5 y un modelo con vista de NVIDIA, por `juez_pareado.py`, en los
  dos órdenes (A|B y B|A). Un par cuenta como acierto sólo si elige la original en los dos.
- **Criterio:** pasa el juez con **≥11/12**. Se informa además el acuerdo entre los dos jueces.
- **Brazo nulo:** 6 pares con la misma captura en los dos lados. Lo correcto es `no puedo
  decidir` o elegir lados distintos en los dos órdenes; el juez que elige el MISMO lado en los
  dos órdenes en más de 1 de 6 no pasa, aunque haga 11/12.
- **Una sola re-corrida**, fijada ahora: si un juez queda en 10/12, se siembran 12 pares más con
  el mismo procedimiento y pasa con ≥21/24. No hay otra.
- **Si ninguno pasa:** se para. E6 no corre y no se pasa a E7. Se escribe el resultado.
- **Límite que se acepta:** E5 mide que el juez vea una degradación, no que elija bien entre dos
  generaciones distintas, que es lo que hace en E6. No hay verdad conocida para lo segundo: es
  justo lo que E6 quiere medir. Por eso en E6 se informa el acuerdo entre las dos familias de
  juez, si las dos pasaron.

## Pregunta 2 — ¿el sustrato mejora lo que se ve? (E6)

- **Diseño:** ablación sobre un plan FIJO. Se planifica una vez y se re-corren sólo las tareas
  de interfaz, con el mismo modelo ejecutor, en tres brazos:
  - **A:** el método de hoy.
  - **B:** E2 + E3 (brief y tokens; E4 corre y sólo se registra).
  - **N (brazo nulo):** la misma estructura que B —brief, tokens, hoja base— con una paleta
    sorteada con semilla fija que cumple la MISMA regla de contraste y de escalas, sin elegir
    nada a ojo. Separa «hay un sistema declarado y coherente» de «los valores por omisión son
    buenos». (Tokens inertes perderían por construcción: no separan nada.)
- **Encargos:** dos, de familias distintas: un web con Python de la biblioteca estándar y uno
  con React. Los briefs de los dos se escriben y commitean antes de correr, sin ver salidas.
  Terminal (curses) queda FUERA de la afirmación: E3 emite sus pares de color, pero ni E4 ni
  un juez los miden acá.
- **Unidad:** la corrida independiente. Por encargo y brazo, 12 corridas de las tareas de
  interfaz con el mismo modelo ejecutor y su configuración por omisión; la corrida i de B se
  empareja con la i de A, y la de N con la de A. Entran sólo corridas con el gate verde; una
  corrida de B o N que no queda verde o no se puede capturar cuenta como **pérdida de ese
  brazo** en su par, no se descarta.
- **Medida:** el juez que pasó E5, ciego al brazo, en los dos órdenes. Un par es de B si el
  juez elige B en los dos; de A si elige A en los dos; si no, empate. Hasta 2 empates por
  encargo se excluyen; más de 2 hacen que el encargo no decida.
- **Regla de decisión:** B entra a las plantillas si, en **cada** encargo, gana ≥10 de los
  pares que deciden y eso es p<0,05 en una prueba de signo de un lado sobre esos pares (con 12,
  ≥10; con 10, ≥9), **N no le gana a A** (no llega a ese mismo umbral) y **ningún gate verde de
  A pasa a rojo en B**. La conjunción de los dos encargos es el criterio, no una corrección:
  si B gana en uno y no en el otro, no entra.
- **Alcance de lo que se puede afirmar:** con dos encargos web, «mejora lo que se ve en apps
  web de estas dos familias, para este juez». No más.
- **Regresiones:** las tareas sin interfaz de los dos encargos se corren en B y tienen que
  quedar igual que en A.

## E7 y E8 (condicionales, no se prometen)

- **E7**, sólo si E6 da B ≈ A: un crítico generativo que propone un parche acotado a tokens y
  hoja base, como tarea nueva con su gate, mejor-de-3, juzgado por el juez de E5.
- **E8**, sólo si E7 no alcanza: un papel de diseñador con modelo grande entre G0 y la etapa 1.

## Riesgos que se aceptan y se nombran

- El juez Claude puede preferir lo que se parece a lo que Claude diseña (autopreferencia). Por
  eso el juez se valida en E5 con degradaciones selladas por otro, y se informa el acuerdo
  entre jueces de dos familias.
- E6 es caro: horas por corrida con NVIDIA. Si la plataforma se cae, se reanuda; no se
  reemplaza un brazo por otro.
- `metodo planificar` sobre un proyecto ya armado no puede romperse: lo verifica la suite.

Cada etapa de código: tests con par y mutante, G2 con un modelo de otra familia, suite completa
con sólo los rojos conocidos, antes de main.

## Revisión de otra familia, antes de commitear

G2 de Qwen (qwen4-35b-a3b) sobre la primera versión, el 2026-12-25. Incorporado: la unidad es
la corrida y no la captura; la estadística escrita sobre los pares que deciden; pérdidas y
empates con regla; valores por omisión por regla y no por gusto; N como paleta coherente
sorteada en vez de tokens inertes (que perdían por construcción); 6 nulos y una sola re-corrida
en E5; roles completos y el brief vacío con su fallback; E4 enumerado y todo como registro;
el método A congelado por hash; terminal fuera de la afirmación. No incorporado: validar el
juez con pares «del tipo E6», porque no hay verdad conocida sobre cuál de dos generaciones es
mejor; queda dicho como límite en la pregunta 1.

## Enmienda del 2026-12-25 (antes de cualquier corrida de E5 o E6)

- **E2 ya está en main** (e174293): la regla 17 de FORMA.md, la sección «## Diseño» del plan y
  el chequeo de `validar-plan.py`. Es antes de la decisión de E6, así que el brazo **A** no es
  «main el día de E6» sino el método congelado en **d5e576b** (el commit de este pre-registro,
  sin E2). Si B no gana, E2 se revierte con el resto de B; no se queda porque ya estaba.
- **E3 entra apagado**: `sembrar_diseno` (scripts/_comun.sh) sólo actúa con `METODO_DISENO=1`,
  que es como se prende el brazo B. Sin la variable el método no deja nada en `diseno/`.
- Los valores por omisión de `plantillas/diseno/tokens.json` quedan fijados con este commit y
  su regla la verifica `scripts/tokens.py verificar` (contrastes medidos: el par más justo es
  borde/superficie, 3,56 en claro y 3,88 en oscuro, contra un mínimo de 3).

## Enmienda del 2026-12-26: el sustrato entra por omisión, por decisión y no por medición

Jose, viendo que clasificados-v2 iba camino a una página sin estilo: «tenemos que planificar mejor
con estilos modernos y técnicas nuevas, arquitecturas modernas; si no hacemos un sitio de los
90s». Es una decisión del dueño del producto, no un resultado: **E6 no corrió y esto no afirma
que B mejore lo que se ve**. Lo que cambia:

- `sembrar_diseno` actúa por omisión; `METODO_DISENO=0` lo apaga. El brazo A sigue siendo el
  método congelado en d5e576b, así que E6 se puede correr igual.
- El pedido del plan, para `web`, agrega cómo se arma una página de hoy, dicho como propiedades y
  no como un stack: HTML semántico, viewport, sin `style=`, tokens.css y base.css publicados como
  estáticos y enlazados, hoja propia sobre las variables, grid o flex, legible a 390 px.
- El guía pregunta una vez por el aspecto y, sin preferencia, escribe el diseño por omisión en
  «Cómo se tiene que ver» en vez de borrar la sección.

E5 (¿hay un juez que vea diseño?) sigue siendo lo próximo que se mide: sin él, «se ve mejor» lo
dice sólo quien hace de Jose mirando la captura.
