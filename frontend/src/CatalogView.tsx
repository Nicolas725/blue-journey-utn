import { AlbumCover } from './AlbumCover'
import type { Album } from './api'
import { InLibraryBadge } from './InLibraryBadge'
import { SelectAlbum, type Selection } from './SelectAlbum'

type Props = {
  albums: Album[]
  isInLibrary: (album: Album) => boolean
  selection: Selection
  onOpenAlbum: (albumId: string) => void
}

/** El Catálogo semilla, con la marca de lo que el Oyente ya tiene en su Biblioteca personal. */
export function CatalogView({ albums, isInLibrary, selection, onOpenAlbum }: Props) {
  return (
    <section>
      <h2 id="catalog-title" className="text-lg font-bold">
        Catálogo
      </h2>
      <ul
        aria-labelledby="catalog-title"
        className="mt-3 grid grid-cols-[repeat(auto-fill,minmax(170px,1fr))] gap-3.5"
      >
        {albums.map((album) => (
          <li key={album.id} className="relative rounded-xl bg-white p-2.5 shadow-sm hover:shadow-md">
            <AlbumCover album={album} />
            {isInLibrary(album) && (
              <span className="absolute top-4 right-4 flex">
                <InLibraryBadge />
              </span>
            )}
            {/* El `after` estira el botón: se puede tocar toda la tarjeta. */}
            <button
              type="button"
              className="mt-2 block cursor-pointer text-left font-semibold after:absolute after:inset-0"
              onClick={() => onOpenAlbum(album.id)}
            >
              {album.title}
            </button>
            <p className="text-sm text-muted">{album.artist}</p>
            <p className="text-xs text-muted">
              {album.year} · {album.label}
            </p>
            <div className="mt-1.5">
              <SelectAlbum album={album} selection={selection} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
