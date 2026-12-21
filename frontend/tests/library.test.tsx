import { render, screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

const libraryCards = async () =>
  within(await screen.findByRole('list', { name: 'Mi Biblioteca' })).getAllByRole('listitem')

test('tiene las pestañas Catálogo, Mi Biblioteca y Recomendaciones, y arranca en el Catálogo', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')

  expect(tab('Catálogo')).toHaveAttribute('aria-current', 'page')
  expect(await screen.findByRole('list', { name: 'Catálogo' })).toBeInTheDocument()

  await user.click(tab('Recomendaciones'))
  expect(tab('Recomendaciones')).toHaveAttribute('aria-current', 'page')
  expect(tab('Catálogo')).not.toHaveAttribute('aria-current')
  expect(screen.getByRole('heading', { name: 'Recomendaciones' })).toBeInTheDocument()
  expect(screen.getByText(/Todavía no hay Recomendaciones/)).toBeInTheDocument()
  expect(screen.queryByRole('list', { name: 'Catálogo' })).not.toBeInTheDocument()
})

test('Mi Biblioteca muestra título, artista y fecha de alta de los discos del Oyente', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))

  const albums = await libraryCards()
  expect(albums).toHaveLength(1)
  expect(albums[0]).toHaveTextContent('Kind of Blue')
  expect(albums[0]).toHaveTextContent('Miles Davis')
  expect(albums[0]).toHaveTextContent('20 de diciembre de 2026')
})

test('al cambiar de Oyente, Mi Biblioteca se actualiza sin mandar ninguna escritura', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  expect((await libraryCards())[0]).toHaveTextContent('Kind of Blue')

  await chooseListener('Juan Manuel')

  expect(tab('Mi Biblioteca')).toHaveAttribute('aria-current', 'page')
  const albums = await libraryCards()
  expect(albums).toHaveLength(1)
  expect(albums[0]).toHaveTextContent('Folk Singer')
  expect(requests.filter((request) => request.method !== 'GET')).toEqual([])
  const listenersSent = requests
    .filter((request) => new URL(request.url).pathname === '/api/library')
    .map((request) => request.headers.get('X-Listener-Id'))
  expect(listenersSent).toEqual(['ariel', 'juan-manuel'])
})

test('la respuesta tardía de un Oyente no pisa la Biblioteca personal de otro', async () => {
  let answerAriel = () => {}
  const arielWaits = new Promise<void>((resolve) => (answerAriel = resolve))
  server.use(
    http.get('/api/library', async ({ request }) => {
      if (request.headers.get('X-Listener-Id') !== 'ariel') return undefined
      await arielWaits
      const late = { title: 'Disco de Ariel', artist: 'Nadie', added_at: '2026-12-20T15:00:00Z', proposal_id: null }
      return HttpResponse.json({ library: { 'disco-de-ariel': late } })
    }),
  )
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await chooseListener('Juan Manuel')
  await libraryCards()

  const arielAnswered = new Promise((resolve) => server.events.on('response:mocked', resolve))
  answerAriel()
  await arielAnswered
  await new Promise((resolve) => setTimeout(resolve))

  const albums = await libraryCards()
  expect(albums).toHaveLength(1)
  expect(albums[0]).toHaveTextContent('Folk Singer')
})

test('volver a una pestaña no repite los pedidos: los datos viven por encima de las vistas', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await libraryCards()
  await user.click(tab('Catálogo'))
  await user.click(tab('Mi Biblioteca'))

  expect(await libraryCards()).toHaveLength(1)
  const paths = requests.map((request) => new URL(request.url).pathname)
  expect(paths.filter((path) => path === '/api/library')).toHaveLength(1)
  expect(paths.filter((path) => path === '/api/albums')).toHaveLength(1)
})

test('una Biblioteca personal vacía lo dice', async () => {
  render(<App />)
  const user = await chooseListener('Lucas')
  await user.click(tab('Mi Biblioteca'))

  expect(await screen.findByText(/Tu Biblioteca personal está vacía/)).toBeInTheDocument()
})

test('si Mi Biblioteca no carga, lo dice y permite reintentar', async () => {
  server.use(http.get('/api/library', () => HttpResponse.error(), { once: true }))
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))

  expect(await screen.findByRole('alert')).toHaveTextContent('No pudimos cargar tu Biblioteca personal')
  await user.click(screen.getByRole('button', { name: 'Reintentar' }))

  expect(await libraryCards()).toHaveLength(1)
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
