import { useEffect, useState } from 'react'

import { AlbumCover } from './AlbumCover'
import { fetchAlbums, type Album } from './api'
import { LoadError } from './LoadError'

type Props = { listenerId: string }

/**
 * El Catálogo semilla, con la marca de lo que el Oyente ya tiene en su Biblioteca personal.
 * Se monta con `key={listenerId}`: así la respuesta tardía de un Oyente nunca pisa la de otro.
 */
export function CatalogView({ listenerId }: Props) {
  const [albums, setAlbums] = useState<Album[]>([])

  const [loadFailed, setLoadFailed] = useState(false)

  function loadAlbums() {
    setLoadFailed(false)
    fetchAlbums(listenerId).then(setAlbums, () => setLoadFailed(true))
  }

  useEffect(loadAlbums, [listenerId])

  if (loadFailed) {
    return (
      <div className="mt-5">
        <LoadError message="No pudimos cargar el Catálogo. Probá de nuevo." onRetry={loadAlbums} />
      </div>
    )
  }

  return (
    <section className="mt-5">
      <h2 id="catalog-title" className="text-lg font-bold">
        Catálogo
      </h2>
      <ul
        aria-labelledby="catalog-title"
        className="mt-3 grid grid-cols-[repeat(auto-fill,minmax(170px,1fr))] gap-3.5"
      >
        {albums.map((album) => (
          <AlbumCard key={album.id} album={album} />
        ))}
      </ul>
    </section>
  )
}

function AlbumCard({ album }: { album: Album }) {
  return (
    <li className="relative rounded-xl bg-white p-2.5 shadow-sm">
      <AlbumCover album={album} />
      {album.in_personal_library && (
        <span className="absolute top-4 right-4 rounded-full bg-[#e3f6ea] px-2 py-0.5 text-xs font-semibold text-[#17663a]">
          En tu biblioteca
        </span>
      )}
      <p className="mt-2 font-semibold">{album.title}</p>
      <p className="text-sm text-muted">{album.artist}</p>
      <p className="text-xs text-muted">
        {album.year} · {album.label}
      </p>
    </li>
  )
}
