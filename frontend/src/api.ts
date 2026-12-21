/** Un Oyente, como lo entrega `GET /api/listeners`. */
export type Listener = { id: string; display_name: string }

export async function fetchListeners(): Promise<Listener[]> {
  const response = await fetch('/api/listeners')
  if (!response.ok) throw new Error(`GET /api/listeners respondió ${response.status}`)
  const body: { listeners: Listener[] } = await response.json()
  return body.listeners
}

export async function fetchMcpEnabled(): Promise<boolean> {
  const response = await fetch('/api/agent-status')
  if (!response.ok) throw new Error(`GET /api/agent-status respondió ${response.status}`)
  const body: { mcp_enabled: boolean } = await response.json()
  return body.mcp_enabled
}
