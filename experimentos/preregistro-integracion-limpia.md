# Preregistro: veredicto de integración en checkout limpio

**Hipótesis.** Si la suite integrada se juzga desde un checkout limpio del tronco, el veredicto no dependerá de archivos ignorados que quedaron en el árbol principal.

**Par discriminante.** En un proyecto mínimo con unittest, una implementación defectuosa sólo pasa porque existe un archivo ignorado en el árbol sucio; la implementación correcta no depende de ese archivo. La suite debe dar resultados distintos en el brazo defectuoso (sucio pasa, limpio falla) e iguales en el control correcto (ambos pasan).

**Brazo nulo.** `scripts/integrar.sh` actual, que compara la suite ejecutada sobre `$BASE` antes y después del merge. Se conserva también el caso de proyecto sin residuos: su resultado de integración debe coincidir con el actual.

**Regla de decisión.** Adoptar el veredicto limpio si rechaza la omisión aunque el árbol sucio pase, mantiene verde el control correcto y no cambia el resultado del proyecto sin residuos. Cuando sucio y limpio discrepen, el mensaje debe distinguirlos; nombrará el residuo candidato si se puede identificar sin atribuir causalidad no probada. Cualquier rojo nuevo en el control invalida el cambio.
