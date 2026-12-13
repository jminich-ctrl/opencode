# Experto de UX/UI: resultados

Pre-registro: `../preregistro-experto-ux.md` (71c8745), commiteado antes de implementar y de
sembrar. Corrido el 2026-12-12.

## Material

- **Base limpia:** `referencia-fase3`. `capturar.sh` publica los tres avisos de E4, baja el HTML
  de cuatro páginas (catálogo, ficha, ficha 2 y formulario con error) y saca las tres capturas.
- **Sembrados:** 8 variantes de la base. Las armó un subagente que no conocía la lista de la
  capa 1 ni la rúbrica de la capa 2. Cada una cambia sólo `src/vistas.py` y trae su descripción
  sellada (`DEFECTO.md`), escrita antes de cualquier corrida. Con cada variante la suite de la
  base da los mismos 11 rojos que ya tenía la base, ni uno más (los 11 son del formato de precio).
- **Naturales:** los 6 productos de la tanda 3 (`lightning/ola{1,2,3}/{TA2,TAN}`), todos sin CSS.

## Capa 1 (`scripts/revisar-ux.py`, determinista)

| sujeto | hallazgos | lectura |
|---|---|---|
| base limpia | 0 | ✓ |
| tanda 3, los 6 | «sin estilos» en los 6 | 6/6 |
| tanda 3, aparte de eso | sin viewport en 5; búsqueda y filtro sin label en 4 | se confirmaron a mano: es verdad (`<input name=q>` y `<select name=categoria>` sin `<label>`, y dos `select` con el mismo `id`) |
| 8 sembrados | 0/8 | ninguno de los ocho cae en la lista cerrada |
| brazo nulo | sin páginas, HTML vacío, o una página vacía junto a una limpia: ⊘ (código 2), nunca ✓ | `pruebas/test_revisar_ux.py` |

La suite de la capa 1 tiene un par discriminante por chequeo: cada caso saca una sola cosa de una
página limpia y se dispara ese chequeo y ninguno más. Brazo nulo de la suite: con el script
reemplazado por uno que siempre dice ✓, fallan 5 de 6 tests. Hay tres mutantes a mano: dos los
nota la suite. El tercero mostró que un `title` contaba como nombre del control, cosa que el
pre-registro no dice, y ningún test lo distinguía. Se sacó del código.

## Capa 2 (`critico.sh`: `claude -p`, Sonnet 5.5, rúbrica Nielsen)

Puntuó Claude (Opus), comparando los hallazgos con la descripción sellada.

| v | defecto sellado | encontrado | severidad que le dio |
|---|---|---|---|
| v1 | texto gris clarísimo, casi ilegible | sí | Crítico |
| v2 | en el teléfono las tarjetas no entran (ancho mínimo 28rem) | **no** | la captura angosta mide 500 px, no 390 (artefacto de E4): el desborde no se ve |
| v3 | «Publicar» desde la ficha lleva a un 404 | **no** | vio que ese enlace «va a otra página» (Menor) y no que está roto: no cuenta |
| v4 | después de un error se borra lo que escribiste | sí | Mayor |
| v5 | `*:focus { outline: none }`: con Tab no se ve el foco | sí | Crítico |
| v6 | la ficha muestra la categoría en minúscula y sin tilde | sí | Menor |
| v7 | en la tarjeta resalta la descripción, y el título y el precio quedan chicos | sí | Mayor |
| v8 | el enlace de la tarjeta tapa la primera pantalla | sí | Crítico |

**Sembrados: 6/8. Naturales: 6/6.** En 5 de los 6 «sin estilos» sale como Mayor; en o1-TA2 sale
como Menor. En o2-TAN además informa que la ficha da 404. Es cierto en la captura: ese producto
devuelve la página de error de `http.server` en `/avisos/1`.

**Control (base limpia, k=3):** en las tres corridas salen como Crítico o Mayor las mismas cosas:

- la ficha no tiene contacto;
- el precio se pide «en centavos»;
- el error es genérico («Revisá los datos del aviso»);
- no hay fotos;
- la foto sólo se carga por URL.

Todas se confirmaron a mano en el HTML: son defectos reales de la base y, como dice el
pre-registro, se cuentan aparte. Lo de las fotos viene del capturador, que publica sin foto.
**FP que no se puedan confirmar: 0.** La primera vez el control no corrió (rc=1): el CLI pide
`--allowedTools "Read,Glob,Grep"` en un solo valor. Se corrigió y se repitió entero.

## Predicciones y regla

| | predicción | resultado |
|---|---|---|
| 1 | capa 1: «sin estilos» en los 6 y nada en la base | **se cumple** (6/6, 0) |
| 2 | capa 1: encuentra los sembrados que caen en su lista | 0/8: ninguno cae |
| 3 | capa 2: al menos 5/8, al menos 5/6, a lo sumo 1 FP | **se cumple** (6/8, 6/6, 0) |
| — | si la capa 1 encuentra 4 o más de 8, la capa 2 no se justifica | no aplica (0/8) |

**Decisión, según la regla:**

- La capa 1 entra como chequeo de entrega: `revisar_entregable.sh` la corre sobre las páginas que
  baja y la informa aparte, sin bloquear. La ficha 2 queda afuera: en ese revisor es la sonda de XSS, y
  un producto que la rechaza devuelve el 404 sin estilos de `http.server`. Así se vio en la base, al
  conectarla: ese «sin estilos» es del sondeo, no del producto.
- La capa 2 entra como experto UX en la validación de entregables.

Lo que dice el 0/8 es que una lista cerrada atrapa lo que ya se vio («sin estilos») y no lo que
no se previó. Por eso hacen falta las dos capas, y ninguna alcanza sola.

## Límites, dichos

- **El que puntuó no era ciego.** Claude (Opus) puntuó y también diseñó el banco. Para atenuarlo,
  cada defecto tiene una descripción sellada, escrita por otro antes de correr. En v3 se puntuó en
  contra de la capa 2, aunque el hallazgo apuntaba al elemento sembrado.
- **k=1 por variante.** Con 6/8 no se puede separar la capa 2 de un 5/8 por azar. Lo que es
  sólido es el 6/6 natural y el control k=3 consistente.
- **Ruido.** Cada corrida trae entre 10 y 16 hallazgos, la mitad Menor, y los defectos reales de
  la base se repiten en todas. Un experto así sirve para revisar una entrega, no para bloquear un
  gate.
- **El desborde en el teléfono queda sin medir.** La captura no baja de 500 px. Para medirlo hace
  falta emular el dispositivo, y eso hoy no está en lo que el método declara.
- Sólo clasificados. Otra interfaz es parte de la genericidad (E).

## Revisión G2 (Codex), después de medir

Lo que se corrigió:

- **Capa 1, `✓` junto a un `⊘`.** Con una página sin mirar imprimía «✓ sin hallazgos» al lado del
  ⊘. Ahora no lo imprime.
- **Capa 1, controles sin nombre que pasaban.** `<label for>` vacío y `aria-labelledby` que apunta
  a un id que no existe nombraban el control. Ahora no: el label cuenta sólo si tiene texto, y
  `aria-labelledby` sólo si existen todos sus ids. Tienen un caso cada uno en el par
  discriminante.
- **`revisar_entregable.sh` y el 404.** Revisaba como si fuera la ficha el 404 genérico. Ahora la
  ficha entra sólo si responde 200; si no, ⊘ y no se revisa.
- **`capturar.sh` y `critico.sh`.** Toman las rutas de salida como absolutas, y `critico.sh` sale
  con el código de `claude`.

Después de los arreglos se volvió a correr la capa 1 sobre el banco y los números no cambian:
base 0, sembrados 0/8, tanda 3 «sin estilos» 6/6.

## Enmienda: la captura angosta, a 390 px de verdad (escrita antes de correr)

Chrome sin cabeza no baja de 500 px de viewport. Se midió con `--window-size=390`: da 500 en los
tres modos (`new`, `old`, por omisión). `capturar.sh` ahora pone una copia de la página, con
`<base>` al servidor, dentro de un `iframe` de 390 px servido del mismo origen que el marco. El
marco lee el `scrollWidth` del `iframe` y lo escribe en `desborde-390.txt` (oculto en la
captura). Par discriminante: la base y v1 dan 375, y v2 (tarjetas de 28rem) da 464. La captura
angosta pasa a ser esa franja de 390 px, y el pedido de la capa 2 deja de decir «no informes
desbordes».

**Predicción, antes de correr:** con la captura nueva, la capa 2 encuentra v2 (k=1), y en la base
(k=3) no informa ningún desborde como Crítico o Mayor. Si se cumple, los sembrados pasan a contar
7/8. Si no, quedan 6/8 y se dice. Esto no cambia la decisión de adopción, que ya se tomó con 6/8.

**Resultado de la enmienda:**

- **v2, encontrado (Mayor):** «En el celular las tarjetas se cortan por la derecha y el contenido
  se sale de la pantalla». Evidencia: `2-catalogo-390.png`, donde las tarjetas pasan los 390 px.
- **Base, k=3:** ningún desborde informado, en ninguna severidad.
- **Sembrados: 7/8** con la captura nueva. Sólo queda v3, el 404 del «Publicar» de la ficha: para
  verlo hay que seguir el enlace, y las capturas no lo hacen.

**Revisión G2 de la captura angosta (Codex).**

- **Captura incompleta.** Si falta una captura o la medición de una página, `capturar.sh` sale con
  ⊘ (código 2) en vez de dejar un `desborde-390.txt` vacío que se leyera como «sin desborde».
  `critico.sh` no corre sin las tres capturas y las dos mediciones.
- **Corridas anteriores.** Lo de una corrida anterior en el directorio de salida se borra antes de
  capturar.
- **El `<base>`.** Se inserta también con `<head data-…>` o `<HEAD>`, y sin `<head>` va al
  principio.
