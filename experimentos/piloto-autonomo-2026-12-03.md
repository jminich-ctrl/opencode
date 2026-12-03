# Pre-registro — piloto autónomo del catálogo, 2026-12-03

Escrito y commiteado **antes** de lanzar la corrida. El resultado va en un commit
posterior, en este mismo archivo, debajo de «Resultado». Si el resultado contradice
la predicción, se publica igual.

## Pregunta

¿El método lleva el encargo del catálogo de G0 a G3 sin que una persona edite
prompts, contratos, código ni tests, con modelos chicos de ColabHive en todos los
roles?

## Punto de partida

- Proyecto: copia del checkout `arquitecto-api-gj8z_88p/catalogo` en el commit
  `d08764f` («Fijar la aceptación HTTP antes de convocar al arquitecto»). Tiene
  T01–T04 hechas (publicar y listar con SQLite) y el encargo con seis requisitos y
  sus pruebas de uso HTTP congeladas en `0cf5751` y `d08764f`. No tiene búsqueda,
  categoría, catálogo ni ficha: eso es lo que se evalúa.
- Directorio: `/Users/jose/prueba-clasificados-metodo/piloto-autonomo-20261203/`.
- Método: el commit de `metodo-agentes` que contiene este archivo.
- Suite reservada: `/Users/jose/prueba-clasificados-metodo/reservados-catalogo-respaldo`,
  fuera del repo del proyecto.

## Roles y modelos

Los de `~/.config/opencode/opencode.json`, sin tocar:

| Rol | Modelo |
|---|---|
| arquitecto (plan y replanificación) | `colabhive/1af07b1f-5832-4451-a61c-76d1fe43115a` |
| tester (escribe los tests) | `colabhive/f5d76140-5b4d-41c0-88da-dad6d11f341a` |
| ejecutor (implementa) | `colabhive/f5d76140-5b4d-41c0-88da-dad6d11f341a` |

**Desvío respecto del handoff:** el piloto anterior usó `openai/gpt-6-luna` como
arquitecto. Esta sesión no tiene credenciales de ese proveedor (`opencode auth list`:
0 credenciales; `opencode models` lista sólo ColabHive y los gratuitos de OpenCode).
Así que esta corrida mide otra cosa: autonomía con **todos** los roles en modelos
chicos propios, que es la apuesta del método. No se compara con el cierre asistido
de Luna.

## Presupuesto

Los valores por omisión, sin cambiar: `INTENTOS=3` vueltas de G0,
`REINTENTOS_TESTS=3` por tarea al escribir tests, `REINTENTOS=2` por tarea al
implementar, `LIMITE_AGENTE=1200` s por llamada. Una sola corrida, sin relanzar.

## Comandos

```bash
export AGENTES=/Users/jose/metodo-agentes AUTONOMO_LOCAL=1 PYTHONDONTWRITEBYTECODE=1
export RESERVADOS=/Users/jose/prueba-clasificados-metodo/reservados-catalogo-respaldo
cd /Users/jose/prueba-clasificados-metodo/piloto-autonomo-20261203/catalogo
bash "$AGENTES/scripts/planificar.sh"      > ../g0.log 2>&1
bash "$AGENTES/scripts/correr-todo.sh"     > ../ejecucion.log 2>&1
```

Si `planificar.sh` sale distinto de cero, la corrida termina ahí: no se relanza.

## Criterio de cierre

Autónomo **sí** sólo si se cumplen las cuatro cosas, sin edición humana intermedia:

1. G0: plan válido en forma, coherencia y cobertura.
2. Todas las tareas nuevas integradas en el tronco.
3. Gate del tronco verde, con su suite reservada.
4. `verificar-encargo.py --exigir`: 6 de 6 requisitos por HTTP.

## Qué se registra por separado

Cada rojo se atribuye a una de estas causas, con el log que la sostiene:
error de herramienta o de plataforma; rojo del plan (G0); rojo del autor de tests;
rojo del ejecutor; defecto del método.

## Predicción

Que **no** cierra autónomo. Lo más probable es que se corte en G0 o al escribir los
tests de rutas. Motivos registrados antes de correr: el arquitecto `1af07b1f` tuvo
corridas de 1200 s sin escribir (`HANDOFF.md` §4); en el piloto anterior, Qwen
(`f5d76140`) quedó rojo en T05b y nunca cerró una ruta; la capa de rutas no cerró
ninguna tarea en `ejemplo-clasificados` (0 de 6 intentadas). Probabilidad que le
asigno a un cierre autónomo completo: 10 %.

## Resultado

Pendiente: se escribe al terminar la corrida.
