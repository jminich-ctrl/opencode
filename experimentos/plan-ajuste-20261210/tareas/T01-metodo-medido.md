# T01 — METODO.md cuenta el método medido

**Estado:** pendiente
**Depende de:** ninguna
**Archivos que podés tocar:** METODO.md
**Prohibido tocar:** scripts/, plantillas/, pruebas/, experimentos/
**Modelo:** arquitecto (es criterio, no transcripción)

## Objetivo

Que quien lea `METODO.md` encuentre el método que se midió que funciona, con cada pieza marcada
como medida (con su archivo) o no medida.

## Alcance

Entra:
- §P2, «Y se puede delegar, detrás de ese gate»: reemplazar el autor de tests chico por el flujo
  del brazo TA tal como lo corre `experimentos/ta_brazo.sh` v6 — el arquitecto escribe el test de la
  tarea, sus decisiones al final del enunciado y una implementación de referencia que no se
  entrega; la validación mecánica del oráculo (la referencia pasa la suite entera, no toca archivos
  fuera de la tarea, el test falla con el código previo, cada ítem del contrato citado por un test,
  el enunciado intacto); al tronco van sólo el test y las decisiones; el ejecutor implementa con
  el test protegido, hasta 3 intentos, y `IMPOSIBLE` lo detiene.
- Un párrafo que diga qué se retiró y por qué, con la medición: el autor de tests chico
  (`escribir-tests.sh`, fase 2: 5/10, igual que el arnés mínimo y la base) y la mutación en el
  camino TA (tiró tests válidos y aceptó uno inválido). Que siguen en `scripts/`, desenchufados.
- §2 Roles: el arquitecto escribe los tests; modelos por omisión Nemotron 3 Ultra (arquitecto) y
  Lightning (ejecutor), por configuración, con la advertencia de que salen de k=3.
- La regla del ⊘ (tabla de §0 y §G1): «un chequeo que no pudo correr da rojo, salvo la lista de
  vacíos legítimos que el gate declara» — tal como la cierra el OBJETIVO.
- Una tabla corta «pieza → evidencia» al final de §P2: medida a favor / medida en contra / no medida,
  con el archivo de `experimentos/` que lo dice.

No entra:
- Cambiar el código: el gate todavía da verde con ⊘ hasta T04 y el camino por omisión sigue siendo
  `escribir-tests.sh` hasta T07. Donde el documento describa algo que todavía no corre, lo dice con
  la tarea que lo trae («desde T07»).
- Las secciones de §5 («Tres cosas que muerden» y siguientes): son historia de incidentes y se
  quedan.
- Otros documentos (T02, T03).

## Criterio de terminado

- [ ] `escribir-tests` no aparece en METODO.md como el camino actual: sólo en el párrafo de lo retirado,
      en historias de incidentes (que se quedan, ver «No entra») o con la tarea que lo reemplaza.
      *(Corregido al ejecutar: la primera versión pedía «sólo en el párrafo de lo retirado», más ancha
      que lo que medía; dos menciones eran historia de incidentes en §3.)*
- [ ] `grep -nc 'arquitecto escribe' METODO.md` ≥ 2 (§P2 y §2), y la tabla pieza → evidencia cita al
      menos `preregistro-fase2-ta.md` y `preregistro-tanda5-ta.md`.
- [ ] `python3 -m pytest -q pruebas/` termina verde (algunos tests leen METODO.md).
