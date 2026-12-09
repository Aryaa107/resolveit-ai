import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Pin the dev port so it matches the backend CORS allow-list.
    // strictPort fails fast instead of silently moving to an origin the
    // backend does not allow (a common cause of "Network Error").
    port: 5173,
    strictPort: true,
  },
  preview: {
    port: 4173,
    strictPort: true,
  },
})
