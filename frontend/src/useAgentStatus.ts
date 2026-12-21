import { useCallback, useEffect, useState } from 'react'

import { fetchMcpEnabled } from './api'

const REFRESH_MS = 10_000

/** Si el agente puede trabajar: pregunta al cargar, cada 10 s y cuando se llama a `refresh`. */
export function useAgentStatus() {
  // `null` hasta la primera respuesta.
  const [enabled, setEnabled] = useState<boolean | null>(null)

  // Si ni la API contesta, el agente tampoco está disponible.
  const refresh = useCallback(() => {
    fetchMcpEnabled().then(setEnabled, () => setEnabled(false))
  }, [])

  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, REFRESH_MS)
    return () => clearInterval(timer)
  }, [refresh])

  return { enabled, refresh }
}
