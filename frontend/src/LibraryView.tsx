import { useEffect, useRef } from 'react'

import { AlbumCover } from './AlbumCover'
import type { Album, Library } from './api'
import { SelectAlbum, type Selection } from './SelectAlbum'

const addedAt = new Intl.DateTimeFormat('es-AR', { dateStyle: 'long' })

type Props = {
  /** `null` mientras carga. */
  library: Library | null
  /** El Catálogo semilla: de ahí sale la `family` con la que se dibuja cada tapa. */
  albums: Album[]
  /** Los que se acaban de agregar: se marcan como «Nuevo» y la página baja hasta el primero. */
  newAlbumIds: string[]
  selection: Selection
  onOpenAlbum: (albumId: string) => void
}

/** Los discos de la Biblioteca personal del Oyente, en el orden en que los agregó. */
export function LibraryView({ library, albums, newAlbumIds, selection, onOpenAlbum }: Props) {
  const firstNew = useRef<HTMLLIElement>(null)
  const firstNewId = Object.keys(library ?? {}).find((albumId) => newAlbumIds.includes(albumId))
  useEffect(() => {
    if (firstNewId) firstNew.current?.scrollIntoView({ block: 'center' })
  }, [firstNewId])

  return (
    <section>
      <h2 id="library-title" className="text-lg font-bold">
        Mi Biblioteca
      </h2>
      {library === null ? (
        <p className="mt-1 text-muted">Cargando…</p>
      ) : Object.keys(library).length === 0 ? (
        <p className="mt-1 text-muted">Tu Biblioteca personal está vacía.</p>
      ) : (
        <ul aria-labelledby="library-title" className="mt-3 grid max-w-3xl gap-2.5">
          {Object.entries(library).map(([albumId, { title, artist, added_at }]) => {
            const album = albums.find(({ id }) => id === albumId)
            const isNew = newAlbumIds.includes(albumId)
            return (
              <li
                key={albumId}
                ref={albumId === firstNewId ? firstNew : undefined}
                className={`relative flex items-center gap-4 rounded-xl bg-white p-2.5 shadow-sm hover:shadow-md ${
                  isNew ? 'outline-2 outline-[#188a45]' : ''
                }`}
              >
                <div className="w-20 shrink-0">{album && <AlbumCover album={album} />}</div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      className="cursor-pointer text-left font-semibold after:absolute after:inset-0"
                      onClick={() => onOpenAlbum(albumId)}
                    >
                      {title}
                    </button>
                    {isNew && (
                      <span className="rounded-full bg-[#188a45] px-2 py-0.5 text-xs font-semibold text-white">Nuevo</span>
                    )}
                  </div>
                  <p className="text-sm text-muted">{artist}</p>
                  <p className="text-xs text-muted">
                    Agregado el <time dateTime={added_at}>{addedAt.format(new Date(added_at))}</time>
                  </p>
                </div>
                <SelectAlbum album={{ id: albumId, title }} selection={selection} />
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
