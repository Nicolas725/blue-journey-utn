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
  http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: true })),
)

/** Lo que responde la API a todo pedido protegido sin un Oyente válido. */
function unknownListener() {
  const message = 'No sabemos quién sos. Elegí un Oyente en el Selector de Oyente.'
  return HttpResponse.json({ detail: { reason: 'unknown_listener', message, trace_id: null } }, { status: 400 })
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

/** Todos los pedidos que salieron de la webapp durante el test. */
export const requests: Request[] = []
server.events.on('request:start', ({ request }) => {
  requests.push(request)
})
