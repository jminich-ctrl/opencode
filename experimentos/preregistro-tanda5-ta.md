# Pre-registro, tanda 5 de TA: ¿un modelo abierto de NVIDIA puede reemplazar a Opus como arquitecto?

Escrito el 2026-12-10, antes de correr.

## Por qué

En las tandas 3 y 4, Opus como arquitecto dio mediana 10. Pero Opus es un modelo muy grande
y cerrado, y el método busca funcionar con modelos abiertos. En la tanda 3, Nemotron Ultra
dio mediana 8. Uno de sus dos defectos fue la decisión que recorta el contrato, que v5
ahora rechaza; el otro, una caída de la plataforma, ahora queda como «sin medir».

## Diseño

- **Brazo:** `experimentos/ta_brazo.sh` v5, con el commit de este pre-registro.
- **Ejecutor:** Lightning (NVIDIA), en todos los brazos.
- **Corrida:** misma base (`fase2-20261206/base`, rama `fase2`), mismo juez reservado y
  k=3. Olas en serie, brazos en paralelo.
- **Carpeta:** `prueba-clasificados-metodo/tanda5-20261210/`.

Brazos, todos de NVIDIA build, con `ARQ_OPENCODE_CONFIG = tanda3-20261208/config/arquitecto-nvidia.json`:

| brazo | arquitecto | tamaño |
|---|---|---|
| TAU | Nemotron 3 Ultra | 550B, 55B activos |
| TAM | Mistral Large 4 | 1T, 52B activos |
| TAS | Nemotron 3.5 Super VL | 120B, 12B activos |

Quedan afuera:

- **Kimi K3.1 Pro:** la cola gratuita estaba llena en la prueba del 2026-12-10, y en la
  piloto lo cortó 4 veces.
- **GLM 5.3 Flash y MiniMax M3.1 Flash:** no respondieron en 90 s.

Pruebas previas, con la misma tarea chica (escribir y correr un test):

- **Super:** la resolvió en 16 s.
- **Mistral:** la primera vez leyó los archivos y se detuvo sin escribir nada. La segunda
  la resolvió en 74 s. Hubo además un intento anulado por el bloqueo de la base de
  OpenCode.

Cambio de esta tanda: la repetición del arquitecto por falla de plataforma ahora también
reconoce «database is locked» y «Cannot connect to API». Se probó en el escenario de
juguete, donde una caída queda «⊘ sin medir».

## Referencia

Opus con Lightning: 10, 10 y 9 en la tanda 3 (v4), y 10, 10 y 10 en la tanda 4 (brazo de
la fase 2). Mediana 10.

## Predicciones

- **TAU:** mediana 9 o más. Con v5 ya no puede recortar el contrato, que fue lo que le
  costó la ola 1 de la tanda 3.
- **TAM:** mediana entre 7 y 9. Sigue mal las instrucciones, como mostró la primera prueba.
- **TAS:** mediana de 8 o menos. Es 4 veces más chico que Ultra.
- **Al menos un modelo abierto** llega a mediana 9 o más.

## Regla de decisión

Un modelo abierto puede reemplazar a Opus como arquitecto del método si cumple las tres
condiciones:

- mediana de 9 o más;
- a lo sumo una ola con alguna tarea «⊘ sin medir»;
- ninguna ola con 6/10 o menos.

Si cumplen varios, gana el más chico.
