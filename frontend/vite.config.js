import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const localInputs = [
  './src/content/public.js',
  './src/data/dashboard.json',
  './src/data/worldSeries.json',
]
const entry = 'virtual:india-over-time'
const resolvedEntry = '\0' + entry

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'india-over-time-entry',
      resolveId(id) {
        if (id === entry) return resolvedEntry
      },
      load(id) {
        if (id !== resolvedEntry) return
        const ready = localInputs.every((path) => existsSync(fileURLToPath(new URL(path, import.meta.url))))
        return ready
          ? 'export { default } from "/src/App.jsx"'
          : 'export { default } from "/src/SourcePreview.jsx"'
      },
    },
  ],
})
