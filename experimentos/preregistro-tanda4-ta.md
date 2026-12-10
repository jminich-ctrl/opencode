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
