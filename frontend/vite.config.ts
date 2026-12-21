import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => {
  // Los mismos puertos que docker compose: del entorno o del `.env` de la raíz.
  const env = loadEnv(mode, '..', ['API_PORT', 'WEB_PORT'])
  const api = `http://127.0.0.1:${env.API_PORT || 8000}`

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: Number(env.WEB_PORT || 5173),
      strictPort: true,
      proxy: { '/api': api, '/cowork': api },
    },
    test: {
      environment: 'jsdom',
      setupFiles: './tests/setup.ts',
    },
  }
})
