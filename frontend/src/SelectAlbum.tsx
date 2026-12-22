import type { Album } from './api'

export type SelectedAlbum = Pick<Album, 'id' | 'title'>

/** Lo que cada vista necesita para tildar álbumes. La selección es una sola y la comparten todas. */
export type Selection = {
  isSelected: (albumId: string) => boolean
  onToggle: (album: SelectedAlbum) => void
}

type Props = { album: SelectedAlbum; selection: Selection; disabled?: boolean }

/** Tilda un álbum para el próximo pedido al agente. No modifica datos. */
export function SelectAlbum({ album, selection, disabled = false }: Props) {
  return (
    // El `z-10` lo deja por encima del botón estirado de la tarjeta.
    <label className="relative z-10 inline-flex cursor-pointer items-center gap-1.5 text-sm has-disabled:cursor-not-allowed has-disabled:opacity-50">
      <input
        type="checkbox"
        className="size-4 accent-accent"
        disabled={disabled}
        checked={selection.isSelected(album.id)}
        onChange={() => selection.onToggle(album)}
      />
      <span>
        Seleccionar <span className="sr-only">{album.title}</span>
      </span>
    </label>
  )
}
