import { render, screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { chooseListener, tab } from './actions'
import { requests, server } from './server'

/** La ficha abierta, una vez que cargó el álbum. */
const sheet = async (title: string) => within(await screen.findByRole('article', { name: title }))

test('desde el Catálogo abre la ficha con resumen, estilos, músicos y fuente, y la cierra', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await screen.findByRole('button', { name: 'Kind of Blue' }))

  const album = await sheet('Kind of Blue')
  expect(album.getByText('Sesiones de 1959 que llevaron el jazz modal al gran público.')).toBeInTheDocument()
  expect(album.getByText('Miles Davis · 1959 · Columbia')).toBeInTheDocument()
  expect(album.getByText('Jazz modal')).toBeInTheDocument()
  expect(album.getByText('En tu biblioteca')).toBeInTheDocument()

  const [miles, coltrane, townsend] = within(album.getByRole('list', { name: 'Músicos' })).getAllByRole('listitem')
  expect(miles).toHaveTextContent('Miles Davis')
  expect(miles).toHaveTextContent('Líder · trompeta')
  expect(coltrane).toHaveTextContent('John Coltrane')
  expect(coltrane).toHaveTextContent('Acompañante · saxo tenor')
  expect(townsend).toHaveTextContent('Irving Townsend')
  expect(townsend).toHaveTextContent(/producción$/i)

  expect(album.getByRole('link', { name: /MusicBrainz/ })).toHaveAttribute(
    'href',
    'https://musicbrainz.org/release-group/8e8a594f-2175-38c7-a871-abb68ec363e7',
  )
  expect(screen.queryByRole('list', { name: 'Catálogo' })).not.toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Cerrar ficha' }))
  expect(await screen.findByRole('list', { name: 'Catálogo' })).toBeInTheDocument()
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})

test('la ficha se pide a nombre del Oyente elegido', async () => {
  render(<App />)
  const user = await chooseListener('Juan Manuel')
  await user.click(await screen.findByRole('button', { name: 'Kind of Blue' }))

  expect((await sheet('Kind of Blue')).queryByText('En tu biblioteca')).not.toBeInTheDocument()
  const request = requests.find(({ url }) => new URL(url).pathname === '/api/albums/kind-of-blue-1959')
  expect(request?.headers.get('X-Listener-Id')).toBe('juan-manuel')
})

test('desde Mi Biblioteca también se abre, y al cerrarla se vuelve a Mi Biblioteca', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(tab('Mi Biblioteca'))
  await user.click(await screen.findByRole('button', { name: 'Kind of Blue' }))
  await sheet('Kind of Blue')

  await user.click(screen.getByRole('button', { name: 'Cerrar ficha' }))

  expect(await screen.findByRole('list', { name: 'Mi Biblioteca' })).toBeInTheDocument()
})

test('tocar cualquier pestaña cierra la ficha, incluso la misma desde la que se abrió', async () => {
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await screen.findByRole('button', { name: 'Folk Singer' }))
  await sheet('Folk Singer')

  await user.click(tab('Catálogo'))

  expect(screen.queryByRole('article')).not.toBeInTheDocument()
  expect(await screen.findByRole('list', { name: 'Catálogo' })).toBeInTheDocument()
})

test('si la ficha no carga, lo dice y permite reintentar', async () => {
  server.use(http.get('/api/albums/:albumId', () => HttpResponse.error(), { once: true }))
  render(<App />)
  const user = await chooseListener('Ariel')
  await user.click(await screen.findByRole('button', { name: 'Kind of Blue' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('No pudimos cargar la ficha')
  await user.click(screen.getByRole('button', { name: 'Reintentar' }))

  await sheet('Kind of Blue')
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
