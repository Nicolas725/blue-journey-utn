import { useEffect, useState } from 'react'

import { fetchMcpEnabled } from './api'

const REFRESH_MS = 10_000

/** Dice si el agente puede trabajar. Es solo un indicador: no apaga nada ni deshabilita otros controles. */
export function AgentStatus() {
  // `null` hasta la primera respuesta.
  const [enabled, setEnabled] = useState<boolean | null>(null)

  useEffect(() => {
    // Si ni la API contesta, el agente tampoco está disponible.
    const refresh = () => fetchMcpEnabled().then(setEnabled, () => setEnabled(false))
    refresh()
    const timer = setInterval(refresh, REFRESH_MS)
    return () => clearInterval(timer)
  }, [])

  return (
    <div role="status" className="text-xs font-semibold whitespace-nowrap">
      {enabled !== null && (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 before:size-2 before:rounded-full before:bg-current ${
            enabled ? 'bg-[#e3f6ea] text-[#17663a]' : 'bg-[#fde5e5] text-[#a11b1b]'
          }`}
        >
          {enabled ? 'Agente encendido' : 'Agente apagado · solo lectura'}
        </span>
      )}
    </div>
  )
}
