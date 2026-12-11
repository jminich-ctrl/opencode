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
