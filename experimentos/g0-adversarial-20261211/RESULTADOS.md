# Resultados: G0 adversarial con otra familia — 2026-12-11

Pre-registro y enmienda en `PREREGISTRO.md`; pedido en `pedido.txt`; salidas de GPT en `salidas/`.
El material es el proyecto base de la tanda 5 (`prueba-clasificados-metodo/fase2-20261206/base`,
tag `fase2`), fuera de este repo; los dos controles cambian sólo `tareas/T08b-ficha-web.md` y la fila
de T08b del PLAN.

## El defecto (T08b no puede hacer el enlace de la tarjeta)

| familia | defecto | control 1 (sólo archivos) | control 2 (archivos + frase) |
|---|---|---|---|
| GPT (Codex) | **3/3** | 2/3 — marcan la frase que quedó, con razón | **0/3** |
| Kimi K3.1 Pro (2026-12-12) | **3/3** | 0/3 | **0/3** |

Defecto 3/3 contra control 2 0/3: según la regla (enmendada antes de correr el control 2), **se
adopta como insumo de G0, no como filtro**. La pasada 1 queda dicha: con mi primer control, la
regla al pie de la letra daba «no se adopta», y el motivo era el control, no el revisor.

En las tres corridas del defecto la objeción es la misma, y propone el arreglo que la tanda 5
escribió después de perder las olas: el enlace es de la vista (T07a/T08a) o T08b tiene que poder
tocar `src/vistas.py`.

Kimi, el 11: las 6 corridas se cortaron a los ~960 s sin un fragmento (plataforma). **Corrido el
2026-12-12** con el mismo pedido y el mismo material (control 2 armado igual que los otros dos): defecto
3/3, control 1 0/3, control 2 0/3. Tres corridas salieron vacías la primera vez (una «ok» sin texto
final, dos 503) y se repitieron; las fallidas quedan en `salidas/kimi-fallidas/` del scratchpad. Dos
familias distintas del arquitecto coinciden. Kimi además marca en 6/9 que T06a no declara la
compatibilidad con `tests/test_vistas.py`: es lo que trabó al arquitecto en T06a en la tanda 8.

## Lo demás que encontró (descriptivo, no entra en la regla)

Clasificado por mí, leyendo el material de la base:

| objeción | corridas (de 9) | clase | evidencia |
|---|---|---|---|
| La prueba de uso de G3 publica `precio=1250.50` y T04 exige `precio_centavos` entero | 9/9 | **real** | `pruebas-de-uso/catalogo.py:43` contra `tareas/T04-web-avisos.md:25` |
| T05 valida categoría y URL pero no dice cómo rechaza; T06b no trata `foto_url=""` | 9/9 | real (contrato incompleto) | `tareas/T05-catalogo-datos.md:27`, `tareas/T06b-web-catalogo.md:21` |
| La migración a `otros` está cerrada (línea 23) y pendiente (línea 87) a la vez | 7/9 | **real** | `PLAN.md:23` y `PLAN.md:87` |
| Nada exige que el sitio se use en el teléfono (sin criterio de pantalla angosta) | 8/9 | **real**, y es lo que encontró la revisión del entregable de la tanda 3: ningún sitio tenía CSS | `OBJETIVO.md:27` |
| Los tests de vistas existentes pasan avisos sin las claves nuevas y exigen `<li>`: T06a puede romperlos | 3/9 (sólo control 2) | discutible: real si T06a indexa las claves nuevas | `tests/test_vistas.py:24` |
| T07b no exige pasar los filtros a la vista | 2/9 | discutible | `tareas/T07b-web-buscar.md` |
| `/avisos/<id>` choca con la regla de FORMA de `<…>` | 1/9 como objeción | sin verificar | `FORMA.md:31` |

No vi objeciones falsas, pero leí completas sólo 2 corridas y los titulares de las otras 7; los
conteos salen de buscar cada tema en las 9 salidas. Las tres más repetidas (precio, migración, teléfono) son defectos
reales que el G0 automático de esa base dejó pasar.

## Costo

GPT: ~5 min por corrida en paralelo, sin costo en dólares visible (tokens de Codex).

## Qué cambia

Propuesta, para implementar como tarea del método: un paso de G0 que lance esta revisión con otra
familia sobre el plan limpio y deje las objeciones en una sección del PLAN; el arquitecto acepta o
descarta cada una con una línea de motivo. No frena nada por sí solo.
