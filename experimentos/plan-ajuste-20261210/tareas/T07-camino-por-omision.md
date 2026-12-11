# T07 — ta-en-scripts y poda: el camino por omisión usa ta-tarea.sh; escribir-tests.sh desenchufado

**Estado:** pendiente
**Depende de:** T06
**Archivos que podés tocar:** scripts/correr-todo.sh, scripts/correr-plan.sh, scripts/_comun.sh
**Prohibido tocar:** plantillas/, experimentos/, scripts/escribir-tests.sh

## Objetivo

Que `correr-todo.sh` corra el método medido sin que nadie tenga que saber que existe otro.

## Contrato

- [C1] Por omisión, la etapa que hoy llama a `escribir-tests.sh` + `correr-tarea.sh` llama a `ta-tarea.sh` sobre el proyecto.
- [C2] `METODO_TESTS=autor-chico` vuelve al camino viejo, sin cambios, para poder reproducir mediciones.
- [C3] `escribir-tests.sh` y sus auxiliares no se borran ni se mueven (los usan el gate y coherencia).
- [C4] La salida de `correr-todo.sh` dice en su primera línea qué camino corre («tests: arquitecto (TA)» o «tests: autor chico»).

## Tests

Archivo: `pruebas/test_camino_por_omision.py`, clase `TestCaminoPorOmision`: con `ta-tarea.sh` y `escribir-tests.sh` reemplazados por falsos que dejan una marca, sin variable corre el primero; con `METODO_TESTS=autor-chico`, el segundo.

## Criterio de terminado

- [ ] Los dos casos verdes; `python3 -m pytest -q pruebas/` verde (los tests viejos del camino del autor chico corren con `METODO_TESTS=autor-chico`; si hay que agregarles la variable, se dice).
