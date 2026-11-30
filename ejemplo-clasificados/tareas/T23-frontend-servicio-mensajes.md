# T23 — Mensajes servicio frontend

**Estado:** pendiente   ← al mergearla: `✅ hecha` (`estado.sh` lee esta línea)
**Depende de:** T22
**Archivos que podés tocar:** frontend/src/services/messages.ts
**Prohibido tocar:** Ninguno
**Modelo:** el del agente `build` (el ejecutor, un modelo no pensante): `opencode run`

## Objetivo

Implementar el cliente de API para mensajes en el frontend.

## Alcance

Entra:
- Función `sendMessage` que llama al endpoint `/messages`.
- Función `listMessages` para obtener conversaciones.
- Función `getMessage` para detalle de mensaje.

No entra:
- UI ni lógica de negocio.

## Contrato

```typescript
export async function sendMessage(senderId: number, receiverId: number, adId: number, content: string): Promise<any> {
    // llama al backend y devuelve el mensaje creado
}
```

## Tests

> **Si te toca IMPLEMENTAR, esta sección no es trabajo tuyo.** El archivo de test ya
> existe en el repo y **no podés tocarlo** —el gate lo verifica—. Lo que sigue es para
> quien escribió los tests, y está acá sólo para que puedas leer contra qué te juzgan.

Los tests de esta tarea se escriben **antes** que la implementación, en una corrida aparte. Si te toca implementar, ya están en el repo y fallan; si te toca escribirlos, **todavía no existen y los estás creando vos**. Archivo: `frontend/tests/test_messages_servicio.test.ts`, clase `TestMessagesServicioFrontend`.

## Criterio de terminado

- [ ] Funciones del servicio implementadas.
- [ ] `bash scripts/gate.sh` en verde.

## Verificación

    bash scripts/gate.sh

## Verificación humana (si aplica)

N/A