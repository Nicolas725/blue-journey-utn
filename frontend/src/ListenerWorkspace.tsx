import { useState } from 'react'

import { AlbumDetailView } from './AlbumDetailView'
import { ApiError, fetchAlbums, fetchLibrary, sendIntent, type Album } from './api'
import { CatalogView } from './CatalogView'
import { CoWorkPanel, MAX_SELECTED, type Notice } from './CoWorkPanel'
import { LibraryView } from './LibraryView'
import { LoadError } from './LoadError'
import type { SelectedAlbum, Selection } from './SelectAlbum'
import { useLoaded } from './useLoaded'
import type { View } from './ViewTabs'

type Props = {
  listenerId: string
  view: View
  openAlbumId: string | null
  onOpenAlbum: (albumId: string) => void
  onCloseAlbum: () => void
  /** El agente rechazó un pedido porque está apagado. */
  onMcpDisabled: () => void
}

/**
 * Lo que la webapp tiene en memoria para un Oyente, compartido por todas las vistas y el panel de Co-Work.
 * Se monta con `key={listenerId}`: cambiar de Oyente descarta todo lo del anterior.
 */
export function ListenerWorkspace({
  listenerId,
  view,
  openAlbumId,
  onOpenAlbum,
  onCloseAlbum,
  onMcpDisabled,
}: Props) {
  const catalog = useLoaded(() => fetchAlbums(listenerId))
  const library = useLoaded(() => fetchLibrary(listenerId))
  const albums = catalog.data ?? []

  // La Biblioteca personal manda. La marca que trae cada álbum solo cubre mientras no haya cargado.
  const isInLibrary = (album: Album) => (library.data ? album.id in library.data : album.in_personal_library)

  const [selected, setSelected] = useState<SelectedAlbum[]>([])
  const [notice, setNotice] = useState<Notice | null>(null)
  const [working, setWorking] = useState(false)

  const isSelected = (albumId: string) => selected.some(({ id }) => id === albumId)

  function toggle({ id, title }: SelectedAlbum) {
    if (isSelected(id)) {
      setSelected(selected.filter((album) => album.id !== id))
    } else if (selected.length === MAX_SELECTED) {
      setNotice({ kind: 'info', text: `Podés seleccionar hasta ${MAX_SELECTED} álbumes por pedido.` })
      return
    } else {
      setSelected([...selected, { id, title }])
    }
    setNotice(null)
  }

  async function askAgent(humanIntent: string, maxRecommendations: number) {
    if (selected.length === 0) {
      return setNotice({ kind: 'info', text: 'Tildá al menos un álbum para que el agente sepa sobre qué trabajar.' })
    }
    if (!humanIntent.trim()) {
      return setNotice({ kind: 'info', text: 'Escribí qué querés que haga el agente con tu selección.' })
    }
    setNotice(null)
    setWorking(true)
    try {
      const response = await sendIntent(listenerId, {
        selected_ids: selected.map(({ id }) => id),
        current_view: openAlbumId ? 'album_detail' : view,
        human_intent: humanIntent,
        constraints: { max_recommendations: maxRecommendations },
      })
      setNotice({ kind: 'info', text: response.message })
    } catch (error) {
      const text =
        error instanceof ApiError ? error.message : 'No pudimos mandarle tu pedido al agente. Probá de nuevo.'
      setNotice({ kind: 'error', text })
      if (error instanceof ApiError && error.reason === 'mcp_disabled') onMcpDisabled()
    } finally {
      setWorking(false)
    }
  }

  const selection: Selection = { isSelected, onToggle: toggle }

  function currentView() {
    if (openAlbumId) {
      return (
        <AlbumDetailView
          key={openAlbumId}
          listenerId={listenerId}
          albumId={openAlbumId}
          isInLibrary={isInLibrary}
          selection={selection}
          onClose={onCloseAlbum}
        />
      )
    }

    if (view === 'catalog') {
      return catalog.failed ? (
        <LoadError message="No pudimos cargar el Catálogo. Probá de nuevo." onRetry={catalog.reload} />
      ) : (
        <CatalogView albums={albums} isInLibrary={isInLibrary} selection={selection} onOpenAlbum={onOpenAlbum} />
      )
    }

    if (view === 'personal_library') {
      return library.failed ? (
        <LoadError message="No pudimos cargar tu Biblioteca personal. Probá de nuevo." onRetry={library.reload} />
      ) : (
        <LibraryView library={library.data} albums={albums} selection={selection} onOpenAlbum={onOpenAlbum} />
      )
    }

    return (
      <section>
        <h2 className="text-lg font-bold">Recomendaciones</h2>
        <p className="mt-1 text-muted">Todavía no hay Recomendaciones.</p>
      </section>
    )
  }

  return (
    <div className="grid items-start gap-6 md:grid-cols-[minmax(0,1fr)_20rem]">
      {currentView()}
      <CoWorkPanel selected={selected} onUnselect={toggle} working={working} notice={notice} onAsk={askAgent} />
    </div>
  )
}
