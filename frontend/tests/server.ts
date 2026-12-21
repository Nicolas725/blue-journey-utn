import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

/** Respuestas por defecto de la API, con la forma de docs/contratos.md. Cada test puede pisar las suyas. */
export const server = setupServer(
  http.get('/api/listeners', () =>
    HttpResponse.json({
      listeners: [
        { id: 'ariel', display_name: 'Ariel' },
        { id: 'juan-manuel', display_name: 'Juan Manuel' },
        { id: 'lucas', display_name: 'Lucas' },
        { id: 'nicolas', display_name: 'Nicolás' },
      ],
    }),
  ),
  http.get('/api/albums', ({ request }) => {
    const listenerId = request.headers.get('X-Listener-Id')
    return listenerId ? HttpResponse.json({ albums: albumsFor(listenerId) }) : unknownListener()
  }),
  http.get('/api/albums/:albumId', ({ request, params }) => {
    const listenerId = request.headers.get('X-Listener-Id')
    if (!listenerId) return unknownListener()
    const album = albumsFor(listenerId).find(({ id }) => id === params.albumId)
    return album ? HttpResponse.json({ ...album, ...SHEETS[album.id] }) : unknownAlbum()
  }),
  http.get('/api/library', ({ request }) => {
    const listenerId = request.headers.get('X-Listener-Id')
    return listenerId ? HttpResponse.json({ library: libraryFor(listenerId) }) : unknownListener()
  }),
  http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: true })),
  http.post('/cowork/intent', ({ request }) =>
    request.headers.get('X-Listener-Id')
      ? HttpResponse.json({
          response_type: 'no_skill',
          trace_id: '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44',
          cause: 'none',
          message: 'No entendí qué querés hacer con tu selección. Probá con «recomendame…», «agregá…» o «quitá…».',
        })
      : unknownListener(),
  ),
)

/** Lo que responde la API a todo pedido protegido sin un Oyente válido. */
function unknownListener() {
  const message = 'No sabemos quién sos. Elegí un Oyente en el Selector de Oyente.'
  return HttpResponse.json({ detail: { reason: 'unknown_listener', message, trace_id: null } }, { status: 400 })
}

function unknownAlbum() {
  const message = 'Ese álbum no está en el Catálogo semilla.'
  return HttpResponse.json({ detail: { reason: 'unknown_album', message, trace_id: null } }, { status: 404 })
}

/** Uno de cada familia, en el orden del contrato. Ariel tiene *Kind of Blue*; Juan Manuel, *Folk Singer*. */
function albumsFor(listenerId: string) {
  return [
    {
      id: 'kind-of-blue-1959', title: 'Kind of Blue', artist: 'Miles Davis', year: 1959, label: 'Columbia',
      family: 'jazz', styles: ['Jazz modal'], in_personal_library: listenerId === 'ariel',
    },
    {
      id: 'idle-moments-1963', title: 'Idle Moments', artist: 'Grant Green', year: 1963, label: 'Blue Note',
      family: 'bridge', styles: ['Soul jazz'], in_personal_library: false,
    },
    {
      id: 'folk-singer-1964', title: 'Folk Singer', artist: 'Muddy Waters', year: 1964, label: 'Chess',
      family: 'blues', styles: ['Blues acústico'], in_personal_library: listenerId === 'juan-manuel',
    },
  ]
}

/** El documento base del JSON Patch, con los mismos discos que marca `albumsFor`. */
function libraryFor(listenerId: string) {
  return Object.fromEntries(
    albumsFor(listenerId)
      .filter((album) => album.in_personal_library)
      .map(({ id, title, artist }) => [
        id,
        { title, artist, added_at: '2026-12-20T15:00:00Z', proposal_id: null as string | null },
      ]),
  )
}

/** Lo que la ficha agrega a los campos de la lista. */
const SHEETS: Record<string, { summary: string; musicians: object[]; source_url: string }> = {
  'kind-of-blue-1959': {
    summary: 'Sesiones de 1959 que llevaron el jazz modal al gran público.',
    musicians: [
      { name: 'Miles Davis', role: 'leader', instrument: 'trompeta' },
      { name: 'John Coltrane', role: 'sideman', instrument: 'saxo tenor' },
      { name: 'Irving Townsend', role: 'producer', instrument: 'producción' },
    ],
    source_url: 'https://musicbrainz.org/release-group/8e8a594f-2175-38c7-a871-abb68ec363e7',
  },
  'idle-moments-1963': {
    summary: 'Una sesión nocturna de tempos lentos.',
    musicians: [{ name: 'Grant Green', role: 'leader', instrument: 'guitarra' }],
    source_url: 'https://musicbrainz.org/release-group/b65889f6-1a7a-3233-b42c-6382fac570b1',
  },
  'folk-singer-1964': {
    summary: 'El único disco totalmente acústico de Muddy Waters.',
    musicians: [{ name: 'Muddy Waters', role: 'leader', instrument: 'voz y guitarra' }],
    source_url: 'https://musicbrainz.org/release-group/7cd640e8-7009-3217-a085-08384da9e49a',
  },
}

/** Todos los pedidos que salieron de la webapp durante el test. */
export const requests: Request[] = []
server.events.on('request:start', ({ request }) => {
  requests.push(request)
})
