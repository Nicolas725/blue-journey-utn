/** Un Oyente, como lo entrega `GET /api/listeners`. */
export type Listener = { id: string; display_name: string }

/** Un álbum del Catálogo semilla, como lo entrega `GET /api/albums`. */
export type Album = {
  id: string
  title: string
  artist: string
  year: number
  label: string
  family: 'jazz' | 'bridge' | 'blues'
  styles: string[]
  in_personal_library: boolean
}

/** La ficha, como la entrega `GET /api/albums/{album_id}`. */
export type AlbumDetail = Album & {
  summary: string
  musicians: { name: string; role: 'leader' | 'sideman' | 'producer'; instrument: string }[]
  source_url: string
}

/** La Biblioteca personal, como la entrega `GET /api/library`: un mapa por `album_id`, base del JSON Patch. */
export type Library = Record<
  string,
  { title: string; artist: string; added_at: string; proposal_id: string | null }
>

/** Sin `X-Listener-Id`: se pide antes de elegir Oyente. */
export async function fetchListeners(): Promise<Listener[]> {
  const body = await getJson<{ listeners: Listener[] }>('/api/listeners')
  return body.listeners
}

export async function fetchAlbums(listenerId: string): Promise<Album[]> {
  const body = await getJson<{ albums: Album[] }>('/api/albums', asListener(listenerId))
  return body.albums
}

export async function fetchAlbum(listenerId: string, albumId: string): Promise<AlbumDetail> {
  return getJson(`/api/albums/${encodeURIComponent(albumId)}`, asListener(listenerId))
}

export async function fetchLibrary(listenerId: string): Promise<Library> {
  const body = await getJson<{ library: Library }>('/api/library', asListener(listenerId))
  return body.library
}

export async function fetchMcpEnabled(): Promise<boolean> {
  const body = await getJson<{ mcp_enabled: boolean }>('/api/agent-status')
  return body.mcp_enabled
}

/** Encabezado que dice a nombre de qué Oyente va el pedido. Lo llevan todos los pedidos protegidos. */
const asListener = (listenerId: string) => ({ 'X-Listener-Id': listenerId })

async function getJson<T>(path: string, headers?: Record<string, string>): Promise<T> {
  const response = await fetch(path, { headers })
  if (!response.ok) throw new Error(`GET ${path} respondió ${response.status}`)
  return response.json()
}
