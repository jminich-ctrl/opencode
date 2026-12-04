# Pre-registro — piloto autónomo 4: Luna de arquitecto

Escrito antes de lanzar. Viene de la decisión del dueño del repo («el arquitecto por
API») y de encontrar la clave de OpenAI que el método ya cargaba. Los pilotos 2 y 3 usaron
modelos gratuitos porque creí que no había clave, y no era así.

## Diseño

- Proyecto: copia nueva de `catalogo` en `d08764f`, en
  `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-4-20261203/catalogo`.
- Arquitecto: `MODELO=openai/gpt-6-luna`, con el papel `arquitecto` de la config. Es el
  modelo que hizo de arquitecto en el cierre asistido del handoff.
- Tester y ejecutor: `colabhive/f5d76140` (Qwen3-Coder-30B), sin cambios.
- Método: el commit que contiene este archivo, con T20, T21 y T22.
- Presupuesto por omisión. Una sola corrida, sin relanzar. Si G0 sale rojo, termina ahí.
- Criterio de cierre: el mismo de los pilotos anteriores (plan válido, todo integrado,
  gate del tronco verde con la reservada, 6 de 6 por HTTP), sin edición humana.

## Predicción

G0 verde: 75 %. En el handoff, Luna ya propuso una descomposición que pasó G0 con
arreglos humanos, y T22 quita uno de los rojos que G0 detectó entonces (el documento
huérfano). Cierre autónomo completo: 20 %. El cuello esperado es la capa de rutas con
Qwen, que en el piloto anterior quedó en rojo en T05b y no cerró ninguna ruta sola.

## Resultado

Pendiente.
