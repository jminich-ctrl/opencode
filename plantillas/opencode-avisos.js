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
//
// La sesión destino es la del agente «metodo» que el usuario está usando: la última que recibió
// un mensaje para ese agente. Los subagentes (la herramienta `task`) y las sesiones internas
// también emiten «idle», y antes cualquiera de ellas se quedaba con el aviso (revisión G2, Qwen).
import fs from "node:fs"
import path from "node:path"

const TOPE_LINEAS = 20

export const AvisosDelMetodo = async ({ client, directory }) => {
  const archivo = path.join(directory, ".metodo", "avisos.log")
  const alAgente = process.env.METODO_AVISOS_AL_AGENTE !== "0"
  const estado = () => { try { return fs.statSync(archivo) } catch { return null } }
  const inicial = estado()
  let leido = inicial ? inicial.size : 0
  let inodo = inicial ? inicial.ino : null
  let sesion = null
  let quieta = false
  let pendientes = []

  const leerNuevas = () => {
    let fd
    try { fd = fs.openSync(archivo, "r") } catch { return [] }
    try {
      const st = fs.fstatSync(fd)                  // el tamaño del archivo que se abrió, no de otro
      if (st.ino !== inodo || st.size < leido) { inodo = st.ino; leido = 0 }  // se recreó
      if (st.size === leido) return []
      const buf = Buffer.alloc(st.size - leido)
      const n = fs.readSync(fd, buf, 0, buf.length, leido)
      const datos = buf.subarray(0, n)
      const corte = datos.lastIndexOf(0x0a)       // sólo líneas completas, cortadas por BYTES:
      if (corte < 0) return []                     // medir el texto decodificado corre el offset
      leido += corte + 1                           // con cualquier byte que no sea UTF-8
      return datos.subarray(0, corte).toString("utf8").split("\n").filter(Boolean)
    } finally { fs.closeSync(fd) }
  }

  const pasarAlAgente = async () => {
    if (!alAgente || !sesion || !quieta || !pendientes.length) return
    let lineas = pendientes
    pendientes = []
    if (lineas.length > TOPE_LINEAS) {
      lineas = [`(…y ${lineas.length - TOPE_LINEAS} aviso(s) anteriores: metodo estado los resume)`,
                ...lineas.slice(-TOPE_LINEAS)]
    }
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
    } catch {
      // Se reencola, pero la sesión NO se da por quieta: puede haber fallado justamente porque
      // el usuario escribió. El próximo intento sale del próximo «idle» real, no del reloj.
      pendientes = lineas.concat(pendientes).slice(-TOPE_LINEAS * 2)
    }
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
      if (alAgente) pendientes.push(l)
    }
    await pasarAlAgente()
  }

  const n = Number(process.env.METODO_AVISOS_SEG)
  const seg = Number.isFinite(n) && n > 0 ? Math.max(5, n) : 20
  const reloj = setInterval(() => { revisar() }, seg * 1000)
  reloj.unref?.()

  return {
    event: async ({ event }) => {
      const p = event?.properties || {}
      const id = p.sessionID || p.info?.sessionID
      if (!id || id !== sesion) return              // sólo la sesión del agente «metodo»
      if (event?.type === "session.idle") { quieta = true; await pasarAlAgente() }
      else if (event?.type === "session.status") {
        quieta = p.status?.type === "idle"
        if (quieta) await pasarAlAgente()
      }
    },
    "chat.message": async ({ sessionID, agent }) => {
      if (!sessionID || (agent && agent !== "metodo")) return
      sesion = sessionID
      quieta = false
    },
    dispose: async () => clearInterval(reloj),
  }
}
