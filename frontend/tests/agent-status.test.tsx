import { act, render, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '../src/App'
import { requests, server } from './server'

const ON = 'Agente encendido'
const OFF = 'Agente apagado · solo lectura'

function answerStatus(mcpEnabled: boolean) {
  server.use(http.get('/api/agent-status', () => HttpResponse.json({ mcp_enabled: mcpEnabled })))
}

function statusRequests() {
  return requests.filter((request) => new URL(request.url).pathname === '/api/agent-status')
}

afterEach(() => {
  vi.useRealTimers()
})

test('al cargar muestra que el agente está encendido', async () => {
  render(<App />)

  expect(await screen.findByText(ON)).toBeInTheDocument()
  expect(screen.queryByText(OFF)).not.toBeInTheDocument()
})

test('con el MCP apagado lo dice, y los Oyentes se siguen pudiendo elegir', async () => {
  answerStatus(false)
  render(<App />)

  expect(await screen.findByText(OFF)).toBeInTheDocument()
  expect(screen.queryByText(ON)).not.toBeInTheDocument()
  expect(await screen.findByRole('option', { name: 'Ariel' })).toBeInTheDocument()
  expect(screen.getByRole('combobox', { name: 'Oyente' })).toBeEnabled()
})

test('vuelve a preguntar cada 10 s y sigue los cambios en las dos direcciones', async () => {
  // Solo el intervalo es falso: la red y las esperas de Testing Library usan el reloj real.
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
  const { unmount } = render(<App />)
  await screen.findByText(ON)

  answerStatus(false)
  act(() => vi.advanceTimersByTime(9_999))
  expect(statusRequests()).toHaveLength(1)
  act(() => vi.advanceTimersByTime(1))
  expect(await screen.findByText(OFF)).toBeInTheDocument()

  answerStatus(true)
  act(() => vi.advanceTimersByTime(10_000))
  expect(await screen.findByText(ON)).toBeInTheDocument()
  expect(statusRequests()).toHaveLength(3)

  unmount()
  vi.advanceTimersByTime(30_000)
  expect(statusRequests()).toHaveLength(3)
})

test('si la API deja de responder, no sigue diciendo que está encendido', async () => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
  render(<App />)
  await screen.findByText(ON)

  server.use(http.get('/api/agent-status', () => HttpResponse.error()))
  act(() => vi.advanceTimersByTime(10_000))

  expect(await screen.findByText(OFF)).toBeInTheDocument()
})

test('es solo un indicador: no hay ningún control para apagar el MCP', async () => {
  render(<App />)
  const indicator = await screen.findByText(ON)

  expect(indicator.closest('button, a, label, [tabindex]')).toBeNull()
  for (const role of ['button', 'switch', 'checkbox', 'link']) {
    expect(screen.queryByRole(role, { name: /agente|mcp|apagar|encender/i })).not.toBeInTheDocument()
  }
})
