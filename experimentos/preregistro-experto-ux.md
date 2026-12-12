# Pre-registro: un experto de UX/UI en dos capas

Escrito el 2026-12-12, antes de implementar las capas y antes de sembrar ningún defecto.

## Por qué

En E4 (`validacion-expertos-20261211.md`) los evaluadores con vista que no son Claude (GPT y
Nemotron VL) sacaron 0/3 sobre un sitio sin hoja de estilos. Vieron los síntomas y nunca nombraron
la causa. Claude sí la nombró (3/3, 0 FP). Los 6 productos de la tanda 3 estaban sin CSS, y ni el
gate ni el juez reservado lo vieron: nadie en el método mira la interfaz.

Lo que hay en el mercado (relevado el 2026-12-12) tiene dos formas:

- **Reglas.** axe-core con Playwright y las checklists WCAG. Son deterministas y no necesitan
  modelo.
- **Juicio de un modelo con una rúbrica.** El skill `design-review` de `ux-ui-agent-skills` usa
  las 10 heurísticas de Nielsen, seis dimensiones con peso y severidades Crítico, Mayor, Menor y
  Mejora. Impeccable y Refactoring UI son críticas sin una lista publicada.

No se instala ninguno. Lo primero necesita Node y un navegador manejado, que el método no declara
(regla 2). Lo segundo se toma como idea y se escribe acá.

## Las dos capas (fijadas ahora)

**Capa 1, `scripts/revisar-ux.py`.** Es determinista y usa sólo la biblioteca estándar. Recibe
archivos HTML ya bajados y no levanta nada: la captura es del proyecto. Lista cerrada de
chequeos:

1. Sin estilos: ningún `<style>`, ningún `<link rel=stylesheet>` y ningún atributo `style`.
2. Sin `<meta name=viewport>`.
3. Control de formulario sin nombre accesible: `input` (salvo hidden, submit, button, reset o
   image), `select` o `textarea` que no tiene ninguna de estas cuatro cosas: `<label for>`,
   `label` que lo envuelva, `aria-label` o `aria-labelledby`.
4. `img` sin `alt`.
5. `<html>` sin `lang`.
6. `button` o `a[href]` sin texto ni `aria-label`.
7. `<title>` ausente o vacío.

Cada hallazgo dice archivo, chequeo y elemento. Sin HTML que leer, la salida es ⊘ (código 2), no
✓. Al pasar, informa el testigo: cuántas páginas y cuántos controles inspeccionó.

**Capa 2, el crítico con vista.** Es `claude -p` (Sonnet 5.5) con las tres capturas de E4
(catálogo a 1280 px, catálogo angosto y ficha) y el HTML de las tres páginas. La rúbrica son las
10 heurísticas de Nielsen más jerarquía visual, consistencia y accesibilidad. Cada hallazgo lleva
severidad Crítico, Mayor o Menor y la evidencia: qué captura y qué se ve. La captura angosta
hereda el artefacto de E4, porque Chrome sin cabeza no baja de 500 px. Un desborde «en el
teléfono» no cuenta ni como acierto ni como FP.

## El banco

- **Base limpia:** `referencia-fase3` levantada con los tres avisos de E4.
- **Defectos sembrados:** los siembra un subagente que NO conoce la lista de la capa 1 ni la
  rúbrica de la capa 2. El pedido es «sembrá 8 defectos de UX/UI que un usuario real notaría,
  uno por variante, variados, en `src/`, sin romper los tests». Cada variante sale con una
  descripción sellada de su defecto, escrita por el sembrador antes de cualquier corrida.
- **Defectos naturales:** los 6 productos de la tanda 3, todos sin CSS.
- **Control:** la base limpia, k=3 corridas de la capa 2.

La capa 2 corre k=1 por variante. Puntúa Claude (Opus), comparando cada hallazgo con la
descripción sellada. El que puntúa ve la descripción y los hallazgos, no la capa que los produjo.

## Brazo nulo

- **Capa 1:** un directorio vacío y un HTML vacío tienen que dar ⊘, no ✓.
- **Capa 2:** el control limpio es su brazo nulo. Un hallazgo Crítico o Mayor sobre la base
  limpia es un FP, salvo que sea un defecto real de la base que se confirme a mano. Si pasa eso,
  se dice y se cuenta aparte.

## Predicciones

1. La capa 1 marca «sin estilos» en los 6 productos de la tanda 3 y no marca nada de severidad
   alta en la base limpia, o lo que marque es real y se confirma a mano.
2. De los 8 sembrados, la capa 1 encuentra los que caen en su lista, y sólo ésos. No se predice
   cuántos son, porque el sembrador no conoce la lista. Ese número es la medida de cuánto cubre
   una lista cerrada.
3. La capa 2 encuentra al menos 5 de los 8 sembrados y al menos 5 de los 6 sin CSS, con a lo
   sumo 1 FP Crítico o Mayor en las 3 corridas de control.

## Regla de decisión

- **La capa 1 entra al método como chequeo de entrega**, informado aparte del gate y sin bloquear
  la tarea, si se cumple la predicción 1 y el brazo nulo da ⊘. Bloquear se decide después de la
  tanda 9, con sus números.
- **La capa 2 entra como experto UX** en la tanda de validación de entregables (`revisar_entregable`)
  si se cumple la predicción 3. Si no se cumple, se dice cuál parte falló y no entra.
- Si la capa 1 sola encuentra 4 o más de los 8, la capa 2 no se justifica por cobertura. Se dice
  así, aunque se cumpla la predicción 3.

## Lo que esto no puede decir

Mide clasificados y nada más. Que sirva en otro tipo de interfaz (un juego, un panel) es parte de
la genericidad (pendiente E), no de esto.
