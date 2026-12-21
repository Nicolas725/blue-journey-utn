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

/** Sin `X-Listener-Id`: se pide antes de elegir Oyente. */
export async function fetchListeners(): Promise<Listener[]> {
  const body = await getJson<{ listeners: Listener[] }>('/api/listeners')
  return body.listeners
}

export async function fetchAlbums(listenerId: string): Promise<Album[]> {
  const body = await getJson<{ albums: Album[] }>('/api/albums', asListener(listenerId))
  return body.albums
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
