import type { Album } from './api'

export type SelectedAlbum = Pick<Album, 'id' | 'title'>

/** Lo que cada vista necesita para tildar álbumes. La selección es una sola y la comparten todas. */
export type Selection = {
  isSelected: (albumId: string) => boolean
  onToggle: (album: SelectedAlbum) => void
}

type Props = { album: SelectedAlbum; selection: Selection }

/** Tilda un álbum para el próximo pedido al agente. No modifica datos. */
export function SelectAlbum({ album, selection }: Props) {
  return (
    // El `z-10` lo deja por encima del botón estirado de la tarjeta.
    <label className="relative z-10 inline-flex cursor-pointer items-center gap-1.5 text-sm">
      <input
        type="checkbox"
        className="size-4 accent-accent"
        checked={selection.isSelected(album.id)}
        onChange={() => selection.onToggle(album)}
      />
      <span>
        Seleccionar <span className="sr-only">{album.title}</span>
      </span>
    </label>
  )
}
