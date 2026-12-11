import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

const envDir = fileURLToPath(new URL('../', import.meta.url))

export default defineConfig(({ mode }) => {
  const { API_PROXY_TARGET } = loadEnv(mode, envDir, 'API_PROXY_TARGET')

  return {
    plugins: [react(), tailwindcss()],
    server: {
      strictPort: true,
      proxy: {
        '/api': API_PROXY_TARGET || 'http://127.0.0.1:8000',
      },
    },
  }
})
