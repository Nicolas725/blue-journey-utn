import { render, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { beforeEach, expect, test } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

type User = Awaited<ReturnType<typeof chooseListener>>

const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))
const select = (title: string) => screen.findByRole('checkbox', { name: `Seleccionar ${title}` })
const addButton = async () => (await panel()).queryByRole('button', { name: /^Agregar a mi biblioteca/ })
const modal = () => screen.findByRole('dialog', { name: PROPOSAL.human_summary })
const sentTo = (path: string) => requests.filter((request) => new URL(request.url).pathname === path)

const PROPOSAL = {
  proposal_id: 'HITL-8F3A19C2',
  status: 'AWAITING_HUMAN_APPROVAL',
  human_summary: 'Agregar Idle Moments a tu Biblioteca personal.',
  diffs: [
    {
      id: 'idle-moments-1963',
      field: 'in_personal_library',
      current_value: false,
      proposed_value: true,
      album: { title: 'Idle Moments', artist: 'Grant Green' },
    },
  ],
  json_patch: [
    {
      op: 'add',
      path: '/library/idle-moments-1963',
      value: { title: 'Idle Moments', artist: 'Grant Green', added_at: null, proposal_id: 'HITL-8F3A19C2' },
    },
  ],
}
const TRACE_ID = '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44'

function answerDecision(status: number, body: object) {
  server.use(http.post('/cowork/approve', () => HttpResponse.json(body, { status })))
}

const error = (reason: string, message: string) => ({ detail: { reason, message, trace_id: TRACE_ID } })

beforeEach(() => {
  server.use(
    http.post('/cowork/intent', () =>
      HttpResponse.json({
        response_type: 'proposal',
        trace_id: TRACE_ID,
        skill: 'add_to_library',
        ui_component: 'HITL_DIFF_CARD',
        proposal: PROPOSAL,
      }),
    ),
  )
  answerDecision(200, { status: 'CANCELLED_BY_HUMAN', proposal_id: PROPOSAL.proposal_id, trace_id: TRACE_ID })
})

async function openProposal(): Promise<User> {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Idle Moments'))
  await user.click((await addButton())!)
  await modal()
  return user
}

test('«Agregar a mi biblioteca» cuenta los seleccionados que faltan y manda el pedido fijo', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  expect(await addButton()).not.toBeInTheDocument()

  // Kind of Blue ya está en su Biblioteca personal.
  await user.click(await select('Kind of Blue'))
  expect(await addButton()).not.toBeInTheDocument()

  await user.click(await select('Idle Moments'))
  await user.click(await select('Folk Singer'))
  expect(await addButton()).toHaveTextContent('Agregar a mi biblioteca (2)')
  await user.click((await addButton())!)

  await waitFor(() => expect(sentTo('/cowork/intent')).toHaveLength(1))
  const [request] = sentTo('/cowork/intent')
  expect(request!.headers.get('X-Listener-Id')).toBe('ariel')
  expect(await request!.clone().json()).toEqual({
    selected_ids: ['kind-of-blue-1959', 'idle-moments-1963', 'folk-singer-1964'],
    current_view: 'catalog',
    human_intent: 'agregá los discos seleccionados a mi biblioteca',
    constraints: { max_recommendations: 3 },
  })
})

test('el botón está en Catálogo, Recomendaciones y ficha, pero no en Mi Biblioteca', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Idle Moments'))
  expect(await addButton()).toBeInTheDocument()

  await user.click(tab('Mi Biblioteca'))
  expect(await addButton()).not.toBeInTheDocument()
  await user.click(tab('Recomendaciones'))
  expect(await addButton()).toBeInTheDocument()

  // La ficha cuenta como su propia vista, también si se abre desde Mi Biblioteca.
  await user.click(tab('Mi Biblioteca'))
  await user.click(await screen.findByRole('button', { name: 'Kind of Blue' }))
  await screen.findByRole('article')
  expect(await addButton()).toBeInTheDocument()
})

test('mientras el agente trabaja, el botón lo dice y no se puede volver a pedir', async () => {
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
  await user.click(await select('Idle Moments'))
  await user.click((await addButton())!)

  expect((await panel()).getByRole('button', { name: 'El agente prepara la Propuesta…' })).toBeDisabled()
  expect((await panel()).getByRole('button', { name: 'Pedir al agente' })).toBeDisabled()
  answer()
  await modal()
})

test('el modal muestra el resumen, el valor actual y el propuesto, y el patch plegado', async () => {
  const user = await openProposal()

  const proposal = within(await modal())
  const [, row] = proposal.getAllByRole('row')
  expect(within(row!).getAllByRole('cell').map((cell) => cell.textContent)).toEqual([
    'Idle MomentsGrant Green',
    'No está en tu biblioteca',
    'En tu biblioteca',
  ])

  const patch = proposal.getByText(/"path": "\/library\/idle-moments-1963"/)
  expect(patch).not.toBeVisible()
  await user.click(proposal.getByText(/Detalle técnico/))
  expect(patch).toBeVisible()
  expect(JSON.parse(patch.textContent!)).toEqual(PROPOSAL.json_patch)
})

test('el modal solo se cierra con Aprobar o Cancelar', async () => {
  const user = await openProposal()
  const buttons = within(await modal()).getAllByRole('button').map((button) => button.textContent)
  expect(buttons).toEqual(['Cancelar', 'Aprobar'])

  await user.keyboard('{Escape}')
  await user.click(document.body)
  await user.click(screen.getByText('Blue Journey'))

  expect(await modal()).toBeInTheDocument()
  expect(sentTo('/cowork/approve')).toHaveLength(0)
})

test('con el modal abierto, afuera solo se puede usar el Selector de Oyente', async () => {
  const user = await openProposal()

  // jsdom no aplica `inert`: alcanza con que esté puesto, porque el navegador bloquea clics y foco.
  const outside = [...document.querySelectorAll('button, input, select, a, summary')].filter(
    (control) => !control.closest('[role=dialog]'),
  )
  const usable = outside.filter((control) => !control.closest('[inert]'))
  expect(usable).toEqual([screen.getByRole('combobox', { name: 'Oyente' })])

  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(document.querySelector('[inert]')).toBeNull()
})

test('al cambiar de Oyente con el modal abierto, las pestañas vuelven a funcionar', async () => {
  await openProposal()

  await chooseListener('Lucas')

  expect(tab('Mi Biblioteca').closest('[inert]')).toBeNull()
})

test('cancelar manda la decisión, cierra el modal y vacía la selección', async () => {
  const user = await openProposal()
  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))

  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  const [request] = sentTo('/cowork/approve')
  expect(request!.headers.get('X-Listener-Id')).toBe('ariel')
  expect(await request!.clone().json()).toEqual({
    proposal_id: 'HITL-8F3A19C2',
    approved: false,
    reviewed_by: 'ariel',
  })
  expect(await select('Idle Moments')).not.toBeChecked()
  expect((await panel()).getByText('Selección (0/5)')).toBeInTheDocument()
})

test.each(['Aprobar', 'Cancelar'])('si falla al %s, el error se ve en el modal y se puede volver a decidir', async (name) => {
  answerDecision(503, error('mcp_disabled', 'El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.'))
  const user = await openProposal()
  await screen.findByText('Agente encendido')
  server.use(http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: false })))
  await user.click(within(await modal()).getByRole('button', { name }))

  expect(await within(await modal()).findByRole('alert')).toHaveTextContent('El agente/MCP está desactivado')
  expect((await panel()).queryByRole('alert')).not.toBeInTheDocument()
  expect(await screen.findByText('Agente apagado · solo lectura')).toBeInTheDocument()
  expect((await panel()).getByText('Selección (1/5)')).toBeInTheDocument()

  answerDecision(200, { status: 'CANCELLED_BY_HUMAN', proposal_id: PROPOSAL.proposal_id, trace_id: TRACE_ID })
  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(await sentTo('/cowork/approve')[0]!.clone().json()).toMatchObject({ approved: name === 'Aprobar' })
})

test('si la red falla, el error también se ve en el modal', async () => {
  server.use(http.post('/cowork/approve', () => HttpResponse.error()))
  const user = await openProposal()
  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))

  expect(await within(await modal()).findByRole('alert')).toHaveTextContent('No pudimos confirmar tu decisión')
})

test.each([
  ['proposal_already_resolved', 409, 'Esa Propuesta ya estaba resuelta: no se cambió nada más. En Mi Biblioteca ves cómo quedó.'],
  ['unknown_proposal', 404, 'No encontramos esa Propuesta.'],
])('si ya no hay nada que decidir (%s), el modal se cierra y el panel avisa', async (reason, status, message) => {
  answerDecision(status, error(reason, message))
  const user = await openProposal()
  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))

  expect(await (await panel()).findByRole('alert')).toHaveTextContent(message)
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  // Pudo resolverse en otra pestaña del navegador: la Biblioteca personal se vuelve a leer.
  expect(sentTo('/api/library')).toHaveLength(2)
})

test('no se puede decidir dos veces mientras se espera la respuesta', async () => {
  let answer = () => {}
  const waiting = new Promise<void>((resolve) => (answer = resolve))
  server.use(
    http.post('/cowork/approve', async () => {
      await waiting
      return undefined
    }),
  )
  const user = await openProposal()
  await user.click(within(await modal()).getByRole('button', { name: 'Cancelar' }))

  for (const button of within(await modal()).getAllByRole('button')) expect(button).toBeDisabled()
  answer()
  await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  expect(sentTo('/cowork/approve')).toHaveLength(1)
})

test('cambiar de Oyente descarta el modal sin resolver la Propuesta', async () => {
  await openProposal()

  await chooseListener('Lucas')

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(await select('Idle Moments')).not.toBeChecked()
  expect(sentTo('/cowork/approve')).toHaveLength(0)
})

test('una Propuesta que llega después de cambiar de Oyente no se le muestra al nuevo', async () => {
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
  await user.click(await select('Idle Moments'))
  await user.click((await addButton())!)
  await chooseListener('Lucas')
  answer()
  // Le da tiempo a la webapp a procesar la respuesta tardía.
  await new Promise((resolve) => setTimeout(resolve, 50))

  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})
