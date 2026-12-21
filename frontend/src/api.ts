/** Un Oyente, como lo entrega `GET /api/listeners`. */
export type Listener = { id: string; display_name: string }

export async function fetchListeners(): Promise<Listener[]> {
  const response = await fetch('/api/listeners')
  if (!response.ok) throw new Error(`GET /api/listeners respondió ${response.status}`)
  const body: { listeners: Listener[] } = await response.json()
  return body.listeners
}
