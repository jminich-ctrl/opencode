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
