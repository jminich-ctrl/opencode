# T02 — una-verdad: los demás documentos dicen lo mismo que METODO.md

**Estado:** pendiente
**Depende de:** T01
**Archivos que podés tocar:** HUMANO.md, PIPELINE.md, AGENTS.md, plantillas/AGENTS.md, EMPEZAR.md, LEEME.md, README.md, experimentos/README.md
**Prohibido tocar:** METODO.md, scripts/, pruebas/, plantillas/gate.sh

## Objetivo

Que ningún documento contradiga a METODO.md sobre quién escribe los tests, qué corre y qué hace un ⊘.

## Contrato

- [C1] HUMANO.md:187 y :245, PIPELINE.md:138 y AGENTS.md:82 dicen que los tests de aceptación los escribe el arquitecto (brazo TA), y remiten a METODO.md §P2 en vez de repetir el flujo.
- [C2] AGENTS.md y plantillas/AGENTS.md: «Antes de decir que terminaste» nombra el comando que existe (`bash scripts/gate.sh` vale sólo dentro de un proyecto; en la raíz del método no hay gate) y la regla 14 dice lo que el gate busca hoy (`TODO`; `FIXME` no).
- [C3] EMPEZAR.md:198 deja de decir que el gate no detecta un test que pasa con el código viejo (lo detecta el paso 4, `plantillas/gate.sh:912`).
- [C4] experimentos/README.md: el paso 4 corre la clase de la tarea, no la suite entera (corregir :88-90); la sección «Pendientes… al 2026-11-21» se marca como histórica.
- [C5] LEEME.md:41 y README.md: TA figura como el método medido; ambos nombran `correr-todo.sh` como punto de entrada.

## Criterio de terminado

- [ ] Cada [C*] tiene su línea cambiada, citada en el resumen con archivo:línea.
- [ ] `python3 -m pytest -q pruebas/` verde.
