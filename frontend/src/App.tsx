import { useEffect, useState } from 'react'

import { AgentStatus } from './AgentStatus'
import { fetchListeners, type Listener } from './api'
import { ListenerSelector } from './ListenerSelector'

export function App() {
  const [listeners, setListeners] = useState<Listener[]>([])
  const [loadFailed, setLoadFailed] = useState(false)
  const [listenerId, setListenerId] = useState<string | null>(null)
  const listener = listeners.find(({ id }) => id === listenerId)

  function loadListeners() {
    setLoadFailed(false)
    fetchListeners().then(setListeners, () => setLoadFailed(true))
  }

  useEffect(loadListeners, [])

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between gap-4 bg-navy px-5 py-2.5 text-white">
        <span className="text-lg font-extrabold tracking-wide">Blue Journey</span>
        <div className="flex flex-wrap items-center justify-end gap-x-4 gap-y-2">
          <AgentStatus />
          <ListenerSelector listeners={listeners} selectedId={listenerId} onSelect={setListenerId} />
        </div>
      </header>
      <main className="flex-1 px-6 py-5">
        {loadFailed ? (
          <div role="alert" className="max-w-xl rounded-lg bg-[#fde5e5] px-4 py-3 text-sm text-[#7c1414]">
            <p>No pudimos cargar los Oyentes. Fijate que la API esté levantada y probá de nuevo.</p>
            <button
              type="button"
              className="mt-2 cursor-pointer rounded-md border border-current px-3 py-1 font-semibold"
              onClick={loadListeners}
            >
              Reintentar
            </button>
          </div>
        ) : listener ? (
          <>
            <h1 className="text-xl font-bold">Hola, {listener.display_name}</h1>
            <p className="mt-1 text-muted">Estás explorando jazz y blues con tu propia Biblioteca personal.</p>
          </>
        ) : (
          <>
            <h1 className="text-xl font-bold">¿Quién está explorando?</h1>
            <p className="mt-1 text-muted">
              Elegí un Oyente arriba a la derecha para empezar. No hace falta contraseña.
            </p>
          </>
        )}
      </main>
    </div>
  )
}
