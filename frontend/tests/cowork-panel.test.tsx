import { render, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))
const select = (title: string) => screen.findByRole('checkbox', { name: `Seleccionar ${title}` })
const selected = async () =>
  within((await panel()).getByRole('list', { name: /^Selección/ }))
    .queryAllByRole('listitem')
    .map((item) => item.firstChild?.textContent)

const intentBar = async () => (await panel()).getByRole('textbox', { name: 'Pedile algo al agente' })
const sendButton = async () => (await panel()).getByRole('button', { name: 'Pedir al agente' })
const intents = () => requests.filter((request) => new URL(request.url).pathname === '/cowork/intent')

/** El único pedido al agente que salió, cuando ya salió. */
async function onlyIntent(): Promise<Request> {
  await waitFor(() => expect(intents()).toHaveLength(1))
  return intents()[0]!.clone()
}

function answerError(status: number, reason: string, message: string) {
  server.use(
    http.post('/cowork/intent', () => HttpResponse.json({ detail: { reason, message, trace_id: null } }, { status })),
  )
}

/** Agranda el Catálogo con discos inventados, para pasar el tope de la selección. */
function answerSevenAlbums() {
  const albums = [1, 2, 3, 4, 5, 6, 7].map((n) => ({
    id: `disco-${n}`, title: `Disco ${n}`, artist: 'Alguien', year: 1960, label: 'Sello',
    family: 'jazz', styles: ['Jazz modal'], in_personal_library: false,
  }))
  server.use(http.get('/api/albums', () => HttpResponse.json({ albums })))
}

test('manda la selección, la vista, el texto y el máximo a nombre del Oyente', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.click(await select('Idle Moments'))
  await user.type(await intentBar(), 'hola, ¿cómo andás?')
  await user.click(await sendButton())

  const request = await onlyIntent()
  expect(request.method).toBe('POST')
  expect(request.headers.get('X-Listener-Id')).toBe('ariel')
  expect(await request.json()).toEqual({
    selected_ids: ['kind-of-blue-1959', 'idle-moments-1963'],
    current_view: 'catalog',
    human_intent: 'hola, ¿cómo andás?',
    constraints: { max_recommendations: 3 },
  })
})

test('no_skill se muestra como aviso, y la selección y el texto quedan para reformular', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'hola')
  await user.click(await sendButton())

  expect(await (await panel()).findByText(/No entendí qué querés hacer/)).toBeInTheDocument()
  expect(await selected()).toEqual(['Kind of Blue'])
  expect(await intentBar()).toHaveValue('hola')
  expect(await sendButton()).toBeEnabled()
})

test('el máximo de recomendaciones va de 1 a 5 y la sugerencia solo completa el texto', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  const max = (await panel()).getByRole('combobox', { name: 'Máximo de recomendaciones' })
  expect(max).toHaveValue('3')
  expect(within(max).getAllByRole('option').map((option) => option.textContent)).toEqual(['1', '2', '3', '4', '5'])

  await user.selectOptions(max, '5')
  await user.click((await panel()).getByRole('button', { name: 'Recomendame discos parecidos' }))
  expect(await intentBar()).toHaveValue('Recomendame discos parecidos')
  expect(intents()).toHaveLength(0)

  await user.click(await sendButton())
  expect(await (await onlyIntent()).json()).toMatchObject({
    human_intent: 'Recomendame discos parecidos',
    constraints: { max_recommendations: 5 },
  })
})

test('se selecciona en Catálogo, ficha y Mi Biblioteca, y la selección sobrevive al cambio de pestaña', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Idle Moments'))
  // Tildar no abre la ficha.
  expect(screen.queryByRole('article')).not.toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Folk Singer' }))
  await user.click(await select('Folk Singer'))
  await user.click(tab('Mi Biblioteca'))
  await user.click(await select('Kind of Blue'))
  expect(await selected()).toEqual(['Idle Moments', 'Folk Singer', 'Kind of Blue'])

  await user.click(tab('Catálogo'))
  for (const title of ['Idle Moments', 'Folk Singer', 'Kind of Blue']) expect(await select(title)).toBeChecked()

  await user.click(await select('Folk Singer'))
  await user.click((await panel()).getByRole('button', { name: 'Quitar Idle Moments de la selección' }))
  expect(await selected()).toEqual(['Kind of Blue'])
  expect(await select('Idle Moments')).not.toBeChecked()
})

test.each([
  ['album_detail', async (user: Awaited<ReturnType<typeof chooseListener>>) => {
    await user.click(screen.getByRole('button', { name: 'Idle Moments' }))
    await screen.findByRole('article')
  }],
  ['personal_library', async (user: Awaited<ReturnType<typeof chooseListener>>) => user.click(tab('Mi Biblioteca'))],
  ['recommendations', async (user: Awaited<ReturnType<typeof chooseListener>>) => user.click(tab('Recomendaciones'))],
])('current_view es la vista en la que está el Oyente al pedir: %s', async (view, goThere) => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await goThere(user)
  await user.type(await intentBar(), 'hola')
  await user.click(await sendButton())

  expect(await (await onlyIntent()).json()).toMatchObject({ current_view: view })
})

test('no deja seleccionar más de 5 álbumes, y lo dice', async () => {
  answerSevenAlbums()
  render(<App />)
  const user = await chooseListener('Ariel')
  for (const n of [1, 2, 3, 4, 5, 6]) await user.click(await select(`Disco ${n}`))

  expect(await selected()).toEqual(['Disco 1', 'Disco 2', 'Disco 3', 'Disco 4', 'Disco 5'])
  expect(await select('Disco 6')).not.toBeChecked()
  expect((await panel()).getByText(/hasta 5 álbumes por pedido/)).toBeInTheDocument()

  await user.click(await select('Disco 1'))
  await user.click(await select('Disco 6'))
  expect(await selected()).toEqual(['Disco 2', 'Disco 3', 'Disco 4', 'Disco 5', 'Disco 6'])
  expect((await panel()).queryByText(/hasta 5 álbumes por pedido/)).not.toBeInTheDocument()
})

test('cambiar de Oyente vacía la selección, el texto y los avisos', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'hola')
  await user.click(await sendButton())
  await (await panel()).findByText(/No entendí/)

  await chooseListener('Lucas')

  expect(await select('Kind of Blue')).not.toBeChecked()
  expect((await panel()).getByText(/Tildá hasta 5 álbumes/)).toBeInTheDocument()
  expect(await intentBar()).toHaveValue('')
  expect((await panel()).queryByText(/No entendí/)).not.toBeInTheDocument()
})

test('sin selección o sin texto avisa qué falta y no manda nada', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await select('Kind of Blue')
  await user.click(await sendButton())
  expect((await panel()).getByRole('status')).toHaveTextContent('Tildá al menos un álbum')

  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), '   ')
  await user.click(await sendButton())
  expect((await panel()).getByRole('status')).toHaveTextContent('Escribí qué querés')
  expect(intents()).toHaveLength(0)
})

test('mientras el agente trabaja no se puede mandar el mismo pedido dos veces', async () => {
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
  await user.type(await intentBar(), 'hola')
  await user.click(await sendButton())

  expect((await panel()).getByRole('button', { name: 'El agente está trabajando…' })).toBeDisabled()
  answer()
  await (await panel()).findByText(/No entendí/)
  expect(await sendButton()).toBeEnabled()
  expect(intents()).toHaveLength(1)
})

test('con el agente apagado los controles siguen activos, y el 503 actualiza el indicador', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await screen.findByText('Agente encendido')
  server.use(http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: false })))
  answerError(503, 'mcp_disabled', 'El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.')

  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'recomendame algo')
  await user.click(await sendButton())

  expect(await (await panel()).findByRole('alert')).toHaveTextContent('El agente/MCP está desactivado')
  expect(await screen.findByText('Agente apagado · solo lectura')).toBeInTheDocument()

  for (const control of (await panel()).getAllByRole('button')) expect(control).toBeEnabled()
  expect(await select('Idle Moments')).toBeEnabled()
  await user.click(await sendButton())
  await waitFor(() => expect(intents()).toHaveLength(2))
})

test('otro error se muestra como aviso, sin volver a preguntar por el agente', async () => {
  answerError(409, 'patch_conflict', 'Tu Biblioteca personal cambió. Volvé a pedirle el cambio al agente.')
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'recomendame algo')
  await user.click(await sendButton())

  expect(await (await panel()).findByRole('alert')).toHaveTextContent('Tu Biblioteca personal cambió')
  expect(requests.filter((request) => new URL(request.url).pathname === '/api/agent-status')).toHaveLength(1)
})

test.each([
  ['llm_unavailable', 'El agente no pudo consultar al modelo de lenguaje. Probá de nuevo en un rato.'],
  ['time_limit', 'El agente tardó demasiado y cortó la vuelta sin cambiar nada. Probá de nuevo.'],
])('un 503 %s se muestra como aviso del panel, y se puede volver a pedir', async (reason, message) => {
  answerError(503, reason, message)
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'recomendame algo')
  await user.click(await sendButton())

  expect(await (await panel()).findByRole('alert')).toHaveTextContent(message)
  // El MCP está encendido: el indicador no cambia, y el pedido queda como estaba.
  expect(screen.getByText('Agente encendido')).toBeInTheDocument()
  expect(await selected()).toEqual(['Kind of Blue'])
  expect(await intentBar()).toHaveValue('recomendame algo')
  expect(await sendButton()).toBeEnabled()
})

test.each([
  ['la red falla', () => HttpResponse.error()],
  ['la API responde sin el formato del contrato', () => new HttpResponse('Internal Server Error', { status: 500 })],
  ['la API rechaza la forma del pedido', () => HttpResponse.json({ detail: [{ msg: 'x' }] }, { status: 422 })],
])('si %s, lo dice y se puede volver a pedir', async (_, answer) => {
  server.use(http.post('/cowork/intent', answer, { once: true }))
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Kind of Blue'))
  await user.type(await intentBar(), 'hola')
  await user.click(await sendButton())
  expect(await (await panel()).findByRole('alert')).toHaveTextContent('No pudimos mandarle tu pedido al agente')

  await user.click(await sendButton())
  expect(await (await panel()).findByText(/No entendí/)).toBeInTheDocument()
  expect((await panel()).queryByRole('alert')).not.toBeInTheDocument()
})
