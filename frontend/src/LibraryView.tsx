import { AlbumCover } from './AlbumCover'
import type { Album, Library } from './api'
import { SelectAlbum, type Selection } from './SelectAlbum'

const addedAt = new Intl.DateTimeFormat('es-AR', { dateStyle: 'long' })

type Props = {
  /** `null` mientras carga. */
  library: Library | null
  /** El Catálogo semilla: de ahí sale la `family` con la que se dibuja cada tapa. */
  albums: Album[]
  selection: Selection
  onOpenAlbum: (albumId: string) => void
}

/** Los discos de la Biblioteca personal del Oyente, en el orden en que los agregó. */
export function LibraryView({ library, albums, selection, onOpenAlbum }: Props) {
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
            return (
              <li
                key={albumId}
                className="relative flex items-center gap-4 rounded-xl bg-white p-2.5 shadow-sm hover:shadow-md"
              >
                <div className="w-20 shrink-0">{album && <AlbumCover album={album} />}</div>
                <div className="min-w-0 flex-1">
                  <button
                    type="button"
                    className="block cursor-pointer text-left font-semibold after:absolute after:inset-0"
                    onClick={() => onOpenAlbum(albumId)}
                  >
                    {title}
                  </button>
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
