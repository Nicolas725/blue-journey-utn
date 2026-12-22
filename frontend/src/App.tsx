import { useState } from 'react'

import { AgentStatus } from './AgentStatus'
import { fetchListeners } from './api'
import { ListenerSelector } from './ListenerSelector'
import { ListenerWorkspace } from './ListenerWorkspace'
import { LoadError } from './LoadError'
import { useAgentStatus } from './useAgentStatus'
import { useLoaded } from './useLoaded'
import { ViewTabs, type View } from './ViewTabs'

export function App() {
  const { data, failed, reload } = useLoaded(fetchListeners)
  const listeners = data ?? []
  const [listenerId, setListenerId] = useState<string | null>(null)
  const listener = listeners.find(({ id }) => id === listenerId)

  const agentStatus = useAgentStatus()
  const [view, setView] = useState<View>('catalog')
  const [openAlbumId, setOpenAlbumId] = useState<string | null>(null)
  const closeAlbum = () => setOpenAlbumId(null)
  const [awaitingDecision, setAwaitingDecision] = useState(false)

  function goTo(nextView: View) {
    setView(nextView)
    closeAlbum()
  }

  return (
    <div className="flex min-h-screen flex-col">
      {/* Queda por encima del fondo de una Propuesta: el Selector de Oyente siempre se puede usar. Las pestañas, no. */}
      <header className="relative z-50 flex items-center justify-between gap-4 bg-navy px-5 py-2.5 text-white">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <span className="text-lg font-extrabold tracking-wide">Blue Journey</span>
          {listener && <ViewTabs view={view} inert={awaitingDecision} onSelect={goTo} />}
        </div>
        <div className="flex flex-wrap items-center justify-end gap-x-4 gap-y-2">
          <AgentStatus enabled={agentStatus.enabled} />
          <ListenerSelector listeners={listeners} selectedId={listenerId} onSelect={setListenerId} />
        </div>
      </header>
      <main className="flex-1 px-6 py-5">
        {failed ? (
          <LoadError
            message="No pudimos cargar los Oyentes. Fijate que la API esté levantada y probá de nuevo."
            onRetry={reload}
          />
        ) : listener ? (
          <>
            <h1 className="text-xl font-bold">Hola, {listener.display_name}</h1>
            <p className="mt-1 text-muted">Estás explorando jazz y blues con tu propia Biblioteca personal.</p>
            <div className="mt-5">
              <ListenerWorkspace
                key={listener.id}
                listenerId={listener.id}
                view={view}
                openAlbumId={openAlbumId}
                onOpenAlbum={setOpenAlbumId}
                onCloseAlbum={closeAlbum}
                onGoTo={goTo}
                onMcpDisabled={agentStatus.refresh}
                onAwaitingDecision={setAwaitingDecision}
              />
            </div>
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
