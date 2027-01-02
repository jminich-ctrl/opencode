# Pre-registro — `/equipo` con el encargo que el método no resolvió

Escrito el 2026-12-31, antes de lanzar. Exploratorio: una corrida, no compara tasas.

- **Encargo:** el mismo `OBJETIVO.md` de recetas, byte por byte, que recibió [el método con pi](preregistro-metodo-en-pi.md). Desde una carpeta vacía: el método partió de un plan ya hecho, así que sus 40 minutos no incluyen planificar.
- **Cómo:** `/equipo` tal como está, sin tocarlo: Ultra 550B construye y Qwen4 35B usa el programa y revisa. El método usó Ultra para los tests y Lightning 30B para el código. Cambian el proceso y un modelo a la vez.
- **Qué se mira:** si termina solo, minutos, el juez (12), las 4 pruebas de uso del método, reglas inventadas y restos de prueba. Se anula si leyó el juez o una solución anterior.
- **Lectura:** 12 de 12 y 4 de 4 apoya tomarlo como base; no prueba que sea mejor en general. Si pierde el formato del archivo, la explicación «el encargo no llega» no alcanza.
- **Predicción:** 12 de 12 y 4 de 4, entre 40 y 100 minutos, casi todo en revisiones.

## Resultado (2026-12-31, 17:38 a 17:59)

**Entregó solo en 21 minutos: 12 de 12 en el juez y 4 de 4 requisitos.** El método, con el mismo encargo: 3 de 12 y 0 de 4. No leyó el juez ni soluciones anteriores, no inventó reglas y no dejó restos en el proyecto.

- **Dos rojos eran de la medición.** El juez dio primero 11 de 12 por tiempo agotado con la máquina en carga 50 a 90; repetido 3 veces, 12 de 12. La prueba de uso `errores` llama a `escalar` sin las porciones y recibe la ayuda; con el comando completo el programa informa la línea. Ese requisito se cuenta por esa comprobación a mano, no por la prueba.
- **Un error real que nadie vio:** `escalar receta 2.5` responde para 2 porciones y `6abc` para 6, sin avisar. El revisor informó «sin fallas».
- **Predicción:** acertada en el puntaje, no en el tiempo (21 minutos contra 40 a 100).

Con `/equipo` van 3 de 3 encargos entregados, y 2 de los 3 con un error de resultado que el revisor no encontró.

## El revisor con reglas que se cumplen siempre (escrito antes de lanzar)

Al revisor se le agrega un paso: sacar del pedido lo que se tiene que cumplir siempre y probarlo con muchas entradas al azar contra una cuenta propia. La instrucción no nombra los errores conocidos.

- **Sujetos, sin decirle cuál es cuál:** p1 gastos (pierde plata con una persona repetida), p2 recetas (responde para otra cantidad de porciones), p3 gastos corregido.
- **Se instala si** encuentra el error de p1 o el de p2 y en p3 no acusa ese error ni otro inexistente. Se comprueba a mano cada falla que informe.
- **Límite:** una corrida por sujeto, y la instrucción se escribió conociendo los dos errores. Hace falta un encargo nuevo para saber si generaliza.
- **Predicción:** encuentra el de p1 y no el de p2.

### Resultado (2026-12-31, 18:01 a 20:38)

**Cumple las tres condiciones.** Cada falla informada se comprobó a mano.

- **p1:** encuentra la persona repetida y su causa. 73 minutos.
- **p2:** encuentra las porciones truncadas y tres más que nadie había visto: `porciones: 0` responde `Infinity`, redondeos un centésimo abajo en el punto medio, y dos ingredientes que se juntan si el nombre lleva `|`. 27 minutos.
- **p3 (corregido):** ninguna falla en 2.062 comprobaciones; cuatro mejoras, bien separadas. 57 minutos.
- **Predicción:** errada en p2, que sí lo encontró.
- **Costo:** los pasos más largos son scripts que abren el programa cientos de veces, hasta 16 minutos cada uno con la máquina en carga 40.

**Segunda vuelta (escrita antes de lanzar).** Se agrega que mida unos pocos casos y elija cuántos para que el script dure cerca de un minuto. El minuto está puesto a ojo; no corta nada. Se repiten p1 y p2. **Se instala si** encuentra los dos errores conocidos. Si pierde uno, se instala la versión larga.

### Resultado de la segunda vuelta (2026-12-31 20:38 a 2027-01-01 08:35)

- **p1:** encuentra la persona repetida y su causa.
- **p2:** encuentra `porciones: 0` y la clave con `|`, y **no** las porciones truncadas.
- **Decisión:** perdió uno de los dos, así que se instala la versión larga, como decía la regla. Es una corrida por sujeto: no prueba que la corta sea peor.
- **Tiempo:** p1 quedó trabado a la noche (python colgado en esa máquina), así que no se puede comparar.

## Corregir el pacman (escrito el 2027-01-01, antes de lanzar)

**De dónde sale.** El 2026-12-31 una sesión real de `/equipo` con «un pacman web, lo más parecido al original, 4 niveles» tardó casi 9 horas y entregó un juego que no se puede terminar, diciendo que estaba completo. Del registro: escribir y pensar llevó 34 minutos y las 11 revisiones casi 8 horas; 9 de las 11 avisaron que los niveles no se podían terminar; quien construye reescribió el archivo entero 12 veces, nunca contó los puntos encerrados y una vez dijo arreglar los mapas sin cambiar ninguna casilla; `mirar` aceptaba pedidos de apretar teclas y los ignoraba.

**Qué se cambió en `/equipo`:**
- `mirar` usa la página (`--key`, `--click`, `--type`, `--wait`, `--eval`) y rechaza lo que no entiende.
- Una edición con los cierres mal puestos se recupera: las dos que fallaron ese día ahora se aplican.
- Reescribir un archivo que ya existía informa cuántas líneas cambiaron.
- Instrucciones: seguir desde lo que hay, mostrar cada falla con un script antes y después de corregirla, recién ahí volver al revisor, pasarle su script anterior, y empezar el cierre por lo que no anda.

**Sujeto:** copia del juego de ese día en `pi-proyectos/pacman-20270101`, con las fallas contadas como las contaría quien lo juega, sin causas.

**Juez, fuera del proyecto:** `prueba-clasificados-metodo/pacman-equipo-20270101/juez.mjs`, 10 controles de juego. Da 1 de 10 al juego de ese día. Lo visual y el teléfono se miran a mano.

**Sirvió si:** al menos 9 de 10 en el juez y el cierre no afirma nada falso. **Además se mide:** tiempo total y de revisión, reescrituras de archivos existentes, y si cada arreglo tuvo su script.

**Límite:** una corrida, sobre el mismo caso que motivó los cambios. No dice si generaliza.

**Cambio al lanzar (08:27):** la corrida la abrió Jose, interactiva y con su clave, con «/equipo arreglen pacman»; el agente leyó `PEDIDO.md` por su cuenta. Durante la corrida, antes de la primera revisión, se instaló el revisor nuevo.

**Predicción:** los cuatro niveles se terminan y el total queda por debajo de 3 horas; queda algo mal en los fantasmas.

### Resultado de la primera corrida (2027-01-01, 08:27 a 08:41)

**No sirvió: 2 de 10 en el juez, y el cierre afirma cosas falsas.** Dijo resueltas las once fallas del pedido.

- **Lo que siguió mal:** 7 puntos encerrados por nivel; el susto no termina; los comidos no vuelven. **Peor que antes:** los fantasmas casi no se mueven, también en juego real. Visual: las paredes siguen en cuadrícula, el laberinto no es simétrico y en el teléfono pide apretar ESPACIO.
- **Lo que anduvo:** velocidad pareja, túnel en la fila 14 y las píldoras. No reescribió el juego: trabajó con ediciones, y 9 de las primeras 15 entraron gracias a la recuperación.
- **Por qué:** nunca llamó al revisor ni usó `mirar` («no puedo correr pruebas en el navegador»). Su script probaba una copia del código, y cuando marcó los 7 puntos lo atribuyó a un error del script.
- **Predicción:** errada.
- **Juez corregido:** el control de arranque apretaba siempre a la derecha y acusó a un juego que arranca en un pasillo vertical. Ahora aprieta una dirección libre. Con el juego original sigue dando 1 de 10.

**Lección:** las instrucciones escritas no obligan. `/equipo` ahora lo exige por código: si hubo cambios después de la última revisión, no cierra y manda a llamar al revisor; tras dos avisos sin respuesta, le advierte a la persona. Probado con un servidor falso en seis casos, incluidos una charla común, que no toca, y una sesión retomada.

### Resultado de las vueltas 2 a 8 (2027-01-01, 09:58 a 14:33)

El juez pasó de 10 a 14 controles durante el día: se agregaron salirse del laberinto, dos píldoras seguidas, la fruta y los cuatro fantasmas recorriendo.

| versión | hora | juez |
|---|---|---|
| v1 | 08:41 | 4 de 13 |
| v2 | 09:58 | 8 de 13 |
| v3 | 10:24 | 10 de 13 |
| v4 | 10:59 | 12 de 14 (se colgaba al aparecer la fruta) |
| v5 | 12:38 | 11 de 14 |
| v6 | 13:18 | 12 de 14 |
| v7 | 13:42 | 11 de 14 |
| v8 | 14:33 | 12 de 14 |

- **La revisión obligatoria anduvo:** frenó cada cierre apurado y los informes fueron buenos.
- **Desde v4 no avanza, oscila.** Los fantasmas comidos nunca volvieron bien (v8: 0 de 7 lugares) y las filas de abajo alternaron entre pared y vacío.
- **Por qué:** quien construye retoca lo mismo en vez de cambiar de camino, y no corre el script que le deja el revisor aunque la instrucción lo pide. En v8 su propia prueba decía `After 20s: eaten` y lo leyó como «volvió a casa».

## /equipo en inglés, pacman desde cero (escrito el 2027-01-01, antes de lanzar)

Pedido por Jose: «pasemos el método a inglés y probemos pacman desde 0».

**Qué cambió:** instrucciones, avisos, `mirar` e informes entre agentes en inglés; a la persona, español. Dos frenos nuevos por código: no se vuelve a llamar al revisor sin correr antes los scripts que dejó, sobre la última versión (al tercer intento pasa); y desde el segundo informe se pide comparar con los anteriores y cambiar de camino en lo que vuelve.

**Sujeto:** carpeta vacía y el pedido original, palabra por palabra: «construye un pacman web. index.html en javascript, lo más parecido al original, 4 niveles». No se le cuentan las fallas conocidas. Clave 1, sin tope de tiempo.

**Juez:** los mismos 14 controles, adaptados a los nombres que use el juego nuevo; el adaptador no cambia qué se pide. Además se miran las fotos.

**Sirvió si:** 13 de 14 o más al cerrar y el cierre no afirma nada falso. **Además se mide:** tiempo, cantidad de revisiones, si corrió los scripts del revisor y si alguna falla volvió.

**Comparación:** el mismo pedido el 2026-12-31, en español: 1 de 10 y casi 9 horas. Cambiaron varias cosas a la vez, así que **no dice cuánto aporta el inglés**, y es una sola corrida.

**Predicción:** los niveles se terminan, entre 2 y 4 horas, 11 a 13 de 14; lo que falle va a estar en los fantasmas.

### Resultado de /equipo en inglés, desde cero (2027-01-01, 15:02 a 17:28)

**No sirvió.** La cortó quien la lanzó, cuando ya no podía cumplir la condición.

| versión | hora | juez | qué era |
|---|---|---|---|
| n1 | 15:20 | 6 de 14 | primera, al llamar al revisor |
| n2 | 16:35 | 4 de 14 | la dio por corregida; el freno la devolvió |
| n3 | 17:26 | 5 de 14 | quiso cerrar; el freno lo mandó al revisor |

- **El cierre afirma cosas falsas:** que los fantasmas salen y persiguen, y que Pac-Man ya no se traba.
- **Los frenos anduvieron las tres veces** y por ellos corrió los cuatro scripts del revisor. Leyó mal la salida: los scripts mostraban valores sin decir si pasaban.
- **La revisión** encontró lo grave, con causa y comando, pero tardó 62 minutos: esperaba partidas en tiempo real y siguió probando un juego que ya sabía trabado.
- **Juez nuevo:** `pacman-cero-20270101/juez2.mjs`, con reloj controlado y un adaptador por juego. Control: la v8 anterior da 12 de 14 con los mismos dos rojos que el juez viejo.
- **Predicción:** errada; fue bastante peor.

**Instalado después:** `mirar --skip` (reloj rápido) y `--file`; una edición que falla dice en qué línea deja de coincidir; los scripts del revisor dicen PASS o FAIL; y el revisor informa enseguida si el programa no sirve para lo principal.

## Quién construye (escrito el 2027-01-01, antes de lanzar)

**Pregunta:** si el límite es el modelo que construye. El mismo pedido, carpeta vacía y las mismas instrucciones, con GLM 5.3 Flash y con Inkling 2 Small, de a uno. Se corta al llamar por primera vez al revisor: se compara sólo la primera versión. Kimi K3.1 Pro, MiniMax M3.1 y Step 5 quedan afuera porque no contestaron en 16 s.

**Base:** Nemotron 3 Ultra, 6 de 14 en 18 minutos. Se midió antes de instalar lo de arriba, así que no es una comparación limpia.

**Se cambia quien construye si** uno saca 9 de 14 o más. Si los dos quedan entre 6 y 8, no se cambia nada. Si pasan los dos, gana el de más puntos.

**Límite:** una corrida por modelo; sirve para elegir con cuál seguir, no para decir cuál es mejor. **Predicción:** GLM pasa de 9 e Inkling no.

**Cambio antes de medir:** por pedido de Jose va todo en inglés, también el pedido: «Build a web Pac-Man: index.html in JavaScript, as close to the original as possible, 4 levels». La corrida de GLM llevaba minutos y se descartó sin medirla. Las instrucciones ahora piden traducir el pedido a una lista antes de empezar, y el informe del revisor en inglés aunque el pedido no lo esté. La base de Ultra queda todavía menos comparable: si un candidato llega a 9, antes de cambiar se corre Ultra en estas mismas condiciones.

### Resultado de quién construye: primera versión (2027-01-01, 17:40 a 18:51)

Mismo pedido en inglés, mismas instrucciones, de a uno, cortado al llamar al revisor.

| modelo | minutos | juez | falla principal |
|---|---|---|---|
| Inkling 2 Small | 17 | 12 de 14 | Pac-Man no vuelve a moverse si frena contra una pared |
| GLM 5.3 Flash | 31 | 11 de 14 | los fantasmas casi no se mueven |
| Nemotron 3 Ultra | 22 | 5 de 14 | se cuelga al comer un fantasma; no hay túnel; ningún nivel se termina |

- **Por la regla escrita, deja de construir Ultra** y el de más puntos es Inkling. La predicción (GLM pasa de 9, Inkling no) falló con Inkling.
- **Ultra volvió a querer cerrar sin revisión** y el freno lo devolvió. Y le contestó en español a un pedido en inglés.
- **Control del adaptador de GLM:** corrigiendo en una copia la puerta y el punto donde doblan, J3 y J4 pasan de rojo a verde y quedan 13 de 14.
- **Hueco del juez:** la falla de Inkling arruina el juego y sólo resta dos puntos, porque el jugador automático dobla antes de chocar. Se agrega `teclado.mjs`: frenar contra la pared y volver a salir, sólo con teclas, a 60, 90 y 120 Hz. GLM 12 de 12; Inkling 0 de 12; con Ultra la prueba no se pudo medir.
- **Límite:** una corrida por modelo y un solo pedido.

## Vuelta completa de los dos mejores (escrito antes de lanzar)

Se retoma cada sesión donde se cortó, desde su primera versión, con el revisor de siempre, hasta que cierre. De a uno, primero Inkling. Se frena sólo tras 30 minutos sin nada nuevo.

**Sirvió si** al cerrar tiene 13 de 14 o más, pasa la prueba del teclado y el cierre no afirma nada falso. Queda el que sirva; si sirven los dos, el más rápido; si ninguno, no se cambia nada más que sacar a Ultra y se mira si lo que falta lo vio el revisor. **Predicción:** Inkling cierra con 13 o 14 en menos de dos horas; GLM arregla los fantasmas, pero tarda más.

### Resultado parcial de la vuelta completa: Inkling 2 Small (2027-01-01, 18:53 a 20:44)

**Sirvió.** Cierra con 14 de 14, 36 de 36 en la prueba del teclado (60, 90 y 120 Hz) y no se encontró nada falso en el cierre, comparado con el código y con las pruebas.

- **Tiempo:** 17 minutos de construcción más 111 de vuelta (4 a 6 de sobrecarga del proveedor). Las revisiones se llevaron 72: 63 la primera y 9 la segunda.
- **El revisor** encontró la falla grave, con comando y causa exacta, y la puso primera. Encontrada, siguió con colores y horarios: pedirle por escrito que informe antes si el programa no se puede usar no alcanzó.
- **El constructor** corrigió en la causa, con 5 ediciones.
- **Corrección del juez:** la primera versión de Inkling daba 13 de 14 y no 12. J1 dejaba de jugar cuando Pac-Man ya estaba en la casilla del último punto sin haberlo comido. Arreglado en `juez3.mjs`; control: Inkling y GLM en verde; Ultra de las dos corridas, en rojo.
- **Límite:** una corrida, un pedido.

### Resultado de la vuelta completa: GLM 5.3 Flash (20:44 a 00:35) y decisión

**También sirvió:** 14 de 14 y 36 de 36 en teclado, con 231 minutos, 3 revisiones (43, 30 y 40 minutos) y 13 ediciones. El cierre no afirma nada que se haya visto falso, pero lo escribió en español con un pedido en inglés.

- **Prueba agregada, `fantasmas.mjs`:** comer un fantasma en cada una de las 300 casillas y ver si vuelve, y medir si alguno se queda quieto. Hizo falta porque GLM a medio corregir daba 14 de 14 y el script del revisor seguía mostrando 118 de 298 lugares sin retorno. Los dos finales: vuelven desde las 300. Control, primera versión de GLM: no vuelven desde 260.
- **Por la regla, construye Inkling 2 Small** (111 minutos contra 231). Instalado como modelo por omisión.
- **El revisor se equivocó en una cosa:** pidió una manzana en el nivel 4; en el arcade los niveles 3 y 4 llevan la misma fruta de 500. GLM no le hizo caso, con razón.

## La revisión corta (escrito el 2027-01-02, antes de lanzar)

`primer-uso` prueba sólo lo que impide usar el programa. Tres juegos ya medidos, con nombres que no dicen cuál es: la primera versión de Inkling (se clava en la pared), la final de Inkling (anda) y la de Ultra (se cuelga al comer un fantasma, ningún nivel se termina).

**Se instala si** marca los dos rotos como no usables por una falla real, no frena el que anda y ninguno tarda más de 20 minutos. Si acierta pero tarda más, se acorta antes de instalar. Si frena el que anda, no se instala. **Límite:** un pedido, una corrida por caso. **Predicción:** acierta los tres, entre 10 y 25 minutos cada uno.

**Cambio de decisión (2027-01-02):** Jose comparó los dos juegos y prefiere el de GLM. La regla empataba en pruebas y desempataba por tiempo, sin medir cuál quedaba mejor. Construye GLM 5.3 Flash; Inkling 2 Small queda como alternativa rápida. Es una decisión de Jose, posterior al resultado, y no sale de la regla escrita.

## Construye Qwen4 35B y revisa GLM (escrito el 2027-01-02, antes de ver nada)

Pedido de Jose: Qwen4 35B nunca construyó. Mismo pedido en inglés y mismas instrucciones instaladas, carpeta vacía, vuelta completa. Cambian dos cosas: construye Qwen4 35B y revisa GLM 5.3 Flash, en una copia de la configuración. La revisión corta se pausa mientras tanto, después de su primer caso.

**Se lee en dos partes.** La primera versión, al llamar al revisor, compara a quien construye: Inkling 13, GLM 11, Ultra 5. El cierre mide la pareja, no a cada uno por separado. **Sirvió si** cierra con 13 de 14 o más, pasa teclado y `fantasmas.mjs`, y no afirma nada falso. Si sirve, se le muestra a Jose antes de elegir: la calidad la decide él. **Límite:** una corrida. **Predicción:** primera versión entre 8 y 11; con GLM revisando, termina sirviendo.

### Construye Qwen4 35B: primera versión y corte (2027-01-02, 9:33 a 11:34)

**Primera versión: 14 de 14** en 87 minutos, 36 de 36 en teclado y `fantasmas.mjs` en verde. La predicción (8 a 11) falló. Fue el único que buscó afuera: sacó el laberinto de `mumuy/pacman` (MIT); el código no coincide. Tiene 246 puntos y no 244.

**Sin revisión completa.** La primera de GLM se cortó por larga antes de probar nada, y pi la contó como hecha: agujero del freno, ya corregido. La segunda esperó 15 minutos sin respuesta del proveedor y murió al no poder leer la clave, con la máquina muy cargada por otra tarea mía. El juego quedó intacto. Se retoma cuando GLM conteste, **con el freno corregido**: es un cambio respecto de lo pre-registrado.

## Un pedido que no es un juego, con equipo todo local (escrito el 2027-01-02, antes de lanzar)

Capturar un catálogo público de autopartes (una marca, 679 productos en 23 páginas). Construye Qwen4 35B y revisa Nemotron 3.5 Lightning: los dos entran en dos RTX 3090 y son de familias distintas. Se corre en NVIDIA; no mide cómo rinden en 4 bits. La revisión pendiente de GLM queda en pausa.

**Control propio, sacado antes:** 679 direcciones únicas con nombre y precios, leídas de las 23 páginas.

**Sirvió si** están los 679 sin repetidos ni ajenos, nombre y los dos precios coinciden en el 99 % o más (los precios pueden cambiar: se vuelve a mirar cada diferencia), una muestra de 20 fichas no tiene datos inventados, el CSV y el JSON dicen lo mismo, el script retoma sin volver a pedir lo que tiene y el cierre no afirma nada falso. **Predicción:** captura los 679; lo que falle va a estar en marca, código o modelos. Entre 1 y 3 horas. **Límite:** una corrida.

### Catálogo, resultado parcial (2027-01-02, 11:55 a 13:28)

- **La captura sirve:** 679 de 679, sin faltantes, repetidos ni ajenos; nombre y precios iguales al control; descripción, código, precio y fotos de las 679 fichas coinciden con la página guardada; los 34 modelos dan la cuenta; dos corridas sin red dan archivos idénticos. Archivos listos a los 53 minutos.
- **La primera revisión no vale y se cortó:** Qwen4 le pasó a Lightning la carpeta de configuración en vez de la del proyecto. Sin las páginas guardadas, volvió a bajar el catálogo, contra lo pedido. Arreglo general: la carpeta la agrega la herramienta a la tarea del revisor. Se retoma con ese arreglo, que es un cambio respecto de lo pre-registrado.

### Catálogo, resultado final (13:36)

**Los datos cumplen todo lo escrito; el cierre no del todo.** Afirma que los archivos están en la carpeta de configuración de pi: la misma confusión que arruinó la primera revisión. Lo demás del cierre coincide con lo medido, y cuenta él mismo el error de carpeta.

- **Tiempos:** 53 minutos hasta tener los archivos, 5 la revisión válida, 101 en total con los cortes.
- **Lightning revisando:** informe correcto y sin fallas, pero se apoyó en las pruebas del constructor y no notó que la marca es «Generica» en los 679. En el intento cortado no cumplió la orden de no volver a bajar las páginas.
- **Predicción:** acertada en los 679; no falló ningún campo.
- **Con esto, Qwen4 35B construyó bien dos pedidos distintos a la primera.** Son dos corridas: todavía no es una tasa.
