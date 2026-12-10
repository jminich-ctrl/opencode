# Pre-registro, tanda 4 de TA: ¿el salto de la tanda 3 es del brazo o del ejecutor?

Escrito el 2026-12-09, antes de correr.

## Pregunta

Entre la fase 2 y la tanda 3, el brazo TA con Opus como arquitecto pasó de una mediana de 7
(rango 5–7) a 10 (10/10/9). En el medio cambiaron dos cosas a la vez:

- **El brazo:** la versión v4, que corrige tests viejos obsoletos, restringe la referencia
  a los archivos de la tarea y le avisa al arquitecto que el implementador sigue sus
  decisiones.
- **El ejecutor:** Nemotron 3.5 Lightning en NVIDIA, en lugar de Qwen3-Coder-30B en
  ColabHive.

Esta tanda deja fijo el ejecutor y vuelve al brazo de la fase 2.

## Diseño

- **TAV:** el brazo TA congelado de la fase 2 (`ta_brazo.sh`, `ta_implementar.sh` y
  `ta_extraer_fallas.py` del commit `0c7c5ea`). Arquitecto Opus y ejecutor Lightning, con
  la misma config que en la tanda 3 (`tanda3-20261208/config/ejecutor-nvidia.json`).
- **Detección de fallas de plataforma:** el `_plataforma.sh` actual, porque el de la fase 2
  no reconoce los cortes de NVIDIA. Sólo afecta qué intentos se repiten, no lo que se le
  pide al agente.
- **Corrida:** k=3, las tres olas en paralelo, desde la misma base (`fase2-20261206/base`,
  rama `fase2`) y con el mismo juez reservado.
- **Comparación:** contra TA2 de la tanda 3 (10/10/9), que usó el mismo ejecutor.
- **Carpeta:** `prueba-clasificados-metodo/tanda4-20261209/`.

## Predicciones

- **Mediana de TAV:** entre 7 y 8, por debajo de la de TA2.
- **T06a falla en al menos 2 de 3 olas:** el brazo viejo no deja corregir el test de T03
  que fija `<li>`.
- **T08b no se integra en al menos 2 de 3 olas.**

## Regla de decisión

- **Mediana de TAV de 9 o más:** el salto es del ejecutor. Los arreglos del brazo no hacen
  falta para Lightning, aunque se quedan porque no empeoran nada.
- **Mediana de TAV de 8 o menos:** los arreglos del brazo explican al menos una parte del
  salto.

## Durante la corrida (2026-12-10 11:20)

**La Mac se durmió de noche.**

- Los topes de tiempo, hechos con `alarm`, no corren mientras duerme. Hubo procesos de
  1h50 con un tope de 30 min, y la ola 1 tardó 8,5 h.
- Desde las 11:20, `caffeinate` la mantiene despierta hasta que termine la tanda.

**Hubo 3 intentos del ejecutor cortados por falta de red** («Cannot connect to API»):

- ola2 T07b, intento 2;
- ola2 T08b, intento 1;
- ola3 T07a, intento 3.

El `_plataforma.sh` que usa esta tanda no reconoce ese error, así que los contó como
intentos rojos del modelo. Al cerrar la tanda, toda tarea que haya quedado sin integrar
con uno de esos intentos se cuenta como afectada por la plataforma, y se informa aparte.

**El `_plataforma.sh` del repo ya reconoce ese error.** Sobre los 297 logs, además de
estos 3 reclasifica uno de la tanda 3 (ola1/TAN, T06a, intento 1), en una tarea que de
todos modos se integró.

## Resultados (2026-12-10 11:25)

| ola | TAV: brazo de la fase 2, Opus y Lightning | juez |
|---|---|---|
| 1 | 7/7 tareas | **10/10** |
| 2 | 7/7 tareas | **10/10** |
| 3 | 6/7 tareas (T07a sin integrar) | **10/10** |
| **mediana** | | **10** |

Como comparación, TA2 de la tanda 3 (brazo v4, Opus y Lightning) sacó 10, 10 y 9, con
mediana 10.

**T07a de la ola 3:** falló en los intentos 1 y 2 por un test real
(`test_busqueda_antes_de_las_tarjetas_y_del_estado_vacio`). El intento 3 se cortó por la
red, así que la tarea queda «afectada por la plataforma» por un intento. Aun así el juez da
10/10: T07b, que se construye encima, completó la búsqueda que el juez mira.

**Contra las predicciones, las tres fallaron:**

- La mediana iba a quedar entre 7 y 8; dio 10.
- T06a iba a fallar en al menos 2 de 3 olas; se integró en las 3.
- T08b no iba a integrarse en al menos 2 de 3 olas; se integró en 2 de 3. En la ola 3 la
  tarea que faltó fue T07a, no T08b.

**Según la regla de decisión** (mediana de 9 o más), **el salto de la fase 2 a la tanda 3
es del ejecutor.** Con Lightning, el brazo de la fase 2 rinde igual que el v4. El cuello de
botella de la fase 2 era Qwen3-Coder-30B, y no el brazo.

**Los arreglos v4 y v5 se quedan,** porque no empeoran nada y cubren defectos que se
midieron:

- la decisión que recorta el contrato;
- la caída de la plataforma contada como «✗».

Lo que esta tanda no puede decir:

- **Si el v4 ayuda con un ejecutor más débil.** Con Qwen no se pudo medir, porque ColabHive
  está caído.
- **Por qué Lightning anda mejor que Qwen.** Puede ser el modelo, el proveedor o la
  ausencia de las caídas de ColabHive. En la fase 2, las fallas de plataforma ya se
  descontaban, así que el modelo es lo más probable, pero no está medido.
