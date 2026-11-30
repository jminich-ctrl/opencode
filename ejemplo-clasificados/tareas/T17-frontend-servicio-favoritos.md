# T17 — Favoritos servicio frontend

**Estado:** pendiente   ← al mergearla: `✅ hecha` (`estado.sh` lee esta línea)
**Depende de:** T16, T08
**Archivos que podés tocar:** frontend/src/services/favorites.ts
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

Implementar el cliente de API para favoritos en el frontend.

## Alcance

Entra:
- Función que llama al endpoint `/favorites/toggle`.
- Función para obtener la lista de favoritos.

No entra:
- UI ni lógica de negocio.

## Contrato

```typescript
export async function toggleFavorite(userId: number, adId: number): Promise<boolean> {
    // llama al backend y devuelve true si quedó como favorito
}
```

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `frontend/tests/test_favorites_servicio.test.ts`, clase `TestFavoritesServicioFrontend`.

## Criterio de terminado

- [ ] Funciones del servicio implementadas.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A