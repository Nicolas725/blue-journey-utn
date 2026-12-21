import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { requests, server } from './server'

async function chooseListener(name: string) {
  const user = userEvent.setup()
  await screen.findByRole('option', { name })
  await user.selectOptions(screen.getByRole('combobox', { name: 'Oyente' }), name)
  return user
}

const cards = async () => within(await screen.findByRole('list', { name: 'Catálogo' })).getAllByRole('listitem')

test('muestra los álbumes en el orden de la API y marca los que ya están en la Biblioteca personal', async () => {
  render(<App />)
  await chooseListener('Ariel')

  const [kindOfBlue, idleMoments, folkSinger] = await cards()
  expect(kindOfBlue).toHaveTextContent('Kind of Blue')
  expect(kindOfBlue).toHaveTextContent('Miles Davis')
  expect(kindOfBlue).toHaveTextContent('1959 · Columbia')
  expect(kindOfBlue).toHaveTextContent('En tu biblioteca')
  expect(idleMoments).toHaveTextContent('Idle Moments')
  expect(idleMoments).not.toHaveTextContent('En tu biblioteca')
  expect(folkSinger).toHaveTextContent('Folk Singer')
  expect(await cards()).toHaveLength(3)
})

test('pide el catálogo a nombre del Oyente elegido, y de nuevo al cambiar de Oyente', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  expect((await cards())[0]).toHaveTextContent('En tu biblioteca')

  await user.selectOptions(screen.getByRole('combobox', { name: 'Oyente' }), 'Juan Manuel')

  const [kindOfBlue, , folkSinger] = await cards()
  expect(kindOfBlue).not.toHaveTextContent('En tu biblioteca')
  expect(folkSinger).toHaveTextContent('En tu biblioteca')
  const listenersSent = requests
    .filter((request) => new URL(request.url).pathname === '/api/albums')
    .map((request) => request.headers.get('X-Listener-Id'))
  expect(listenersSent).toEqual(['ariel', 'juan-manuel'])
})

test('no pide el catálogo antes de que haya un Oyente elegido', async () => {
  render(<App />)
  await screen.findByRole('option', { name: 'Ariel' })

  expect(requests.map((request) => new URL(request.url).pathname)).not.toContain('/api/albums')
})

test('dibuja cada tapa con las iniciales del título y un degradé por familia, sin pedir imágenes', async () => {
  render(<App />)
  await chooseListener('Ariel')
  await cards()

  const covers = ['KO', 'IM', 'FS'].map((initials) => screen.getByText(initials))
  const gradients = covers.map((cover) => cover.style.backgroundImage)
  for (const gradient of gradients) expect(gradient).toMatch(/^linear-gradient\(/)
  expect(new Set(gradients).size).toBe(3)

  expect(document.querySelector('img')).toBeNull()
  for (const request of requests) expect(new URL(request.url).origin).toBe(window.location.origin)
})

test('si el catálogo no carga, lo dice y permite reintentar', async () => {
  server.use(http.get('/api/albums', () => HttpResponse.error(), { once: true }))
  render(<App />)
  const user = await chooseListener('Ariel')

  expect(await screen.findByRole('alert')).toHaveTextContent('No pudimos cargar el Catálogo')
  await user.click(screen.getByRole('button', { name: 'Reintentar' }))

  expect(await cards()).toHaveLength(3)
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
