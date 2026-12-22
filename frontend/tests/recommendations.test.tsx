import { render, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))
const select = (title: string) => screen.findByRole('checkbox', { name: `Seleccionar ${title}` })
const card = async (title: string) => {
  const items = within(await screen.findByRole('list', { name: 'Recomendaciones' })).getAllByRole('listitem')
  return within(items.find((item) => within(item).queryByRole('button', { name: title }))!)
}

const IDLE_MOMENTS = {
  album_id: 'idle-moments-1963',
  title: 'Idle Moments',
  artist: 'Grant Green',
  explanation: 'Grant Green grabó este disco en el mismo clima nocturno.',
  evidence: [
    {
      connection_type: 'documentary_relation',
      evidence_path: ['folk-singer-1964', 'idle-moments-1963'],
      detail: 'Los dos discos nacieron de sesiones de 1963.',
      source_url: 'https://en.wikipedia.org/wiki/Grant_Green',
    },
    {
      connection_type: 'bridge_musician',
      evidence_path: ['folk-singer-1964', 'willie-dixon', 'x', 'joe-henderson', 'idle-moments-1963'],
      detail: 'Willie Dixon tocó en Folk Singer y en X; Joe Henderson, en X y en Idle Moments',
      source_url: 'https://musicbrainz.org/release-group/b65889f6-1a7a-3233-b42c-6382fac570b1',
    },
  ],
}

const KIND_OF_BLUE = {
  album_id: 'kind-of-blue-1959',
  title: 'Kind of Blue',
  artist: 'Miles Davis',
  explanation: 'Es la puerta de entrada al jazz modal.',
  evidence: [
    {
      connection_type: 'same_label',
      evidence_path: ['folk-singer-1964', 'Columbia', 'kind-of-blue-1959'],
      detail: 'Columbia',
      source_url: 'https://musicbrainz.org/release-group/8e8a594f-2175-38c7-a871-abb68ec363e7',
    },
  ],
}

function answerRecommendations(...recommendations: object[]) {
  server.use(
    http.post('/cowork/intent', () =>
      HttpResponse.json({
        response_type: 'recommendations',
        trace_id: '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44',
        skill: 'recommend_albums',
        recommendations,
      }),
    ),
  )
}

async function askAbout(user: Awaited<ReturnType<typeof chooseListener>>, ...titles: string[]) {
  for (const title of titles) await user.click(await select(title))
  await user.type((await panel()).getByRole('textbox', { name: 'Pedile algo al agente' }), 'recomendame algo parecido')
  await user.click((await panel()).getByRole('button', { name: 'Pedir al agente' }))
}

test('al recibir Recomendaciones pasa a esa vista, con el pedido y cada disco con su explicación y evidencia', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer', 'Kind of Blue')

  const request = within(await screen.findByRole('region', { name: 'Tu pedido' }))
  expect(request.getByText('recomendame algo parecido')).toBeInTheDocument()
  expect(request.getAllByRole('listitem').map((item) => item.textContent)).toEqual([
    // Las iniciales de la tapa y el título.
    'FSFolk Singer',
    'KOKind of Blue',
  ])
  expect(tab('Recomendaciones')).toHaveAttribute('aria-current', 'page')

  const idleMoments = await card('Idle Moments')
  expect(idleMoments.getByText('Grant Green')).toBeInTheDocument()
  expect(idleMoments.getByText('Grant Green grabó este disco en el mismo clima nocturno.')).toBeInTheDocument()

  const evidence = within(idleMoments.getByRole('list', { name: 'Evidencia de Idle Moments' })).getAllByRole('listitem')
  expect(evidence).toHaveLength(2)
  expect(evidence[0]).toHaveTextContent('Relación documentada: Los dos discos nacieron de sesiones de 1963.')
  expect(within(evidence[0]!).getByRole('link', { name: 'fuente' })).toHaveAttribute(
    'href',
    'https://en.wikipedia.org/wiki/Grant_Green',
  )
  expect(evidence[1]).toHaveTextContent('Músico puente: Willie Dixon tocó en Folk Singer')
})

test('un disco que conecta con dos álbumes del pedido muestra los dos caminos y de cuál sale cada uno', async () => {
  const sameStyle = (selectedId: string) => ({
    connection_type: 'same_style',
    evidence_path: [selectedId, 'blues-electrico', 'idle-moments-1963'],
    detail: 'Blues eléctrico',
    source_url: 'https://musicbrainz.org/release-group/b65889f6-1a7a-3233-b42c-6382fac570b1',
  })
  answerRecommendations({ ...IDLE_MOMENTS, evidence: [sameStyle('folk-singer-1964'), sameStyle('kind-of-blue-1959')] })
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer', 'Kind of Blue')

  const evidence = within(
    (await card('Idle Moments')).getByRole('list', { name: 'Evidencia de Idle Moments' }),
  ).getAllByRole('listitem')
  expect(evidence).toHaveLength(2)
  expect(evidence[0]).toHaveTextContent('Con Folk Singer · Mismo estilo: Blues eléctrico')
  expect(evidence[1]).toHaveTextContent('Con Kind of Blue · Mismo estilo: Blues eléctrico')
})

test('con un solo álbum en el pedido, la evidencia no repite con cuál conecta', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer')

  expect((await card('Idle Moments')).queryByText(/Con Folk Singer/)).not.toBeInTheDocument()
})

test('al recibir Recomendaciones se vacía la selección, y los discos recomendados se pueden tildar', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  const user = await chooseListener('Ariel')
  await askAbout(user, 'Folk Singer')

  const idleMoments = await card('Idle Moments')
  expect((await panel()).getByText(/Tildá hasta 5 álbumes/)).toBeInTheDocument()

  await user.click(idleMoments.getByRole('checkbox', { name: 'Seleccionar Idle Moments' }))
  expect((await panel()).getByText('Selección (1/5)')).toBeInTheDocument()
})

test('un disco recomendado que ya está en la Biblioteca personal se marca y no se puede tildar', async () => {
  answerRecommendations(KIND_OF_BLUE, IDLE_MOMENTS)
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer')

  const kindOfBlue = await card('Kind of Blue')
  expect(kindOfBlue.getByText('En tu biblioteca')).toBeInTheDocument()
  expect(kindOfBlue.getByRole('checkbox')).toBeDisabled()

  const idleMoments = await card('Idle Moments')
  expect(idleMoments.queryByText('En tu biblioteca')).not.toBeInTheDocument()
  expect(idleMoments.getByRole('checkbox')).toBeEnabled()
})

test('con mucha evidencia muestra la primera y deja el resto plegado', async () => {
  const [relation] = IDLE_MOMENTS.evidence
  const evidence = [1, 2, 3, 4, 5, 6, 7].map((n) => ({
    ...relation, detail: `Camino ${n}`, evidence_path: ['folk-singer-1964', `m-${n}`, 'idle-moments-1963'],
  }))
  answerRecommendations({ ...IDLE_MOMENTS, evidence })
  render(<App />)
  const user = await chooseListener('Ariel')
  await askAbout(user, 'Folk Singer')

  const idleMoments = await card('Idle Moments')
  expect(idleMoments.getByText('Camino 5', { exact: false })).toBeVisible()
  expect(idleMoments.getByText('Camino 6', { exact: false })).not.toBeVisible()

  await user.click(idleMoments.getByText('Ver toda la evidencia (2 más)'))
  expect(idleMoments.getByText('Camino 7', { exact: false })).toBeVisible()
})

test('las Recomendaciones quedan al ir a la ficha o a otra pestaña y volver', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  const user = await chooseListener('Ariel')
  await askAbout(user, 'Folk Singer')

  await user.click((await card('Idle Moments')).getByRole('button', { name: 'Idle Moments' }))
  await screen.findByRole('article', { name: 'Idle Moments' })
  await user.click(screen.getByRole('button', { name: 'Cerrar ficha' }))
  await card('Idle Moments')

  await user.click(tab('Catálogo'))
  await user.click(tab('Recomendaciones'))
  await card('Idle Moments')
})

test('pedidas desde la ficha, la ficha se cierra para mostrarlas', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await screen.findByRole('button', { name: 'Folk Singer' }))
  await screen.findByRole('article')
  await askAbout(user, 'Folk Singer')

  await card('Idle Moments')
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})

test.each([
  ['no_candidates', 'No encontré en el Catálogo semilla discos con evidencia que los conecte con tu selección.'],
  ['llm_abstained', 'Ninguno de estos discos es más blusero que el que elegiste.'],
  ['validation_failed', 'No pude armar una respuesta que se apoye en la evidencia del Catálogo semilla. Probá de nuevo.'],
])('una Abstención (%s) se muestra como aviso del panel, sin cambiar de vista ni perder la selección', async (reason, message) => {
  server.use(
    http.post('/cowork/intent', () =>
      HttpResponse.json({
        response_type: 'abstention',
        trace_id: '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44',
        skill: 'recommend_albums',
        reason,
        message,
      }),
    ),
  )
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer')

  expect(await (await panel()).findByRole('status')).toHaveTextContent(message)
  expect(tab('Catálogo')).toHaveAttribute('aria-current', 'page')
  expect((await panel()).getByText('Selección (1/5)')).toBeInTheDocument()
})

test('si se cambia de Oyente mientras el agente trabaja, el nuevo no recibe las Recomendaciones del anterior', async () => {
  let answer = () => {}
  const agentWorks = new Promise<void>((resolve) => (answer = resolve))
  server.use(
    http.post('/cowork/intent', async () => {
      await agentWorks
      return HttpResponse.json({
        response_type: 'recommendations',
        trace_id: '6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44',
        skill: 'recommend_albums',
        recommendations: [IDLE_MOMENTS],
      })
    }),
  )
  let answered = false
  server.events.on('response:mocked', ({ request }) => {
    if (new URL(request.url).pathname === '/cowork/intent') answered = true
  })
  render(<App />)
  await askAbout(await chooseListener('Ariel'), 'Folk Singer')
  await waitFor(() => expect(requests.some(({ url }) => url.endsWith('/cowork/intent'))).toBe(true))

  const user = await chooseListener('Lucas')
  answer()
  await waitFor(() => expect(answered).toBe(true))
  // Le da tiempo a la webapp a procesar la respuesta tardía.
  await new Promise((resolve) => setTimeout(resolve, 50))

  expect(tab('Catálogo')).toHaveAttribute('aria-current', 'page')
  await user.click(tab('Recomendaciones'))
  expect(screen.getByText(/Todavía no hay Recomendaciones/)).toBeInTheDocument()
})

test('al llegar Recomendaciones la página vuelve arriba, aunque el pedido se haya hecho desde el final del Catálogo', async () => {
  answerRecommendations(IDLE_MOMENTS)
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await select('Folk Singer'))
  expect(window.scrollTo).not.toHaveBeenCalled()

  await user.type((await panel()).getByRole('textbox', { name: 'Pedile algo al agente' }), 'recomendame algo parecido')
  await user.click((await panel()).getByRole('button', { name: 'Pedir al agente' }))

  await screen.findByRole('list', { name: 'Recomendaciones' })
  expect(window.scrollTo).toHaveBeenCalledExactlyOnceWith(0, 0)
})
