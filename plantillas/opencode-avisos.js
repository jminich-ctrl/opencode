// Avisos de la corrida dentro de OpenCode. Lo carga la config que genera `scripts/metodo`.
//
// OpenCode no tiene cron: el agente sólo trabaja mientras se le habla. La corrida (planificar o
// correr) va dejando sus hitos en `.metodo/avisos.log`. Este plugin mira ese archivo cada
// METODO_AVISOS_SEG segundos (20 por omisión) mientras OpenCode está abierto, y por cada línea
// nueva:
//   · muestra un cartel en la TUI, en rojo si el hito es un ✗;
//   · si la conversación está quieta, le pasa el aviso al agente «metodo» para que lo cuente.
//     Nunca mientras el agente está contestando: el aviso espera a que la sesión quede libre.
//     METODO_AVISOS_AL_AGENTE=0 deja sólo los carteles.
// Lo que ya estaba en el archivo al abrir no se avisa: eso lo cuenta `metodo estado`.
import fs from "node:fs"
import path from "node:path"

export const AvisosDelMetodo = async ({ client, directory }) => {
  const archivo = path.join(directory, ".metodo", "avisos.log")
  const tamano = () => { try { return fs.statSync(archivo).size } catch { return 0 } }
  let leido = tamano()
  let sesion = null
  let quieta = false
  const pendientes = []

  const leerNuevas = () => {
    const t = tamano()
    if (t < leido) leido = 0                       // el archivo se recreó
    if (t === leido) return []
    const fd = fs.openSync(archivo, "r")
    try {
      const buf = Buffer.alloc(t - leido)
      fs.readSync(fd, buf, 0, buf.length, leido)
      const texto = buf.toString("utf8")
      const corte = texto.lastIndexOf("\n")        // sólo líneas completas
      if (corte < 0) return []
      leido += Buffer.byteLength(texto.slice(0, corte + 1))
      return texto.slice(0, corte).split("\n").filter(Boolean)
    } finally { fs.closeSync(fd) }
  }

  const pasarAlAgente = async () => {
    if (process.env.METODO_AVISOS_AL_AGENTE === "0" || !sesion || !quieta || !pendientes.length) return
    const lineas = pendientes.splice(0)
    quieta = false
    try {
      await client.session.promptAsync({
        path: { id: sesion },
        body: {
          agent: "metodo",
          parts: [{ type: "text", text:
            "[aviso automático de la corrida, no lo escribió el usuario]\n" + lineas.join("\n") +
            "\n\nContale al usuario en una o dos líneas qué significa. Si es un rojo o terminó, " +
            "corré `metodo estado` antes de explicarlo. No lances nada nuevo sin preguntarle." }],
        },
      })
    } catch { pendientes.unshift(...lineas); quieta = true }
  }

  const revisar = async () => {
    let nuevas
    try { nuevas = leerNuevas() } catch { return }
    for (const l of nuevas) {
      try {
        await client.tui.showToast({ body: {
          title: "método", message: l.slice(0, 300),
          variant: l.includes("✗") || l.includes("error") ? "error" : "info",
        } })
      } catch { /* sin TUI (opencode run): el aviso igual queda para el agente */ }
      pendientes.push(l)
    }
    await pasarAlAgente()
  }

  const seg = Number(process.env.METODO_AVISOS_SEG || 20)
  const reloj = setInterval(() => { revisar() }, Math.max(5, seg) * 1000)
  reloj.unref?.()

  return {
    event: async ({ event }) => {
      const p = event?.properties || {}
      const id = p.sessionID || p.info?.sessionID
      if (event?.type === "session.idle" && id) { sesion = id; quieta = true; await pasarAlAgente() }
      else if (event?.type === "session.status" && id) {
        sesion = id
        quieta = p.status?.type === "idle"
        if (quieta) await pasarAlAgente()
      }
    },
    "chat.message": async ({ sessionID }) => { if (sessionID) { sesion = sessionID; quieta = false } },
    dispose: async () => clearInterval(reloj),
  }
}
