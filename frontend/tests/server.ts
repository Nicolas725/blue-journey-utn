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
  http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: true })),
)

/** Todos los pedidos que salieron de la webapp durante el test. */
export const requests: Request[] = []
server.events.on('request:start', ({ request }) => {
  requests.push(request)
})
