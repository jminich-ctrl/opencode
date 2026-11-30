# T11 — Editar propios avisos

**Estado:** pendiente   ← al mergearla: `✅ hecha` (`estado.sh` lee esta línea)
**Depende de:** T05c, T08
**Archivos que podés tocar:** frontend/src/pages/EditAd.jsx, frontend/src/services/ads.ts, frontend/src/App.jsx
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`, que usa el runner, no puede elegir un subagente

## Objetivo

Permitir a los usuarios editar sus propios anuncios desde el frontend.

## Alcance

Entra:
- Página React para editar anuncio.
- Servicio frontend que llama al endpoint de actualización.
- Validaciones básicas de formulario.

No entra:
- Cambios de esquema de base de datos.

## Contrato

```typescript
export async function updateAd(adId: number, data: Partial<Ad>): Promise<Ad> {
    // Llama al backend para actualizar y devuelve el anuncio actualizado.
}
```

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `frontend/tests/test_edit_ad_frontend.test.ts`, clase `TestEditAdFrontend`.

## Criterio de terminado

- [ ] Página EditAd.jsx implementada.
- [ ] Servicio `updateAd` funciona.
- [ ] UI muestra cambios y errores.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A
