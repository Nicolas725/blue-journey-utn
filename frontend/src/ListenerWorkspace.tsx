import { AlbumDetailView } from './AlbumDetailView'
import { fetchAlbums, fetchLibrary, type Album } from './api'
import { CatalogView } from './CatalogView'
import { LibraryView } from './LibraryView'
import { LoadError } from './LoadError'
import { useLoaded } from './useLoaded'
import type { View } from './ViewTabs'

type Props = {
  listenerId: string
  view: View
  openAlbumId: string | null
  onOpenAlbum: (albumId: string) => void
  onCloseAlbum: () => void
}

/**
 * Lo que la webapp tiene en memoria para un Oyente, compartido por todas las vistas.
 * Se monta con `key={listenerId}`: cambiar de Oyente descarta todo lo del anterior.
 */
export function ListenerWorkspace({ listenerId, view, openAlbumId, onOpenAlbum, onCloseAlbum }: Props) {
  const catalog = useLoaded(() => fetchAlbums(listenerId))
  const library = useLoaded(() => fetchLibrary(listenerId))
  const albums = catalog.data ?? []

  // La Biblioteca personal manda. La marca que trae cada álbum solo cubre mientras no haya cargado.
  const isInLibrary = (album: Album) => (library.data ? album.id in library.data : album.in_personal_library)

  if (openAlbumId) {
    return (
      <AlbumDetailView
        key={openAlbumId}
        listenerId={listenerId}
        albumId={openAlbumId}
        isInLibrary={isInLibrary}
        onClose={onCloseAlbum}
      />
    )
  }

  if (view === 'catalog') {
    return catalog.failed ? (
      <LoadError message="No pudimos cargar el Catálogo. Probá de nuevo." onRetry={catalog.reload} />
    ) : (
      <CatalogView albums={albums} isInLibrary={isInLibrary} onOpenAlbum={onOpenAlbum} />
    )
  }

  if (view === 'personal_library') {
    return library.failed ? (
      <LoadError message="No pudimos cargar tu Biblioteca personal. Probá de nuevo." onRetry={library.reload} />
    ) : (
      <LibraryView library={library.data} albums={albums} onOpenAlbum={onOpenAlbum} />
    )
  }

  return (
    <section>
      <h2 className="text-lg font-bold">Recomendaciones</h2>
      <p className="mt-1 text-muted">Todavía no hay Recomendaciones.</p>
    </section>
  )
}
