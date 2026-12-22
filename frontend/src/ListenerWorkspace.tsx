import { useEffect, useRef, useState } from 'react'

import { AlbumDetailView } from './AlbumDetailView'
import { ApiError, fetchAlbums, fetchLibrary, sendDecision, sendIntent, type Album, type Proposal } from './api'
import { CatalogView } from './CatalogView'
import { CoWorkPanel, MAX_SELECTED, type Notice } from './CoWorkPanel'
import { addedAlbumIds, patchLibrary } from './libraryPatch'
import { LibraryView } from './LibraryView'
import { LoadError } from './LoadError'
import { ProposalDialog } from './ProposalDialog'
import { RecommendationsView, type LatestRecommendations } from './RecommendationsView'
import type { SelectedAlbum, Selection } from './SelectAlbum'
import { useLoaded } from './useLoaded'
import type { View } from './ViewTabs'

const titles = new Intl.ListFormat('es')

type Props = {
  listenerId: string
  view: View
  openAlbumId: string | null
  onOpenAlbum: (albumId: string) => void
  onCloseAlbum: () => void
  onGoTo: (view: View) => void
  /** El agente rechazó un pedido porque está apagado. */
  onMcpDisabled: () => void
  /** Se abrió o se cerró una Propuesta. También se cierra al cambiar de Oyente. */
  onAwaitingDecision: (awaiting: boolean) => void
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
  onGoTo,
  onMcpDisabled,
  onAwaitingDecision,
}: Props) {
  const catalog = useLoaded(() => fetchAlbums(listenerId))
  const library = useLoaded(() => fetchLibrary(listenerId))
  const albums = catalog.data ?? []

  // La Biblioteca personal manda. La marca que trae cada álbum solo cubre mientras no haya cargado.
  const isInLoadedLibrary = (albumId: string) => (library.data ? albumId in library.data : null)
  const isInLibrary = ({ id, in_personal_library }: Album) => isInLoadedLibrary(id) ?? in_personal_library

  const [selected, setSelected] = useState<SelectedAlbum[]>([])
  const [notice, setNotice] = useState<Notice | null>(null)
  const [working, setWorking] = useState<string | null>(null)
  const [recommendations, setRecommendations] = useState<LatestRecommendations | null>(null)

  // Mientras hay una Propuesta, el modal está abierto.
  const [proposal, setProposal] = useState<Proposal | null>(null)
  const awaitingDecision = proposal !== null
  useEffect(() => {
    onAwaitingDecision(awaitingDecision)
    return () => onAwaitingDecision(false)
  }, [awaitingDecision, onAwaitingDecision])
  const [deciding, setDeciding] = useState(false)
  const [decisionError, setDecisionError] = useState<string | null>(null)

  // Si se cambia de Oyente mientras el agente trabaja, la respuesta tardía no le mueve la vista al nuevo.
  const mounted = useRef(false)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  const currentViewName = openAlbumId ? 'album_detail' : view

  // Los álbumes de la última alta aprobada, que Mi Biblioteca resalta como «Nuevo» hasta que el Oyente sale de ahí.
  const [newAlbumIds, setNewAlbumIds] = useState<string[]>([])
  if (newAlbumIds.length > 0 && currentViewName !== 'personal_library') setNewAlbumIds([])

  const selectedInLibrary = selected.filter(
    ({ id }) => isInLoadedLibrary(id) ?? albums.some((album) => album.id === id && album.in_personal_library),
  ).length
  // En qué vistas va cada botón: las mismas donde el router acepta su pedido. En la ficha van los dos.
  const addable = currentViewName === 'personal_library' ? 0 : selected.length - selectedInLibrary
  const removable = ['personal_library', 'album_detail'].includes(currentViewName) ? selectedInLibrary : 0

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
    setWorking(humanIntent)
    try {
      const response = await sendIntent(listenerId, {
        selected_ids: selected.map(({ id }) => id),
        current_view: currentViewName,
        human_intent: humanIntent,
        constraints: { max_recommendations: maxRecommendations },
      })
      if (response.response_type === 'recommendations') {
        setRecommendations({ humanIntent: humanIntent.trim(), selected, recommendations: response.recommendations })
        setSelected([])
        if (mounted.current) {
          onGoTo('recommendations')
          // El pedido pudo hacerse desde el final del Catálogo.
          window.scrollTo(0, 0)
        }
      } else if (response.response_type === 'proposal') {
        setDecisionError(null)
        setProposal(response.proposal)
      } else {
        setNotice({ kind: 'info', text: response.message })
      }
    } catch (error) {
      const text =
        error instanceof ApiError ? error.message : 'No pudimos mandarle tu pedido al agente. Probá de nuevo.'
      setNotice({ kind: 'error', text })
      if (error instanceof ApiError && error.reason === 'mcp_disabled') onMcpDisabled()
    } finally {
      setWorking(null)
    }
  }

  async function decide({ proposal_id, diffs }: Proposal, approved: boolean) {
    // Al reintentar, el error anterior sigue a la vista: hasta que vuelva la respuesta no se sabe nada nuevo.
    setDeciding(true)
    try {
      const resolution = await sendDecision(listenerId, proposal_id, approved)
      closeProposal()
      if (resolution.status === 'COMMITTED' && mounted.current) {
        library.update((current) => patchLibrary(current, resolution.json_patch))
        const added = addedAlbumIds(resolution.json_patch)
        // Una baja no les saca la marca a los que se acaban de agregar.
        if (added.length > 0) setNewAlbumIds(added)
        const removed = diffs.filter(({ proposed_value }) => !proposed_value).map(({ album }) => album.title)
        if (removed.length > 0) {
          setNotice({ kind: 'info', text: `Quitaste ${titles.format(removed)} de tu Biblioteca personal.` })
        }
        onGoTo('personal_library')
      }
    } catch (error) {
      const text = error instanceof ApiError ? error.message : 'No pudimos confirmar tu decisión. Probá de nuevo.'
      const reason = error instanceof ApiError ? error.reason : null
      if (reason === 'proposal_already_resolved' || reason === 'unknown_proposal') {
        // Ya no hay nada que decidir. Pudo resolverse en otra pestaña del navegador, y haber cambiado la Biblioteca.
        closeProposal()
        library.reload()
        setNotice({ kind: 'error', text })
      } else {
        setDecisionError(text)
        // La Biblioteca cambió en otro lado: la que está en memoria quedó vieja.
        if (reason === 'patch_conflict') library.reload()
      }
      if (reason === 'mcp_disabled') onMcpDisabled()
    } finally {
      setDeciding(false)
    }
  }

  function closeProposal() {
    setProposal(null)
    setSelected([])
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
        <LibraryView
          library={library.data}
          albums={albums}
          newAlbumIds={newAlbumIds}
          selection={selection}
          onOpenAlbum={onOpenAlbum}
        />
      )
    }

    return (
      <RecommendationsView
        latest={recommendations}
        albums={albums}
        isInLibrary={isInLibrary}
        selection={selection}
        onOpenAlbum={onOpenAlbum}
      />
    )
  }

  return (
    <>
      {/* Con una Propuesta abierta, lo de atrás no recibe clics ni foco. */}
      <div inert={awaitingDecision} className="grid items-start gap-6 md:grid-cols-[minmax(0,1fr)_20rem]">
        {currentView()}
        <CoWorkPanel
          selected={selected}
          onUnselect={toggle}
          addable={addable}
          removable={removable}
          working={working}
          notice={notice}
          onAsk={askAgent}
        />
      </div>
      {proposal && (
        <ProposalDialog
          proposal={proposal}
          deciding={deciding}
          error={decisionError}
          onDecide={(approved) => decide(proposal, approved)}
        />
      )}
    </>
  )
}
