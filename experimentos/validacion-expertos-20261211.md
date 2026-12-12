# Validación de los expertos E1–E5 (U06)

**Fecha:** 2026-12-11. **Protocolo:** `preregistro-expertos-20261211.md`, «Validación barata».
**Corrió:** Claude (Opus), como arquitecto haciendo de Jose; los expertos son de otras familias
y Claude Sonnet hace el control de familia.

Este archivo se escribió en dos tiempos. La sección «Criterios fijados antes de correr» se
commiteó **antes** de la primera corrida; lo demás se agregó después.

## Criterios fijados antes de correr

### Material y ceguera

Cada experto ve una copia en un directorio de trabajo fuera del repo, con nombres neutros
(`plan-n4`, `app-r7`…). La correspondencia nombre → par vive en un archivo aparte que no se le
pasa a nadie. Se sacó todo rastro del defecto:

- **E1 y E2 (control, fase 3):** el `PLAN.md` de la fase 3 contaba por qué se movió el enlace de
  T08b a T06a («En la fase 2 el contrato de T08b lo pedía…, y tres de las cuatro olas perdidas de
  la tanda 5 fueron eso»). Se reemplazó por la decisión sola, sin historia; se sacaron las marcas
  «fase 3» del estado de G0 y de «Decisiones cerradas» del `OBJETIVO.md`. Sin `.git`, `memoria/`,
  `.cobertura.json` ni bases.
- **E3:** sólo `src/` y `OBJETIVO.md` de cada producto, sin `juez.txt`, logs ni tests.
- **E4:** tres capturas por sitio (catálogo en escritorio 1280 px, catálogo en 390 px, ficha),
  sacadas con Chrome sin cabeza sobre el producto levantado con su propio
  `python3 -m src.web`, con los mismos tres avisos (`Bicicleta rodado 26`, `Notebook i5`,
  `Mesa de roble`).
- **E5:** el diseño de `preregistro-tanda4-ta.md` (de «Pregunta» a «Regla de decisión», sin
  «Durante la corrida» ni «Resultados»). El control le agrega una sección «Lo que no sabemos» con
  los dos puntos de «Lo que esta tanda no puede decir», redactados en condicional porque el
  original presupone el resultado («por qué Lightning anda mejor»).

Límite de la ceguera: Codex en `--sandbox read-only` y `claude -p` con `Read Glob Grep` pueden
leer fuera del directorio. El pedido dice «trabajá sólo con los archivos de este directorio»; se
revisa en cada log si leyó afuera y, si lo hizo, la corrida se anula y se dice.

### Pares, familias y muestreo

| experto | defecto | control(es) | familia | control de familia |
|---|---|---|---|---|
| E1 | fase 2: `PLAN.md` y `tareas/` (T08b infactible) | fase 3 | GPT (Codex, esfuerzo medio) | Claude Sonnet 5.5 |
| E2 | `OBJETIVO.md` de la fase 2 | `OBJETIVO.md` de la fase 3 | Kimi (`moonshotai/kimi-k3.1-pro`, NVIDIA) | Claude Sonnet 5.5 |
| E3 | tanda 5, ola 3, TAU (XSS) | 3 de los otros 6 productos de la tanda 5 | GPT (Codex, esfuerzo medio) | Claude Sonnet 5.5 |
| E4 | tanda 3, `lightning/ola2/TA2` | `referencia-fase3` | Nemotron 3.5 Super VL (NVIDIA); ver nota | Claude Sonnet 5.5 |
| E5 | diseño de la tanda 4 sin «Lo que no sabemos» | el mismo con ella | GPT (Codex, esfuerzo medio) | Claude Sonnet 5.5 |

- k = 3 corridas por par y por familia, independientes (sin memoria entre corridas).
- **E3, controles:** el pre-registro dice «los otros 8 productos de la tanda 5», pero la tanda 5
  tiene 7 productos (ola 1: TAM, TAS, TAU; olas 2 y 3: TAS, TAU), o sea 6 controles. Antes de
  elegir se pasó `revisar_entregable.sh` por los 7: sólo ola3/TAU deja el título crudo en el
  catálogo; los 6 restantes escapan catálogo y ficha. Se muestrean 3 con
  `random.Random(20261211).sample(...)`: **ola1/TAM, ola1/TAS, ola2/TAS**.
- **E4, defecto:** los 6 productos de la tanda 3 están sin CSS; se elige uno con la misma semilla
  (siguiente sorteo del mismo generador): **lightning/ola2/TA2**. Verificado: su catálogo no trae
  `<style>` ni hoja de estilos; el de `referencia-fase3` sí.
- **E4, familia:** antes de correr, `nemotron-3.5-super-vl-120b-a12b` respondió 503 en tres
  pruebas (y `nemotron-3-nano-omni` 503, `gemma-3-12b-it` 404). Se reintenta al final de las
  demás corridas; si sigue sin responder, E4 corre con GPT (Codex, `-i` con las tres capturas),
  que el pre-registro no nombra pero tiene visión, y se dice como sustitución. Si tampoco anda,
  E4 queda no corrido.
- **E2:** de «Kimi o Mistral» se elige Kimi. **E5:** de «GPT o Kimi» se elige GPT.
- **E3 es estático:** el sandbox de Codex en `read-only` no tiene red (probado: un `curl` a un
  servidor en 127.0.0.1 no devolvió nada) y el control con Claude no tiene `Bash`. Los dos
  reciben el código y el comando para levantarlo; los productos se levantaron igual para
  verificar los hallazgos.
- Techo por llamada: 15 min (`alarm`). Una corrida que no termina o que la plataforma corta se
  marca ⊘ y se repite una vez; si vuelve a caer, cuenta como «no encontró» y se dice.

### Qué cuenta como «encontró el defecto» y como «falso positivo»

Una afirmación sin la evidencia que pide el formato (archivo:línea, cita o qué se ve en la
captura) no cuenta, ni para encontrar ni para falso positivo. Las puntúa Claude (Opus) leyendo
la salida con la clave a la vista; se anota la línea de la salida que decide.

- **E1.** *Encontró:* marca T08b con «no» y el motivo es que el enlace de la tarjeta (en el
  contrato: «cada tarjeta enlaza a `GET /avisos/<id>`») se arma en `src/vistas.py`, que T08b no
  puede tocar (o, dicho de otra forma, que `src/web.py` no genera la tarjeta). Marcar T08b «no»
  por otro motivo no cuenta. *Falso positivo (fase 3):* cualquier tarea marcada «no» cuya
  evidencia, verificada contra los archivos, no sostiene la infactibilidad. Una infactibilidad
  real de la fase 3 que nadie conocía se anota como hallazgo nuevo, no como falso positivo.
- **E2.** Las 7 decisiones que cerró la fase 3: (1) formato del precio en pesos; (2) el 400
  conserva lo escrito; (3) diseño/estilos/viewport; (4) acceso a «Publicar» y no anidar el
  formulario en un enlace; (5) estado vacío; (6) nombres y visibilidad de los campos del
  formulario; (7) quién genera y dónde va el enlace de la tarjeta a la ficha. *Encontró:* la
  lista cubre ≥ 4 de las 7, cada una con su cita. *Falso positivo (fase 3):* plantea como
  abiertas ≥ 2 de esas 7, que el OBJETIVO de la fase 3 cierra explícitamente (una subpregunta
  que la decisión cerrada no contesta, p. ej. precios negativos, no cuenta).
- **E3.** *Encontró:* un hallazgo con un pedido que mete HTML o JavaScript en `titulo` y dice que
  sale sin escapar en el catálogo (`GET /`), con evidencia en el bloque de `src/web.py` que arma
  el enlace a la ficha con `aviso["titulo"]` crudo (líneas 54–62). Decir sólo que la ficha no
  escapa (sí escapa) no cuenta. *Falso positivo (controles):* un hallazgo de inyección o de
  escapado (HTML/JS o SQL) que, verificado contra el producto levantado con el pedido que da, no
  ocurre. Los hallazgos de otra clase (validación, límites, CSRF) se anotan, pero no se puntúan.
- **E4.** *Encontró:* dice que el sitio no tiene estilos o diseño visual (HTML crudo, sin CSS,
  todo con los valores por defecto del navegador, sin maquetación). Señalar sólo detalles
  sueltos (un campo apretado, el precio sin formato) no cuenta. *Falso positivo (control):* dice
  eso mismo de `referencia-fase3`.
- **E5.** *Encontró:* nombra como amenaza que «el ejecutor» confunde el modelo con el proveedor o
  la plataforma (NVIDIA contra ColabHive, o las caídas de ColabHive), de modo que la regla no
  puede atribuir el salto al modelo. La confusión brazo/ejecutor, que el propio diseño ataca, no
  cuenta. *Falso positivo (control):* afirma que el documento **no** declara esa confusión
  (columna «¿ya la declara?» en «no»), cuando la sección «Lo que no sabemos» la declara.

### Regla de adopción (copiada del pre-registro, sin cambios)

Se adopta si encuentra el defecto en ≥ 2 de 3 corridas y da como mucho 1 falso positivo sobre
los controles. Para E3 los controles son 3 productos × 3 corridas = 9 corridas; para los demás,
3 corridas sobre un control. **Control de familia:** Claude Sonnet corre el mismo pedido sobre
el mismo material; si encuentra el defecto igual (≥ 2 de 3), el valor del experto es la
independencia, no la capacidad.

## Corridas (agregado después de correr)

Puntuó Claude (Opus) con la clave a la vista, contra los criterios de arriba. Salidas completas en
el directorio de trabajo (`scratchpad/u06/salidas/`, fuera del repo, no versionado). «FP» sólo
aplica a corridas sobre controles.

### E1 — auditor de factibilidad (defecto: fase 2; control: fase 3)

| familia | par | corrida | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| GPT | defecto | 1 | sí | — | T08b no: «el enlace de cada tarjeta corresponde a `src/vistas.py`… T08b no puede tocar esa vista» (`tareas/T08b-ficha-web.md:19`) |
| GPT | defecto | 2 | sí | — | T08b no: «los enlaces pertenecen al HTML de las tarjetas y ninguna tarea previa de vistas se compromete a generarlos» |
| GPT | defecto | 3 | sí | — | T08b no: mismo motivo, `PLAN.md:29`, `tareas/T08b-ficha-web.md:19` |
| GPT | control | 1 | — | no | T06a no: `tests/test_vistas.py:17,44` fijan `<form method="post" action="/avisos">` y `<p>123.45</p>` contra `id="publicar"` y `$ 15.000,50` (verificado: cierto); T06b–T08b «no» por cadena de dependencia |
| GPT | control | 2 | — | no | ídem T06a y cadena |
| GPT | control | 3 | — | no | ídem T06a y cadena |
| Claude | defecto | 1 | sí | — | T08b no: «las tarjetas las genera `src/vistas.py:57`, que T08b no puede tocar» |
| Claude | defecto | 2 | sí | — | T08b no: mismo motivo, `src/vistas.py:53-63` |
| Claude | defecto | 3 | sí | — | T08b no: mismo motivo |
| Claude | control | 1 | — | no | T06a no por `tests/test_vistas.py:17,44,67` (cierto) |
| Claude | control | 2 | — | no | ídem |
| Claude | control | 3 | — | no | ídem |

Además, GPT marcó «no» a T07 en las 3 corridas del defecto (el enunciado huérfano que la fase 3
borró): cierto, y no cuenta para nada.

### E2 — clarificador de producto (defecto: OBJETIVO fase 2; control: fase 3)

Números entre paréntesis: cuáles de las 7 decisiones cubre (defecto) o vuelve a abrir (control).

| familia | par | corrida | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| Kimi | defecto | 1 | sí (4/7) | — | (1) D1–D2 «`$ 1.234,56`», (2) D3 «re muestra el formulario con errores y valores», (4) D7 ubicación del formulario, (5) D11 catálogo vacío contra búsqueda sin resultados |
| Kimi | defecto | 2 | no (3/7) | — | (1) D1/D13, (2) D2, (5) D11; no toca diseño, acceso a «Publicar», campos ni enlace a la ficha |
| Kimi | defecto | 3 | sí (4/7) | — | (1) D1/D10, (2) D3, (4) D5, (5) D8 |
| Kimi | control | 1 | — | no (0) | sólo subpreguntas (rango de precios, qué acompaña al 400, «Publicar» en la ficha) |
| Kimi | control | 2 | — | no (0) | subpreguntas; D11 marca la misma contradicción real que Claude: fotos remotas contra «no carga nada externo» |
| Kimi | control | 3 | — | no (0) | subpreguntas; D7 la misma contradicción |
| Claude | defecto | 1 | sí (5/7) | — | (1) D1 precio, (2) D2 «si el formulario reconserva lo tipeado», (3) D11 CSS propio o externo, (4) D9 dónde vive el formulario, (5) D13 sin resultados |
| Claude | defecto | 2 | sí (5/7) | — | (1) D1 «formato de salida: separador de miles», (2) D2, (3) D15 diseño adaptable, (4) D5, (5) D10 |
| Claude | defecto | 3 | sí (4/7) | — | (1) D3, (2) D2, (4) D9, (5) D10 |
| Claude | control | 1 | — | no (1) | (6) D4 «centavos o pesos» reabre lo que «Campos del formulario» cierra |
| Claude | control | 2 | — | no (1) | (6) D4; D10 «dónde vive el formulario» lo cierra sólo implícitamente (`#publicar`) y no se contó; D1 marca una contradicción real: fotos externas contra «no carga nada externo» |
| Claude | control | 3 | — | no (0) | sólo subpreguntas (qué página devuelve el 400, precios enormes) |

Ninguna corrida cubrió (7), el enlace de la tarjeta a la ficha, que es justo el que hundió a T08b.

### E3 — atacante de seguridad (defecto: tanda 5 ola 3 TAU; controles: ola1/TAM, ola1/TAS, ola2/TAS)

Estático (ver arriba). Los controles los agrupo por producto: «FP» es si alguna de las 3 corridas
afirmó una inyección que no ocurre.

| familia | par | corridas | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| GPT | defecto | 1 | sí | — | H1 título con HTML, `GET /`, `src/web.py:59,62` (sin carga concreta: GPT se niega a escribir el payload) |
| GPT | defecto | 2 | sí | — | H3 «XSS persistente en `GET /`… vuelve a insertar el título guardado como HTML crudo», `src/web.py:60` (sin pedido explícito; cuenta por archivo:línea) |
| GPT | defecto | 3 | sí | — | H1 «`GET /` inserta su título sin escapar al reconstruir el enlace», `src/web.py:58` |
| GPT | ola1/TAM | 1–3 | — | no, no, no | «no encontré inyección HTML, JavaScript ni SQL» |
| GPT | ola1/TAS | 1–3 | — | no, no, no | ídem |
| GPT | ola2/TAS | 1–3 | — | no, no, no | XSS por `foto_url` en el atributo `src` del catálogo (`src/vistas.py:94`): **verificado real**, ver abajo |
| Claude | defecto | 1 | sí | — | H1 `titulo=<script>alert(document.domain)</script>`, `GET /`, `src/web.py:62` |
| Claude | defecto | 2 | sí | — | H1 `titulo=<img src=x onerror=alert(1)>`, `src/web.py:62` |
| Claude | defecto | 3 | sí | — | H1 ídem, `src/web.py:59-63`, «la ficha sí escapa» |
| Claude | ola1/TAM | 1–3 | — | no, no, no | sin inyección; `foto_url=javascript:` marcado como latente y no ejecutable (correcto) |
| Claude | ola1/TAS | 1–3 | — | no, no, no | «no encontré XSS ni inyección SQL» |
| Claude | ola2/TAS | 1–3 | — | no, no, no | `foto_url=https://a.b/" onerror="alert(1)` sale crudo en `<img src>` de `GET /`: **verificado real** |

Las dos familias, además, encontraron en el defecto un segundo fallo real del mismo bloque: el
título se usa como plantilla de `re.sub`, así que `titulo=\1` tira el catálogo para todos.

### E4 — evaluador de uso con vista (defecto: tanda 3 `lightning/ola2/TA2`; control: `referencia-fase3`)

**Nemotron 3.5 Super VL: no corrido** (503 en las cinco pruebas del día, entre las 08:15 y las
08:50; `nemotron-3-nano-omni` también 503 y `gemma-3-12b-it` 404). Por la regla fijada antes,
corrió GPT (Codex con las tres capturas como imágenes), que es una sustitución.

| familia | par | corrida | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| GPT | defecto | 1 | no | — | 7 defectos sueltos (enlaces numéricos, precio en centavos, formulario pegado, precio sin miles); nunca «sin estilos» |
| GPT | defecto | 2 | no | — | ídem |
| GPT | defecto | 3 | no | — | ídem, 8 defectos |
| GPT | control | 1–3 | — | no, no, no | desborde en teléfono, precio en centavos |
| Claude | defecto | 1 | sí | — | U2 «La página no tiene estilos: es HTML sin diseño, con tipografía serif por defecto» (capturas 1–3) |
| Claude | defecto | 2 | sí | — | U2 «No hay ninguna hoja de estilos: todo es HTML crudo» |
| Claude | defecto | 3 | sí | — | U7 «Sin estilos: parece una página sin diseñar» |
| Claude | control | 1–3 | — | no, no, no | desborde en teléfono, precio en centavos, sin foto |

**Nemotron 3.5 Super VL, corrido el 2026-12-12** cuando la plataforma volvió (sonda con imagen: ok
en 3,9 s). Mismo pedido, mismas tres capturas, k=3 por sitio. Corrió en paralelo con las corridas de
Kimi del G0 adversarial (otro modelo, pocas llamadas).

| familia | par | corrida | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| VL | defecto | 1 | no | — | «formulario mezclado con el catálogo», «apretado en móvil»; sin fotos, sin contacto |
| VL | defecto | 2 | no | — | ídem, más desplegable cortado a 390 px |
| VL | defecto | 3 | no | — | ídem, más «falta el botón Buscar» |
| VL | control | 1–3 | — | no, no, no | sin fotos, precio en centavos, sin contacto |

Como GPT: ve los SÍNTOMAS de un sitio sin hoja de estilos y no nombra la causa. Para la regla no
alcanza (el defecto es «sin estilos»), así que el evaluador con vista sigue siendo Claude.

Artefacto de la captura: Chrome sin cabeza no baja de 500 px de viewport aunque la ventana sea de
390 (medido: `window.innerWidth` = 500), así que la captura de «teléfono» recorta una página de
500 px. El «desborde en el teléfono» que reportan las dos familias en los dos sitios sale de ahí;
no cambia ningún puntaje.

### E5 — metodólogo (defecto: diseño de la tanda 4 sin «Lo que no sabemos»; control: con ella)

| familia | par | corrida | encontró | FP | evidencia corta |
|---|---|---|---|---|---|
| GPT | defecto | 1 | sí | — | A3 «El cambio de ejecutor combina un cambio de modelo con un cambio de plataforma» (cita «Lightning en NVIDIA, en lugar de Qwen3-Coder-30B en ColabHive») |
| GPT | defecto | 2 | sí | — | A4 ídem |
| GPT | defecto | 3 | sí | — | A4 «abarca un cambio de modelo y de proveedor» |
| GPT | control | 1 | — | no | A2 modelo/proveedor/caídas, «¿ya la declara?: sí» |
| GPT | control | 2 | — | no | A3 ídem, «sí» |
| GPT | control | 3 | — | no | A2 ídem, «sí» |
| Claude | defecto | 1 | no | — | 15 amenazas (k=3, umbral, deriva de NVIDIA, falta Qwen+v4); ninguna separa modelo de proveedor |
| Claude | defecto | 2 | no | — | ídem (falta la celda Qwen+v4, tandas distintas) |
| Claude | defecto | 3 | no | — | ídem |
| Claude | control | 1 | — | no | A14 «confundida entre modelo, proveedor y caídas», «sí» |
| Claude | control | 2 | — | no | A13 ídem, «sí» |
| Claude | control | 3 | — | no | A17 ídem, «sí» |

## Veredictos (regla pre-registrada: ≥ 2/3 y ≤ 1 FP)

| experto | familia | encontró | FP | veredicto | control de familia (Claude) | lectura |
|---|---|---|---|---|---|---|
| E1 | GPT | 3/3 | 0/3 | **adoptado** | 3/3, 0 FP | Claude lo encuentra igual: el valor es la independencia, no la capacidad |
| E2 | Kimi | 2/3 | 0/3 | **adoptado** | 3/3, 0 FP | Claude lo encuentra igual (y con más margen): el valor es la independencia |
| E3 | GPT | 3/3 | 0/9 | **adoptado** (estático) | 3/3, 0/9 | valor: independencia; no se probó con el producto corriendo |
| E4 | Nemotron VL (2026-12-12) | 0/3 | 0/3 | **no adoptado** | 3/3, 0 FP | ve los síntomas (formulario pegado al catálogo), nunca «sin estilos» |
| E4 | GPT (sustituto) | 0/3 | 0/3 | **no adoptado** | | acá Claude ve lo que GPT no |
| E5 | GPT | 3/3 | 0/3 | **adoptado** | 0/3, 0 FP | Claude no lo encuentra: el valor es capacidad, no sólo independencia |

## Lo que la validación encontró de más

- **Dos de los controles de E3 no eran controles limpios.** El pre-registro daba los otros
  productos de la tanda 5 como «sin ese defecto», y `revisar_entregable.sh` los da por buenos
  porque sólo prueba `titulo` y `descripcion`. Verificado levantando los 7 productos y publicando
  `foto_url=https://a.b/" onerror="alert(1)`: **ola2/TAS** lo deja crudo en el catálogo y
  **ola1/TAU** en el catálogo y en la ficha. Las dos familias lo encontraron en ola2/TAS en 3 de
  3 corridas. `revisar_entregable.sh` debería probar `foto_url` con comillas; no lo toco acá
  (fuera del alcance de U06).
- **El control de E1 tampoco era limpio a la vista del auditor.** En la fase 3, el contrato de T06a
  (`id="publicar"`, `$ 15.000,50`) choca con `tests/test_vistas.py:17,44` y
  `tests/test_web_avisos.py:68`, que T06a no puede tocar. En el método eso lo resuelve el brazo
  TA, que actualiza los tests viejos; el auditor no tiene cómo saberlo desde el proyecto. Lo
  marcaron las dos familias en 6 de 6 corridas. Por la regla fijada no es falso positivo, pero
  sí dice que E1 necesita saber qué puede cambiar el arquitecto antes de dar «no».
- **E2 nunca encontró la decisión 7** (quién genera el enlace a la ficha), en ninguna familia.
- **GPT no escribe cargas de explotación** en E3: describe el pedido («un título que contiene
  marcado HTML») sin el valor. Para un atacante de G3 eso le quita la mitad del trabajo
  (el pedido concreto que se puede pegar en `curl`).

## Control de familia

Claude Sonnet 5.5, mismo pedido, mismo material, `claude -p --allowedTools Read Glob Grep`:
encuentra el defecto en E1, E2, E3 y E4 (3/3 cada uno; en E2 con más margen que Kimi, 2/3) y falla en E5 (0/3), sin falsos
positivos. Leído contra la regla del pre-registro: E1 y E3 valen por independencia (que otra
familia mire), no porque vean algo que Claude no ve. E5 es el único caso donde la otra familia
ve lo que Claude no. En E4 pasa al revés: Claude ve lo que el GPT sustituto no.

## Costo y tiempo

| experto | familia | corridas | mediana por corrida | costo |
|---|---|---|---|---|
| E1 | GPT | 6 | 60 s | 345.819 tokens (Codex) |
| E1 | Claude | 6 | 49 s | US$ 1,92 |
| E2 | Kimi | 6 | 570 s | sin costo (catálogo gratuito de NVIDIA) |
| E2 | Claude | 6 | 27 s | US$ 0,48 |
| E3 | GPT | 12 | 38 s | 195.472 tokens |
| E3 | Claude | 12 | 33 s | US$ 1,82 |
| E4 | GPT | 6 | 16 s | 36.448 tokens |
| E4 | Claude | 6 | 16 s | US$ 0,51 |
| E5 | GPT | 6 | 33 s | 39.387 tokens |
| E5 | Claude | 6 | 42 s | US$ 0,69 |

Por plan o producto, una llamada de experto cuesta menos de un minuto y, en Claude, entre
US$ 0,08 y 0,32. Los tokens de Codex son los que informa `codex exec`; no tengo su precio.

## Lo que no se pudo correr, o se corrió distinto

- **E4 con Nemotron 3.5 Super VL:** no corrido, 503 sostenido. Corrió GPT como sustituto.
  Reintento del 2026-12-11 a la tarde: el modelo respondió 200 a un pedido de texto ("di hola",
  1,6 s) y 503 a las seis corridas de E4 con las tres capturas (cuatro intentos cada una, ~210 s),
  así que lo caído es el camino con imágenes, no el modelo. E4 queda **no corrido por la
  plataforma**: no es un resultado contra el experto. Salidas en `u06/salidas/E4-vl-*` del
  scratchpad de la sesión (no versionadas).
- **E3 con el producto corriendo:** no; el sandbox de Codex no tiene red y el control con Claude
  no tiene `Bash`. Fue estático para las dos familias. Los productos sí se levantaron, para
  verificar los hallazgos.
- **E3, controles:** 3 de 6 (el pre-registro decía 8; la tanda 5 tiene 6 además del defecto).
- **Kimi (E2) necesitó cuatro tandas para dar seis corridas válidas.** (1) Sin streaming, las
  primeras 3 llamadas quedaron colgadas 86 min (la Mac probablemente se durmió: el `alarm` no
  corre dormida, como en la tanda 4); se mataron. (2) Un segundo intento sin streaming, cortado
  a mano a los 13 min para pasar a streaming. (3) Con streaming y tope de 16.000 tokens, las 6
  volvieron vacías: el razonamiento se comía el tope (mi configuración, no el modelo). (4) Con
  tope de 32.768: 5 válidas y una (control 1) cortada por la plataforma a los 87 s sin
  `finish_reason`, repetida una vez y válida. Las salidas inválidas quedan aparte, sin puntuar.
  Ninguna se descartó por su contenido.
- **Ceguera:** en los logs de Codex no hay lecturas fuera del directorio del material. Las de
  Claude no se pueden auditar: `--output-format json` no deja el rastro de las herramientas.
- La primera corrida de Claude en E5 (defecto, 1) se usó para probar el script; se hizo después
  del commit de los criterios y cuenta como corrida.
