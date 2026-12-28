# Plan: replantear la etapa de ejecución

Borrador del 2026-12-28. Sale de la [segunda ronda](preregistro-de-plan-a-producto-2.md): dos frenadas por el método, 0 de 2 entregados.
Nada de esto está implementado. Cada etapa se pre-registra antes de correr.

## Qué se sabe

Medido:

1. En gastos T06, ocho implementaciones pasaron todos los tests y se rechazaron sólo por mutación. Por el juez fueron de 14 a 11 de 21: insistir no mejoró.
2. Sobre 66 unidades archivadas, la mutación pone en rojo 9 de 17 rotas y 22 de 49 sanas (p = 0,59): en esa muestra su rojo no distingue; no prueba que nunca lo haga.
3. El A/B de la fase 2 (mutación como señal contra mutación que frena) dio mediana +1,5 requisitos sobre 16, y quedó **refutado por seguridad**: 2 falsos verdes
   de 10. Los dos eran el mismo defecto, un enlace que aparecía sólo con la lista vacía.
4. Ese defecto lo ve ahora otro chequeo, los gemelos de estado: 14 de 14 en el archivo, con 1 sana acusada de 49. No existía en la fase 2.
5. Pruebas de uso generadas de cada frase del encargo: 0 de 3 muestras sirven; rechazan del 36 al 96 % de las sanas. **No se repite.**

Observado, sin medir cuánto pasa:

6. Dos requisitos se perdieron entre el encargo y los tests: el saldo `0,00` (gastos) y el título al escalar (recetas).
7. El pedido al arquitecto no nombra el encargo, pero él lo leyó por su cuenta en las dos tareas y tampoco los exigió. Mostrárselo no alcanza. El ejecutor no lo leyó.

## Qué se propone

**E1. Los ejemplos del encargo se copian, no se interpretan.** El «Contrato de uso» trae formas literales (`0,00`, `<deudor> -> <acreedor> <monto>`). El planificador
copia textualmente en cada tarea las líneas que esa tarea entrega, y el arquitecto las prueba tal cual. Que toda línea esté copiada en alguna tarea se
comprueba comparando texto, sin modelo. No es la prueba por frase del punto 5: no genera pruebas nuevas contra el producto; agrega
ítems al contrato que ya se testea. Si dos ejemplos se contradicen, el planificador no elige: lo informa y frena antes de producir.
*Límite conocido:* cubre lo que el encargo escribe en forma literal. «Mostrar la receta» no dice que lleve título: ese caso no lo arregla.

**E2. La mutación informa y no frena, con los gemelos prendidos.** Los mutantes vivos quedan en el informe de la corrida y no vuelven a nadie: rechazaron
22 de 49 sanas, y en T06 devolverlos no mejoró el producto. Si los tests, los gemelos y el resto del gate dan verde, la tarea se integra. El interruptor ya existe (`MUTACION=senal`).

**E3. Un rojo de uso vuelve al plan una vez.** Hoy el método se detiene. Pasaría la salida de la prueba de uso al planificador, que decide si está mal el contrato
o la prueba. No puede tocar la prueba: si dice que está mal, para y decide una persona. Va último, porque 11 de 15 pruebas de uso
exigen de más y un lazo sobre pruebas malas empuja al producto a equivocarse.

## Cómo se mide

| etapa | qué | decide |
|---|---|---|
| M0 | E2 sobre lo archivado, sin agentes: las 66 unidades del punto 2 con «frena la mutación» y con «frenan sólo los gemelos» | si los gemelos dejan pasar alguna rota que la mutación frenaba y que no sea el enlace, se mira cuál y se informa antes de seguir |
| M1 | E1 sobre tests: seis tareas de tres encargos **que nadie usó para arreglar el método**, cuatro muestras por brazo (24 y 24). Por cada ejemplo literal, un producto sano y el mismo con ese ejemplo roto | sirve si detecta al menos 20 puntos más de ejemplos rotos, mejora en 5 de 6 tareas y rechaza a lo sumo un sano más de 24. Con ese tamaño sólo se ve un efecto grande: si queda en el medio, es «no se sabe», no «no sirve» |
| M2 | A/B de punta a punta, seis olas sobre encargos nuevos: método de hoy contra E1 + E2, juez de uso escrito antes | falso verde: tarea integrada con un requisito suyo en rojo en el juez, igual que en la fase 2. Más de 10 puntos sobre el brazo de hoy refuta. Si no, gana el que cumple más requisitos en al menos 5 de 6. Con denominador menor que 5 en un brazo, la seguridad queda sin decidir y no se adopta |

E3 entra después de M2 y se mide solo.

**Tope:** M0 es gratis. Si M1 no separa, E1 se tira y M2 corre sólo con E2.

## Qué puede salir mal

- E1 puede producir contratos que copian todo y nadie prueba.
- E2 puede integrar tareas con tests flojos: el defecto aparece más tarde y cuesta más encontrarlo.
- M2 vuelve a mezclar capacidad del modelo con método; por eso los dos brazos usan el mismo modelo y arrancan del mismo plan base. E1 es una pasada
  más sobre ese plan, así que esa pasada es parte de lo que se compara.
- M2 prueba E1 y E2 juntos: si gana, no dice cuál de los dos ayudó.

## M0, hecho el 2026-12-28

Cruce de `uso-contra-mutacion-20261226/analisis.txt` con `gemelos-3-por-funcion.txt`, las mismas 66 unidades. Es descriptivo: los dos archivos ya se conocían.

| frena | rotas que ve | sanas que rechaza |
|---|---|---|
| mutación | 9 de 17 | 22 de 49 |
| gemelos | 14 de 17 | 1 de 49 |
| los dos | 14 de 17 | sin cruzar unidad por unidad: entre 22 y 23 |

Las 9 rotas que ve la mutación son todas del enlace, y los gemelos las ven. Las otras 3 se les escapan a los dos.

**Límites, y son serios.** Es un solo producto, y los gemelos se hicieron mirando ese defecto. En otros proyectos no se armó ninguno en 39 tareas con test: ahí, sacar el freno deja
el lugar vacío. M0 permite seguir con M2; no autoriza a sacar el freno.

## Revisión de otra familia (Nemotron Super VL, 2026-12-28)

- **Aceptados:** no concluir de más con p = 0,59 y no usar la mutación como aviso (1); tamaño y margen de M1 (2); definir el falso verde (3); ejemplos contradictorios (6).
- **Aceptado como límite:** M0 no predice qué pasa con agentes reales (7). Por eso sólo habilita M2.
- **Aceptado a medias:** E1 no recupera lo que el encargo no escribe (4). El título sigue sin arreglo. El `0,00` sí está escrito.
- **Rechazados:** frenar hasta matar cada mutante (5) es lo de hoy, y es lo que se trabó. Reemplazar todo por revisión humana (8) contradice el objetivo del método.

## Estado al 2026-12-28

En pausa. M0 hecho; M1 empezado y sin resultado; M2 sin empezar. Antes de retomarlo hay que contestar qué entrega un modelo solo
([preregistro-modelo-solo.md](preregistro-modelo-solo.md)), que puede dejar este plan sin sentido.
Falta también medir la calidad, no sólo la entrega. Idea sin probar: construir, y después repasos de un tema cada uno (uso, seguridad, diseño, código y tests), donde un repaso que rompe
algo que andaba se descarta.
