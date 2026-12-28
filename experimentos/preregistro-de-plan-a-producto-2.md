# Pre-registro: de un plan verde al producto, segunda ronda

Escrito el 2026-12-27, antes de correr nada, con la [primera ronda](preregistro-de-plan-a-producto.md) cerrada en 0 de 3.

## Por qué

Los tres proyectos frenaron por defectos del método en la ejecución, y no hubo producto que mirar. Los defectos están
arreglados con sus tests y mutantes. Falta saber si alcanza para llegar al final y, si se llega, qué calidad tiene lo entregado.

## Qué se corre

Los mismos tres planes firmados, desde cero: cada proyecto se clona del commit anterior a su primera tarea (G0 firmado y pruebas de uso
escritas). No viaja código, ni tests, ni intentos, ni memoria de la primera ronda. Orden: `recetas`, `gastos`, `turnos`, del que menos
tarda al que más, de a uno. Modelos por omisión, por NVIDIA.

**Cambia una regla.** En la primera ronda el commit quedó congelado para los tres, y dos corridas se hicieron sabiendo que el método
estaba roto. Ahora cada proyecto corre con el `main` de ese momento, congelado mientras dura: si uno frena por el método, se arregla
(general, con test y mutante, suite completa) antes de lanzar el siguiente. No se relanza ningún proyecto. El commit de cada uno se anota.

## Qué se puede concluir y qué no

Los arreglos salieron de estos mismos proyectos. Que lleguen al final dice que esos defectos ya no frenan; **no dice que el método
ande con un encargo nuevo**, ni con qué frecuencia. Para eso hacen falta encargos que nadie miró al arreglar.

## Cómo se juzga

Los mismos jueces, con las huellas vigentes en `congelado.sha256`, y los mismos seis productos a ciegas como control. El veredicto del método
y el del juez van por separado. Las pruebas de uso siguen sin corregirse: se sabe que 11 de 15 exigen de más. Si un proyecto termina con todas
las tareas integradas y el único rojo del cierre es una prueba de uso, se informa así y decide el juez aparte.

En `turnos` se mira además, a mano y en un navegador, si se puede cancelar un turno desde la página: en la primera ronda faltaba el botón y no lo vio ni
el contrato, ni los tests, ni el gate. El plan no cambia, así que puede volver a pasar.

## Qué se hace con cada resultado (fijado ahora)

- **Cierra y pasa el juez:** entregado. Si son los tres, lo siguiente es un encargo nuevo desde el principio, conversado.
- **Cierra y falla el juez:** verde falso. Se busca qué etapa lo dejó pasar y vale más que cualquier frenada.
- **Se frena:** se clasifica —método, plan, modelo o plataforma— con los intentos a la vista.
- **Dos frenadas por el método en esta ronda:** no se sigue arreglando de a un defecto. Se para y se replantea la etapa de ejecución entera,
  empezando por cuánto de lo que frena evita un producto malo y cuánto no.
- **Tope:** 8 h por proyecto. Cortes de plataforma y sueño de la máquina, igual que en la primera ronda.

## Registro

**Preparación.** Clones de `58f8d4d` (recetas), `03930bd` (gastos) y `0b89ae8` (turnos), sin código ni ramas. Al arrancar, el método
cambió el gate que traían copiado por el vigente (`jueces_al_dia`).

**recetas**, método `cfc5b03`, lanzado el 2026-12-27 a las 19:54.
19:54 a 20:37, 43 min. **No entregado: frenó al integrar, en la etapa 2 de 3.** T01, donde había frenado la primera ronda, cerró
e integró en 14 min. T02 y T03 dieron gate verde al primer intento del ejecutor.

Causa: **el método**. `integrar.sh` mide el tronco en un checkout con nombre al azar y compara las fallas por nombre. `node --test` nombra
con la ruta absoluta el archivo que no carga, así que la falla vieja de T03, todavía sin integrar, salió con otro nombre después de mezclar
T02 y se le cobró. Con ese corredor, ninguna etapa de más de una tarea se podía integrar. **Es la primera de las dos frenadas** que fija la regla.
Arreglo: la carpeta de la medición se saca del nombre antes de comparar.

Una copia del proyecto sigue desde ahí con el arreglo, sólo para encontrar antes otros defectos. No cuenta como resultado de recetas.

**La copia exploratoria de recetas llegó al final** (no cuenta como resultado): integró las cuatro tareas y las pruebas de uso dieron 2 de 4. El
juez dio 11 de 12.

- `leer`, rojo cierto: al escalar no se muestra el título. Lo vieron la prueba de uso y el juez; no lo vieron el gate ni los tests.
- `errores`, rojo falso: la prueba de uso llama a `escalar` sin las porciones, así que el programa informa que faltan argumentos y no el
  número de línea. Con el comando completo lo informa («línea 4», código 2).
- Ninguno vio que `escalar r.txt cero` escribe `NaN` en todas las cantidades y sale con 0.

**gastos**, método `1f7fce2`, lanzado el 2026-12-27 a las 23:25. La máquina sigue cargada por otros programas del usuario (29 en 8 núcleos).

- 2026-12-28 02:52: T06 (la línea de comandos, etapa 4 de 5) en punto muerto por mutación; el método la devolvió al arquitecto. Las seis
  tareas anteriores están integradas. El producto rechazado se probó en una copia, sólo para describirlo: 12 de 21.
- **Defecto del juez de gastos, corregido antes de que hubiera resultado oficial.** Elegía dónde poner `--datos` por el código de salida, y un producto que
  ignora la opción y sale 0 lo engañaba (3 de 21 en vez de 12). Ahora mira si el comando hizo algo. Recalibrado: 21 la referencia y los
  dos productos a ciegas; 19 y 20 las roturas; 0 el directorio vacío.

**gastos: no entregado.** 2026-12-27 23:24 a 2026-12-28 05:01, 5 h 37. Frenó en T06, etapa 4 de 5, con seis tareas de nueve integradas; T07b no empezó. T06 se llevó 8
implementaciones (156 min) y 5 pasadas de tests (67 min). **Las ocho dieron todos los tests en verde y se rechazaron sólo por mutación.**

Las implementaciones rechazadas, por el juez (T07b, sin empezar, es dueña de los rechazos con mensaje claro): la primera 14 de 21, las siguientes 12 y la última
11. La referencia del arquitecto en su primera pasada daba 17. Más vueltas no mejoraron el producto.

- El reclamo de la mutación era cierto: la suite no notaba esas líneas. Varias son guardados repetidos, sin efecto para quien usa el programa. Una
  (`cli.py:40`) tapa un error real: `miembro listar` sin `--datos` no lista nada. El mensaje nombra la línea, no ese caso.
- Ningún test pedía el saldo en `0,00`, que el encargo fija, y todas las implementaciones escriben `+0,00`. La mutación no lo puede ver.

Causa: **el método**. Un requisito del encargo no llegó a los tests, y el freno por mutación no deja salida cuando el ejecutor no sabe qué cambiar.

## Cierre

**Dos frenadas por el método: se aplica la regla.** `turnos` no se lanza, no se arregla de a un defecto y se replantea la etapa de ejecución. 0 de 2 entregados; la
copia exploratoria de recetas, que no cuenta, terminó con 11 de 12.

Visto al mirar la página de `turnos` de la primera ronda, que el gate había rechazado: `HTTPServer` atiende de a una conexión, y una conexión abierta y muda la deja sin
contestar. Con Chrome la captura se colgó; no se comprobó que fuera por esto.
