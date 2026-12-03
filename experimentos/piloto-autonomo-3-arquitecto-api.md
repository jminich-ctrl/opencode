# Pre-registro — piloto autónomo 3: la misma competencia, con T22

Escrito antes de lanzar. Es el piloto 2 repetido sin cambios de diseño
(`piloto-autonomo-2-arquitecto-api.md`: candidatos, orden, regla de elección, criterio de
cierre). La única diferencia es el método: ahora incluye T22, y el padre de una tarea
partida pasa a ser aviso.

- Método: el commit que contiene este archivo.
- Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-3-20261203/`.
- Cuatro copias nuevas de `catalogo` en `d08764f`.

## Predicción

Que al menos uno deja G0 verde: 60 %. Big-pickle sólo tenía ese rojo, pero cada corrida
deliberá distinto. Que cierra autónomo completo: 15 %.

## Resultado

**Anulado por la plataforma, sin dato sobre los modelos.** Es una causa de anulación
declarada en el diseño del experimento (`preregistro-metodo-vs-arnes-minimo.md`, «Qué
invalida una corrida»).

| Candidato | Vueltas | Segundos | Qué pasó |
|---|---:|---:|---|
| `nemotron-3.5-super-vl-free` | 2 | 471 | vuelta 1: escribió un plan, con rojos del modelo (T06 y T07 cruzan capas; requisitos sin cubrir). Vuelta 2: cortada |
| `hy4-flash-free` | 1 | 378 | cortado sin pasar del encabezado |
| `deepseek-v4.1-flash-free` | 1 | 378 | ídem |
| `big-pickle` | 1 | 378 | ídem |

Al terminar, una sonda con `--print-logs` dio, para big-pickle y deepseek:
`AI_APICallError: Free usage limit reached. Free models work in OpenCode; subscribe to
OpenCode Go to keep going`. **Se agotó la cuota gratuita de OpenCode** en algún punto de
la vuelta 2 de nemotron. Los tres cortes de 378 s idénticos apuntan a una causa común, no a tres
modelos fallando. Cada uno tiene **un solo** corte por inactividad registrado; de dónde
salen los 378 s no lo verifiqué (⊘).

### Defecto del instrumento que esto expuso

Sin `--print-logs`, `opencode run` no imprime el error del proveedor. El arnés informó
«el agente no respondió: inactividad 90s», que acusa al sujeto equivocado: el proveedor
respondió con un rechazo claro, y el rechazo quedó en un log que nadie lee. Queda
anotado. No se corrige acá: tocaría cómo el método lanza cada agente.

### Qué falta para seguir

Un arquitecto por API **con cuota**: una credencial de pago (`opencode auth login`), o
la suscripción OpenCode Go. Es una decisión de gasto, y le corresponde al dueño del repo.
