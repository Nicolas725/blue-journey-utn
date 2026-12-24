import { useEffect, useRef } from 'react'

import { AlbumCover } from './AlbumCover'
import { fetchAlbum, type Album, type AlbumDetail } from './api'
import { InLibraryBadge } from './InLibraryBadge'
import { LoadError } from './LoadError'
import { SelectAlbum, type Selection } from './SelectAlbum'
import { useLoaded } from './useLoaded'

type Props = {
  listenerId: string
  albumId: string
  isInLibrary: (album: Album) => boolean
  selection: Selection
  onClose: () => void
}

/** La ficha de un álbum. Se monta con `key={albumId}`. */
export function AlbumDetailView({ listenerId, albumId, isInLibrary, selection, onClose }: Props) {
  const { data: album, failed, reload } = useLoaded(() => fetchAlbum(listenerId, albumId))
  const closeButton = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    closeButton.current?.focus()
  }, [])

  return (
    <div className="max-w-3xl">
      {/* Con el foco acá, la página sube hasta la ficha y se la puede cerrar con el teclado. */}
      <button
        ref={closeButton}
        type="button"
        className="mb-3 cursor-pointer rounded-md border border-current px-3 py-1 text-sm font-semibold text-accent"
        onClick={onClose}
      >
        Cerrar ficha
      </button>
      {failed ? (
        <LoadError message="No pudimos cargar la ficha del álbum. Probá de nuevo." onRetry={reload} />
      ) : album ? (
        <Sheet album={album} inLibrary={isInLibrary(album)} selection={selection} />
      ) : (
        <p className="text-muted">Cargando…</p>
      )}
    </div>
  )
}

type SheetProps = { album: AlbumDetail; inLibrary: boolean; selection: Selection }

function Sheet({ album, inLibrary, selection }: SheetProps) {
  return (
    <article aria-labelledby="album-title" className="rounded-xl bg-white p-5 shadow-sm">
      <div className="flex flex-wrap gap-5">
        <div className="w-40 shrink-0">
          <AlbumCover album={album} />
        </div>
        <div className="min-w-60 flex-1">
          <h2 id="album-title" className="text-xl font-bold">
            {album.title}
          </h2>
          <p className="text-muted">
            {album.artist} · {album.year} · {album.label}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <ul aria-label="Estilos" className="flex flex-wrap gap-2">
              {album.styles.map((style) => (
                <li key={style} className="rounded-full bg-paper px-2.5 py-0.5 text-xs font-semibold">
                  {style}
                </li>
              ))}
            </ul>
            {inLibrary && <InLibraryBadge />}
          </div>
          <p className="mt-3">{album.summary}</p>
          <div className="mt-3">
            <SelectAlbum album={album} selection={selection} />
          </div>
        </div>
      </div>
      <h3 id="musicians-title" className="mt-5 font-bold">
        Músicos
      </h3>
      <ul aria-labelledby="musicians-title" className="mt-2 grid gap-x-6 gap-y-1.5 sm:grid-cols-2">
        {album.musicians.map((musician) => (
          <li key={`${musician.name} ${musician.role}`} className="flex flex-col">
            <span className="font-semibold">{musician.name}</span>
            <span className="text-sm text-muted">{roleAndInstrument(musician)}</span>
          </li>
        ))}
      </ul>
      <p className="mt-5 text-sm">
        Fuente:{' '}
        <a className="font-semibold text-accent underline" href={album.source_url} target="_blank" rel="noreferrer">
          ver el disco en MusicBrainz
        </a>
      </p>
    </article>
  )
}

/** En la producción, el rol y el «instrumento» son lo mismo: se dice una sola vez. */
function roleAndInstrument({ role, instrument }: AlbumDetail['musicians'][number]): string {
  if (role === 'producer') return 'Producción'
  return `${role === 'leader' ? 'Líder' : 'Acompañante'} · ${instrument}`
}
