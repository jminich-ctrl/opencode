# Pre-registro: genericidad, un tercer proyecto de otro tipo

Escrito el 2026-12-12, antes de planificar nada en el proyecto nuevo.

## Pregunta

¿El método, tal como está, lleva un encargo de otro tipo desde `OBJETIVO.md` hasta un producto
que aprueba un juez independiente? Hasta hoy sólo se midió en clasificados (web) y pacman
(juego).

## El proyecto

**Gastos compartidos.** Es una herramienta de línea de comandos que persiste en JSON, calcula
reparto, saldos y liquidación, y rechaza entradas inválidas. No es web ni juego. Está en
`prueba-clasificados-metodo/genericidad-20261212/`:

- `encargo/OBJETIVO.md` es el encargo que vio el juez. Lo escribió Claude haciendo de Jose.
- `base/` es el esqueleto armado con `EMPEZAR.md` §1. Al encargo le agrega una sección «Decisiones
  cerradas» con la arquitectura (`almacen`, `cuentas`, `gastos`), que es el papel de Jose. Está
  en el commit 19c0933, y declara las capas en `scripts/_arquitectura.py`.
- `juez/juez.py` (sha256 `4a61564f76a8c29f…`) tiene 21 chequeos de caja negra. Lo escribió un
  subagente que sólo vio el encargo: no conoce el método ni sus tests, y la tarea no le dijo para
  qué era. Calibración, re-corrida por Claude:
  - referencia: 21/21;
  - directorio vacío: 0/21;
  - dos variantes rotas: 19/21 y 20/21, y cada una pierde sólo sus chequeos.

  El juez y la referencia quedan fuera del proyecto, y ningún agente del método los ve.

## Diseño

- Un brazo: **UU**. Arquitecto Nemotron 3 Ultra, ejecutor Lightning, con las configs de la tanda 3,
  igual que la tanda 9.
- k = 3 olas, cada una sobre un clon limpio de `base/`. Tres pasos:
  1. `planificar.sh`, del encargo al plan, con el G0 adversarial. Enmienda del 2026-12-13,
     antes de la primera ola válida: todo NVIDIA, a pedido de Jose. El objetor es Kimi K3.1 Pro,
     llamado por la API con `objetor-kimi.sh`. En `g0-adversarial-20261211` midió igual que
     Codex: marcó el defecto 3 de 3 veces y los controles 0 de 3. Un primer lanzamiento salió
     anulado en 0 s: la base no versionaba `tareas/`. Quedó en `anuladas-20261212/`.
  2. `correr-todo.sh`, el pipeline unificado.
  3. El juez, sobre la rama `main` del proyecto.
- El método congelado es el mismo commit que la tanda 9.
- Corre **después** de la tanda 9, para no sumar carga a NVIDIA mientras corren sus dos brazos.

## Predicciones

1. `planificar.sh` deja un plan que valida en al menos 2 de las 3 olas.
2. En al menos 1 ola el pipeline integra todas las tareas del plan.
3. La mediana del juez es al menos 11/21.

## Regla de decisión

- **Mediana de al menos 15/21:** el método es genérico para este tipo de proyecto (CLI con
  persistencia), sin cambios. Se dice así, con la reserva de que es un solo proyecto.
- **Entre 8 y 14:** genericidad parcial. Cada detención se clasifica:
  - (a) defecto del método que el dominio nuevo destapa;
  - (b) defecto del plan;
  - (c) el modelo no lo resolvió.

  El arreglo va a la clase con más detenciones.
- **Menos de 8:** no es genérico hoy. Se dice dónde se cae, con la misma clasificación.
- Una ola con más de una tarea ⊘ por la plataforma no cuenta y se repite.
- **No se cambia el método durante las 3 olas.** Si aparece un defecto (a), se anota, se arregla
  después y se re-mide aparte.

## Lo que esto no puede decir

Que sea genérico para otros stacks: es Python, como los otros dos. Que lo sea para proyectos
grandes: éste tiene tres módulos.
