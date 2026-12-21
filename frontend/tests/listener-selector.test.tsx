import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '../src/App'
import { requests, server } from './server'

test('muestra a los cuatro Oyentes que entrega la API, sin ninguno elegido y sin pedir contraseña', async () => {
  render(<App />)

  expect(await screen.findByRole('option', { name: 'Nicolás' })).toBeInTheDocument()
  const selector = screen.getByRole('combobox', { name: 'Oyente' })
  expect(selector).toHaveDisplayValue('Elegí un Oyente')
  for (const name of ['Ariel', 'Juan Manuel', 'Lucas']) {
    expect(screen.getByRole('option', { name })).toBeInTheDocument()
  }
  expect(document.querySelector('input[type="password"]')).toBeNull()
})

test('elegir un Oyente, y después otro, cambia quién explora sin mandar ninguna escritura', async () => {
  const user = userEvent.setup()
  render(<App />)
  await screen.findByRole('option', { name: 'Ariel' })
  const selector = screen.getByRole('combobox', { name: 'Oyente' })

  await user.selectOptions(selector, 'Ariel')
  expect(selector).toHaveDisplayValue('Ariel')
  expect(screen.getByRole('heading', { name: 'Hola, Ariel' })).toBeInTheDocument()

  await user.selectOptions(selector, 'Juan Manuel')
  expect(selector).toHaveDisplayValue('Juan Manuel')
  expect(screen.getByRole('heading', { name: 'Hola, Juan Manuel' })).toBeInTheDocument()

  expect(requests.filter((request) => request.method !== 'GET')).toEqual([])
})

test('si la API no responde, lo dice y permite reintentar', async () => {
  server.use(http.get('/api/listeners', () => HttpResponse.error(), { once: true }))
  const user = userEvent.setup()
  render(<App />)

  expect(await screen.findByRole('alert')).toHaveTextContent('No pudimos cargar los Oyentes')
  await user.click(screen.getByRole('button', { name: 'Reintentar' }))

  expect(await screen.findByRole('option', { name: 'Ariel' })).toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
