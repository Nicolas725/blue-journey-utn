import type { Album } from './api'

const GRADIENT: Record<Album['family'], string> = {
  jazz: 'linear-gradient(135deg, #1f4fd1, #0f2a5c)',
  bridge: 'linear-gradient(135deg, #138a7e, #0b4d47)',
  blues: 'linear-gradient(135deg, #c27a1a, #6b3a0a)',
}

/** La inicial de las dos primeras palabras del título. */
function initials(title: string): string {
  const words = title.match(/\p{L}[\p{L}'’]*/gu) ?? []
  return words
    .slice(0, 2)
    .map((word) => word.charAt(0).toUpperCase())
    .join('')
}

/** Tapa dibujada por la webapp: degradé según la familia e iniciales. No pide ninguna imagen. */
export function AlbumCover({ album }: { album: Pick<Album, 'title' | 'family'> }) {
  return (
    <div
      aria-hidden="true"
      className="grid aspect-square w-full place-items-center rounded-md text-4xl font-bold tracking-wide text-white [text-shadow:0_1px_2px_#0005]"
      style={{ backgroundImage: GRADIENT[album.family] }}
    >
      {initials(album.title)}
    </div>
  )
}
