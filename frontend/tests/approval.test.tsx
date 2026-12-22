import { render, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { beforeEach, expect, test, vi } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

const PROPOSAL_ID = 'HITL-8F3A19C2'
const TRACE_ID = '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44'
const ALBUMS = {
  'idle-moments-1963': { title: 'Idle Moments', artist: 'Grant Green' },
  'folk-singer-1964': { title: 'Folk Singer', artist: 'Muddy Waters' },
}
type AlbumId = keyof typeof ALBUMS

const patch = (albumIds: AlbumId[], added_at: string | null) =>
  albumIds.map((id) => ({
    op: 'add',
    path: `/library/${id}`,
    value: { ...ALBUMS[id], added_at, proposal_id: PROPOSAL_ID },
  }))

const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))
const modal = async () => within(await screen.findByRole('dialog'))
const modalIsClosed = () => waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
const sentTo = (path: string) => requests.filter((request) => new URL(request.url).pathname === path)
const libraryCards = async () =>
  within(await screen.findByRole('list', { name: 'Mi Biblioteca' })).getAllByRole('listitem')
const cardOf = async (list: string, title: string) =>
  within(await screen.findByRole('list', { name: list }))
    .getAllByRole('listitem')
    .find((card) => within(card).queryByRole('button', { name: title }))!

/** El agente propone agregar `albumIds`, y aprobarlo sale bien. */
function agentAdds(...albumIds: AlbumId[]) {
  server.use(
    http.post('/cowork/intent', () =>
      HttpResponse.json({
        response_type: 'proposal',
        trace_id: TRACE_ID,
        skill: 'add_to_library',
        ui_component: 'HITL_DIFF_CARD',
        proposal: {
          proposal_id: PROPOSAL_ID,
          status: 'AWAITING_HUMAN_APPROVAL',
          human_summary: 'Agregar a tu Biblioteca personal.',
          diffs: albumIds.map((id) => ({
            id, field: 'in_personal_library', current_value: false, proposed_value: true, album: ALBUMS[id],
          })),
          json_patch: patch(albumIds, null),
        },
      }),
    ),
    approvalWorks(...albumIds),
  )
}

const approvalWorks = (...albumIds: AlbumId[]) =>
  http.post('/cowork/approve', () =>
    HttpResponse.json({
      status: 'COMMITTED',
      proposal_id: PROPOSAL_ID,
      trace_id: TRACE_ID,
      json_patch: patch(albumIds, '2026-12-21T15:02:11.123456Z'),
    }),
  )

const approvalFails = (status: number, reason: string, message: string) =>
  http.post('/cowork/approve', () => HttpResponse.json({ detail: { reason, message, trace_id: TRACE_ID } }, { status }))

/** Lo que devuelve `GET /api/library` desde ahora: *Kind of Blue* y, además, estos. */
const libraryHas = (...albumIds: AlbumId[]) =>
  http.get('/api/library', () =>
    HttpResponse.json({
      library: {
        'kind-of-blue-1959': {
          title: 'Kind of Blue', artist: 'Miles Davis', added_at: '2026-12-20T15:00:00Z', proposal_id: null,
        },
        ...Object.fromEntries(patch(albumIds, '2026-12-21T15:02:11Z').map(({ path, value }) => [path.split('/')[2], value])),
      },
    }),
  )

async function openProposal(...titles: string[]) {
  render(<App />)
  const user = await chooseListener('Ariel')
  for (const title of titles) await user.click(await screen.findByRole('checkbox', { name: `Seleccionar ${title}` }))
  await user.click((await panel()).getByRole('button', { name: /^Agregar a mi biblioteca/ }))
  await modal()
  return user
}

const decide = async (user: Awaited<ReturnType<typeof chooseListener>>, name: 'Aprobar' | 'Cancelar') =>
  user.click((await modal()).getByRole('button', { name }))

const scrolledTo: Element[] = []
beforeEach(() => {
  // jsdom no dibuja: no tiene `scrollIntoView`. Como en Chrome, devuelve una promesa: un efecto no la puede devolver.
  scrolledTo.length = 0
  Element.prototype.scrollIntoView = vi.fn(function (this: Element) {
    scrolledTo.push(this)
    return Promise.resolve()
  })
})

test('aprobar agrega los álbumes en memoria, pasa a Mi Biblioteca y los marca como «Nuevo»', async () => {
  agentAdds('idle-moments-1963')
  // Folk Singer está seleccionado, pero el agente no lo incluyó en la Propuesta.
  const user = await openProposal('Idle Moments', 'Folk Singer')
  await decide(user, 'Aprobar')
  await modalIsClosed()

  expect(await sentTo('/cowork/approve')[0]!.clone().json()).toEqual({
    proposal_id: PROPOSAL_ID,
    approved: true,
    reviewed_by: 'ariel',
  })
  expect(tab('Mi Biblioteca')).toHaveAttribute('aria-current', 'page')
  const cards = await libraryCards()
  expect(cards.map((card) => within(card).queryByText('Nuevo') !== null)).toEqual([false, true])
  expect(cards[1]).toHaveTextContent('Idle Moments')
  expect(cards[1]).toHaveTextContent('21 de diciembre de 2026')
  expect(scrolledTo).toEqual([cards[1]])
  expect((await panel()).getByText('Selección (0/5)')).toBeInTheDocument()

  // El patch alcanza: no se vuelve a leer nada.
  expect(sentTo('/api/library')).toHaveLength(1)
  expect(sentTo('/api/albums')).toHaveLength(1)
})

test('con varios álbumes, marca todos y baja hasta el primero', async () => {
  agentAdds('folk-singer-1964', 'idle-moments-1963')
  const user = await openProposal('Idle Moments', 'Folk Singer')
  await decide(user, 'Aprobar')

  await waitFor(() => expect(screen.getAllByText('Nuevo')).toHaveLength(2))
  expect(scrolledTo).toEqual([(await libraryCards())[1]])
})

test('el Catálogo y la ficha reflejan el cambio, y «Nuevo» dura hasta salir de Mi Biblioteca', async () => {
  agentAdds('idle-moments-1963')
  const user = await openProposal('Idle Moments')
  await decide(user, 'Aprobar')
  await screen.findByText('Nuevo')

  await user.click(tab('Catálogo'))
  const card = await cardOf('Catálogo', 'Idle Moments')
  expect(within(card).getByText('En tu biblioteca')).toBeInTheDocument()
  await user.click(within(card).getByRole('button', { name: 'Idle Moments' }))
  expect(within(await screen.findByRole('article')).getByText('En tu biblioteca')).toBeInTheDocument()

  await user.click(tab('Mi Biblioteca'))
  expect(await libraryCards()).toHaveLength(2)
  expect(screen.queryByText('Nuevo')).not.toBeInTheDocument()
  expect(scrolledTo).toHaveLength(1)
})

test('aprobar desde Recomendaciones marca el disco recomendado, que ya no se puede tildar', async () => {
  agentAdds('idle-moments-1963')
  server.use(
    http.post(
      '/cowork/intent',
      () =>
        HttpResponse.json({
          response_type: 'recommendations',
          trace_id: TRACE_ID,
          skill: 'recommend_albums',
          recommendations: [
            {
              album_id: 'idle-moments-1963',
              ...ALBUMS['idle-moments-1963'],
              explanation: 'Comparte el clima nocturno.',
              evidence: [],
            },
          ],
        }),
      { once: true },
    ),
  )
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await screen.findByRole('checkbox', { name: 'Seleccionar Kind of Blue' }))
  await user.type((await panel()).getByRole('textbox'), 'recomendame discos parecidos')
  await user.click((await panel()).getByRole('button', { name: 'Pedir al agente' }))
  const recommended = () => cardOf('Recomendaciones', 'Idle Moments')
  await user.click(within(await recommended()).getByRole('checkbox'))
  await user.click((await panel()).getByRole('button', { name: 'Agregar a mi biblioteca (1)' }))
  await decide(user, 'Aprobar')
  await screen.findByText('Nuevo')

  await user.click(tab('Recomendaciones'))
  expect(within(await recommended()).getByText('En tu biblioteca')).toBeInTheDocument()
  expect(within(await recommended()).getByRole('checkbox')).toBeDisabled()
})

test('si Mi Biblioteca no había cargado, después de aprobar la vuelve a pedir', async () => {
  agentAdds('idle-moments-1963')
  server.use(http.get('/api/library', () => HttpResponse.error(), { once: true }))
  const user = await openProposal('Idle Moments')
  server.use(libraryHas('idle-moments-1963'))
  await decide(user, 'Aprobar')

  const card = (await screen.findByText('Nuevo')).closest('li')
  expect(card).toHaveTextContent('Idle Moments')
  expect(await libraryCards()).toHaveLength(2)
  expect(scrolledTo).toEqual([card])
})

test('una lectura vieja de Mi Biblioteca que llega tarde no borra lo aprobado', async () => {
  agentAdds('idle-moments-1963')
  let answerOld = () => {}
  const oldWaits = new Promise<void>((resolve) => (answerOld = resolve))
  server.use(
    http.get('/api/library', async () => {
      await oldWaits
      return HttpResponse.json({ library: {} })
    }),
  )
  const user = await openProposal('Idle Moments')
  server.use(libraryHas('idle-moments-1963'))
  await decide(user, 'Aprobar')
  await screen.findByText('Nuevo')
  answerOld()
  // Le da tiempo a la webapp a procesar la respuesta tardía.
  await new Promise((resolve) => setTimeout(resolve, 50))

  expect(await libraryCards()).toHaveLength(2)
})

test('si se perdió la respuesta, volver a decidir muestra la Biblioteca personal como quedó', async () => {
  agentAdds('idle-moments-1963')
  const user = await openProposal('Idle Moments')
  server.use(approvalFails(503, 'mcp_disabled', 'No sabemos si tu decisión llegó a aplicarse.'))
  await decide(user, 'Aprobar')

  expect(await (await modal()).findByRole('alert')).toHaveTextContent('No sabemos si tu decisión llegó a aplicarse.')
  // Ya no se puede asegurar.
  expect((await modal()).queryByText(/Todavía no cambió nada/)).not.toBeInTheDocument()

  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  server.use(
    http.post('/cowork/approve', async () => {
      await waiting
      return undefined
    }),
    approvalFails(409, 'proposal_already_resolved', 'Esa Propuesta ya estaba resuelta.'),
    libraryHas('idle-moments-1963'),
  )
  await decide(user, 'Aprobar')
  expect((await modal()).getByRole('button', { name: 'Aprobar' })).toBeDisabled()
  expect((await modal()).queryByText(/Todavía no cambió nada/)).not.toBeInTheDocument()
  answer()
  await modalIsClosed()

  expect((await panel()).getByRole('alert')).toHaveTextContent('Esa Propuesta ya estaba resuelta.')
  const card = await cardOf('Catálogo', 'Idle Moments')
  expect(await within(card).findByText('En tu biblioteca')).toBeInTheDocument()
  await user.click(tab('Mi Biblioteca'))
  expect(await libraryCards()).toHaveLength(2)
})

test('si la Biblioteca personal cambió en otro lado, el error queda en el modal y se vuelve a leer', async () => {
  agentAdds('idle-moments-1963')
  const user = await openProposal('Idle Moments')
  server.use(
    approvalFails(409, 'patch_conflict', 'Tu Biblioteca personal cambió.'),
    libraryHas('idle-moments-1963'),
  )
  await decide(user, 'Aprobar')
  expect(await (await modal()).findByRole('alert')).toHaveTextContent('Tu Biblioteca personal cambió.')

  server.use(
    http.post('/cowork/approve', () =>
      HttpResponse.json({ status: 'CANCELLED_BY_HUMAN', proposal_id: PROPOSAL_ID, trace_id: TRACE_ID }),
    ),
  )
  await decide(user, 'Cancelar')
  await modalIsClosed()
  const card = await cardOf('Catálogo', 'Idle Moments')
  expect(await within(card).findByText('En tu biblioteca')).toBeInTheDocument()
})

test('una aprobación que termina después de cambiar de Oyente no le mueve la vista al nuevo', async () => {
  agentAdds('idle-moments-1963')
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  server.use(
    http.post('/cowork/approve', async () => {
      await waiting
      return undefined
    }),
  )
  const user = await openProposal('Idle Moments')
  await decide(user, 'Aprobar')
  await chooseListener('Lucas')
  answer()
  // Le da tiempo a la webapp a procesar la respuesta tardía.
  await new Promise((resolve) => setTimeout(resolve, 50))

  expect(tab('Catálogo')).toHaveAttribute('aria-current', 'page')
  await user.click(tab('Mi Biblioteca'))
  expect(await screen.findByText(/Tu Biblioteca personal está vacía/)).toBeInTheDocument()
})
