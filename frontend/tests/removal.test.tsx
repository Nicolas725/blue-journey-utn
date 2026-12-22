import { render, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { beforeEach, expect, test, vi } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

type User = Awaited<ReturnType<typeof chooseListener>>

const PROPOSAL_ID = 'HITL-8F3A19C2'
const TRACE_ID = '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44'
const ALBUMS = {
  'kind-of-blue-1959': { title: 'Kind of Blue', artist: 'Miles Davis' },
  'idle-moments-1963': { title: 'Idle Moments', artist: 'Grant Green' },
  'folk-singer-1964': { title: 'Folk Singer', artist: 'Muddy Waters' },
}
type AlbumId = keyof typeof ALBUMS

const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))
const modal = async () => within(await screen.findByRole('dialog'))
const select = (title: string) => screen.findByRole('checkbox', { name: `Seleccionar ${title}` })
const addButton = async () => (await panel()).queryByRole('button', { name: /^Agregar a mi biblioteca/ })
const removeButton = async () => (await panel()).queryByRole('button', { name: /^Quitar de mi biblioteca/ })
const sentTo = (path: string) => requests.filter((request) => new URL(request.url).pathname === path)
const libraryTitles = async () =>
  within(await screen.findByRole('list', { name: 'Mi Biblioteca' }))
    .getAllByRole('listitem')
    .map((card) => within(card).getByRole('button').textContent)

/** Ariel tiene estos discos en su Biblioteca personal. */
const libraryHas = (...albumIds: AlbumId[]) =>
  server.use(
    http.get('/api/library', () =>
      HttpResponse.json({
        library: Object.fromEntries(
          albumIds.map((id) => [id, { ...ALBUMS[id], added_at: '2026-12-20T15:00:00Z', proposal_id: null }]),
        ),
      }),
    ),
  )

/** El agente propone `operation` sobre esos discos, y aprobarlo sale bien. */
function agentProposes(operation: 'add' | 'remove', ...albumIds: AlbumId[]) {
  const patch = (added_at: string | null) =>
    albumIds.map((id) => ({
      op: operation,
      path: `/library/${id}`,
      ...(operation === 'add' && { value: { ...ALBUMS[id], added_at, proposal_id: PROPOSAL_ID } }),
    }))
  const adding = operation === 'add'
  server.use(
    http.post('/cowork/intent', () =>
      HttpResponse.json({
        response_type: 'proposal',
        trace_id: TRACE_ID,
        skill: adding ? 'add_to_library' : 'remove_from_library',
        ui_component: 'HITL_DIFF_CARD',
        proposal: {
          proposal_id: PROPOSAL_ID,
          status: 'AWAITING_HUMAN_APPROVAL',
          human_summary: 'Cambiar tu Biblioteca personal.',
          diffs: albumIds.map((id) => ({
            id, field: 'in_personal_library', current_value: !adding, proposed_value: adding, album: ALBUMS[id],
          })),
          json_patch: patch(null),
        },
      }),
    ),
    http.post('/cowork/approve', () =>
      HttpResponse.json({
        status: 'COMMITTED',
        proposal_id: PROPOSAL_ID,
        trace_id: TRACE_ID,
        json_patch: patch('2026-12-21T15:02:11Z'),
      }),
    ),
  )
}

const decide = async (user: User, name: 'Aprobar' | 'Cancelar') => {
  await user.click((await modal()).getByRole('button', { name }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
}

beforeEach(() => {
  // jsdom no dibuja: no tiene `scrollIntoView`. Como en Chrome, devuelve una promesa.
  Element.prototype.scrollIntoView = vi.fn(() => Promise.resolve())
})

test('«Quitar de mi biblioteca» cuenta los seleccionados que están en ella y manda el pedido fijo', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Idle Moments'))
  await user.click(tab('Mi Biblioteca'))
  // Idle Moments no está en su Biblioteca personal.
  expect(await removeButton()).not.toBeInTheDocument()

  await user.click(await select('Kind of Blue'))
  expect(await removeButton()).toHaveTextContent('Quitar de mi biblioteca (1)')
  await user.click((await removeButton())!)

  await waitFor(() => expect(sentTo('/cowork/intent')).toHaveLength(1))
  const [request] = sentTo('/cowork/intent')
  expect(request!.headers.get('X-Listener-Id')).toBe('ariel')
  expect(await request!.clone().json()).toEqual({
    selected_ids: ['idle-moments-1963', 'kind-of-blue-1959'],
    current_view: 'personal_library',
    human_intent: 'quitá los discos seleccionados de mi biblioteca',
    constraints: { max_recommendations: 3 },
  })
})

test('el botón está en Mi Biblioteca y en la ficha, donde convive con el de agregar', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.click(await select('Idle Moments'))
  await user.click(await select('Folk Singer'))
  expect(await removeButton()).not.toBeInTheDocument()
  await user.click(tab('Recomendaciones'))
  expect(await removeButton()).not.toBeInTheDocument()

  await user.click(tab('Mi Biblioteca'))
  expect(await removeButton()).toBeInTheDocument()
  expect(await addButton()).not.toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Kind of Blue' }))
  await screen.findByRole('article')
  expect(await addButton()).toHaveTextContent('Agregar a mi biblioteca (2)')
  expect(await removeButton()).toHaveTextContent('Quitar de mi biblioteca (1)')
})

test('si el Catálogo no cargó, la ficha cuenta igual lo que está en la Biblioteca personal', async () => {
  server.use(http.get('/api/albums', () => HttpResponse.error()))
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await user.click(await select('Kind of Blue'))
  await user.click(screen.getByRole('button', { name: 'Kind of Blue' }))
  await screen.findByRole('article')

  expect(await removeButton()).toHaveTextContent('Quitar de mi biblioteca (1)')
  expect(await addButton()).not.toBeInTheDocument()
})

test('mientras el agente trabaja, solo el botón que se tocó dice que prepara la Propuesta', async () => {
  let answer = () => {}
  const agentWorks = new Promise<void>((resolve) => (answer = resolve))
  server.use(
    http.post('/cowork/intent', async () => {
      await agentWorks
      return undefined
    }),
  )
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.click(await select('Idle Moments'))
  await user.click(screen.getByRole('button', { name: 'Kind of Blue' }))
  await user.click((await removeButton())!)

  expect((await panel()).getByRole('button', { name: 'El agente prepara la Propuesta…' })).toBeDisabled()
  expect(await addButton()).toBeDisabled()
  expect((await panel()).getByRole('button', { name: 'Pedir al agente' })).toBeDisabled()
  answer()
  await waitFor(async () => expect(await removeButton()).toBeEnabled())
})

test('aprobar quita los álbumes en memoria, pasa a Mi Biblioteca y avisa qué se quitó', async () => {
  libraryHas('folk-singer-1964', 'idle-moments-1963', 'kind-of-blue-1959')
  agentProposes('remove', 'folk-singer-1964', 'kind-of-blue-1959')
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Folk Singer'))
  await user.click(await select('Kind of Blue'))
  await user.click(screen.getByRole('button', { name: 'Folk Singer' }))
  await screen.findByRole('article')
  await user.click((await removeButton())!)

  const [, row] = (await modal()).getAllByRole('row')
  expect(within(row!).getAllByRole('cell').map((cell) => cell.textContent)).toEqual([
    'Folk SingerMuddy Waters',
    'En tu biblioteca',
    'No está en tu biblioteca',
  ])
  await decide(user, 'Aprobar')

  expect(tab('Mi Biblioteca')).toHaveAttribute('aria-current', 'page')
  expect(await libraryTitles()).toEqual(['Idle Moments'])
  expect((await panel()).getByRole('status')).toHaveTextContent(
    'Quitaste Folk Singer y Kind of Blue de tu Biblioteca personal.',
  )
  expect((await panel()).getByText('Selección (0/5)')).toBeInTheDocument()
  // El patch alcanza: no se vuelve a leer nada.
  expect(sentTo('/api/library')).toHaveLength(1)

  await user.click(tab('Catálogo'))
  expect(screen.queryAllByText('En tu biblioteca')).toHaveLength(1)
})

test('quitar el último disco deja la Biblioteca personal vacía', async () => {
  agentProposes('remove', 'kind-of-blue-1959')
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await user.click(await select('Kind of Blue'))
  await user.click((await removeButton())!)
  await decide(user, 'Aprobar')

  expect(screen.getByText('Tu Biblioteca personal está vacía.')).toBeInTheDocument()
  expect((await panel()).getByRole('status')).toHaveTextContent('Quitaste Kind of Blue de tu Biblioteca personal.')
})

test('cancelar una baja deja todo como estaba', async () => {
  agentProposes('remove', 'kind-of-blue-1959')
  server.use(
    http.post('/cowork/approve', () =>
      HttpResponse.json({ status: 'CANCELLED_BY_HUMAN', proposal_id: PROPOSAL_ID, trace_id: TRACE_ID }),
    ),
  )
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await user.click(await select('Kind of Blue'))
  await user.click((await removeButton())!)
  await decide(user, 'Cancelar')

  expect(await sentTo('/cowork/approve')[0]!.clone().json()).toMatchObject({ approved: false })
  expect(await libraryTitles()).toEqual(['Kind of Blue'])
  expect((await panel()).queryByRole('status')).not.toBeInTheDocument()
})

test('quitar un disco no les saca el «Nuevo» a los que se acaban de agregar', async () => {
  agentProposes('add', 'idle-moments-1963')
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Idle Moments'))
  await user.click((await addButton())!)
  await decide(user, 'Aprobar')
  await screen.findByText('Nuevo')

  agentProposes('remove', 'kind-of-blue-1959')
  await user.click(await select('Kind of Blue'))
  await user.click((await removeButton())!)
  await decide(user, 'Aprobar')

  expect(await libraryTitles()).toEqual(['Idle Moments'])
  expect(screen.getByText('Nuevo')).toBeInTheDocument()
})
