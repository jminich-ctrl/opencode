# Forma del plan y de los enunciados

Las reglas MECÁNICAS que los chequeos del método hacen cumplir. No son estilo: cada una tiene
abajo qué pasa si no se cumple, y varias fallan **en silencio** —un glob que no encuentra nada,
un aviso en vez de un error— así que no te enterás hasta dos corridas después.

Esto vive DENTRO del proyecto a propósito. Hasta el 2026-11-29 estas reglas estaban sólo en
`plantillas/PLAN.md` y `plantillas/TAREA.md`, el prompt de sistema del arquitecto las
referenciaba por una ruta que no existe dentro de un proyecto, y el pedido de cada vuelta le
prohibía abrir la documentación del método. Medido con un modelo capaz: hizo la descomposición
bien y falló en cuatro de estas reglas, las cuatro por no tenerlas.

## El archivo de cada tarea

1. **Un archivo por tarea: `tareas/TNN-slug.md`**, con el guion y el slug corto en minúsculas.
   Si partís `TNN`, las piezas son `TNNa-slug.md`, `TNNb-slug.md`… saltando las letras ya
   tomadas por otra tarea; la que ya la usaba NO se renombra. Una pieza se puede volver a
   partir: las de `TNNc` son `TNNca`, `TNNcb`…
   *El guion no es estético*: el arnés resuelve el enunciado con el glob `tareas/<id>-*.md` en
   34 sitios. Un archivo sin él es invisible para todo el método, y el plan igual pasa G0: el
   rojo llega recién cuando el runner intenta lanzar la tarea, con dos corridas ya gastadas.

2. **Las cuatro cabeceras, exactamente una vez cada una:**
   `# TNN — <título>`, `**Estado:**`, `**Depende de:**`, `**Archivos que podés tocar:**`.
   Faltar o estar dos veces es rojo, en el gate y en el validador. El valor va en la **misma
   línea**, separado por comas: `**Archivos que podés tocar:** src/a.py, src/b.py`. Una lista
   en renglones de abajo el gate no la lee, y la tarea queda sin alcance.

3. **`tests/` y `scripts/` NUNCA van en «Archivos que podés tocar».** El gate los declara
   intocables, así que una tarea que los declara en su alcance es insatisfacible: rojo.

4. **`**Prohibido tocar:**` se escribe aunque sea «Ninguno».** Vacío es aviso.

5. **Nada entre `<` y `>`.** Las plantillas traen `<título>`, `<rutas>`, `<riesgo>`: si alguno
   sobrevive en lo que escribís, es rojo. Son marcadores para completar, no texto.

6. **`## Contrato` con los imports exactos entre backticks**, y las firmas que la tarea
   entrega como `def nombre(...)` o `class Nombre:`. Lo que no es ni función ni clase —una
   aplicación, una constante— se entrega con su import y qué es, en un ítem:
   «- `from src.rutas.x import app` — la aplicación web». De ahí sale el cruce de «quién entrega lo que esta otra
   importa». Si la tarea consume algo y no lo declara, el consumidor se lleva un rojo que es
   de su proveedora, no suyo.
   **Si tu archivo está en una capa que tiene que usar otra, el contrato trae el import exacto
   de esa otra.** Los pares están en `REQUERIDAS` de `scripts/_arquitectura.py`: con
   `("rutas", "servicios")`, la tarea de `src/rutas/x.py` nombra un `from src.servicios… import …`.
   También vale llegar a través de otro módulo: un servicio que parte de otro servicio importa ése.

7. **La línea del test, exacta** (con esas comillas invertidas y sin barras):

       Archivo: `ruta/al/test.py`, clase `NombreClase`.

   Con backticks en los DOS y con el punto final. Sin el punto, el validador no la reconoce y
   lo informa como **aviso**: se pierde callado. Sin los backticks en la clase, el gate no
   puede acotar la suite y se conforma con que falle entera.
   **La ruta y la «clase» siguen la forma del corredor del proyecto**, no la del lenguaje que
   uno supone: `bash scripts/correr-suite.sh --forma` dice el patrón de los archivos de test
   («tests=») y cómo se declara el grupo («agrupador=»); la «clase» es el nombre de ese grupo.
   Un test que no sigue el patrón no lo ejecuta nadie, y el validador lo da en rojo.

## El plan

8. **Cada tarea, su fila en la tabla de tareas Y su fila en la tabla de tests.** Las dos tablas
   son `| T01 | … |` con las columnas en orden: tareas `| # | Tarea | Depende de | Archivos |
   Estado |`, tests `| Tarea | Archivo de test | Clase |`.
   *Ojo con esta asimetría*: si NINGUNA tarea declara su test, es aviso y el plan pasa; si
   algunas sí y otras no, es rojo. O sea que declarar a medias es peor que no declarar nada, y
   lo que querés es declararlas todas. **Cada tarea, su propio archivo de test**: dos tareas
   con el mismo es rojo, porque el segundo pisa al primero.
   **Cada requisito del encargo se nombra con su clave, tal cual, en el título de alguna fila**
   de la tabla de tareas: para «- `listar` — ver los avisos», una fila dice «Pantalla de avisos:
   listar». Una clave que ninguna fila nombra es rojo.

9. **El `**Estado:**` del archivo y la columna Estado de la fila dicen lo mismo.** El deductor
   de etapas lee la tabla y `estado.sh` lee el archivo: si discrepan, una tarea integrada se
   relanza o una pendiente no se lanza nunca.

10. **Las dependencias del archivo y de la fila dicen lo mismo.** Igual que el estado.

11. **Si declarás etapas** —`**ETAPA 1:** T01 T02`, sólo identificadores— tienen que **cubrir
    toda tarea pendiente** y no nombrar ninguna que la tabla no tenga. El runner lo cruza: si
    falta alguna, avisa y deduce el corte entero, porque una pendiente que ninguna etapa nombra
    no se lanzaría nunca y el informe diría que el plan terminó.
    Dos tareas en la misma línea se lanzan EN PARALELO: no pongas juntas dos donde una depende
    de la otra, ni dos que escriban el mismo archivo.

12. **Si una tarea entrega algo que ninguna otra usa**, o falta la tarea que lo monta, o el
    plan tiene que decirlo: `**Montajes automáticos:** <patrón> — lo monta <archivo>`.

## Cuando retirás una tarea

13. **Su fila sale de las DOS tablas.** Dejarla es rojo en las dos direcciones: «en la tabla
    pero sin archivo en tareas/», y la tabla de tests nombrando una tarea que la de tareas no
    tiene.

14. **Si la tarea que retirás tenía un archivo de test, mirá quién más lo nombra.** Partir una
    tarea renombra su test, y cualquier otra fila o enunciado que apuntaba al nombre viejo
    queda apuntando al vacío: rojo «le pide escribir <ruta>, y no está en su alcance ni en el
    de ninguna otra tarea: nadie lo va a escribir». Medido el 2026-11-29: partir T04 dejó a
    T26 pidiendo `test_auth_backend.py`, que había sido el test de T04.

15. **El archivo del enunciado NO se toca y no se borra.** No tenés herramienta para borrar y
    no es tu trabajo: el validador lo informa como huérfano y borrarlo es del humano. Los
    jueces no juzgan un enunciado cuya fila no está, así que dejarlo no bloquea nada.

## El segmento de cada tarea

16. **Cada tarea declara su segmento: `**Segmento:** S-<ÁREA>`**, el código del área del
    proyecto que toca, en mayúsculas, números y guiones: `S-CATALOGO`, `S-AUTH`, `S-PAGOS`. Las
    tareas de la misma área comparten código. El código es para ENCONTRAR: con un grep en
    `tareas/` y con `git log --grep "Segmento: S-CATALOGO"`, porque el método lo copia al cuerpo
    de los commits de integración y de cierre, aparece todo lo de un área.
    Pocos segmentos y estables: un código por área, no por tarea. Si una tarea lo declara, lo
    declaran todas; a medias es rojo en el validador.

## El diseño, si hay interfaz

17. **Si el encargo declara `**Interfaz:**` web, terminal o canvas, `PLAN.md` lleva `## Diseño`**
    con una línea por rol, `- <rol>: <valor>`, para estos once: `fondo`, `superficie`, `borde`,
    `texto`, `texto-secundario`, `acento`, `foco`, `peligro`, `deshabilitado`, `tipo` y
    `espacio`. El valor sale de lo que el encargo dice en «Cómo se tiene que ver»; si no dice
    nada, es `por omisión` y lo anotás en «Decisiones abiertas»: no lo inventes. Un rol que esa
    interfaz no tiene es `no aplica`. Un color literal (`#…`, `rgb(…)`) que el encargo no trae
    es rojo: lo eligió el plan. Con `**Interfaz:** ninguna` la sección no va.
    Un test de estilo verifica PROPIEDADES contra esos roles —que el texto use el rol `texto`,
    que el par texto/fondo tenga contraste—, nunca un color, una fuente o un tamaño que el
    plan no declare: ese valor lo inventaría el test, y obligaría a toda implementación a
    adivinarlo.
