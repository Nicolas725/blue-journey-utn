import type { Operation } from 'fast-json-patch'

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

/** Dónde está el Oyente cuando pide algo. La ficha abierta cuenta como `album_detail`. */
export type CurrentView = 'catalog' | 'album_detail' | 'personal_library' | 'recommendations'

/** El cuerpo de `POST /cowork/intent`. */
export type IntentRequest = {
  selected_ids: string[]
  current_view: CurrentView
  human_intent: string
  constraints: { max_recommendations: number }
}

/** Un camino del Catálogo semilla que une un álbum seleccionado con el recomendado. */
export type Evidence = {
  connection_type: 'documentary_relation' | 'shared_musician' | 'same_style' | 'same_label' | 'bridge_musician'
  evidence_path: string[]
  /** El camino en palabras, para el Oyente. */
  detail: string
  source_url: string
}

export type Recommendation = {
  album_id: string
  title: string
  artist: string
  explanation: string
  evidence: Evidence[]
}

/** Un cambio que el agente preparó y que espera la decisión del Oyente. */
export type Proposal = {
  proposal_id: string
  status: 'AWAITING_HUMAN_APPROVAL'
  human_summary: string
  diffs: {
    id: string
    field: 'in_personal_library'
    current_value: boolean
    proposed_value: boolean
    album: { title: string; artist: string }
  }[]
  /** Lo que se aplica al aprobar (RFC 6902), sobre el documento de `GET /api/library`. */
  json_patch: Operation[]
}

/** La respuesta de una vuelta, según `response_type`. Cada variante nueva se suma acá. */
export type IntentResponse =
  | { response_type: 'no_skill'; trace_id: string; cause: 'none' | 'ambiguous'; message: string }
  | { response_type: 'recommendations'; trace_id: string; skill: string; recommendations: Recommendation[] }
  | {
      response_type: 'proposal'
      trace_id: string
      skill: string
      ui_component: 'HITL_DIFF_CARD'
      proposal: Proposal
    }
  | { response_type: 'abstention'; trace_id: string; skill: string; reason: string; message: string }

/** La respuesta de `POST /cowork/approve`. */
export type ApprovalResponse =
  | {
      status: 'COMMITTED'
      proposal_id: string
      trace_id: string
      /** El de la Propuesta, con el `added_at` real. */
      json_patch: Operation[]
    }
  | { status: 'CANCELLED_BY_HUMAN'; proposal_id: string; trace_id: string }

/** Un error propio de la API (docs/contratos/errores-y-auditoria.md §9). `message` está escrito para el Oyente. */
export class ApiError extends Error {
  readonly reason: string

  constructor(reason: string, message: string) {
    super(message)
    this.reason = reason
  }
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

/** Le manda un pedido al agente. Lanza `ApiError` si la API lo rechaza con un motivo del contrato. */
export async function sendIntent(listenerId: string, intent: IntentRequest): Promise<IntentResponse> {
  return postJson('/cowork/intent', listenerId, intent)
}

/** Aprueba o cancela una Propuesta del Oyente. Lanza `ApiError`, igual que `sendIntent`. */
export async function sendDecision(
  listenerId: string,
  proposalId: string,
  approved: boolean,
): Promise<ApprovalResponse> {
  return postJson('/cowork/approve', listenerId, { proposal_id: proposalId, approved, reviewed_by: listenerId })
}

/** Encabezado que dice a nombre de qué Oyente va el pedido. Lo llevan todos los pedidos protegidos. */
const asListener = (listenerId: string) => ({ 'X-Listener-Id': listenerId })

async function postJson<T>(path: string, listenerId: string, content: object): Promise<T> {
  const response = await fetch(path, {
    method: 'POST',
    headers: { ...asListener(listenerId), 'Content-Type': 'application/json' },
    body: JSON.stringify(content),
  })
  const body = await response.json()
  if (response.ok) return body
  if (body.detail?.reason) throw new ApiError(body.detail.reason, body.detail.message)
  throw new Error(`POST ${path} respondió ${response.status}`)
}

async function getJson<T>(path: string, headers?: Record<string, string>): Promise<T> {
  const response = await fetch(path, { headers })
  if (!response.ok) throw new Error(`GET ${path} respondió ${response.status}`)
  return response.json()
}
