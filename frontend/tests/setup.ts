import '@testing-library/jest-dom/vitest'

import { cleanup } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach, vi } from 'vitest'

import { requests, server } from './server'

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))

// jsdom no dibuja: su `scrollTo` solo escribe un aviso en la consola.
beforeEach(() => {
  window.scrollTo = vi.fn()
})

afterEach(() => {
  cleanup()
  server.resetHandlers()
  requests.length = 0
})

afterAll(() => server.close())
